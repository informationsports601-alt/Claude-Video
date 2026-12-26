#!/usr/bin/env python3
"""Create voice-timed overlay whoosh, pop and text-tick SFX without external assets."""
import argparse
import json
import math
import wave
from pathlib import Path
import numpy as np

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--timeline",default="voice_timeline.json")
    p.add_argument("--output",default="snap_sfx.wav")
    p.add_argument("--duration",type=float,default=30.0)
    a=p.parse_args()
    data=json.loads(Path(a.timeline).read_text(encoding="utf-8"))
    # Reuse the exact same alias and timestamp detection as the visual overlay.
    from snap_overlay import cues_from_word_timestamps
    cues=data.get("cues") or cues_from_word_timestamps(data.get("words",[]))
    sr=44100
    total=int(sr*a.duration)
    mix=np.zeros(total,dtype=np.float32)
    rng=np.random.default_rng(41)
    for cue in cues:
        t=float(cue.get("start",0.0))
        if t<0 or t>=a.duration: continue
        i=int(t*sr)
        # Short airy whoosh, synchronized to the overlay entrance.
        n=min(int(.18*sr),total-i)
        if n>0:
            x=np.arange(n,dtype=np.float32)/sr
            noise=rng.standard_normal(n).astype(np.float32)
            smooth=np.convolve(noise,np.ones(41,dtype=np.float32)/41,mode="same")
            env=np.sin(np.linspace(0,math.pi,n,dtype=np.float32))**1.5
            mix[i:i+n]+=smooth*env*.42
        # Rounded low pop at the same cue point.
        n=min(int(.12*sr),total-i)
        if n>0:
            x=np.arange(n,dtype=np.float32)/sr
            pop=np.sin(2*math.pi*(105-42*x/.12)*x)*np.exp(-x*34)
            mix[i:i+n]+=pop.astype(np.float32)*.34
        # Fine text tick just after the word lands.
        j=i+int(.035*sr)
        n=min(int(.045*sr),total-j)
        if n>0:
            x=np.arange(n,dtype=np.float32)/sr
            tick=np.sin(2*math.pi*1850*x)*np.exp(-x*95)
            mix[j:j+n]+=tick.astype(np.float32)*.12
    mix=np.tanh(mix*1.15)*.82
    pcm=(np.column_stack((mix,mix))*32767).astype(np.int16)
    Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    with wave.open(a.output,"wb") as out:
        out.setnchannels(2); out.setsampwidth(2); out.setframerate(sr)
        out.writeframes(pcm.tobytes())
    print(f"Generated {a.output}: {len(cues)} voice-synced overlay SFX cues")

if __name__=="__main__":
    main()
