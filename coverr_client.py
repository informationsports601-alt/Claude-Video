#!/usr/bin/env python3
"""Coverr Free Videos API fallback downloader.

Reads COVERR_API_KEY only from the environment. Searches only free videos and
uses the signed MP4 download URL returned by Coverr (never guesses a media URL).
"""
from __future__ import annotations
import argparse, json, os, re, sys, time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_URL = "https://api.coverr.co/videos"

def safe_name(value):
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip().lower()).strip("-")[:48] or "clip"

def search(key, query, page_size):
    params = urlencode({"query": query, "page": 0, "page_size": page_size,
                        "sort": "popular", "filter": "is_premium:false", "urls": "true"})
    req = Request(API_URL + "?" + params, headers={"x-api-key": key, "Accept": "application/json",
                                                   "User-Agent": "Claude-Video-CoverrClient/1.0"})
    with urlopen(req, timeout=35) as response:
        return json.loads(response.read().decode("utf-8"))

def get_items(payload):
    if isinstance(payload, list):
        return payload
    for key in ("videos", "items", "results", "data"):
        value = payload.get(key) if isinstance(payload, dict) else None
        if isinstance(value, list):
            return value
        if isinstance(value, dict):
            for nested in ("videos", "items", "results"):
                if isinstance(value.get(nested), list):
                    return value[nested]
    return []

def download(url, target):
    req = Request(url, headers={"User-Agent": "Claude-Video-CoverrClient/1.0"})
    with urlopen(req, timeout=90) as response, target.open("wb") as out:
        while True:
            chunk = response.read(256 * 1024)
            if not chunk:
                break
            out.write(chunk)

def main():
    parser = argparse.ArgumentParser(description="Download free Coverr stock videos.")
    parser.add_argument("--query", action="append", required=True)
    parser.add_argument("--per-query", type=int, default=1, choices=range(1, 6))
    parser.add_argument("--output", default="assets/coverr")
    args = parser.parse_args()
    key = os.getenv("COVERR_API_KEY", "").strip()
    if not key:
        print("COVERR_API_KEY missing; skipping Coverr fallback.", file=sys.stderr)
        return 2
    outdir = Path(args.output); outdir.mkdir(parents=True, exist_ok=True)
    manifest, seen = [], set()
    for query in args.query:
        try:
            payload = search(key, query, max(5, args.per_query * 4))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:300]
            print(f"Coverr API HTTP {exc.code} for {query}: {detail}", file=sys.stderr)
            continue
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            print(f"Coverr request failed for {query}: {exc}", file=sys.stderr)
            continue
        saved = 0
        for item in get_items(payload):
            vid = str(item.get("id") or item.get("_id") or "")
            urls = item.get("urls") or {}
            media = urls.get("mp4_download") or urls.get("mp4")
            if not vid or vid in seen or not media:
                continue
            # API filter requests free-only content; still reject explicit premium records.
            if item.get("is_premium") is True:
                continue
            target = outdir / f"{safe_name(query)}_{safe_name(vid)}.mp4"
            try:
                download(media, target)
            except (HTTPError, URLError, TimeoutError, OSError) as exc:
                print(f"Coverr download failed for {vid}: {exc}", file=sys.stderr)
                target.unlink(missing_ok=True)
                continue
            if not target.exists() or target.stat().st_size == 0:
                target.unlink(missing_ok=True); continue
            seen.add(vid)
            manifest.append({"provider":"Coverr","query":query,"id":vid,"file":str(target),
                             "title":item.get("title"),"page_url":item.get("url") or item.get("page_url"),
                             "duration":item.get("duration"),"is_vertical":item.get("is_vertical",False)})
            saved += 1
            if saved >= args.per_query: break
        print(f"Coverr '{query}': downloaded {saved} clip(s).")
        time.sleep(.2)
    (outdir / "manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Coverr saved {len(manifest)} clip(s).")
    return 0 if manifest else 1

if __name__ == "__main__":
    raise SystemExit(main())
