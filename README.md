# Claude-Video — Animated Stock-Footage Reel Renderer

A vertical 9:16 Reel renderer for ShohorFly International. It combines downloaded stock footage with animated typography, animated graphic cards/icons, moving accents, transitions, voice-synced overlays, synthesized music/SFX, and FFmpeg audio/video output.

## Stock footage sources
- **Pixabay Video API:** searches and downloads clips using the `PIXABAY_API_KEY` GitHub Actions secret.
- **Coverr:** independently searches and downloads free clips using `COVERR_API_KEY`. It is not only a fallback; both Pixabay and Coverr download steps run.
- **Mixkit:** optional direct MP4 URL downloads using the `MIXKIT_VIDEO_URLS` GitHub Actions secret (comma-separated HTTPS MP4 URLs). This is a direct-download option, not an official Mixkit API integration; no undocumented API is scraped.

Add secrets in **GitHub → Settings → Secrets and variables → Actions**. Never commit API keys or private download URLs into source code. Observe each provider's current license and attribution terms.

The render requires at least one usable downloaded MP4 clip. The workflow fails instead of silently producing a stock-free video. `reel.py` reads clips from `assets/**/*.mp4`, crops them to fill the 1080×1920 canvas, and composites the animated design and voice-synced graphics over the footage.

## Voiceover and synchronization
Two separate builds are produced:
- Bangla female voice: `bn-BD-NabanitaNeural`
- US English female voice: `en-US-AriaNeural`

`voiceover.py` generates the voice track and word-boundary timestamps. `snap_overlay.py` maps spoken English/Bangla keywords to animated visual cards and icons at the actual word timestamps. `snap_sfx.py` uses the same cue timestamps to generate whoosh, pop and text-tick effects. The final FFmpeg mix combines voiceover, soundtrack and synchronized SFX.

Edit the narration in `voiceover_bn.txt` and `voiceover_en.txt`. Add more visual keyword aliases in `snap_overlay.py` or `motion_config.json`.

## Animation system
The Reel includes animated titles and subtitles, graphic cards/icons, kinetic accents, moving particles/light streaks, scene transitions, keyword overlays, and synchronized sound effects. Titles remain readable while still animated; scene graphics and footage motion provide the visual energy. Tune overlay and SFX behavior in `motion_config.json`.

## Output
- 30 seconds, 9:16 vertical, 1080 × 1920, 30 fps.
- Separate Bangla and English MP4 artifacts.
- Optional 4K renderer: `render4k.py` (CPU intensive).

## GitHub Actions
Push to `main` or use **Actions → Render Animated Instagram Reels → Run workflow**. The workflow validates Python syntax, downloads stock footage, requires at least one valid clip, renders both language variants, validates the MP4 dimensions/duration/audio, and uploads the finished MP4s as artifacts.

## Local render
Install FFmpeg and Python dependencies, configure the provider keys in your environment, then run:
```bash
python -m pip install -r requirements.txt
python voiceover.py --language bn
python snap_sfx.py --timeline voice_timeline.json --output outputs/snap_sfx_bn.wav --duration 30
python reel.py audio
python reel.py seg 0 900 outputs/europe_bn_silent.mp4
```
