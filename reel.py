#!/usr/bin/env python3
"""Stock-footage-backed travel Reel renderer with voice-synced graphics and FFmpeg output."""
import sys, subprocess, wave, math, glob, os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W,H,FPS,DURATION=1080,1920,30,30
SCENES=[
 (0,2,"BANGKOK ESCAPE","THAILAND • CITY & CULTURE","#10142f","#6b4a14"),
 (2,6,"CITY LIGHTS","BANGKOK AFTER DARK","#35140d","#d47b38"),
 (6,10,"RIVER VIEWS","CHAO PHRAYA • WAT ARUN","#101b3c","#bd547a"),
 (10,14,"LOCAL DISCOVERY","MARKETS • STREET FOOD","#0d2934","#4b91a8"),
 (14,20,"MAKE IT YOURS","CITY  •  RIVER  •  FOOD","#15110a","#70551c"),
 (20,25,"YOUR NEXT TRIP","ASK FOR CURRENT PACKAGE DETAILS","#071b12","#237b50"),
 (25,30,"PLAN YOUR TRIP","DM SHOHORFLY INTERNATIONAL","#10142f","#6b4a14"),
]
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(size,bold=True):
    try: return ImageFont.truetype(FONT if bold else REG,size)
    except OSError: return ImageFont.load_default()
def clamp(x): return max(0.,min(1.,x))
def ease(x):
    x=clamp(x); return 1-(1-x)**3
def back(x):
    x=clamp(x); c=1.70158
    return 1+(c+1)*(x-1)**3+c*(x-1)**2
def centered(draw,text,y,f,fill,stroke=0,stroke_fill=(0,0,0,180)):
    b=draw.textbbox((0,0),text,font=f,stroke_width=stroke)
    draw.text(((W-(b[2]-b[0]))/2,y),text,font=f,fill=fill,stroke_width=stroke,stroke_fill=stroke_fill)
def rounded_label(draw,text,y,progress,fill=(255,255,255,24),outline=(255,220,150,190)):
    f=font(28); b=draw.textbbox((0,0),text,font=f); tw=b[2]-b[0]
    width=min(900,tw+74); width=int(width*ease(progress))
    if width<4:return
    x=(W-width)//2
    draw.rounded_rectangle((x,y,x+width,y+66),radius=28,fill=fill,outline=outline,width=2)
    if progress>.3: centered(draw,text,y+17,f,(255,232,185,int(255*ease((progress-.3)/.7))))
_STOCK_FILES = sorted(glob.glob("assets/**/*.mp4", recursive=True))
_STOCK_CAPS = []
for _path in _STOCK_FILES:
    _cap = cv2.VideoCapture(_path)
    if _cap.isOpened() and _cap.get(cv2.CAP_PROP_FRAME_COUNT) > 0:
        _STOCK_CAPS.append((_path, _cap, int(_cap.get(cv2.CAP_PROP_FRAME_COUNT))))
    else:
        _cap.release()

def _stock_background(frame_no):
    if not _STOCK_CAPS:
        return None
    clip_index = (frame_no // (FPS * 5)) % len(_STOCK_CAPS)
    _, cap, count = _STOCK_CAPS[clip_index]
    local = frame_no % (FPS * 5)
    cap.set(cv2.CAP_PROP_POS_FRAMES, (local * int(cap.get(cv2.CAP_PROP_FPS) or FPS)) % count)
    ok, bgr = cap.read()
    if not ok:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0); ok, bgr = cap.read()
    if not ok: return None
    h, w = bgr.shape[:2]; scale = max(W/w, H/h)
    resized = cv2.resize(bgr, (int(w*scale), int(h*scale)), interpolation=cv2.INTER_AREA)
    y=max(0,(resized.shape[0]-H)//2); x=max(0,(resized.shape[1]-W)//2)
    rgb=cv2.cvtColor(resized[y:y+H,x:x+W],cv2.COLOR_BGR2RGB)
    return np.clip(rgb.astype(np.float32)*0.62,0,255).astype(np.uint8)

def frame(n):
    t=n/FPS
    idx=max(i for i,s in enumerate(SCENES) if s[0]<=t)
    start,end,title,sub,c1,c2=SCENES[idx]; local=t-start
    top=np.array([int(c1[i:i+2],16) for i in (1,3,5)],dtype=np.float32)
    bot=np.array([int(c2[i:i+2],16) for i in (1,3,5)],dtype=np.float32)
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    grad=yy[...,None]/H
    arr=top*(1-grad)+bot*grad
    for j in range(4):
        cx=W*(.25+.5*(.5+.5*np.sin(t*.48+j*2.1)))
        cy=H*(.3+.35*np.cos(t*.34+j*1.7))
        glow=np.exp(-((xx-cx)**2+(yy-cy)**2)/(2*(330+65*j)**2))[...,None]
        arr+=glow*np.array([70,62,48],dtype=np.float32)
    grain=np.random.default_rng(n//2).normal(0,2.0,(H,W,1))
    arr=np.clip(arr+grain,0,255).astype(np.uint8)
    stock = _stock_background(n)
    if stock is not None:
        arr = stock
    im=Image.fromarray(arr,"RGB").convert("RGBA")
    d=ImageDraw.Draw(im,"RGBA")
    # Moving diagonal light streaks and floating particles.
    for k in range(12):
        x=int((k*137+t*115)% (W+180))-90
        y=int((k*211+t*42)%H)
        d.ellipse((x-3,y-3,x+3,y+3),fill=(255,232,180,115))
        if k%3==0:
            d.line((x-90,y+55,x+90,y-55),fill=(255,255,255,22),width=2)
    # Snap transition: rapid scale pulse, white flash and lateral whip streaks.
    snap=math.exp(-local*15)
    if local<.42:
        flash=int(150*math.exp(-local*13))
        d.rectangle((0,0,W,H),fill=(255,255,255,flash))
        for k in range(8):
            yy0=250+k*190
            d.line((0,yy0,W,yy0-45),fill=(255,255,255,int(100*snap)),width=3)
    # Subtle framing grid and edge vignette.
    for x in (70,1010):
        d.line((x,250,x,1660),fill=(255,255,255,20),width=2)
    d.rounded_rectangle((34,210,1046,1690),radius=38,outline=(255,255,255,24),width=2)
    # Small top category tag.
    rounded_label(d,"SHOHORFLY  /  BANGKOK COLLECTION",300,local/.45)
    # Scene-specific text templates.
    p=ease((local-.08)/.62)
    title_y=735+int((1-back((local-.03)/.55))*115)
    if idx==0:
        centered(d,"YOUR NEXT STORY STARTS HERE",620,font(27),(255,220,155,int(255*p)))
        centered(d,title,760,font(112),(255,255,255,int(255*p)),3)
        centered(d,sub,930,font(43),(255,225,170,int(255*p)))
    elif idx in (1,2,3):
        # Oversized editorial number, country title and compact destination pill.
        centered(d,f"0{idx}",590,font(230),(255,255,255,22))
        centered(d,title,title_y,font(120),(255,255,255,int(255*p)),3)
        rounded_label(d,sub,930,(local-.3)/.55)
    elif idx==4:
        centered(d,"THE DETAILS THAT MATTER",610,font(30),(255,220,155,int(255*p)))
        centered(d,"YOUR PACKAGE INCLUDES",700,font(46),(255,255,255,int(255*p)))
        # Three separate word cards: each pops in on its own beat with a snap flash.
        # The staggered timing makes the visual sequence easy to align to narration:
        # VISA -> FLIGHT -> HOTEL.
        items=[("CITY",.25),("RIVER",1.65),("FOOD",3.05)]
        for word, cue in items:
            q=local-cue
            if q < 0: continue
            pop=back(min(1,q/.24))
            fade=int(255*ease(q/.12))
            card_w=int(760*ease(q/.18))
            cy=825+int((1-pop)*85)
            cx=W//2
            d.rounded_rectangle((cx-card_w//2,cy,cx+card_w//2,cy+150),radius=34,
                                fill=(255,255,255,int(28*fade/255)),
                                outline=(255,220,155,fade),width=3)
            # Small accent bar snaps across the card as the word lands.
            bw=int(500*ease((q-.04)/.24))
            d.rounded_rectangle((cx-bw//2,cy+116,cx+bw//2,cy+124),radius=4,
                                fill=(255,213,137,fade))
            centered(d,word,cy+28,font(76),(255,255,255,fade),2)
            # Short flash + lateral streak at each individual word cue.
            snap=math.exp(-max(0,q)*18)
            if q < .18:
                d.rectangle((0,0,W,H),fill=(255,255,255,int(95*snap)))
                for line_y in (cy+24,cy+75,cy+126):
                    d.line((0,line_y,W,line_y-24),fill=(255,255,255,int(110*snap)),width=4)
            im = draw_keyword_visual(im, word, q, local)
    elif idx==5:
        centered(d,"YOUR THAILAND ESCAPE",620,font(34),(255,220,155,int(255*p)))
        # Price card with animated reveal and accent underline.
        cardw=int(900*ease((local-.05)/.55))
        d.rounded_rectangle(((W-cardw)//2,735,(W+cardw)//2,1095),radius=36,fill=(0,0,0,65),outline=(238,197,111,190),width=3)
        centered(d,title,820,font(100),(255,255,255,int(255*p)),2)
        rounded_label(d,sub,1000,(local-.55)/.55)
    else:
        centered(d,"READY WHEN YOU ARE",650,font(32),(255,220,155,int(255*p)))
        centered(d,title,780,font(94),(255,255,255,int(255*p)),2)
        rounded_label(d,sub,950,(local-.35)/.55)
    # Kinetic accent bar: grows, then snaps to full width.
    bar=int(570*ease((local-.62)/.38))
    d.rounded_rectangle((W//2-bar//2,1165,W//2+bar//2,1177),radius=6,fill=(238,197,111,235))
    # Bottom CTA / brand footer with a moving indicator.
    d.text((70,1580),"SHOHORFLY INTERNATIONAL",font=font(30),fill=(255,255,255,210))
    d.text((70,1630),"TRAVEL MORE. FEEL MORE.",font=font(19,False),fill=(255,225,175,170))
    dotx=890+int(70*math.sin(t*4))
    d.ellipse((dotx,1590,dotx+12,1602),fill=(255,218,140,220))
    # Micro shake on the first frames of every scene, like a snap cut.
    if local<.16:
        dx=int(math.sin(local*95)*snap*9)
        im=im.transform((W,H),Image.Transform.AFFINE,(1,0,dx,0,1,0),resample=Image.Resampling.BICUBIC)
    # Apply narration-timestamped snap overlays when voice_timeline.json is present.
    # No stock footage? These illustrated overlays remain available as the visual fallback.
    try:
        from snap_overlay import apply_voice_synced_overlays
        im = apply_voice_synced_overlays(im, t)
    except (ImportError, OSError, ValueError):
        pass
    return im.convert("RGB")
def draw_keyword_visual(im, word, progress, local):
    """Draw an animated illustrated overlay for a spoken keyword cue."""
    if progress <= 0 or progress >= 1.8: return im
    p = clamp(progress / 0.22)
    alpha = int(255 * min(1.0, p) * (1.0 if progress < 1.45 else clamp((1.8-progress)/.35)))
    scale = 0.72 + 0.28 * ease(progress / .22)
    cw, ch = int(390*scale), int(230*scale)
    layer = Image.new('RGBA', (cw, ch), (0,0,0,0))
    q = ImageDraw.Draw(layer, 'RGBA')
    gold=(255,216,140,alpha); white=(255,255,255,alpha)
    dark=(14,25,48,int(alpha*.92))
    q.rounded_rectangle((8,8,cw-8,ch-8), radius=28, fill=dark, outline=gold, width=4)
    if word == 'VISA':
        q.rounded_rectangle((cw*.19,ch*.18,cw*.57,ch*.82), radius=15, fill=(27,83,91,alpha), outline=gold, width=4)
        q.ellipse((cw*.30,ch*.29,cw*.46,ch*.53), outline=gold, width=3)
        q.arc((cw*.32,ch*.30,cw*.44,ch*.51), 0, 300, fill=gold, width=3)
        q.rounded_rectangle((cw*.63,ch*.28,cw*.88,ch*.68), radius=10, outline=white, width=3)
        q.ellipse((cw*.66,ch*.34,cw*.85,ch*.63), outline=(255,105,105,alpha), width=5)
        q.text((cw*.69,ch*.43),'VISA',font=font(max(18,int(23*scale))),fill=(255,125,125,alpha))
    elif word == 'FLIGHT':
        cy=ch*.47
        q.line((cw*.12,cy+35,cw*.38,cy+35), fill=(255,255,255,int(alpha*.45)), width=4)
        q.line((cw*.08,cy+52,cw*.30,cy+52), fill=(255,255,255,int(alpha*.3)), width=3)
        q.polygon([(cw*.20,cy),(cw*.48,cy-10),(cw*.62,cy-72),(cw*.69,cy-72),(cw*.66,cy-8),(cw*.88,cy+8),(cw*.90,cy+25),(cw*.65,cy+20),(cw*.62,cy+62),(cw*.55,cy+62),(cw*.48,cy+22),(cw*.20,cy+17)], fill=white)
    elif word == 'HOTEL':
        x0,y0,x1,y1=cw*.30,ch*.18,cw*.72,ch*.82
        q.rounded_rectangle((x0,y0,x1,y1), radius=8, fill=(42,65,91,alpha), outline=gold, width=4)
        for row in range(3):
            for col in range(3):
                x=x0+22+col*37; y=y0+20+row*43
                q.rectangle((x,y,x+17,y+22), fill=(255,224,157,int(alpha*.9)))
        q.rectangle((cw*.46,ch*.63,cw*.56,ch*.82), fill=(12,24,43,alpha), outline=gold, width=2)
        q.text((cw*.39,ch*.05),'HOTEL',font=font(max(16,int(20*scale))),fill=white)
    im.alpha_composite(layer, (int((W-cw)/2), 1270))
    return im
def render(f0,f1,out,width=W,height=H):
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{width}x{height}","-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
    for n in range(f0,f1):
        im=frame(n)
        if (width,height)!=(W,H): im=im.resize((width,height),Image.Resampling.LANCZOS)
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait()!=0: raise RuntimeError("FFmpeg video render failed")
def audio(path="audio.wav"):
    sr=44100; count=sr*DURATION; mix=np.zeros(count,dtype=np.float32)
    rng=np.random.default_rng(7)
    for k in range(60):
        n=int(.38*sr); tt=np.arange(n)/sr
        phase=2*np.pi*np.cumsum(48+85*np.exp(-tt*28))/sr
        i=k*sr//2; mix[i:i+n]+=0.55*np.sin(phase)*np.exp(-tt*10)
    for k in range(120):
        n=int(.07*sr); tt=np.arange(n)/sr; i=int((k*.25+.125)*sr)
        mix[i:i+n]+=.035*rng.standard_normal(n)*np.exp(-tt*65)
    for ts in (2,6,10,14,20,25):
        n=int(.65*sr); noise=np.convolve(rng.standard_normal(n),np.ones(35)/35,mode="same")
        i=ts*sr; mix[i:i+n]+=.13*noise*np.sin(np.linspace(0,np.pi,n))**2
    mix=np.tanh(mix*1.2)*.8
    pcm=(np.column_stack((mix,mix))*32767).astype(np.int16)
    with wave.open(path,"wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
if __name__=="__main__":
    if len(sys.argv)<2: raise SystemExit("Usage: python reel.py audio | seg START END OUTPUT | still FRAME OUTPUT")
    if sys.argv[1]=="audio": audio()
    elif sys.argv[1]=="seg": render(int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
    elif sys.argv[1]=="still": frame(int(sys.argv[2])).save(sys.argv[3])
