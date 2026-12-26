#!/usr/bin/env python3
"""Download user-supplied direct Mixkit MP4 URLs; no undocumented API scraping."""
import argparse
import os
import re
import sys
from pathlib import Path
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="assets/mixkit")
    args = parser.parse_args()
    urls = [u.strip() for u in os.getenv("MIXKIT_VIDEO_URLS", "").split(",") if u.strip()]
    if not urls:
        print("MIXKIT_VIDEO_URLS not set; Mixkit direct-URL source skipped.")
        return 0
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    saved = 0
    for index, url in enumerate(urls, 1):
        if not url.startswith("https://"):
            print(f"Skipping non-HTTPS URL #{index}", file=sys.stderr)
            continue
        request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        target = out / f"mixkit_{index:02d}.mp4"
        try:
            with urlopen(request, timeout=90) as response, target.open("wb") as stream:
                if "video" not in response.headers.get("Content-Type", "").lower() and not url.lower().split("?")[0].endswith(".mp4"):
                    raise ValueError("URL did not return an MP4 video content type")
                while True:
                    chunk = response.read(256 * 1024)
                    if not chunk:
                        break
                    stream.write(chunk)
            if target.stat().st_size < 100_000:
                target.unlink(missing_ok=True)
                raise ValueError("Downloaded file is too small to be a usable clip")
            saved += 1
        except Exception as exc:
            target.unlink(missing_ok=True)
            print(f"Mixkit URL #{index} failed: {exc}", file=sys.stderr)
    print(f"Mixkit direct URL downloads: {saved}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
