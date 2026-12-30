# bw-editorial-romance-edit

Reusable Antigravity skill for creating **20-second full-bleed 4:3 (`1440×1080 @ 60fps`) black-and-white emotional romance edits** with:

- Continuous BGM from `0.00s` with `sidechaincompress` ducking under the spoken dialogue hook
- **Dialogue-only** `Helvetica Neue` editorial captions (no song lyric captions during the montage)
- Unique B-roll per edit (never repeats clips or reuses the same movie across edits)
- `ffmpeg cropdetect` active-area `4:3` cropping (zero black letterbox bars)
- Editable DaVinci Resolve FCP7 XML (`xmeml version="4"`)
- Automated 3-slot "lovers online" scheduling (`6:30 PM`, `9:30 PM`, `11:45 PM`) via Safari + `osascript` + disk cleanup

## The 3-Edit Daily Set
1. **6:30 PM — Full Emotional Song + Blended B-Roll** (Movie A, pure music & seamless B&W cinema)
2. **9:30 PM — Dialogue Hook ➔ Emotional Breakdown** (Dialogue hook + `sidechaincompress` BGM + dialogue-only captions + Movie B)
3. **11:45 PM — Painful Relatable Quote + B-Roll + Emotional Song** (Movie C + one painful relatable quote for late-night saves/shares)

## Quick Usage
```bash
# 1. Render 4:3 B&W edit (continuous sidechain-ducked BGM + dialogue-only captions)
python3 scripts/build_editorial_4x3.py \
  --dlg-src dialogue_movie.mp4 --dlg-start 110.0 --dlg-dur 5.5 --dlg-crop "352:264:144:0" \
  --raw broll_movie.mp4 --crop "1068:800:426:106" \
  --song song_48k.wav --song-offset 60.0 \
  --shots-json shots.json --captions-json dlg_captions.json \
  --out-dir ./output

# 2. Publish or schedule 3 Reels at peak "lovers online" viral times
python3 scripts/ig_fast_post.py --video output/bw_editorial_4x3.mp4 --caption "..." --hour 6 --minute 30 --ampm 1
python3 scripts/ig_fast_post.py --video output2/bw_editorial_4x3.mp4 --caption "..." --hour 9 --minute 30 --ampm 1
python3 scripts/ig_fast_post.py --video output3/bw_editorial_4x3.mp4 --caption "..." --hour 11 --minute 45 --ampm 1

# 3. Clean up temporary media from disk once confirmed uploaded
rm -rf raw refs output output2 output3
```
