#!/usr/bin/env python3
"""Render a 20-second, 9:16 Switzerland travel Reel from licensed Pixabay clips."""
import json, os, subprocess, sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
STOCK = ROOT / "assets" / "stock" / "pixabay"
W, H, FPS, DURATION = 1080, 1920, 30, 20

SCENES = [
    ("swiss alps mountain lake", "SWITZERLAND", "A DREAM ESCAPE"),
    ("switzerland scenic mountain train", "SWISS ALPS", "A JOURNEY THROUGH THE MOUNTAINS"),
    ("lauterbrunnen waterfall valley switzerland", "LAUTERBRUNNEN", "NATURE AT ITS MOST BEAUTIFUL"),
    ("interlaken lake brienz switzerland", "INTERLAKEN", "BLUE LAKES. BIG VIEWS."),
    ("matterhorn switzerland sunset mountain", "YOUR NEXT ADVENTURE", "DM @SHOHORFLY"),
]
VOICE_TEXT = (
    "বরফঢাকা সুইস আল্পস, নীল হ্রদ আর পাহাড়ের বুক চিরে ছুটে চলা ট্রেন—সুইজারল্যান্ড সত্যিই স্বপ্নের মতো। "
    "লাউটারব্রুনেন থেকে ইন্টারলাকেন, প্রতিটি দৃশ্যই মুগ্ধ করবে। "
    "আপনার Switzerland trip plan করতে আজই DM করুন ShohorFly International-এ।"
)


def probe_video(path):
    result = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                            "-show_entries", "stream=width,height:format=duration",
                            "-of", "json", str(path)], capture_output=True, text=True)
    if result.returncode != 0:
        return None
    try:
        data = json.loads(result.stdout)
        stream = data["streams"][0]
        duration = float(data.get("format", {}).get("duration") or 0)
        if duration <= 0 or int(stream["width"]) <= 0 or int(stream["height"]) <= 0:
            return None
        return {"width": int(stream["width"]), "height": int(stream["height"]), "duration": duration}
    except (ValueError, KeyError, IndexError, TypeError):
        return None

def search_pixabay(query, out_dir, per_page=5):
    key = os.getenv("PIXABAY_API_KEY", "").strip()
    response = requests.get("https://pixabay.com/api/videos/",
        params={"key": key, "q": query, "per_page": per_page, "orientation": "vertical", "safesearch": "true"},
        timeout=40)
    response.raise_for_status()
    saved, manifest = [], []
    for hit in response.json().get("hits", []):
        variants = sorted((v for v in hit.get("videos", {}).values() if v.get("url")),
                          key=lambda v: (v.get("height", 0), v.get("width", 0)), reverse=True)
        if not variants:
            continue
        vid = hit.get("id", len(saved))
        target = out_dir / f"pixabay_{vid}.mp4"
        if not target.exists() or not probe_video(target):
            tmp = target.with_suffix(".mp4.part")
            try:
                with requests.get(variants[0]["url"], stream=True, timeout=120) as media:
                    media.raise_for_status()
                    with tmp.open("wb") as fh:
                        for chunk in media.iter_content(1024 * 1024):
                            if chunk:
                                fh.write(chunk)
                if not probe_video(tmp):
                    raise RuntimeError(f"Pixabay returned an invalid video for query: {query}")
                tmp.replace(target)
            finally:
                tmp.unlink(missing_ok=True)
        saved.append(str(target))
        user = hit.get("user") or ""
        manifest.append({"provider": "Pixabay", "id": vid, "page_url": hit.get("pageURL"),
                         "creator": user if isinstance(user, str) else user.get("name", ""),
                         "license": "Pixabay Content License",
                         "license_url": "https://pixabay.com/service/license-summary/",
                         "file": str(target)})
    manifest_path = out_dir / "sources.json"
    existing = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else []
    known = {(x.get("provider"), x.get("id")) for x in existing}
    existing.extend(x for x in manifest if (x.get("provider"), x.get("id")) not in known)
    manifest_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")
    return saved


def run(cmd):
    subprocess.run(cmd, check=True)


def main():
    key = os.getenv("PIXABAY_API_KEY", "").strip()
    if not key:
        raise SystemExit("Missing GitHub Actions secret: PIXABAY_API_KEY. Add it in Settings > Secrets and variables > Actions.")
    OUT.mkdir(parents=True, exist_ok=True)
    STOCK.mkdir(parents=True, exist_ok=True)

    clips = []
    for i, (query, _, _) in enumerate(SCENES):
        print(f"Searching Pixabay: {query}", flush=True)
        found = search_pixabay(query, STOCK, per_page=5)
        valid = [p for p in found if probe_video(p)]
        if not valid:
            raise RuntimeError(f"No valid vertical Pixabay footage returned for: {query}")
        # Pick a valid downloaded clip. The provider helper already records license/source metadata.
        clips.append(valid[0])

    normalized = []
    for i, src in enumerate(clips):
        dst = OUT / f"scene_{i:02d}.mp4"
        run([
            "ffmpeg", "-y", "-loglevel", "error", "-i", src, "-t", "4",
            "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1",
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", str(dst)
        ])
        normalized.append(dst)

    concat = OUT / "concat.txt"
    concat.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in normalized), encoding="utf-8")
    silent = OUT / "montage.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat),
         "-c", "copy", "-movflags", "+faststart", str(silent)])

    # One title pair per 4-second scene; all overlays are burned into the video.
    filters = []
    for i, (_, title, sub) in enumerate(SCENES):
        start, end = i * 4, (i + 1) * 4
        for text, y, size, color in [(title, 760, 76, "white"), (sub, 875, 38, "0xF5D58A")]:
            safe = text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
            filters.append(
                f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
                f"text='{safe}':fontcolor={color}:fontsize={size}:borderw=3:bordercolor=black@0.65:"
                f"x=(w-text_w)/2:y={y}:enable='between(t,{start},{end})'"
            )
    filters.append("eq=contrast=1.06:saturation=1.12:brightness=-0.015")
    titled = OUT / "titled.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-vf", ",".join(filters),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(titled)])

    # Separate Bangla female narration track (not mixed Bangla + English voices).
    voice = OUT / "voiceover.mp3"
    run([sys.executable, "-m", "edge_tts", "--voice", "bn-BD-NabanitaNeural", "--rate", "+4%",
         "--text", VOICE_TEXT, "--write-media", str(voice)])

    final = OUT / "switzerland_travel_reel.mp4"
    # A subtle synthesized music bed under the narration; narration remains clearly dominant.
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(titled), "-i", str(voice),
         "-f", "lavfi", "-i", "sine=frequency=196:sample_rate=44100:duration=20",
         "-filter_complex",
         "[1:a]aresample=44100,volume=1.0,apad=pad_dur=20,atrim=0:20[vo];"
         "[2:a]lowpass=f=500,volume=0.035,afade=t=in:st=0:d=1,afade=t=out:st=18:d=2[bg];"
         "[vo][bg]amix=inputs=2:duration=longest:dropout_transition=1,alimiter=limit=0.95[a]",
         "-map", "0:v:0", "-map", "[a]", "-t", "20", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", str(final)])

    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                            "format=duration:stream=codec_type,width,height", "-of", "json", str(final)],
                           capture_output=True, text=True, check=True)
    info = json.loads(probe.stdout)
    streams = info.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio = any(s.get("codec_type") == "audio" for s in streams)
    duration = float(info.get("format", {}).get("duration", 0))
    if (video.get("width"), video.get("height")) != (1080, 1920) or not audio or not (19.5 <= duration <= 20.5):
        raise RuntimeError(f"Final MP4 validation failed: {info}")

    manifest = STOCK / "sources.json"
    print(json.dumps({"status": "success", "output": str(final), "duration": duration,
                      "resolution": "1080x1920", "audio": audio,
                      "stock_manifest": str(manifest)}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
