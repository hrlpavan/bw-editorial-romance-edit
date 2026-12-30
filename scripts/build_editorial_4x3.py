#!/usr/bin/env python3
"""
Build a 20s full-bleed 4:3 (1440x1080 @ 60fps) black-and-white emotional edit
with a continuous dialogue hook, sidechain-ducked BGM swell, dialogue-only
Helvetica Neue captions, and an editable DaVinci Resolve FCP7 XML timeline.
"""
import argparse
import json
import os
import subprocess
import urllib.parse
import xml.etree.ElementTree as ET
from xml.dom import minidom


def run(cmd):
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Failed: {' '.join(cmd)}\n{res.stderr[-1000:]}")
    return res


def fmt_ass(t):
    h, m, s = int(t // 3600), int((t % 3600) // 60), int(t % 60)
    cs = int(round((t - int(t)) * 100))
    if cs >= 100:
        s += 1
        cs -= 100
    return f"{h:d}:{m:02d}:{s:02d}.{cs:02d}"


def build_ass(caption_cues, width, height, out_ass, watermark="VALCOSOCIETY"):
    """Build dialogue-only ASS captions (no song lyric captions)."""
    cy = height // 2
    x_left = int(round(width * 0.145))
    x_right = int(round(width * 0.855))
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Editorial,Helvetica Neue,44,&H00FFFFFF,&H00FFFFFF,&H00000000,&H60000000,0,0,0,0,100,100,-1.6,0,1,0,1.0,4,40,40,40,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(out_ass, "w") as f:
        f.write(header)
        for idx, cue in enumerate(caption_cues):
            st, en, side, lines = cue["start"], cue["end"], cue["side"], cue["lines"]
            an = 4 if side == "left" else 6
            cx = x_left if side == "left" else x_right
            rendered_lines = []
            for line_words in lines:
                parts = []
                for w_st, word in line_words:
                    ms0 = max(0, int(round((w_st - st) * 1000)))
                    ms1 = ms0 + 160
                    parts.append(f"{{\\alpha&HFF&\\t({ms0},{ms1},\\alpha&H00&)}}{word}")
                rendered_lines.append(" ".join(parts))
            body = "\\N".join(rendered_lines)
            f.write(
                f"Dialogue: {idx},{fmt_ass(st)},{fmt_ass(en)},Editorial,,0,0,0,,"
                f"{{\\fnHelvetica Neue\\fs44\\b0\\c&H00FFFFFF&\\an{an}\\pos({cx},{cy})\\fad(0,200)}}{body}\n"
            )
        if watermark:
            f.write(
                f"Dialogue: 99,0:00:00.00,0:01:00.00,Editorial,,0,0,0,,"
                f"{{\\fnHelvetica Neue\\fs20\\b0\\fsp4.0\\c&H58FFFFFF&\\an5\\pos({width // 2},{int(round(height * 0.87))})}}{watermark}\n"
            )


def render_dialogue(dlg_src, dlg_start, dlg_dur, dlg_crop, width, height, fps, out_dir):
    dlg_mp4 = os.path.join(out_dir, "dlg.mp4")
    run([
        "ffmpeg", "-y", "-ss", f"{dlg_start:.3f}", "-t", f"{dlg_dur:.3f}", "-i", dlg_src,
        "-vf", f"crop={dlg_crop},scale={width}:{height}:flags=lanczos,fps={fps},fade=t=in:st=0:d=0.30,format=yuv420p",
        "-af", "highpass=f=85,acompressor=threshold=-18dB:ratio=3:attack=5:release=50,loudnorm=I=-14:TP=-1.5:LRA=7",
        "-c:v", "libx264", "-preset", "fast", "-crf", "15",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", dlg_mp4
    ])
    dlg_wav = os.path.join(out_dir, "dlg.wav")
    run(["ffmpeg", "-y", "-i", dlg_mp4, "-vn", "-ar", "48000", "-ac", "2", dlg_wav])
    return dlg_mp4, dlg_wav


def render_shots(raw_video, shots, crop_expr, width, height, fps, clips_dir):
    base_scale = f"crop={crop_expr},scale={width}:{height}:flags=lanczos"
    clip_paths = []
    for idx, shot in enumerate(shots):
        raw_st = shot["raw_start"]
        dur = shot["duration"]
        spd = shot.get("speed", 0.80)
        label = shot.get("label", f"shot_{idx:02d}")
        out_clip = os.path.join(clips_dir, f"shot_{idx:02d}_{label}.mp4")
        src_dur = dur * spd + 0.15
        fade_out = f",fade=t=out:st={dur - 0.85:.2f}:d=0.85" if idx == len(shots) - 1 else ""
        vf = (
            f"{base_scale},setpts=PTS/{spd:.3f},fps={fps},"
            f"vignette=PI/4{fade_out},format=yuv420p"
        )
        run([
            "ffmpeg", "-y", "-ss", f"{raw_st:.3f}", "-t", f"{src_dur:.3f}", "-i", raw_video,
            "-vf", vf, "-t", f"{dur:.3f}", "-an",
            "-c:v", "libx264", "-preset", "fast", "-crf", "15", out_clip
        ])
        clip_paths.append(out_clip)
    return clip_paths


def export_resolve_xml(raw_video, song_wav, song_offset, shots, width, height, fps, out_xml):
    total_dur = sum(s["duration"] for s in shots)
    xmeml = ET.Element("xmeml", version="4")
    seq = ET.SubElement(xmeml, "sequence")
    ET.SubElement(seq, "name").text = "BW_Editorial_4x3"
    ET.SubElement(seq, "duration").text = str(int(round(total_dur * fps)))
    rate = ET.SubElement(seq, "rate")
    ET.SubElement(rate, "timebase").text = str(fps)
    ET.SubElement(rate, "ntsc").text = "FALSE"

    media = ET.SubElement(seq, "media")
    video = ET.SubElement(media, "video")
    fmt = ET.SubElement(video, "format")
    sc = ET.SubElement(fmt, "samplecharacteristics")
    ET.SubElement(sc, "width").text = str(width)
    ET.SubElement(sc, "height").text = str(height)

    v1 = ET.SubElement(video, "track")
    raw_url = "file://" + urllib.parse.quote(os.path.abspath(raw_video))
    song_url = "file://" + urllib.parse.quote(os.path.abspath(song_wav))

    cur_frame = 0
    for idx, shot in enumerate(shots):
        dur_frames = int(round(shot["duration"] * fps))
        in_frame = int(round(shot["raw_start"] * fps))
        out_frame = in_frame + int(round(shot["duration"] * shot.get("speed", 0.80) * fps))
        ci = ET.SubElement(v1, "clipitem", id=f"clip_{idx}")
        ET.SubElement(ci, "name").text = f"{idx+1:02d}_{shot.get('label', 'shot')}"
        ET.SubElement(ci, "start").text = str(cur_frame)
        ET.SubElement(ci, "end").text = str(cur_frame + dur_frames)
        ET.SubElement(ci, "in").text = str(in_frame)
        ET.SubElement(ci, "out").text = str(out_frame)
        f_el = ET.SubElement(ci, "file", id="raw_src_file")
        if idx == 0:
            ET.SubElement(f_el, "name").text = os.path.basename(raw_video)
            ET.SubElement(f_el, "pathurl").text = raw_url
            r2 = ET.SubElement(f_el, "rate")
            ET.SubElement(r2, "timebase").text = str(fps)
            ET.SubElement(r2, "ntsc").text = "FALSE"
        cur_frame += dur_frames

    audio = ET.SubElement(media, "audio")
    a1 = ET.SubElement(audio, "track")
    ac = ET.SubElement(a1, "clipitem", id="music_1")
    ET.SubElement(ac, "name").text = os.path.basename(song_wav)
    ET.SubElement(ac, "start").text = "0"
    ET.SubElement(ac, "end").text = str(int(round(total_dur * fps)))
    ET.SubElement(ac, "in").text = str(int(round(song_offset * fps)))
    ET.SubElement(ac, "out").text = str(int(round((song_offset + total_dur) * fps)))
    af = ET.SubElement(ac, "file", id="song_src_file")
    ET.SubElement(af, "name").text = os.path.basename(song_wav)
    ET.SubElement(af, "pathurl").text = song_url

    xml_str = minidom.parseString(ET.tostring(xmeml)).toprettyxml(indent="  ")
    with open(out_xml, "w") as f:
        f.write(xml_str)


def main():
    ap = argparse.ArgumentParser(description="Render 4:3 B&W Editorial Edit + Resolve XML")
    ap.add_argument("--dlg-src", required=True, help="Dialogue source video")
    ap.add_argument("--dlg-start", type=float, required=True)
    ap.add_argument("--dlg-dur", type=float, required=True)
    ap.add_argument("--dlg-crop", default="1068:800:426:106", help="Active 4:3 crop for dialogue")
    ap.add_argument("--raw", required=True, help="Unique B-roll source video")
    ap.add_argument("--crop", default="1068:800:426:106", help="Active 4:3 crop for B-roll")
    ap.add_argument("--song", required=True, help="48kHz BGM WAV")
    ap.add_argument("--song-offset", type=float, default=0.0, help="Start offset so BGM runs continuously from 0.00s")
    ap.add_argument("--shots-json", required=True)
    ap.add_argument("--captions-json", required=True, help="Dialogue-only captions JSON")
    ap.add_argument("--width", type=int, default=1440)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--watermark", default="VALCOSOCIETY", help="Optional subtle lower-center watermark")
    ap.add_argument("--out-dir", default="./output")
    args = ap.parse_args()

    out_dir = os.path.abspath(args.out_dir)
    clips_dir = os.path.join(out_dir, "clips")
    os.makedirs(clips_dir, exist_ok=True)

    with open(args.shots_json) as f:
        shots = json.load(f)
    with open(args.captions_json) as f:
        captions = json.load(f)

    total_dur = args.dlg_dur + sum(s["duration"] for s in shots)
    ass_path = os.path.join(out_dir, "captions.ass")
    build_ass(captions, args.width, args.height, ass_path, watermark=args.watermark)

    dlg_mp4, dlg_wav = render_dialogue(
        args.dlg_src, args.dlg_start, args.dlg_dur, args.dlg_crop,
        args.width, args.height, args.fps, out_dir
    )
    broll_clips = render_shots(args.raw, shots, args.crop, args.width, args.height, args.fps, clips_dir)
    all_clips = [dlg_mp4] + broll_clips

    concat_txt = os.path.join(out_dir, "concat.txt")
    with open(concat_txt, "w") as f:
        for c in all_clips:
            f.write(f"file '{c}'\n")

    merged_silent = os.path.join(out_dir, "merged_silent.mp4")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt, "-an", "-c:v", "copy", merged_silent])

    # Continuous BGM from 0.00s, sidechain-ducked under dialogue hook, swelling at drop
    song_slice = os.path.join(out_dir, "song_slice.wav")
    run([
        "ffmpeg", "-y", "-ss", f"{args.song_offset:.3f}", "-t", f"{total_dur:.3f}", "-i", args.song,
        "-af", f"afade=t=in:st=0:d=0.40,afade=t=out:st={total_dur - 1.1:.2f}:d=1.1,loudnorm=I=-13:TP=-1.0:LRA=7",
        "-ar", "48000", "-ac", "2", song_slice
    ])

    mixed_wav = os.path.join(out_dir, "mixed.wav")
    run([
        "ffmpeg", "-y", "-i", song_slice, "-i", dlg_wav,
        "-filter_complex",
        f"[1:a]apad=whole_dur={total_dur:.3f},asplit=2[dlg_sc][dlg_mix];"
        f"[0:a][dlg_sc]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=350[bgm_ducked];"
        f"[bgm_ducked][dlg_mix]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[out]",
        "-map", "[out]", "-ar", "48000", "-ac", "2", mixed_wav
    ])

    final_mp4 = os.path.join(out_dir, "bw_editorial_4x3.mp4")
    run([
        "ffmpeg", "-y", "-i", merged_silent, "-i", mixed_wav,
        "-vf", f"hue=s=0,eq=contrast=1.12:brightness=-0.01,ass='{ass_path}',format=yuv420p",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-c:a", "aac", "-b:a", "256k", "-shortest", final_mp4
    ])

    xml_path = os.path.join(out_dir, "resolve_editable.xml")
    export_resolve_xml(args.raw, args.song, args.song_offset, shots, args.width, args.height, args.fps, xml_path)
    print("DONE:", final_mp4)
    print("XML:", xml_path)


if __name__ == "__main__":
    main()
