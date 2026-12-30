---
name: bw-editorial-romance-edit
description: Create viral 20-second full-bleed 4:3 (1440x1080 @ 60fps) black-and-white emotional romance edits with a continuous dialogue hook, sidechain-ducked BGM swell, dialogue-only Helvetica Neue captions, and an editable DaVinci Resolve FCP7 XML timeline. Use when asked for an emotional/romantic 4:3 B&W Instagram Reel or TikTok edit.
---

# B&W Editorial Romance Edit (`4:3`)

End-to-end workflow to turn a continuous emotional movie dialogue hook + fresh B-roll from a **different** romance movie + a trending BGM track into a **full-bleed `4:3` (`1440×1080 @ 60fps`) monochrome cinema edit** and a **DaVinci Resolve FCP7 `.xml`** timeline.

## Prerequisites
- `ffmpeg` & `ffprobe`
- `yt-dlp`
- Python 3.11+ with `librosa` and `numpy`
- macOS `Helvetica Neue` (system font)

## The 3-Edit Daily Set (Mandatory Structure)

Every daily batch produces **3 distinct 20-second `4:3` B&W edits**, each using a **different movie's B-roll** (never repeat clips or reuse movies across edits):

1. **Edit 1 (`6:30 PM` — Full Emotional Song + Blended B-Roll):**
   - **Audio:** Full 20s of a deep, meaningful emotional song (no dialogue hook).
   - **Visuals:** Seamless, slow-paced unique B-roll from Movie A blended to the emotional arc of the music (clean monochrome cinema, zero lyric captions).

2. **Edit 2 (`9:30 PM` — Dialogue Hook ➔ Emotional Breakdown):**
   - **Audio:** Continuous, complete spoken dialogue hook (`Phase 1`) with `sidechaincompress`-ducked emotional BGM from `0.00s`, swelling seamlessly into the aching breakdown (`Phase 2`).
   - **Visuals & Captions:** Dialogue roll first with **dialogue-only** `Helvetica Neue` per-word fade captions (`\alpha&HFF&\t(...)`), then drops into unique B-roll from Movie B (zero song captions).

3. **Edit 3 (`11:45 PM` — Painful Relatable Quote + B-Roll + Emotional Song):**
   - **Audio:** Deeply emotional late-night song (20s, no dialogue).
   - **Visuals & Captions:** Unique B-roll from Movie C + **one painful, ultra-relatable quote** (`Helvetica Neue`, static whole text from `0.00s` with no word-by-word fade, then a smooth `800ms` fade-out at the end) designed for late-night saves and DM shares.

## Core Creative Rules

1. **Continuous BGM + Proper `sidechaincompress` Audio Ducking**
   - The BGM/song plays **naturally from `0.00s`** (never starting abruptly after the dialogue).
   - Use `ffmpeg` `sidechaincompress` (`threshold=0.02:ratio=6:attack=40:release=350`) so the BGM ducks smoothly underneath the spoken dialogue hook and swells seamlessly to full volume right as the dialogue ends and the montage drops.
   - Keep the dialogue hook **continuous and complete** (never cut mid-sentence or mid-word).

2. **Dialogue Captions ONLY (No Song Captions)**
   - Caption **only** the spoken dialogue in the hook phase so viewers lock in immediately.
   - **Zero song lyric captions** during the montage phase—let the monochrome visuals and music carry the emotion cleanly.
   - Style: `Helvetica Neue`, `44px`, regular weight (`\b0`), tight tracking (`Spacing = -1.6`), pure white (`#FFFFFF`), zero box/outline, soft drop shadow (`Shadow = 1.0`), alternating left (`\an4`, `x=14.5%`) / right (`\an6`, `x=85.5%`) along `y=540`, per-word `160ms` alpha fade-in, never duplicated.

3. **Fresh Celebrity Movie B-Roll Every Edit (Never Repeat Clips or Movies)**
   - Use **famous, recognizable celebrity actors & actresses** (e.g. *Aashiqui 2*, *YJHD*, *Sanam Teri Kasam*, *Rockstar*, *The Notebook*, *La La Land*, *Titanic*) for maximum scroll-stop retention.
   - Every montage shot inside an edit must be unique.
   - **Never reuse a movie across edits**: once a film's B-roll is used for an edit, retire it and pick a **new movie** for the next edit.
   - Always run `ffmpeg cropdetect` to strip baked-in letterbox bars and scale full-bleed `1440×1080` (`4:3`) with zero black space.

4. **VALCOSOCIETY Watermark**
   - Always burn the subtle, clean **`VALCOSOCIETY`** watermark (all caps, `Helvetica Neue`, `20px`, `Spacing = 4.0`, semi-transparent white `&H58FFFFFF&`, centered lower-third at `pos(720,940)` in `1440×1080`) on every edit.

4. **3-Video Viral Upload & Schedule Flow (Lovers Peak Hours via Safari + `osascript`)**
   - Use `scripts/ig_fast_post.py` (chunked Base64 + `DataTransfer` + React Fiber `onFileChange` + `ClipboardEvent("paste")`, always preserving **`Original`** `4:3` crop, zero em-dashes in captions).
   - Target the 3 Peak "Lovers Online" Windows (Local Time):
     1. **6:30 PM (`--hour 6 --minute 30 --ampm 1`)** — Evening wind-down scroll.
     2. **9:30 PM (`--hour 9 --minute 30 --ampm 1`)** — Night couple / DM-sharing peak.
     3. **11:45 PM (`--hour 11 --minute 45 --ampm 1`)** — Late-night emotional "3 AM thoughts" peak.

5. **Mandatory Verification & Auto-Cleanup**
   - Inspect the rendered MP4 with `read_file` (`VideoOptions` `frames` + `audio`) before posting to verify full dialogue completion, smooth `sidechaincompress` ducking, zero black bars, and zero song captions.
   - Once confirmed shared/scheduled on Instagram, delete temporary `raw/`, `refs/`, and `output/` media files (`rm -rf raw refs output`) so large assets never pile up on disk.
