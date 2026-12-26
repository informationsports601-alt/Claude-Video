#!/usr/bin/env python3
"""Search and download royalty-free stock clips from the Pixabay Video API.

The API key is read only from PIXABAY_API_KEY (never from source code).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_URL = "https://pixabay.com/api/videos/"
USER_AGENT = "Claude-Video-PixabayClient/1.0"


def safe_name(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip().lower())
    return value.strip("-")[:48] or "clip"


def api_search(key: str, query: str, per_page: int) -> list[dict]:
    params = urlencode({
        "key": key,
        "q": query,
        "per_page": per_page,
        "safesearch": "true",
        "order": "popular",
    })
    request = Request(API_URL + "?" + params, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return payload.get("hits", [])


def choose_file(hit: dict) -> tuple[str, str] | None:
    videos = hit.get("videos", {})
    # Prefer a good balance of resolution and download size.
    for quality in ("medium", "small", "large", "tiny"):
        item = videos.get(quality) or {}
        url = item.get("url")
        if url:
            return quality, url
    return None


def download(url: str, destination: Path) -> None:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=90) as response, destination.open("wb") as output:
        while True:
            chunk = response.read(1024 * 256)
            if not chunk:
                break
            output.write(chunk)


def main() -> int:
    parser = argparse.ArgumentParser(description="Download stock video clips from Pixabay.")
    parser.add_argument("--query", action="append", required=True, help="Search phrase; repeat for multiple searches.")
    parser.add_argument("--per-query", type=int, default=1, choices=range(1, 6))
    parser.add_argument("--output", default="assets/pixabay")
    args = parser.parse_args()

    key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not key:
        print("ERROR: PIXABAY_API_KEY is missing. Add it in GitHub Settings > Secrets and variables > Actions.", file=sys.stderr)
        return 2

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    seen_ids = set()

    for query in args.query:
        try:
            hits = api_search(key, query, max(args.per_query, 3))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:400]
            print(f"Pixabay API error for '{query}': HTTP {exc.code}: {detail}", file=sys.stderr)
            return 1
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            print(f"Pixabay request failed for '{query}': {exc}", file=sys.stderr)
            return 1

        saved = 0
        for hit in hits:
            video_id = hit.get("id")
            if not video_id or video_id in seen_ids:
                continue
            selected = choose_file(hit)
            if not selected:
                continue
            quality, url = selected
            filename = f"{safe_name(query)}_{video_id}.mp4"
            destination = output_dir / filename
            try:
                download(url, destination)
            except (HTTPError, URLError, TimeoutError, OSError) as exc:
                print(f"Download failed for Pixabay video {video_id}: {exc}", file=sys.stderr)
                continue
            if destination.stat().st_size == 0:
                destination.unlink(missing_ok=True)
                continue
            seen_ids.add(video_id)
            manifest.append({
                "query": query,
                "id": video_id,
                "file": str(destination),
                "quality": quality,
                "tags": hit.get("tags", ""),
                "duration_seconds": hit.get("duration"),
                "page_url": hit.get("pageURL"),
                "user": hit.get("user"),
            })
            saved += 1
            if saved >= args.per_query:
                break
        print(f"Pixabay '{query}': downloaded {saved} clip(s).")
        time.sleep(0.2)

    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(manifest)} clip(s); manifest: {manifest_path}")
    if not manifest:
        print("No matching clips were downloaded. Try broader search phrases.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
