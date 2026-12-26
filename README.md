# Claude-Video — Instagram Travel Reel Renderer

A GitHub Actions pipeline for creating a 20-second, 9:16 Switzerland travel Reel for ShohorFly International.

## Reel specification
- 1080 × 1920, 30 fps, 20 seconds
- Real vertical stock clips sourced from Pixabay; source/license manifest is saved alongside the render
- Separate Bangla female narration (`bn-BD-NabanitaNeural`); no simultaneous Bangla/English voice tracks
- Burned-in English destination titles, cinematic grade and a subtle synthesized music bed
- Final MP4 is validated with `ffprobe` before the artifact is uploaded

## Required repository secret
Add `PIXABAY_API_KEY` under **Settings → Secrets and variables → Actions → New repository secret**. Never put API keys in source files or commit them.

## Render
Pushing changes to the renderer starts the workflow automatically. You can also run it from **Actions → Render Instagram Travel Reel → Run workflow**.

The workflow uploads `switzerland-instagram-reel` containing:
- `switzerland_travel_reel.mp4`
- `assets/stock/pixabay/sources.json` (source and license details)

The output is an Actions artifact, not committed to Git, to keep video binaries out of repository history.
