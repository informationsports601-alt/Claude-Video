# Claude-Video — Stock-free Animated Reel Renderer

A procedural, FFmpeg-based Instagram Reel renderer for ShohorFly International. It creates animated motion graphics locally; **no stock footage, footage API keys, or external media downloads are required**.

## Output
- 30 seconds, vertical 9:16, 1080 × 1920 at 30 fps
- Animated gradient scenes, moving glow, particles, animated titles and transitions
- Synthesized beat, percussion and transition SFX
- Animated illustrated keyword overlays: passport/visa stamp, airplane and hotel facade; each pops in on its own cue with zoom and snap styling
- Europe tour scenes: Italy, France, Switzerland, package inclusions, price and DM call-to-action
- Optional 4K output (2160 × 3840) by rendering the same frames at higher resolution

## Run locally
```bash
sudo apt-get install -y ffmpeg fonts-dejavu-core
python -m pip install -r requirements.txt
python reel.py audio
python reel.py seg 0 900 outputs/europe_1080_silent.mp4
ffmpeg -y -i outputs/europe_1080_silent.mp4 -i audio.wav -c:v copy -c:a aac -b:a 192k -shortest outputs/europe_animated_reel.mp4
```

For 4K (CPU intensive):
```bash
python render4k.py 0 900 outputs/europe_4k_silent.mp4
ffmpeg -y -i outputs/europe_4k_silent.mp4 -i audio.wav -c:v copy -c:a aac -b:a 192k -shortest outputs/europe_animated_reel_4k.mp4
```

## GitHub Actions
Push to `main` or manually run **Render Animated Instagram Reel** from Actions. The workflow validates the final MP4 with ffprobe and uploads it as an artifact. Video files are not committed to Git.

## Important limits
- This is an animated graphics reel, not real travel footage.
- The soundtrack is procedurally synthesized; no real voiceover or licensed commercial music is included. Keyword overlay cue times are currently hand-timed in the `items` list inside `frame()` and must be aligned to the final narration timing. Automatic speech recognition and voice generation are not included yet.
- 4K is rendered from the same procedural design at 2160 × 3840, and is CPU intensive.
- Edit scene text, colours and timings in `SCENES` in `reel.py`.
