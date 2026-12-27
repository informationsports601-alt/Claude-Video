"""Reusable animated graphic-card compositor for ShohorFly Reels.

Cards are drawn with Pillow so they work in the existing FFmpeg pipeline and
GitHub Actions Linux runner; no After Effects or browser/GPU runtime required.
"""
from __future__ import annotations
from PIL import Image, ImageDraw
import math

ACCENTS = {
    "VISA": (105, 215, 255), "DOCUMENT": (105, 215, 255),
    "FLIGHT": (255, 204, 125), "HOTEL": (145, 232, 188),
    "BEACH": (80, 220, 230), "BOAT": (95, 205, 245),
    "FOOD": (255, 165, 105), "CITY": (160, 190, 255),
    "SHOPPING": (235, 170, 245), "BOOKING": (255, 205, 125),
    "PAYMENT": (150, 225, 190), "DISCOUNT": (255, 145, 145),
    "TOUR": (255, 210, 135), "MOSQUE": (190, 185, 255),
    "MOUNTAIN": (160, 215, 175), "NATURE": (135, 220, 175),
    "TRAIN": (255, 190, 125), "FAMILY": (255, 190, 210),
    "SAFETY": (145, 220, 210), "AIRPORT": (135, 200, 255),
    "EMI": (255, 205, 130),
}

def _rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)

def draw_animated_card(base, cue, elapsed, enter, fade, scale, index,
                       config, draw_icon, font_factory):
    """Draw a themed glass/ticket card with icon, animated route line and accent."""
    w, h = base.size
    kind = str(cue.get("kind", "TOUR")).upper()
    label = str(cue.get("label", kind)).upper()
    accent = tuple(ACCENTS.get(kind, (255, 210, 135)))
    alpha = int(242 * fade)
    width_ratio = float(config.get("card_width_ratio", .72))
    height_ratio = float(config.get("card_height_ratio", .145))
    cw, ch = int(w * width_ratio * scale), int(h * height_ratio * scale)
    cx = w // 2
    cy = int(h * float(config.get("center_y_ratio", .70))) + index * int(h*.018)
    cy += int((1-enter) * h * float(config.get("slide_height_ratio", .075)))
    x0, y0 = cx-cw//2, cy-ch//2
    layer = Image.new("RGBA", (w,h), (0,0,0,0))
    d = ImageDraw.Draw(layer, "RGBA")
    glow_on = bool(config.get("glow_enabled", True))
    if glow_on:
        pulse = .55 + .45 * math.sin(elapsed * 8)
        ga = int(alpha * .24 * pulse)
        _rounded(d, (x0-13,y0-13,x0+cw+13,y0+ch+13), 42,
                 (accent[0],accent[1],accent[2],int(ga*.18)),
                 (accent[0],accent[1],accent[2],ga), 8)
    # Deep translucent panel and a subtle offset shadow.
    _rounded(d, (x0+9,y0+14,x0+cw+9,y0+ch+14), 34, (0,0,0,int(alpha*.55)))
    _rounded(d, (x0,y0,x0+cw,y0+ch), 34, (7,17,34,int(alpha*.94)),
             (accent[0],accent[1],accent[2],alpha), 3)
    # A vertical accent rail gives each card a strong graphic identity.
    rail_h = int(ch*.66)
    _rounded(d, (x0+20,cy-rail_h//2,x0+31,cy+rail_h//2), 6,
             (accent[0],accent[1],accent[2],alpha))
    # Icon occupies the left third; label sits on the right.
    icon_cx = x0 + int(cw*.25)
    icon_cy = cy - int(ch*.015)
    radius = int(min(cw,ch)*.22)
    draw_icon(d, kind, icon_cx, icon_cy, radius, alpha)
    f = font_factory(max(20,int(w*.038*scale)))
    text_box = d.textbbox((0,0),label,font=f)
    text_x = x0 + int(cw*.43)
    text_y = cy - (text_box[3]-text_box[1])//2 - int(ch*.06)
    d.text((text_x,text_y),label,font=f,fill=(255,255,255,alpha))
    # Animated progress/route track under the title.
    track_x0, track_x1 = text_x, x0 + cw - 34
    track_y = y0 + int(ch*.76)
    d.rounded_rectangle((track_x0,track_y,track_x1,track_y+7),radius=4,
                        fill=(255,255,255,int(alpha*.18)))
    progress = min(1.0,max(0.0,elapsed/max(.2,float(config.get("duration",1.25))*.78)))
    px = int(track_x0 + (track_x1-track_x0)*progress)
    d.rounded_rectangle((track_x0,track_y,max(track_x0+2,px),track_y+7),radius=4,
                        fill=(accent[0],accent[1],accent[2],alpha))
    dot_r = 7
    d.ellipse((px-dot_r,track_y-3,px+dot_r,track_y+11),
              fill=(255,255,255,alpha))
    # Ticket-style corner notches and a dashed travel route.
    notch = int(ch*.075)
    for nx in (x0+int(cw*.39), x0+int(cw*.41)):
        d.ellipse((nx-notch,y0-notch,nx+notch,y0+notch),fill=(0,0,0,0))
    route_y = y0 + int(ch*.22)
    for k in range(5):
        xx = x0 + int(cw*.48) + k*int(cw*.075)
        d.ellipse((xx,route_y,xx+5,route_y+5),
                  fill=(accent[0],accent[1],accent[2],int(alpha*.65)))
    # Entry flash and speed lines are brief and optional.
    if bool(config.get("flash_enabled", True)) and elapsed < .075:
        flash = int(55*(1-elapsed/.075))
        d.rectangle((0,0,w,h),fill=(255,255,255,flash))
    if bool(config.get("speed_lines_enabled", True)) and elapsed < .16:
        streak = int(115*(1-elapsed/.16))
        for dy in (-28,0,28):
            d.line((0,cy+dy,w,cy+dy-18),fill=(255,255,255,streak),width=3)
    return Image.alpha_composite(base,layer)
