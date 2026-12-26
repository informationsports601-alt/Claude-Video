# Claude-Video — Animated Reel Renderer with Pixabay Stock Fetching

A procedural FFmpeg-based Instagram Reel renderer for ShohorFly International, with an optional Pixabay Video API downloader. Pixabay clips are fetched during GitHub Actions and saved as a separate artifact.

## Output
- 30 seconds, vertical 9:16, 1080 × 1920 at 30 fps
- Animated gradient scenes, moving glow, particles, animated titles and transitions
- Synthesized beat, percussion and transition SFX
- Animated illustrated keyword overlays: passport/visa stamp, airplane and hotel facade
- Optional 4K output (2160 × 3840) using the same procedural design

## Pixabay API setup
1. Open the repository's **Settings → Secrets and variables → Actions**.
2. Add a repository secret named `PIXABAY_API_KEY` containing your Pixabay API key. Do not put the key in Python files, workflow text, or commits.
3. Run **Actions → Render Animated Instagram Reel → Run workflow**, or push a change to `main`.

The workflow passes the secret to `pixabay_client.py` as an environment variable and searches for Europe travel, Italy, Paris, Swiss Alps, airplane, and hotel clips. Downloads and a `manifest.json` are uploaded as the separate **pixabay-stock-footage** artifact. The API key is never printed or saved in the artifact.

## Run the Pixabay downloader locally
```bash
export PIXABAY_API_KEY="your-key"
python pixabay_client.py --query "Bangladesh beach" --query "Cox's Bazar sea" --per-query 1
```

## Render locally
```bash
sudo apt-get install -y ffmpeg fonts-dejavu-core
python -m pip install -r requirements.txt
python reel.py audio
python reel.py seg 0 900 outputs/europe_1080_silent.mp4
ffmpeg -y -i outputs/europe_1080_silent.mp4 -i audio.wav -c:v copy -c:a aac -b:a 192k -shortest outputs/europe_animated_reel.mp4
```

## Important limits
- **Pixabay is connected as a stock-footage download step; the current renderer does not yet composite those downloaded clips into the final MP4.** The existing MP4 remains the procedural animated-graphics render. The footage is available in the separate artifact for the next integration step.
- The soundtrack is procedurally synthesized; real voiceover and automatic speech-to-text timing are not included yet.
- Current keyword overlay cue times are hand-timed in `reel.py`.
- 4K rendering is CPU intensive.
