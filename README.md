# Claude-Video — Stock Footage + Script-Driven Snap Overlay Renderer

A vertical FFmpeg Reel renderer for ShohorFly International. Stock search is attempted in this order: **Pixabay → Coverr → built-in animated snap overlays**. The overlay engine can trigger visual cards from word-level voice timestamps.

## Stock-footage fallback
1. Pixabay Video API is tried first (PIXABAY_API_KEY).
2. If Pixabay returns no downloadable clips, Coverr Free Videos API is tried (COVERR_API_KEY).
3. If neither source provides clips, the render continues with built-in animated vector overlays and snap effects. A missing stock API key or empty search result must not block the MP4 render.

Add API keys under **GitHub → Settings → Secrets and variables → Actions**:
- PIXABAY_API_KEY
- COVERR_API_KEY

Never commit API keys into source files. Coverr's free Demo tier requires an app-level “Videos by Coverr” credit; follow the current Coverr API/license terms for the key's tier.

## Script/voice-synchronized snap overlays
snap_overlay.py maps English and Bangla keyword aliases to visual types, including VISA, FLIGHT, HOTEL, BEACH, BOAT, MOSQUE, FOOD, TRAIN, BOOKING, PAYMENT/EMI, DISCOUNT, TOUR, MOUNTAIN, NATURE, SHOPPING, CITY, DOCUMENT, FAMILY and SAFETY. Add more aliases in KEYWORD_MAP as new scripts need them.

The renderer reads an optional voice_timeline.json. The timeline must contain actual word-level timestamps from the generated/recorded voiceover or a speech-alignment step:

```json
{
  "words": [
    {"word": "visa", "start": 1.20, "end": 1.62},
    {"word": "flight", "start": 2.10, "end": 2.55},
    {"word": "hotel", "start": 3.00, "end": 3.48},
    {"word": "beach", "start": 4.20, "end": 4.75}
  ]
}
```

Convert the word timestamps into overlay cues:

```bash
python snap_overlay.py --timeline voice_timeline.json --output voice_timeline.json
```

When reel.py renders, each cue triggers its matching illustrated visual card at the spoken timestamp, with snap-pop scaling, a brief flash and speed-line accent. The timeline file is optional; if it is absent, the renderer continues without dynamic word-timed cards. The current sample reel still contains its original hand-timed VISA/FLIGHT/HOTEL scene animation.

## Current output and limitations
- 30 seconds, vertical 9:16, 1080 × 1920 at 30 fps.
- Procedural motion graphics, kinetic titles, snap transitions, synthesized beat and SFX.
- Pixabay/Coverr downloaders currently save source clips as separate Actions artifacts. **The current render does not yet composite downloaded stock clips into the final MP4.**
- **Natural Bangla/English female TTS and automatic word-level alignment are not yet implemented.** To get true voice synchronization, a TTS/alignment step must create voice_timeline.json from the final voice track. The overlay renderer consumes those real timestamps; it does not guess timing from script character counts.
- The current soundtrack is synthesized and is not spoken narration.
- Optional 4K renderer: render4k.py (2160 × 3840; CPU intensive).

## Local render
```bash
sudo apt-get install -y ffmpeg fonts-dejavu-core
python -m pip install -r requirements.txt
python reel.py audio
python reel.py seg 0 900 outputs/europe_1080_silent.mp4
ffmpeg -y -i outputs/europe_1080_silent.mp4 -i audio.wav -c:v copy -c:a aac -b:a 192k -shortest outputs/europe_animated_reel.mp4
```
