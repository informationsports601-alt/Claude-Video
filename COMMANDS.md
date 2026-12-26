# Claude-Video — Command Reference

Repository: https://github.com/informationsports601-alt/Claude-Video  
Branch: `main`

## 1. GitHub Actions (recommended)

Run the full Bangla + English Reel workflow:

1. Open https://github.com/informationsports601-alt/Claude-Video/actions
2. Select **Render Animated Instagram Reels**.
3. Press **Run workflow** → choose `main` → **Run workflow**.

The workflow downloads stock footage, generates both female voiceovers, creates word-timed overlays/SFX, renders both MP4s, validates them and uploads artifacts.

## 2. Required GitHub Actions secrets

Open **Settings → Secrets and variables → Actions → New repository secret**.

- `PIXABAY_API_KEY` — Pixabay video API key.
- `COVERR_API_KEY` — Coverr API key.
- `MIXKIT_VIDEO_URLS` — optional comma-separated direct HTTPS MP4 URLs. This is optional; it is not an official Mixkit API integration.

Never paste API keys into source files or commit them to Git.

## 3. Local setup

Run these commands from the repository root:

```bash
python -m venv .venv
```

Activate the environment:

```bash
# Windows PowerShell
.venv\\Scripts\\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

Install dependencies (FFmpeg must also be installed and available on PATH):

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 4. Generate voiceover

Bangla female voice (`bn-BD-NabanitaNeural`):

```bash
python voiceover.py --language bn
```

English female voice (`en-US-AriaNeural`):

```bash
python voiceover.py --language en
```

Optional custom input/output paths:

```bash
python voiceover.py --language bn --text voiceover_bn.txt --audio outputs/voiceover_bn.mp3 --timeline voice_timeline.json
python voiceover.py --language en --text voiceover_en.txt --audio outputs/voiceover_en.mp3 --timeline voice_timeline.json
```

Edit narration in `voiceover_bn.txt` and `voiceover_en.txt`.

## 5. Generate synchronized sound effects

```bash
python snap_sfx.py --timeline voice_timeline.json --output outputs/snap_sfx_bn.wav --duration 30
python snap_sfx.py --timeline voice_timeline.json --output outputs/snap_sfx_en.wav --duration 30
```

Important: generate the matching voiceover/timeline immediately before each SFX command. The workflow does this separately for each language.

## 6. Download stock footage manually

Pixabay (requires environment variable `PIXABAY_API_KEY`):

```bash
# macOS / Linux
export PIXABAY_API_KEY="YOUR_KEY"

# Windows PowerShell
$env:PIXABAY_API_KEY="YOUR_KEY"

python pixabay_client.py --query "Europe travel city" --query "Italy street travel" --query "Paris France landmark" --query "Swiss Alps mountains" --query "airplane flying clouds" --query "luxury hotel room" --per-query 1 --output assets/pixabay
```

Coverr (requires `COVERR_API_KEY`):

```bash
# macOS / Linux
export COVERR_API_KEY="YOUR_KEY"

# Windows PowerShell
$env:COVERR_API_KEY="YOUR_KEY"

python coverr_client.py --query "Europe travel city" --query "Italy street travel" --query "Paris France landmark" --query "Swiss Alps mountains" --query "airplane flying clouds" --query "luxury hotel room" --per-query 1 --output assets/coverr
```

Optional Mixkit direct MP4 URLs (comma-separated):

```bash
# macOS / Linux
export MIXKIT_VIDEO_URLS="https://example.com/clip1.mp4,https://example.com/clip2.mp4"

# Windows PowerShell
$env:MIXKIT_VIDEO_URLS="https://example.com/clip1.mp4,https://example.com/clip2.mp4"

python mixkit_client.py --output assets/mixkit
```

At least one usable MP4 must exist under `assets/` before rendering.

## 7. Render the Reel locally

Generate the soundtrack:

```bash
python reel.py audio
```

Render 30 seconds at 30 fps (frames 0–899):

```bash
python reel.py seg 0 900 outputs/europe_bn_silent.mp4
```

For English, use a different silent output filename:

```bash
python reel.py seg 0 900 outputs/europe_en_silent.mp4
```

The renderer reads stock clips from `assets/**/*.mp4`. Voiceover and SFX are mixed in the workflow's FFmpeg step (see section 9).

Render a single preview frame:

```bash
python reel.py still 150 outputs/preview_frame.png
```

## 8. Render at 4K (CPU intensive)

`render4k.py` usage:

```bash
python render4k.py START_FRAME END_FRAME OUTPUT.mp4
```

Example, 30-second 4K silent render:

```bash
python render4k.py 0 900 outputs/europe_4k_silent.mp4
```

This produces 2160×3840 video. It does not itself add voiceover/music/SFX.

## 9. Mix voiceover, soundtrack and synchronized SFX

After rendering a silent video and generating the matching voiceover and SFX files:

Bangla:

```bash
ffmpeg -y -i outputs/europe_bn_silent.mp4 -i outputs/voiceover_bn.mp3 -i audio.wav -i outputs/snap_sfx_bn.wav -filter_complex "[1:a]volume=1.0[voice];[2:a]volume=0.16[music];[3:a]volume=0.62[snap];[voice][music][snap]amix=inputs=3:duration=first:dropout_transition=2[a]" -map 0:v:0 -map "[a]" -c:v copy -c:a aac -b:a 192k -t 30 -movflags +faststart outputs/shohorfly_europe_bn_voiceover.mp4
```

English:

```bash
ffmpeg -y -i outputs/europe_en_silent.mp4 -i outputs/voiceover_en.mp3 -i audio.wav -i outputs/snap_sfx_en.wav -filter_complex "[1:a]volume=1.0[voice];[2:a]volume=0.16[music];[3:a]volume=0.62[snap];[voice][music][snap]amix=inputs=3:duration=first:dropout_transition=2[a]" -map 0:v:0 -map "[a]" -c:v copy -c:a aac -b:a 192k -t 30 -movflags +faststart outputs/shohorfly_europe_en_voiceover.mp4
```

## 10. Validate an MP4

Check metadata:

```bash
ffprobe -v error -show_entries format=duration:stream=codec_type,width,height -of json outputs/shohorfly_europe_bn_voiceover.mp4
```

Expected workflow output: 1080×1920, audio stream present, about 30 seconds.

## 11. Check Python syntax

```bash
python -m py_compile reel.py render4k.py pixabay_client.py coverr_client.py mixkit_client.py snap_overlay.py snap_sfx.py voiceover.py
```

## 12. Download the finished MP4 artifacts

After a successful GitHub Actions run:

1. Open https://github.com/informationsports601-alt/Claude-Video/actions
2. Open the latest successful **Render Animated Instagram Reels** run.
3. Under **Artifacts**, download:
   - `shohorfly-europe-bn-voiceover-reel`
   - `shohorfly-europe-en-voiceover-reel`
4. Extract the ZIP archive; the MP4 is inside.

## 13. Useful source files

- `reel.py` — video frames, animation and rendering.
- `render4k.py` — 4K rendering wrapper.
- `voiceover.py` — Bangla/English voiceover and word timestamps.
- `voiceover_bn.txt`, `voiceover_en.txt` — narration scripts.
- `snap_overlay.py` — keyword-to-animated-overlay mapping.
- `snap_sfx.py` — voice-timed whoosh/pop/tick sound effects.
- `motion_config.json` — overlay and SFX tuning.
- `pixabay_client.py`, `coverr_client.py` — stock footage downloaders.
- `mixkit_client.py` — optional direct MP4 URL downloader.
- `.github/workflows/render-animated-reel.yml` — automated two-language build.

