#!/usr/bin/env python3
"""Generate no-API-key neural voiceovers with Edge TTS and real word timestamps."""
import argparse
import asyncio
import json
from pathlib import Path
import edge_tts

VOICES = {
    "bn": "bn-BD-NabanitaNeural",
    "en": "en-US-AriaNeural",
}

async def generate(language, text_path, audio_path, timeline_path):
    text = Path(text_path).read_text(encoding="utf-8").strip()
    if not text:
        raise SystemExit(f"Voice script is empty: {text_path}")
    communicate = edge_tts.Communicate(text, VOICES[language])
    audio_parts, words = [], []
    async for item in communicate.stream():
        if item["type"] == "audio":
            audio_parts.append(item["data"])
        elif item["type"] == "WordBoundary":
            start = item["offset"] / 10_000_000
            end = start + item["duration"] / 10_000_000
            words.append({"word": item["text"], "start": round(start, 3), "end": round(end, 3)})
    if not audio_parts:
        raise RuntimeError("Edge TTS returned no audio. Check GitHub Actions network access.")
    Path(audio_path).parent.mkdir(parents=True, exist_ok=True)
    Path(audio_path).write_bytes(b"".join(audio_parts))
    Path(timeline_path).write_text(
        json.dumps({"language": language, "voice": VOICES[language], "words": words}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Generated {audio_path}; voice={VOICES[language]}; word timestamps={len(words)}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--language", choices=VOICES, required=True)
    parser.add_argument("--text", default=None)
    parser.add_argument("--audio", default=None)
    parser.add_argument("--timeline", default=None)
    args = parser.parse_args()
    lang = args.language
    asyncio.run(generate(
        lang,
        args.text or f"voiceover_{lang}.txt",
        args.audio or f"outputs/voiceover_{lang}.mp3",
        args.timeline or "voice_timeline.json",
    ))

if __name__ == "__main__":
    main()
