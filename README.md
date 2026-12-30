# bw-editorial-romance-edit

Reusable Antigravity skill for creating **20-second full-bleed 4:3 (`1440×1080 @ 60fps`) black-and-white emotional romance edits** with:

- `ffmpeg cropdetect` active-area `4:3` cropping (zero black letterbox bars)
- `librosa` 4/4 beat-locked slow-motion cuts & 50ms RMS vocal-entrance detection
- Alternating left/right `Helvetica Neue` 2-line editorial captions with **per-word `160ms` alpha fade-in** and `220ms` phrase fade-out
- Monochrome cinema color grade (`hue=s=0`)
- Editable DaVinci Resolve FCP7 XML (`xmeml version="4"`)

## Install as an Antigravity Skill
Clone or symlink into `~/.gemini/config/skills/bw-editorial-romance-edit`.

## Quick Usage
```bash
# 1. Detect 4/4 beats & 50ms vocal-entrance spikes
python3 scripts/detect_vocal_onsets.py --wav song_20s.wav

# 2. Render 4:3 B&W edit + DaVinci Resolve XML
python3 scripts/build_editorial_4x3.py \
  --raw raw.mp4 \
  --song song_48k.wav \
  --song-offset 43.629 \
  --crop "1068:800:426:106" \
  --shots-json shots.json \
  --captions-json captions.json \
  --out-dir ./output
```
