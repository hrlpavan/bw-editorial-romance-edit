---
name: bw-editorial-romance-edit
description: Create viral 20-second full-bleed 4:3 (1440x1080 @ 60fps) black-and-white emotional romance edits with beat-locked cuts, 50ms RMS vocal-synced per-word fade-in/out Helvetica Neue editorial captions, and an editable DaVinci Resolve FCP7 XML timeline. Use when asked for an emotional/romantic 4:3 B&W Instagram Reel or TikTok edit with understated alternating left/right lyric captions.
---

# B&W Editorial Romance Edit (`4:3`)

End-to-end workflow to turn raw movie/trailer clips and a viral emotional track into a **full-bleed `4:3` (`1440×1080 @ 60fps`) monochrome cinema edit** with **per-word fade-in/out `Helvetica Neue` editorial captions** and a **DaVinci Resolve FCP7 `.xml`** timeline.

## Prerequisites
- `ffmpeg` & `ffprobe`
- `yt-dlp`
- Python 3.11+ with `librosa` and `numpy`
- macOS `Helvetica Neue` (system font)

## Workflow

1. **Scout Footage & Strip Baked Letterbox Bars (`cropdetect`)**
   - Probe active non-black pixels first so `4:3` has **zero black bars**:
     ```bash
     ffmpeg -ss 60 -t 5 -i raw.mp4 -vf cropdetect=24:16:0 -f null - 2>&1 | grep "crop=" | tail -n 5
     ```
   - Compute centered `4:3` crop from the active height `H_act` (`W_crop = even(round(H_act * 4 / 3))`) and scale to `1440×1080`.
   - Generate a `5×6` contact sheet (`fps=0.25,scale=320:-1,tile=5x6`) and inspect frames with `read_file` to pick clean, emotional shots with **zero title cards, logos, or black fades**.

2. **Fetch Music & Measure Exact Beat + Vocal-Entrance Timestamps**
   - Download the song as 48kHz stereo WAV via `yt-dlp` + `ffmpeg`.
   - Run `scripts/detect_vocal_onsets.py` on the 20s song slice to extract:
     - **4/4 beat grid** (`librosa.beat.beat_track`) so every video cut lands on exact `2-beat` / `4-beat` multiples.
     - **50ms RMS energy spikes** around every vocal phrase entrance so **no caption ever appears early** before the singer's voice enters.

3. **Editorial Captions (`Helvetica Neue`, Alternating Left/Right, Per-Word Fade)**
   - **Font & Look:** `Helvetica Neue`, `44px`, regular weight (`\b0`), tight tracking (`Spacing = -1.6`), pure white (`#FFFFFF`), zero box, zero outline, soft drop shadow (`Shadow = 1.0`).
   - **Placement:** Alternating 1–2 line stacked blocks along the vertical midline (`y = 540`):
     - Left-aligned (`\an4`, `x = 14.5%` = `209px`)
     - Right-aligned (`\an6`, `x = 85.5%` = `1231px`)
   - **Never Duplicate:** Only **one** caption block may appear on screen at any given timestamp.
   - **Per-Word Fade-In / Phrase Fade-Out:** Each word starts transparent (`\alpha&HFF&`) and fades in smoothly over `160ms` (`\t(ms0,ms1,\alpha&H00&)`) at its exact vocal onset without shifting layout; the completed block fades out smoothly (`\fad(0,220)`).

4. **Render Monochrome `4:3` MP4 + DaVinci Resolve XML**
   - Apply full black-and-white cinema grade (`hue=s=0,eq=contrast=1.12:brightness=-0.01`, subtle vignette, `0.7x–0.85x` slow-mo velocity).
   - Run `scripts/build_editorial_4x3.py` to output `viral_romantic_edit_20s.mp4` (`1440×1080 @ 60fps`, H.264 + AAC 256k) and `resolve_editable.xml` (`xmeml version="4"`).

5. **Mandatory Verification**
   - Inspect the rendered MP4 with `read_file` (`VideoOptions` `frames` + `audio`) around key vocal entrances to confirm zero black bars, zero duplicate captions, and 100% vocal-to-caption sync.

6. **3-Video Viral Upload & Schedule Flow (Lovers Peak Hours via Safari + `osascript`)**
   - Produce **3 distinct 20s 4:3 B&W romance edits** per batch and upload/schedule them using `scripts/ig_fast_post.py` (chunked Base64 + `DataTransfer` + React Fiber `onFileChange` + `ClipboardEvent("paste")`, always preserving **`Original`** `4:3` crop, zero em-dashes in captions).
   - **Target the 3 Peak "Lovers Online" Windows (Local Time):**
     1. **6:30 PM (`--hour 6 --minute 30 --ampm 1`)** — Evening wind-down & post-work scroll.
     2. **9:30 PM (`--hour 9 --minute 30 --ampm 1`)** — Night couple / DM-sharing peak.
     3. **11:45 PM (`--hour 11 --minute 45 --ampm 1`)** — Late-night emotional "3 AM thoughts" peak (highest saves & shares).
   - For immediate first-post publishing, omit `--hour`/`--minute`/`--ampm`; schedule the remaining two edits into the next peak slots (or next day with `--day <DD>`).
   - Caption formula: **1 scroll-stop emotional hook + 1 reply-driving question + 4–5 niche hashtags** (e.g. `#backtofriends #emotionaledit #cinema #relatable #monochrome`), zero em-dashes (`—`).

7. **Auto-Cleanup Mac Disk After Confirmed Upload**
   - Once all 3 Reels are confirmed shared/scheduled on Instagram, immediately delete temporary `raw/`, `refs/`, and `output/` media files (`rm -rf raw refs output`) so large MP4/WAV assets never pile up on disk.
