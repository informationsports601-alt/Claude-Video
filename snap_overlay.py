#!/usr/bin/env python3
"""Voice-timestamp-driven animated snap overlays for travel and promo Reels.

A TTS/alignment step supplies voice_timeline.json:
{"words":[{"word":"visa","start":1.20,"end":1.62}, ...]}
Each recognized word/phrase triggers a short illustrated overlay at its spoken time.
Unknown words are ignored safely; add aliases to KEYWORD_MAP to extend the vocabulary.
"""
from __future__ import annotations
import json
import os
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# Extend this map as needed. Keys are visual types; values are English/Bangla aliases.
KEYWORD_MAP = {
    "VISA": ["visa", "ভিসা", "passport", "পাসপোর্ট", "embassy", "এম্বেসি"],
    "FLIGHT": ["flight", "airplane", "plane", "ফ্লাইট", "বিমান", "উড়োজাহাজ", "উড়োজাহাজ"],
    "HOTEL": ["hotel", "resort", "হোটেল", "রিসোর্ট", "accommodation", "থাকার"],
    "BEACH": ["beach", "sea", "ocean", "wave", "সমুদ্র", "সৈকত", "ঢেউ", "বিচ"],
    "BOAT": ["boat", "ship", "yacht", "cruise", "জাহাজ", "নৌকা", "ক্রুজ"],
    "MOSQUE": ["mosque", "kaaba", "মসজিদ", "কাবা", "মক্কা", "মদিনা"],
    "FOOD": ["food", "restaurant", "cuisine", "খাবার", "রেস্টুরেন্ট", "রান্না"],
    "TRAIN": ["train", "rail", "ট্রেন", "রেল"],
    "BOOKING": ["booking", "reservation", "book", "বুকিং", "বুক", "রিজার্ভেশন"],
    "PAYMENT": ["emi", "payment", "price", "cost", "টাকা", "মূল্য", "কিস্তি", "পেমেন্ট", "দাম"],
    "DISCOUNT": ["discount", "offer", "sale", "ছাড়", "ছাড়", "অফার", "ডিসকাউন্ট"],
    "TOUR": ["tour", "travel", "trip", "ভ্রমণ", "ট্যুর", "ট্রিপ", "ঘুরতে"],
    "MOUNTAIN": ["mountain", "hill", "পাহাড়", "পাহাড়", "পর্বত"],
    "NATURE": ["forest", "waterfall", "জঙ্গল", "বন", "ঝর্ণা", "ঝরনা"],
    "SHOPPING": ["shopping", "market", "mall", "শপিং", "বাজার", "মার্কেট"],
    "CITY": ["city", "village", "street", "শহর", "গ্রাম", "রাস্তা"],
    "DOCUMENT": ["document", "ticket", "ই-টিকিট", "টিকিট", "কাগজপত্র"],
    "FAMILY": ["family", "পরিবার", "পরিবারের"],
    "SAFETY": ["safe", "safety", "নিরাপদ", "নিরাপত্তা"],
}
# Runtime-configurable motion/keyword engine. Edit motion_config.json; no renderer code edits needed.
CONFIG_PATH = Path(os.getenv("MOTION_CONFIG", "motion_config.json"))
def load_motion_config():
    try: return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError): return {}
MOTION_CONFIG = load_motion_config()
for _kind, _aliases in MOTION_CONFIG.get("keywords", {}).items():
    KEYWORD_MAP.setdefault(_kind, [])
    KEYWORD_MAP[_kind] = list(dict.fromkeys(KEYWORD_MAP[_kind] + list(_aliases)))
ALIASES = {alias.casefold(): kind for kind, words in KEYWORD_MAP.items() for alias in words}
OVERLAY_CONFIG = MOTION_CONFIG.get("overlay", {})
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def _font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except OSError:
        return ImageFont.load_default()

def cues_from_word_timestamps(words):
    """Convert TTS word-level timestamps into deduplicated visual cue events."""
    cues, last = [], {}
    for item in words or []:
        word = str(item.get("word", "")).strip().strip(".,!?;:()[]{}\"'").casefold()
        kind = ALIASES.get(word)
        if not kind:
            # Match multi-word aliases against a supplied token/phrase.
            kind = next((v for alias, v in ALIASES.items() if " " in alias and alias in word), None)
        if not kind:
            continue
        try:
            start = max(0.0, float(item["start"]))
            end = max(start, float(item.get("end", start + .35)))
        except (KeyError, TypeError, ValueError):
            continue
        # Avoid repeating the same visual on every repeated word in a short phrase.
        if kind in last and start - last[kind] < 1.0:
            continue
        last[kind] = start
        cues.append({"kind": kind, "label": kind, "start": start, "end": end})
    return cues

_CUE_CACHE = {"path": None, "mtime": None, "cues": []}

def load_cues(path=None):
    path = Path(path or os.getenv("VOICE_TIMELINE", "voice_timeline.json"))
    try:
        mtime = path.stat().st_mtime_ns
    except OSError:
        _CUE_CACHE.update({"path": str(path), "mtime": None, "cues": []})
        return []
    if _CUE_CACHE["path"] == str(path) and _CUE_CACHE["mtime"] == mtime:
        return _CUE_CACHE["cues"]
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        cues = data.get("cues") or cues_from_word_timestamps(data.get("words", []))
        _CUE_CACHE.update({"path": str(path), "mtime": mtime, "cues": cues})
        return cues
    except (OSError, json.JSONDecodeError, AttributeError):
        return []

def _draw_icon(draw, kind, cx, cy, r, alpha):
    white = (250, 252, 255, alpha)
    gold = (255, 198, 112, alpha)
    sw = max(3, r // 13)
    if kind in ("FLIGHT",):
        draw.polygon([(cx-r*.75,cy),(cx+r*.78,cy-r*.08),(cx+r*.12,cy+r*.12),(cx,cy+r*.72),(cx-r*.14,cy+r*.12)], fill=white)
    elif kind in ("VISA","DOCUMENT"):
        draw.rounded_rectangle((cx-r*.48,cy-r*.65,cx+r*.48,cy+r*.65), radius=12, outline=white, width=sw)
        draw.ellipse((cx-r*.22,cy-r*.18,cx+r*.22,cy+r*.28), outline=gold, width=sw)
    elif kind in ("HOTEL","CITY","SHOPPING"):
        draw.rectangle((cx-r*.48,cy-r*.58,cx+r*.48,cy+r*.58), outline=white, width=sw)
        for yy in (-.32,0,.30):
            for xx in (-.25,.12):
                draw.rectangle((cx+xx*r,cy+yy*r,cx+(xx+.13)*r,cy+(yy+.13)*r), fill=gold)
    elif kind in ("BEACH","BOAT","NATURE","MOUNTAIN"):
        draw.arc((cx-r*.72,cy-r*.05,cx+r*.72,cy+r*.65),0,180,fill=white,width=sw)
        if kind == "BOAT":
            draw.polygon([(cx-r*.6,cy),(cx+r*.6,cy),(cx+r*.34,cy+r*.32),(cx-r*.35,cy+r*.32)],fill=gold)
            draw.line((cx,cy-r*.68,cx,cy),fill=white,width=sw)
        else:
            draw.polygon([(cx-r*.65,cy+r*.28),(cx-r*.12,cy-r*.52),(cx+r*.15,cy-r*.05),(cx+r*.42,cy-r*.38),(cx+r*.7,cy+r*.28)], outline=gold)
    elif kind in ("PAYMENT","DISCOUNT","BOOKING"):
        draw.rounded_rectangle((cx-r*.65,cy-r*.4,cx+r*.65,cy+r*.4),radius=18,outline=white,width=sw)
        draw.line((cx-r*.5,cy-r*.1,cx+r*.5,cy-r*.1),fill=gold,width=sw*2)
    elif kind == "MOSQUE":
        draw.rectangle((cx-r*.55,cy-r*.02,cx+r*.55,cy+r*.48),outline=white,width=sw)
        draw.arc((cx-r*.38,cy-r*.7,cx+r*.38,cy+r*.12),180,360,fill=gold,width=sw)
        draw.line((cx,cy-r*.72,cx,cy-r*.48),fill=gold,width=sw)
    elif kind in ("FOOD",):
        draw.ellipse((cx-r*.55,cy-r*.25,cx+r*.55,cy+r*.4),outline=white,width=sw)
        draw.arc((cx-r*.38,cy-r*.55,cx+r*.38,cy+r*.18),180,360,fill=gold,width=sw)
    elif kind == "TRAIN":
        draw.rounded_rectangle((cx-r*.45,cy-r*.62,cx+r*.45,cy+r*.48),radius=18,outline=white,width=sw)
        draw.line((cx-r*.3,cy-r*.12,cx+r*.3,cy-r*.12),fill=gold,width=sw)
    else:
        draw.ellipse((cx-r*.52,cy-r*.52,cx+r*.52,cy+r*.52),outline=white,width=sw)

def apply_voice_synced_overlays(frame, time_sec, cues=None):
    """Animate keyword cards exactly on the spoken word: slide, overshoot, glow, flash and exit."""
    import math
    cues = load_cues() if cues is None else cues
    duration = float(OVERLAY_CONFIG.get("duration", 1.05))\n    active = [c for c in cues if -0.025 <= float(time_sec)-float(c.get("start", 0)) <= duration]
    if not active:
        return frame
    base = frame.convert("RGBA")
    w, h = base.size
    for index, cue in enumerate(active[-int(OVERLAY_CONFIG.get("max_simultaneous", 2)):]):
        elapsed = max(0.0, float(time_sec)-float(cue["start"]))
        fade_out = max(0.0, min(1.0, (1.05-elapsed)/.24))
        enter = min(1.0, elapsed/.24)
        # Overshoot gives the card a punchy snap-in rather than a static fade.
        bounce = 1.0 + .13 * math.sin(min(1.0, enter) * math.pi) * (1.0-enter)
        scale = (.66 + .34 * (1-(1-enter)**3)) * bounce
        cw, ch = int(w*.60*scale), int(h*.205*scale)
        layer = Image.new("RGBA", (w,h), (0,0,0,0))
        d = ImageDraw.Draw(layer, "RGBA")
        cx = w//2
        cy = int(h*(.69 + index*.018))
        # Slide upward from below while the card scales into place.
        slide_y = int((1-enter) * h*float(OVERLAY_CONFIG.get("slide_height_ratio", .075)))
        cy += slide_y
        x0,y0 = cx-cw//2,cy-ch//2
        alpha = int(238*fade_out)
        # Soft outer glow and shadow make the overlay read over real footage.
        glow_alpha = int(alpha*.20*(.5+.5*math.sin(elapsed*10)))
        d.rounded_rectangle((x0-12,y0-12,x0+cw+12,y0+ch+12),radius=42,
                            outline=(95,205,255,glow_alpha),width=12)
        d.rounded_rectangle((x0+8,y0+13,x0+cw+8,y0+ch+13),radius=28,
                            fill=(0,0,0,int(alpha*.58)))
        d.rounded_rectangle((x0,y0,x0+cw,y0+ch),radius=28,
                            fill=(5,18,40,int(alpha*.94)),
                            outline=(115,220,255,alpha),width=4)
        radius = int(min(cw,ch)*.27)
        _draw_icon(d, cue.get("kind","TOUR"), cx, cy-int(ch*.10), radius, alpha)
        label = str(style.get("label", cue.get("label", cue.get("kind","TRAVEL")))).upper()
        f = _font(max(18,int(w*.034*scale)))
        box = d.textbbox((0,0),label,font=f)
        d.text((cx-(box[2]-box[0])//2, y0+int(ch*.72)),label,
               font=f,fill=(255,255,255,alpha))
        # Animated underline sweeps in with the spoken keyword.
        sweep = int(cw * min(1.0, max(0.0, elapsed/.20)))
        d.rounded_rectangle((cx-sweep//2, y0+ch-13, cx+sweep//2, y0+ch-7),
                            radius=3,fill=(255,198,112,alpha))
        # White flash and speed lines are timed to the exact word boundary.
        if elapsed < .075:
            flash = int(82*(1-elapsed/.075))
            d.rectangle((0,0,w,h),fill=(255,255,255,flash))
        if elapsed < .17:
            streak = int(155*(1-elapsed/.17))
            for dy in (-34,0,34):
                d.line((0,cy+dy,w,cy+dy-20),fill=(255,255,255,streak),width=4)
        base = Image.alpha_composite(base,layer)
    return base

def main():
    import argparse
    parser=argparse.ArgumentParser(description="Build snap-overlay cues from word-level TTS timestamps.")
    parser.add_argument("--timeline",default="voice_timeline.json")
    parser.add_argument("--output",default="voice_timeline.json")
    args=parser.parse_args()
    source=Path(args.timeline)
    data=json.loads(source.read_text(encoding="utf-8"))
    cues=data.get("cues") or cues_from_word_timestamps(data.get("words",[]))
    Path(args.output).write_text(json.dumps({"cues":cues},ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Built {len(cues)} voice-synced snap cue(s).")

if __name__=="__main__":
    main()
