# Hindi story renderer (cinematic silhouettes). Run from a work folder holding
# kokoro.onnx, voices.bin, Mukta-ExtraBold.ttf, Mukta-SemiBold.ttf:
#   python hindi_story.py still|full story.json out.mp4
import sys, json, math, random, subprocess, os
import numpy as np, cv2, cairocffi as cairo, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, features
from kokoro_onnx import Kokoro
assert features.check('raqm'), 'Devanagari shaping needs raqm'
W,H,FPS,SR=1080,1920,30,24000
TAU=2*math.pi
def hx(h,a=1): return (int(h[0:2],16)/255,int(h[2:4],16)/255,int(h[4:6],16)/255,a)
def col(c,h,a=1): c.set_source_rgba(*hx(h,a))
def disc(c,x,y,r,h,a=1): c.new_sub_path(); c.arc(x,y,r,0,TAU); col(c,h,a); c.fill()
def glow(c,x,y,r,h,a):
    g=cairo.RadialGradient(x,y,0,x,y,r); R,G,B,_=hx(h)
    for o,k in((0,1),(.3,.5),(.65,.14),(1,0)): g.add_color_stop_rgba(o,R,G,B,a*k)
    c.set_source(g); c.new_sub_path(); c.arc(x,y,r,0,TAU); c.fill()
def vgrad(c,st,y0=0,y1=H):
    g=cairo.LinearGradient(0,y0,0,y1)
    for o,h in st: g.add_color_stop_rgba(o,*hx(h))
    c.set_source(g); c.rectangle(0,0,W,H); c.fill()
def rect(c,x,y,w,h,k,a=1): c.rectangle(x,y,w,h); col(c,k,a); c.fill()
def poly(c,p,k,a=1):
    c.move_to(*p[0])
    for q in p[1:]: c.line_to(*q)
    c.close_path(); col(c,k,a); c.fill()
def line(c,pts,w,k,a=1):
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_width(w); col(c,k,a)
    c.move_to(*pts[0])
    for q in pts[1:]: c.line_to(*q)
    c.stroke()
def wrap(a): return cairo.ImageSurface.create_for_data(memoryview(a).cast('B'),cairo.FORMAT_ARGB32,a.shape[1],a.shape[0])
def font(sz,bold=True): return ImageFont.truetype('Mukta-ExtraBold.ttf' if bold else 'Mukta-SemiBold.ttf',sz,layout_engine=ImageFont.Layout.RAQM)
def bokeh(c,n,seed,y0,y1,cols,a=.3,rmin=8,rmax=34):
    r=random.Random(seed)
    for i in range(n):
        x,y,rr=r.uniform(0,W),r.uniform(y0,y1),r.uniform(rmin,rmax); k=r.choice(cols)
        glow(c,x,y,rr*2.2,k,a); disc(c,x,y,rr*.55,k,a*.8)
def skyline(c,base,k,seed,hmin,hmax,lit):
    r=random.Random(seed); x=-20
    while x<W:
        w=r.randint(80,170); h=r.randint(hmin,hmax); rect(c,x,base-h,w,H,k)
        for yy in range(base-h+26,base-20,46):
            for xx in range(x+18,x+w-24,34):
                if r.random()<lit: rect(c,xx,yy,13,20,'ffc56b',r.uniform(.25,.8))
        x+=w+r.randint(0,8)
# ---------- figure: feet at 0,0, about 620 tall ----------
def limb(c,pts,w0,w1):
    n=len(pts)-1
    for i in range(n): line(c,[pts[i],pts[i+1]],w0+(w1-w0)*(i+.5)/n,INK[0])
INK=['0b0710']
def person(c,x,y,s,pose='stand',rim='ffb45a',flip=1,old=False,head=0):
    for k,dx,dy in((rim,-6*flip,-5),('0d0912',0,0)):
        INK[0]=k; c.save(); c.translate(x+dx,y+dy); c.scale(s*flip,s); _body(c,pose,k,old,head); c.restore()
def _head(c,x,y,k,old,tilt):
    c.save(); c.translate(x,y); c.rotate(tilt)
    line(c,[(0,40),(0,70)],40,k)
    c.save(); c.scale(.88,1); c.new_sub_path(); c.arc(0,0,56,0,TAU); col(c,k); c.fill(); c.restore()
    c.move_to(40,-8); c.curve_to(62,6,58,20,42,22); c.close_path(); col(c,k); c.fill()   # nose
    if old:
        c.move_to(-58,-14); c.curve_to(-62,-92,66,-92,58,-20); c.curve_to(20,-40,-20,-40,-58,-14); col(c,k); c.fill()
        line(c,[(-48,-20),(-70,50)],22,k)
        c.move_to(8,34); c.curve_to(62,36,54,84,20,92); c.curve_to(4,70,0,54,8,34); col(c,k); c.fill()
    else:
        c.move_to(-52,-6); c.curve_to(-72,-84,30,-92,54,-44); c.curve_to(66,-24,48,-20,40,-30); c.curve_to(0,-30,-30,-20,-52,-6); col(c,k); c.fill()
    c.restore()
def _torso(c,hx_,hy,sx,sy,k):
    dx,dy=sx-hx_,sy-hy; L=math.hypot(dx,dy) or 1; nx,ny=-dy/L,dx/L
    c.move_to(hx_+nx*55,hy+ny*55); c.curve_to(hx_+dx*.5+nx*62,hy+dy*.5+ny*62,sx+nx*100,sy+ny*100,sx+dx*.08,sy+dy*.08)
    c.curve_to(sx-nx*100,sy-ny*100,hx_+dx*.5-nx*62,hy+dy*.5-ny*62,hx_-nx*55,hy-ny*55); c.close_path(); col(c,k); c.fill()
def _body(c,pose,k,old,head):
    if pose=='stand':
        limb(c,[(-28,-270),(-34,-140),(-40,-6)],66,34); limb(c,[(28,-270),(36,-140),(46,-6)],66,34)
        line(c,[(-40,-6),(-6,-4)],30,k); line(c,[(46,-6),(82,-4)],30,k)
        _torso(c,0,-270,6,-470,k)
        limb(c,[(-60,-452),(-88,-356),(-80,-262)],48,24); limb(c,[(68,-452),(92,-356),(78,-262)],48,24)
        _head(c,12,-556+head*14,k,old,head*.34)
    elif pose=='proud':
        limb(c,[(-28,-270),(-48,-140),(-62,-6)],66,34); limb(c,[(28,-270),(48,-140),(64,-6)],66,34)
        line(c,[(-62,-6),(-30,-4)],30,k); line(c,[(64,-6),(100,-4)],30,k)
        _torso(c,0,-270,0,-478,k)
        limb(c,[(-66,-462),(-128,-372),(-52,-300)],48,24); limb(c,[(66,-462),(128,-372),(52,-300)],48,24)
        _head(c,8,-570,k,old,-.12)
    elif pose=='sit':
        limb(c,[(-20,-190),(110,-200),(126,-6)],62,34); limb(c,[(-30,-180),(70,-176),(80,-6)],62,34)
        line(c,[(126,-6),(164,-4)],30,k); line(c,[(80,-6),(118,-4)],30,k)
        _torso(c,-28,-190,6,-386,k)
        limb(c,[(-30,-372),(2,-276),(92,-272)],46,22); limb(c,[(44,-372),(70,-290),(122,-280)],46,22)
        _head(c,26,-468+head*14,k,old,head*.34)
    elif pose=='crouch':
        limb(c,[(-40,-150),(70,-210),(60,-6)],66,36); limb(c,[(-40,-140),(30,-30),(-100,-16)],66,36)
        line(c,[(60,-6),(98,-4)],30,k)
        _torso(c,-48,-150,44,-320,k)
        limb(c,[(40,-312),(118,-240),(184,-190)],46,22); limb(c,[(66,-300),(140,-220),(196,-150)],46,22)
        _head(c,82,-386,k,old,.24)
def cycle(c,x,y,s,t,spin=0,rim='ffb45a',flip=False):
    c.save(); c.translate(x,y); c.scale(s,-s if flip else s)
    for k,dy in((rim,-5),('0d0912',0)):
        c.save(); c.translate(0,dy)
        for wx in(-190,190):
            c.new_sub_path(); c.arc(wx,-118,112,0,TAU); col(c,k); c.set_line_width(17); c.stroke()
            for j in range(12):
                a=j*TAU/12+(spin*t if wx>0 else 0); line(c,[(wx,-118),(wx+104*math.cos(a),-118+104*math.sin(a))],3,k)
            disc(c,wx,-118,15,k)
        line(c,[(-190,-118),(-40,-118),(-90,-270),(-190,-118)],17,k); line(c,[(-40,-118),(120,-260),(-90,-270)],17,k)
        line(c,[(190,-118),(112,-300),(160,-320)],17,k); line(c,[(-90,-270),(-100,-305)],15,k); line(c,[(-135,-308),(-66,-308)],24,k)
        disc(c,-40,-118,30,k); c.restore()
    c.restore()
def rain(c,t,n=230,seed=4,a=.34):
    r=random.Random(seed)
    for i in range(n):
        z=r.uniform(.4,1.2); x=r.uniform(-100,W+200); y=(r.uniform(0,H)+t*1500*z)%H
        line(c,[(x-(y/H)*120,y),(x-(y/H)*120-7*z,y+46*z)],2.2*z,'bcd4ff',a*z)
def steam(c,x,y,t,s=1):
    for j in range(16):
        u=(t*.45+j/16)%1; glow(c,x+math.sin(u*6+j)*26*u*s,y-u*230*s,(16+44*u)*s,'fff0dc',.22*(1-u))
def motes(c,t,seed,k='ffd98a',n=40):
    r=random.Random(seed)
    for j in range(n):
        u=(t*r.uniform(.03,.1)+r.random())%1; x=r.uniform(0,W)+25*math.sin(t+j); y=H*(1-u)
        glow(c,x,y,r.uniform(6,20),k,.55*math.sin(u*math.pi))
def text_on(c,txt,cx,cy,sz,fill,ang=0,bold=True):
    f=font(sz,bold); b=f.getbbox(txt); w,h=b[2]-b[0],b[3]-b[1]
    im=Image.new('RGBA',(w+20,h+20),(0,0,0,0)); ImageDraw.Draw(im).text((10-b[0],10-b[1]),txt,font=f,fill=fill)
    a=np.array(im).astype(np.float32); al=a[:,:,3:]/255
    bgra=np.dstack([a[:,:,2::-1]*al,a[:,:,3]]).astype(np.uint8).copy()
    s=wrap(bgra); c.save(); c.translate(cx,cy); c.rotate(ang); c.set_source_surface(s,-im.width/2,-im.height/2); c.paint(); c.restore()
# ---------- scenes: (background once, foreground per frame) ----------
def bg_night(c):
    vgrad(c,[(0,'050816'),(.45,'111a3a'),(.72,'2a2b52'),(1,'07060d')]); skyline(c,1330,'0c1028',3,200,620,.2)
    bokeh(c,46,5,900,1330,['ffb45a','ff6a5a','7ab8ff','ffe0a0'],.3)
    rect(c,0,1500,W,420,'080811')
    r=random.Random(9)
    for i in range(130):
        x=r.uniform(0,W); y=r.uniform(1510,1900); line(c,[(x,y),(x+r.uniform(30,130),y)],r.uniform(2,7),r.choice(['ffb45a','7ab8ff','8a7ac0']),r.uniform(.08,.28))
def bg_palm(c):
    vgrad(c,[(0,'060917'),(.6,'1c1f42'),(1,'08060e')]); bokeh(c,70,11,100,1800,['ffb45a','ff6a5a','7ab8ff','ffe0a0'],.22,12,60)
def coin(c,x,y,rx,v):
    c.save(); c.translate(x,y); c.scale(1,.66)
    disc(c,0,14,rx,'5a3a12'); g=cairo.LinearGradient(-rx,-rx,rx,rx)
    for o,k in((0,'fff0b8'),(.45,'d9a441'),(1,'7a4c12')): g.add_color_stop_rgba(o,*hx(k))
    c.new_sub_path(); c.arc(0,0,rx,0,TAU); c.set_source(g); c.fill(); c.new_sub_path(); c.arc(0,0,rx*.76,0,TAU); col(c,'fff3c8',.7); c.set_line_width(5); c.stroke()
    text_on(c,v,0,0,int(rx*.95),(106,66,14,255)); c.restore()
def fg_palm(c,t,d):
    glow(c,540,1120,640,'ffb45a',.42)
    g=cairo.LinearGradient(0,940,0,1700); g.add_color_stop_rgba(0,*hx('b9754c')); g.add_color_stop_rgba(1,*hx('2a1410'))
    def fingers(k,w):
        for x0,y0,x1,y1,ww in((390,1180,235,965,92),(470,1120,400,850,98),(590,1110,630,840,98),(690,1150,815,920,88),(400,1330,180,1180,108)):
            c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(ww+w); c.move_to(x0,y0); c.curve_to(x0,y0-60,x1,y1+90,x1,y1)
            if k: col(c,k)
            else: c.set_source(g)
            c.stroke()
    fingers('ffcf90',12); fingers(None,0)
    c.move_to(330,1180); c.curve_to(430,1060,700,1060,760,1180); c.curve_to(800,1330,700,1430,680,1520); c.line_to(760,1920); c.line_to(300,1920); c.line_to(400,1520); c.curve_to(330,1420,300,1300,330,1180); c.set_source(g); c.fill()
    for x,y,r,v,at in((455,1215,92,'₹5',.0),(635,1190,92,'₹5',.12),(560,1345,74,'₹2',.24)):
        k=min(1,max(0,(t-at)/.35)); coin(c,x,y-(1-k)**2*500,r,v)
    rain(c,t,110,7,.3)
def lamp(c,x,t):
    rect(c,x-9,560,18,960,'05050b'); line(c,[(x,570),(x+120,540)],18,'05050b'); disc(c,x+132,548,26,'fff0c0')
    g=cairo.LinearGradient(0,550,0,1600); g.add_color_stop_rgba(0,1,.82,.45,.4); g.add_color_stop_rgba(1,1,.82,.45,0)
    c.move_to(x+112,560); c.line_to(x+152,560); c.line_to(x+520,1600); c.line_to(x-190,1600); c.close_path(); c.set_source(g); c.fill(); glow(c,x+132,548,170,'ffd48a',.9)
def fg_walk(c,t,d):
    lamp(c,250,t); k=t/d
    c.save(); c.translate(560,1640); c.scale(1,.2); disc(c,0,0,170,'000000',.6); c.restore()
    person(c,500+90*k,1640,1.12,'stand',head=1); rain(c,t)
def stall_bg(c):
    vgrad(c,[(0,'0a0712'),(.55,'2a1426'),(1,'120a0c')]); bokeh(c,34,21,200,900,['ffb45a','7ab8ff','ff7a5a'],.2)
    glow(c,740,900,760,'ff9d2e',.55)
    rect(c,520,560,520,50,'3a1a10'); poly(c,[(490,610),(1070,610),(1040,690),(520,690)],'7a2a1c')
    for i in range(7): poly(c,[(520+i*78,610),(559+i*78,610),(555+i*76,690),(522+i*76,690)],'b9542e')
    rect(c,540,690,14,720,'1a0c0a'); rect(c,1010,690,14,720,'1a0c0a'); rect(c,0,1560,W,360,'0c0709')
    for x in(600,665,930): rect(c,x,880,48,82,'ffcf8a',.3); rect(c,x,868,48,14,'7a4a20')
    rect(c,570,962,430,14,'3a1a10')
def stall_front(c,t,kaka_glow=0):
    line(c,[(780,690),(780,780)],4,'05050b'); sw=1+.06*math.sin(t*9); disc(c,780,800,24,'fff6d0'); glow(c,780,800,300*sw,'ffd48a',.75)
    person(c,820,1420,1.04,'stand','ffcf7a',-1,True)
    rect(c,560,1120,500,440,'160b08'); rect(c,545,1100,530,34,'6a3318'); rect(c,545,1100,530,7,'ffb45a',.7)
    text_on(c,'चाय',800,1270,110,(255,190,100,255))
    disc(c,660,1056,48,'2a2530'); rect(c,612,1056,96,46,'2a2530'); line(c,[(706,1060),(752,1030)],14,'2a2530'); line(c,[(618,1012),(660,985),(702,1012)],10,'2a2530'); disc(c,645,1040,12,'ffd9a0',.8); steam(c,752,1022,t)
def bench(c): rect(c,120,1372,330,28,'2a140c'); rect(c,150,1400,22,170,'1a0c08'); rect(c,400,1400,22,170,'1a0c08')
def glass(c,x,y,t): poly(c,[(x-24,y-62),(x+24,y-62),(x+17,y),(x-17,y)],'ffcf8a',.55); rect(c,x-20,y-44,40,42,'b86a2a',.95); steam(c,x,y-70,t,.55)
def fg_stall(head):
    def f(c,t,d):
        stall_front(c,t); bench(c); person(c,265,1560,1.1,'sit','ffb45a',1,False,head); glass(c,400,1258-(0 if head else 4*math.sin(t*2)),t); motes(c,t,31,n=20)
    return f
def morning_bg(c):
    vgrad(c,[(0,'3a5a9a'),(.35,'d88a8a'),(.62,'ffc97a'),(1,'3a2018')]); glow(c,830,820,620,'fff0b0',.95); disc(c,830,820,100,'fff8dc')
    skyline(c,1330,'7a5066',8,100,420,0); skyline(c,1430,'4a2c42',12,60,240,0)
    rect(c,0,1500,W,420,'241410'); rect(c,0,1500,W,10,'ffd08a',.7)
    rect(c,60,700,64,820,'1c0e0c')
    r=random.Random(2)
    for i in range(150):
        disc(c,r.gauss(90,150),r.gauss(640,100),r.uniform(30,70),r.choice(['16201a','1f2c1c','2a3820']))
def board(c,x,y,t):
    line(c,[(x-150,y+60),(x-190,y+420)],18,'2a160c'); line(c,[(x+150,y+60),(x+190,y+420)],18,'2a160c')
    rect(c,x-230,y-120,460,240,'ffd27a'); rect(c,x-216,y-106,432,212,'24170f')
    text_on(c,'पंक्चर',x,y-42,104,(255,214,110,255)); text_on(c,'15 मिनट में',x,y+55,60,(255,255,255,255))
def fg_board(c,t,d):
    board(c,760,1060+max(0,.5-t)**2*-900,t); cycle(c,400,1650,1.15,t,3); person(c,170,1655,.98,'crouch','ffd08a'); motes(c,t,41)
def fg_custom(c,t,d):
    board(c,780,880,t); k=min(1,t/1.6); k=1-(1-k)**3
    cycle(c,330,1520,.95,t,5,flip=False); person(c,110,1640,1.0,'crouch','ffd08a')
    person(c,1180-380*k,1660,1.02,'stand','ffd08a',-1,True); cycle(c,1500-700*k,1735,.86,t,0); motes(c,t,43)
def dawn_bg(c):
    vgrad(c,[(0,'241c52'),(.35,'8a3f78'),(.6,'ff8a55'),(.72,'ffd37a'),(1,'2a1008')]); glow(c,540,1280,900,'ffe6a0',.9); disc(c,540,1300,230,'fff4cc')
    skyline(c,1430,'5a2a48',15,80,330,0); skyline(c,1520,'2c1428',16,50,190,.15); rect(c,0,1620,W,300,'12080a')
def fg_dawn(c,t,d):
    for j in range(9):
        x=(150+j*95+t*70)%1200-60; y=640+60*math.sin(j*2.1)+10*math.sin(t*3+j); f=14*math.sin(t*9+j)
        line(c,[(x-26,y-f),(x,y),(x+26,y-f)],6,'2a1030')
    cycle(c,690,1660,1.0,t,0,'ffe29a'); person(c,330,1665,1.14+.04*t/d,'proud','ffe29a'); motes(c,t,51,n=60)
def fg_cta(c,t,d):
    fg_dawn(c,t,d); rect(c,0,0,W,H,'10061a',.45)
    for i,(txt,y,k,at) in enumerate((('आपके घर बरकत आए 🙏'.replace(' 🙏',''),760,'ffd27a',.2),('फ़ॉलो करें  •  शेयर करें',1040,'e23b2e',1.2))):
        u=min(1,max(0,(t-at)/.35))
        if u>0:
            s=.6+.4*u+.08*math.sin(u*math.pi); c.save(); c.translate(540,y); c.scale(s,s); w=880
            c.new_sub_path(); c.arc(-w/2+70,0,70,math.pi/2,1.5*math.pi); c.arc(w/2-70,0,70,-math.pi/2,math.pi/2); c.close_path(); col(c,k); c.fill()
            text_on(c,txt,0,0,68,(30,12,20,255) if i==0 else (255,255,255,255)); c.restore()
SC={'palm':(bg_palm,fg_palm),'walk':(bg_night,fg_walk),'stall':(stall_bg,fg_stall(0)),'stallsad':(stall_bg,fg_stall(1)),'turn':(stall_bg,fg_stall(0)),
    'board':(morning_bg,fg_board),'customers':(morning_bg,fg_custom),'dawn':(dawn_bg,fg_dawn),'cta':(dawn_bg,fg_cta)}
# camera per scene: (zoom from, zoom to, focus x, focus y)
CAM={'palm':(1.16,1.0,540,1180),'walk':(1.0,1.1,560,1250),'stall':(1.0,1.08,560,1150),'stallsad':(1.38,1.48,300,1230),'turn':(1.18,1.3,640,1150),
     'board':(1.12,1.0,540,1200),'customers':(1.0,1.09,540,1250),'dawn':(1.0,1.14,450,1200),'cta':(1.1,1.0,540,1200)}
# ---------- voice, music, sound ----------
def voice(cfg):
    k=Kokoro('kokoro.onnx','voices.bin'); plan=[]
    for i,sc in enumerate(cfg['scenes']):
        at=.1 if i==0 else .28; cl=[]
        for text,who in sc['lines']:
            v,sr=k.create(text.replace('*',''),voice=cfg['voices'][who],speed=cfg['speed'][who],lang='hi')
            nz=np.where(np.abs(v)>.012)[0]; v=v[max(0,nz[0]-300):nz[-1]+1500]
            cl.append((at,v,text,who)); at+=len(v)/SR+.2
        d=at+.15+(1.6 if sc['art']=='cta' else 0)
        plan.append([math.ceil(d*FPS)/FPS,cl])
    return plan
def audio(cfg,plan):
    total=sum(p[0] for p in plan); n=int(total*SR); vo=np.zeros(n); fx=np.zeros(n); mu=np.zeros(n); rng=np.random.default_rng(5)
    T=lambda d: np.arange(int(d*SR))/SR
    def add(b,at,s):
        i=max(0,int(at*SR)); e=min(n,i+len(s))
        if e>i: b[i:e]+=s[:e-i]
    note=lambda m:440*2**((m-69)/12)
    chords=[(50,57,62,65),(46,53,58,62),(53,57,60,65),(48,55,60,64)]
    mel=[74,77,81,79,77,74,72,74, 70,74,77,81,79,77,74,72]
    bar=3.2
    for b in range(int(total/bar)+1):
        u=T(bar); env=np.minimum(1,u*1.6)*np.minimum(1,(bar-u)*1.6); ch=chords[b%4]
        add(mu,b*bar,sum(np.sin(TAU*note(m)*u)+.3*np.sin(TAU*note(m)*1.003*u*2) for m in ch)*env*.03)
        for j in range(4):
            v=T(1.3); f=note(mel[(b*4+j)%16])
            pl=sum(np.sin(TAU*f*h*v)*np.exp(-v*(3+1.8*h))/h**1.3 for h in range(1,7))*np.minimum(1,v*220)
            add(mu,b*bar+j*bar/4,pl*.13)
    at=0
    for i,(d,cl) in enumerate(plan):
        art=cfg['scenes'][i]['art']
        for a,v,_,_ in cl: add(vo,at+a,v)
        if art in('palm','walk'):
            u=T(d); r=np.convolve(rng.standard_normal(len(u)),np.ones(5)/5,'same'); add(fx,at,r*.045*np.minimum(1,u*6+.3)*np.minimum(1,(d-u)*6))
        if art=='palm':
            for k_,off in enumerate((.3,.42,.54)):
                u=T(.6); add(fx,at+off,(np.sin(TAU*(2100+k_*240)*u)+.6*np.sin(TAU*3300*u))*np.exp(-u*11)*.11)
        if i:
            u=T(.5); add(fx,at-.35,np.convolve(rng.standard_normal(len(u)),np.ones(14)/14,'same')*np.exp(-((u-.35)/.1)**2)*.3)
        if art in('turn','dawn'):
            u=T(2.2); add(fx,at+.05,sum(np.sin(TAU*f*u)*np.exp(-u*(1.6+j)) for j,f in enumerate((587,1175,1760,2349)))*.05)
            u=T(1.0); add(fx,at,np.sin(TAU*(46*u+3*(1-np.exp(-u*14))))*np.exp(-u*3.6)*.4)
        at+=d
    env=np.convolve((np.abs(vo)>.02).astype(float),np.ones(SR//4)/(SR//4),'same')
    mu=mu/np.abs(mu).max()*np.clip((total-np.arange(n)/SR)/1.0,0,1)
    mix=vo/np.abs(vo).max()*.92+mu*(.34-.19*np.clip(env*3,0,1))+fx
    sf.write('a.wav',np.tanh(mix*1.1)*.92,SR)
# ---------- captions (word by word, shaped with raqm) ----------
def chunks(cl):
    out=[]
    for a,v,text,who in cl:
        ws=text.split(); dur=len(v)/SR-.08; wt=[len(w.replace('*',''))+2+(4 if w[-1] in '।,?…' else 0) for w in ws]; tot=sum(wt); acc=0; items=[]
        for w,x in zip(ws,wt): items.append((w.replace('*',''),w.startswith('*'),a+dur*acc/tot)); acc+=x
        while items:
            k=len(items) if len(items)<=4 else (3 if len(items)!=5 else 3)
            out.append(items[:k]); items=items[k:]
    return out
def caption(img,ch,t):
    cur=None
    for g in ch:
        if t>=g[0][2]-.03: cur=g
    if not cur: return
    size=104; dr=ImageDraw.Draw(img)
    while True:
        f=font(size); sp=size*.26; ws=[f.getlength(w) for w,_,_ in cur]
        rows=[[]]; used=0
        for it,w in zip(cur,ws):
            if rows[-1] and used+w>900: rows.append([]); used=0
            rows[-1].append((it,w)); used+=w+sp
        if len(rows)<=2 and max(ws)<=900: break
        size-=4
    act=max([i for i,x in enumerate(cur) if t>=x[2]-.02] or [0]); i=0
    for r,row in enumerate(rows):
        tot=sum(w for _,w in row)+sp*(len(row)-1); x=540-tot/2; y=360+r*size*1.45
        for (w,key,a),ww in row:
            on=t>=a-.02
            fill=(255,214,64) if i==act else (120,255,140) if key and on else (255,255,255)
            if not on: fill=(150,145,160)
            dr.text((x,y),w,font=f,fill=fill,stroke_width=int(size*.11),stroke_fill=(12,6,18),anchor='lm')
            x+=ww+sp; i+=1
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
V=np.clip(1-.5*np.clip(((xx-540)/720)**2+((yy-960)/1180)**2-.2,0,1),0,1); V=cv2.merge([(V*255).astype(np.uint8)]*3); del yy,xx
def layer(): a=np.zeros((H,W,4),np.uint8); s=wrap(a); return a,s,cairo.Context(s)
BG={}
def cam(a,z,fx,fy): return cv2.warpAffine(a,cv2.getRotationMatrix2D((fx,fy),0,z),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def render(cfg,plan,CH,i,t):
    art=cfg['scenes'][i]['art']; d=plan[i][0]; bgf,fgf=SC[art]
    if art not in BG:
        a,s,c=layer(); bgf(c); s.flush(); BG[art]=a
    z0,z1,fx,fy=CAM[art]; k=t/d; k=k*k*(3-2*k)*.6+k*.4; z=z0+(z1-z0)*k
    punch=.07*max(0,1-t/.25)**2 if i else 0
    base=cam(BG[art],1+(z-1)*.65+punch*.5,fx,fy)          # parallax: far layer moves less
    a,s,c=layer(); fgf(c,t,d); s.flush()
    f=cam(a,z+punch,fx,fy).astype(np.float32)
    out=(f[:,:,:3]+base[:,:,:3]*(1-f[:,:,3:]/255)).clip(0,255).astype(np.uint8)
    out=cv2.multiply(out,V,scale=1/255)
    img=Image.fromarray(cv2.cvtColor(out,cv2.COLOR_BGR2RGB))
    dr=ImageDraw.Draw(img)
    dr.text((540,190),'WEALTHY VIBES',font=font(40),fill=(255,226,150),stroke_width=4,stroke_fill=(10,5,15),anchor='mm')
    caption(img,CH[i],t)
    done=(sum(p[0] for p in plan[:i])+t)/sum(p[0] for p in plan); dr.rectangle([0,0,W*done,12],fill=(255,210,80))
    res=np.array(img)
    if i and t<.18: res=cv2.addWeighted(res,1,np.full_like(res,(255,225,180)),.55*(1-t/.18),0)
    return res
if __name__=='__main__':
    mode,cfg,OUT=sys.argv[1],json.load(open(sys.argv[2])),sys.argv[3]
    plan=voice(cfg); CH=[chunks(p[1]) for p in plan]; print('seconds',round(sum(p[0] for p in plan),1),[round(p[0],1) for p in plan])
    if mode=='still':
        sh=[cv2.resize(render(cfg,plan,CH,i,plan[i][0]*.8),(360,640),interpolation=cv2.INTER_AREA) for i in range(len(plan))]
        while len(sh)%5: sh.append(np.zeros_like(sh[0]))
        cv2.imwrite('sheet.jpg',cv2.cvtColor(np.vstack([np.hstack(sh[j:j+5]) for j in range(0,len(sh),5)]),cv2.COLOR_RGB2BGR))
    else:
        audio(cfg,plan)
        p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-i','a.wav','-c:v','libx264','-preset','veryfast','-crf','21','-maxrate','4M','-bufsize','8M','-pix_fmt','yuv420p','-af','loudnorm=I=-14:TP=-1.5','-ar','48000','-c:a','aac','-b:a','160k','-movflags','+faststart','-shortest','tmp.mp4'],stdin=subprocess.PIPE)
        for i,(d,_) in enumerate(plan):
            for n in range(round(d*FPS)): p.stdin.write(render(cfg,plan,CH,i,n/FPS).tobytes())
        p.stdin.close(); assert p.wait()==0; os.replace('tmp.mp4',OUT); print('done')
