import numpy as np, subprocess, sys, math, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC, OUT = sys.argv[1], sys.argv[2]
W,H,FPS,DUR = 1080,1920,30,15.0
N=int(FPS*DUR)
src = Image.open(SRC).convert("RGB")
# warm, filmic grade on the source once
a = np.asarray(src).astype(np.float32)/255
a = a**0.95
a[...,0]*=1.03; a[...,2]*=0.94
a = 0.04+0.92*a          # lifted blacks / soft highlights
src = Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8))
SW,SH = src.size
SERIF_B="/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_I="/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
SANS="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def F(p,s): return ImageFont.truetype(p,s)
CREAM=(246,238,224); INK=(38,24,20); RUBY=(168,22,48)
ease=lambda t: 0.5-0.5*math.cos(math.pi*max(0,min(1,t)))
rng=np.random.default_rng(7)
grain=[(rng.normal(0,9,(H//2,W//2,1))).repeat(2,0).repeat(2,1) for _ in range(12)]
yy,xx=np.mgrid[0:H,0:W]; d=np.sqrt(((xx-W/2)/(W*0.75))**2+((yy-H/2)/(H*0.7))**2)
vign=(1-0.38*np.clip(d,0,1)**2)[...,None]

def crop(cx,cy,zoom,t):
    # zoom = fraction of source height shown; tiny handheld drift
    jx=2.2*math.sin(t*1.7)+1.3*math.sin(t*3.1); jy=2.0*math.cos(t*1.3)
    h=SH*zoom; w=h*W/H
    x0=cx*SW-w/2+jx; y0=cy*SH-h/2+jy
    x0=max(0,min(SW-w,x0)); y0=max(0,min(SH-h,y0))
    return src.transform((W,H),Image.EXTENT,(x0,y0,x0+w,y0+h),Image.BICUBIC)

def text(draw,xy,s,font,fill,alpha,anchor="la",shadow=True):
    if alpha<=0: return
    x,y=xy; y+= (1-alpha)*24
    if shadow:
        draw.text((x+2,y+3),s,font=font,fill=(0,0,0,int(110*alpha)),anchor=anchor)
    draw.text((x,y),s,font=font,fill=fill+(int(255*alpha),),anchor=anchor)

def fade(t,a,b,fi=0.45,fo=0.35):
    return ease((t-a)/fi)*(1-ease((t-(b-fo))/fo))

def frame(i):
    t=i/FPS
    if t<3.4:      # pomegranate macro
        p=t/3.4; img=crop(0.62,0.66,0.34-0.05*ease(p),t)
    elif t<7.0:    # granola + apple pan
        p=(t-3.4)/3.6; img=crop(0.30+0.22*ease(p),0.50,0.30,t)
    elif t<10.6:   # full bowl pull-back
        p=(t-7.0)/3.6; img=crop(0.5,0.55,0.62+0.12*ease(p),t)
    else:
        img=None
    if img is not None:
        img=img.filter(ImageFilter.GaussianBlur(0.4))
    else:
        img=Image.new("RGB",(W,H),CREAM)
    ov=Image.new("RGBA",(W,H),(0,0,0,0)); dr=ImageDraw.Draw(ov)
    # scene 1
    a=fade(t,0.3,3.5)
    if a>0:
        [dr.line([(0,yy0),(W,yy0)],fill=(0,0,0,int(100*a*(yy0-1100)/820))) for yy0 in range(1100,1920)]
        text(dr,(80,1300),"Breakfast,",F(SERIF_B,104),CREAM,a)
        text(dr,(80,1420),"done properly.",F(SERIF_I,104),CREAM,fade(t,0.7,3.5))
    # scene 2: ingredient tags appear one by one
    for k,(lab,y) in enumerate([("Crunchy granola",1250),("Crisp red apple",1360),("Fresh pomegranate",1470)]):
        a=fade(t,3.7+0.45*k,7.1)
        if a>0:
            f=F(SANS,46); tw=dr.textlength(lab.upper(),font=f)
            dr.rounded_rectangle([80,y-12+(1-a)*24,80+tw+60,y+66+(1-a)*24],radius=38,fill=CREAM+(int(235*a),))
            text(dr,(110,y),lab.upper(),f,INK,a,shadow=False)
    # scene 3
    a=fade(t,7.3,10.7)
    if a>0:
        [dr.line([(0,yy0),(W,yy0)],fill=(0,0,0,int(90*a*(1-yy0/620)))) for yy0 in range(620)]
        text(dr,(W/2,200),"No shortcuts.",F(SERIF_B,96),CREAM,a,anchor="ma")
        text(dr,(W/2,330),"Just real food.",F(SERIF_I,92),CREAM,fade(t,7.7,10.7),anchor="ma")
    base=Image.alpha_composite(img.convert("RGBA"),ov).convert("RGB")
    # end card
    if t>=10.3:
        e=ease((t-10.3)/0.6)
        card=Image.new("RGB",(W,H),CREAM)
        R=400; circ=src.crop((140,350,830,1050)).resize((2*R,2*R),Image.LANCZOS)
        m=Image.new("L",(2*R,2*R),0); ImageDraw.Draw(m).ellipse([0,0,2*R-1,2*R-1],fill=255)
        s=1+0.04*ease((t-10.3)/4.7)
        cs=int(2*R*s); card.paste(circ.resize((cs,cs)),(W//2-cs//2,560-cs//2),m.resize((cs,cs)))
        cd=ImageDraw.Draw(card,"RGBA")
        cd.ellipse([W//2-R-14,560-R-14,W//2+R+14,560+R+14],outline=RUBY+(255,),width=4)
        text(cd,(W/2,1060),"Made fresh,",F(SERIF_B,92),INK,ease((t-10.7)/0.5),anchor="ma",shadow=False)
        text(cd,(W/2,1170),"every morning.",F(SERIF_I,92),RUBY,ease((t-11.0)/0.5),anchor="ma",shadow=False)
        b=ease((t-11.6)/0.5)
        if b>0:
            bf=F(SANS,50); lab="ORDER YOURS TODAY"; tw=cd.textlength(lab,font=bf)
            y=1420+(1-b)*24
            cd.rounded_rectangle([W/2-tw/2-60,y,W/2+tw/2+60,y+120],radius=60,fill=RUBY+(int(255*b),))
            cd.text((W/2,y+60),lab,font=bf,fill=CREAM+(int(255*b),),anchor="mm")
        text(cd,(W/2,1640),"Link in bio  ·  Delivered fresh",F(SERIF_I,48),INK,ease((t-12.1)/0.5),anchor="ma",shadow=False)
        base=Image.blend(base,card,e)
    arr=np.asarray(base).astype(np.float32)*vign+grain[i%12]
    if t>=10.3: arr=arr*(1-0.6*ease((t-10.3)/0.6))+np.asarray(base).astype(np.float32)*0.6*ease((t-10.3)/0.6)
    # fade in/out
    g=min(1,t/0.35,(DUR-t)/0.5)
    return np.clip(arr*g,0,255).astype(np.uint8)

# --- soft original music bed: warm chord pad + plucks ---
sr=44100; ts=np.arange(int(sr*DUR))/sr; audio=np.zeros_like(ts)
def hz(n): return 440*2**((n-69)/12)
chords=[[57,60,64,67],[53,57,60,64],[48,52,55,60],[55,59,62,67]]
for ci,ch in enumerate(chords*2):
    st=ci*1.875; seg=(ts>=st)&(ts<st+2.3)
    env=np.clip((ts-st)/0.5,0,1)*np.clip((st+2.3-ts)/0.6,0,1)
    for n in ch:
        f=hz(n); audio+=seg*env*0.05*(np.sin(2*np.pi*f*ts)+0.3*np.sin(2*np.pi*2*f*ts+0.4)+0.15*np.sin(2*np.pi*(f*1.003)*ts))
    for k,n in enumerate([ch[0]+12,ch[2]+12,ch[1]+12,ch[3]+12]):
        ps=st+k*0.47; m=ts>=ps
        audio+=m*0.07*np.exp(-(ts-ps)*5)*np.sin(2*np.pi*hz(n)*ts)*(ts-ps<1.5)
audio+=0.004*rng.normal(size=ts.size)  # vinyl-ish hiss
audio*=np.clip(ts/0.8,0,1)*np.clip((DUR-ts)/1.5,0,1)
audio=audio/np.abs(audio).max()*0.6
st=np.stack([audio,np.roll(audio,300)],1)
with wave.open(OUT+".wav","wb") as w:
    w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((st*32767).astype(np.int16).tobytes())

p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
  "-i",OUT+".wav","-c:v","libx264","-preset","medium","-crf","21","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",OUT],stdin=subprocess.PIPE)
for i in range(N): p.stdin.write(frame(i).tobytes())
p.stdin.close(); p.wait(); print("done",p.returncode)
