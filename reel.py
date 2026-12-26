#!/usr/bin/env python3
"""Stock-free procedural travel Reel renderer: Pillow frames + FFmpeg + synthesized audio."""
import sys, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W,H,FPS,DURATION=1080,1920,30,30
SCENES=[
 (0,2,"EUROPE TOUR","7 DAYS • 6 NIGHTS","#10142f","#6b4a14"),
 (2,6,"ITALY","Rome • Florence • Venice","#35140d","#d47b38"),
 (6,10,"FRANCE","Paris • Lyon • Nice","#101b3c","#bd547a"),
 (10,14,"SWITZERLAND","Zurich • Lucerne • Interlaken","#0d2934","#4b91a8"),
 (14,20,"WHAT'S INCLUDED","VISA  •  FLIGHT  •  HOTEL","#15110a","#70551c"),
 (20,25,"ONLY 199,999 BDT","EMI AVAILABLE • NO HIDDEN CHARGE","#071b12","#237b50"),
 (25,30,"BOOKING NOW","DM US TO BOOK  •  ShohorFly International","#10142f","#6b4a14"),
]
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def font(size):
    try: return ImageFont.truetype(FONT,size)
    except OSError: return ImageFont.load_default()
def clamp(x): return max(0.,min(1.,x))
def ease(x):
    x=clamp(x); return 1-(1-x)**3
def frame(n):
    t=n/FPS
    idx=max(i for i,s in enumerate(SCENES) if s[0]<=t)
    start,end,title,sub,c1,c2=SCENES[idx]; local=t-start
    top=np.array([int(c1[i:i+2],16) for i in (1,3,5)],dtype=np.float32)
    bot=np.array([int(c2[i:i+2],16) for i in (1,3,5)],dtype=np.float32)
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    grad=yy[...,None]/H
    arr=top*(1-grad)+bot*grad
    for j in range(3):
        cx=W*(.25+.5*(.5+.5*np.sin(t*.42+j*2.1)))
        cy=H*(.3+.35*np.cos(t*.31+j*1.7))
        glow=np.exp(-((xx-cx)**2+(yy-cy)**2)/(2*(360+80*j)**2))[...,None]
        arr+=glow*np.array([75,65,45],dtype=np.float32)
    grain=np.random.default_rng(n//2).normal(0,2.2,(H,W,1))
    arr=np.clip(arr+grain,0,255).astype(np.uint8)
    im=Image.fromarray(arr,"RGB").convert("RGBA")
    d=ImageDraw.Draw(im,"RGBA")
    # subtle moving orbit lines and animated particles
    for k in range(9):
        x=int((k*149+t*42)%W); y=int((k*227+t*67)%H)
        d.ellipse((x-3,y-3,x+3,y+3),fill=(255,232,180,100))
    # scene transition crossfade
    alpha=ease(local/.48)
    ytitle=790+int((1-alpha)*115)
    title_size=112 if idx not in (4,5) else 86
    f=font(title_size)
    while d.textbbox((0,0),title,font=f,stroke_width=2)[2]>980 and title_size>42:
        title_size-=4; f=font(title_size)
    bbox=d.textbbox((0,0),title,font=f,stroke_width=2)
    d.text(((W-(bbox[2]-bbox[0]))/2,ytitle),title,font=f,fill=(255,255,255,int(255*alpha)),stroke_width=2,stroke_fill=(0,0,0,150))
    sf=font(48)
    sb=d.textbbox((0,0),sub,font=sf,stroke_width=1)
    d.text(((W-(sb[2]-sb[0]))/2,970),sub,font=sf,fill=(245,211,145,int(255*alpha)),stroke_width=1,stroke_fill=(0,0,0,150))
    # animated accent bar
    bar=int(500*ease((local-.55)/.7))
    d.rounded_rectangle((W//2-bar//2,1080,W//2+bar//2,1092),radius=6,fill=(232,190,96,230))
    d.text((70,1780),"SHOHORFLY INTERNATIONAL",font=font(34),fill=(255,255,255,170))
    return im.convert("RGB")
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

# CI trigger: render this stock-free procedural animation on main pushes.
