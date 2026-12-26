#!/usr/bin/env python3
"""Create voice-timed whoosh, pop and tick SFX from overlay cue timestamps."""
import argparse
import json
import math
import wave
from pathlib import Path

import numpy as np


def load_config():
    path = Path("motion_config.json")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data.get("sfx", data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeline", default="voice_timeline.json")
    parser.add_argument("--output", default="snap_sfx.wav")
    parser.add_argument("--duration", type=float, default=30.0)
    args = parser.parse_args()

    data = json.loads(Path(args.timeline).read_text(encoding="utf-8"))
    config = load_config()
    sr = 44100
    total = int(sr * args.duration)
    mix = np.zeros(total, dtype=np.float32)

    if config.get("enabled", True):
        from snap_overlay import cues_from_word_timestamps
        cues = data.get("cues") or cues_from_word_timestamps(data.get("words", []))
        whoosh = config.get("whoosh", {})
        pop_cfg = config.get("pop", {})
        tick_cfg = config.get("tick", {})
        rng = np.random.default_rng(41)

        for cue in cues:
            t = float(cue.get("start", 0.0))
            if t < 0 or t >= args.duration:
                continue
            i = int(t * sr)

            n = min(int(float(whoosh.get("duration", .18)) * sr), total - i)
            if n > 0:
                noise = rng.standard_normal(n).astype(np.float32)
                smooth = np.convolve(noise, np.ones(41, dtype=np.float32) / 41, mode="same")
                env = np.sin(np.linspace(0, math.pi, n, dtype=np.float32)) ** 1.5
                mix[i:i+n] += smooth * env * float(whoosh.get("gain", .42))

            pop_duration = max(.001, float(pop_cfg.get("duration", .12)))
            n = min(int(pop_duration * sr), total - i)
            if n > 0:
                x = np.arange(n, dtype=np.float32) / sr
                start_hz = float(pop_cfg.get("start_hz", 105))
                end_hz = float(pop_cfg.get("end_hz", 63))
                pop = np.sin(2 * math.pi * (start_hz - (start_hz-end_hz) * x/pop_duration) * x)
                pop *= np.exp(-x * float(pop_cfg.get("decay", 34)))
                mix[i:i+n] += pop * float(pop_cfg.get("gain", .34))

            j = i + int(.035 * sr)
            n = min(int(.045 * sr), total - j)
            if n > 0:
                x = np.arange(n, dtype=np.float32) / sr
                tick = np.sin(2 * math.pi * float(tick_cfg.get("frequency", 1850)) * x)
                tick *= np.exp(-x * float(tick_cfg.get("decay", 95)))
                mix[j:j+n] += tick * float(tick_cfg.get("gain", .12))

    mix = np.tanh(mix * 1.15) * float(config.get("master_gain", .82))
    pcm = (np.column_stack((mix, mix)) * 32767).astype(np.int16)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(args.output, "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(sr)
        out.writeframes(pcm.tobytes())
    print(f"Generated {args.output}: {total/sr:.1f}s synchronized SFX track")


if __name__ == "__main__":
    main()
