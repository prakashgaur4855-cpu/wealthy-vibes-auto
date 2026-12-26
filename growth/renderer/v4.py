import os, cairocffi as cairo, cv2, math, random, re, subprocess, sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
W,H,F,SR=1080,1920,30,24000
FONT='Liberation Sans'
TAU=2*math.pi
def hx(h,a=1): return (int(h[0:2],16)/255,int(h[2:4],16)/255,int(h[4:6],16)/255,a)
def wrap(arr): return cairo.ImageSurface.create_for_data(memoryview(arr).cast('B'),cairo.FORMAT_ARGB32,arr.shape[1],arr.shape[0])
def new(): a=np.zeros((H,W,4),np.uint8); s=wrap(a); return a,s,cairo.Context(s)
def vgrad(c,stops,y0=0,y1=H):
    g=cairo.LinearGradient(0,y0,0,y1)
    for o,col in stops: g.add_color_stop_rgba(o,*hx(col))
    c.set_source(g); c.paint()
def disc(c,x,y,r,col): c.new_sub_path(); c.arc(x,y,r,0,TAU); c.set_source_rgba(*col); c.fill()
def halo(c,x,y,r,col,a):
    g=cairo.RadialGradient(x,y,0,x,y,r); R,G,B,_=hx(col)
    for o,k in((0,1),(.25,.55),(.6,.15),(1,0)): g.add_color_stop_rgba(o,R,G,B,a*k)
    c.set_source(g); c.new_sub_path(); c.arc(x,y,r,0,TAU); c.fill()
def stars(c,n,ymax,seed):
    r=random.Random(seed)
    for i in range(n): disc(c,r.uniform(0,W),r.uniform(0,ymax),r.random()**3*3+.7,(1,.95,.85,r.random()*.8+.15))
def city(c,base,col,seed,hmin,hmax,lit=0):
    r=random.Random(seed); x=-20
    while x<W:
        w=r.randint(60,150); h=r.randint(hmin,hmax)
        c.rectangle(x,base-h,w,H-base+h); c.set_source_rgba(*hx(col)); c.fill()
        if r.random()<.35: c.rectangle(x+w/2-3,base-h-70,6,70); c.fill()
        for yy in range(base-h+22,base-10,34):
            for xx in range(x+14,x+w-18,28):
                if r.random()<lit: c.rectangle(xx,yy,11,16); c.set_source_rgba(1,.79,.36,r.uniform(.4,.95)); c.fill()
        x+=w+r.randint(0,10)
def ridge(c,y,amp,col,seed):
    r=random.Random(seed); c.move_to(-20,H); c.line_to(-20,y); x=-20
    while x<W+20:
        x+=r.randint(90,200); c.line_to(x,y+r.uniform(-amp,amp))
    c.line_to(x,H); c.close_path(); c.set_source_rgba(*hx(col)); c.fill()
# ---------- silhouette figure (feet at 0,0, about 500 tall) ----------
def seg(c,pts,w0,w1):
    n=14
    def bz(t):
        if len(pts)==2: return tuple(pts[0][i]*(1-t)+pts[1][i]*t for i in (0,1))
        return tuple((1-t)**2*pts[0][i]+2*t*(1-t)*pts[1][i]+t*t*pts[2][i] for i in (0,1))
    for k in range(n+1):
        x,y=bz(k/n); c.new_sub_path(); c.arc(x,y,(w0+(w1-w0)*k/n)/2,0,TAU); c.fill()
    for k in range(n):
        (x0,y0),(x1,y1)=bz(k/n),bz((k+1)/n); c.set_line_width(w0+(w1-w0)*(k+.5)/n); c.move_to(x0,y0); c.line_to(x1,y1); c.stroke()
def body(c,lh,rh,le,re_,lf,rf,lk,rk,hair=0):
    for hip,k,f in(((-24,-225),lk,lf),((24,-225),rk,rf)):
        seg(c,[hip,k],50,34); seg(c,[k,f],34,20); seg(c,[f,(f[0]+(16 if f[0]>0 else -16),f[1]+4)],22,16)
    c.move_to(-66,-385); c.curve_to(-70,-410,-30,-418,0,-418); c.curve_to(30,-418,70,-410,66,-385)
    c.curve_to(52,-320,38,-290,44,-220); c.curve_to(20,-205,-20,-205,-44,-220); c.curve_to(-38,-290,-52,-320,-66,-385); c.fill()
    seg(c,[(0,-405),(0,-438)],28,26)
    for sh,e,h in(((-58,-388),le,lh),((58,-388),re_,rh)):
        seg(c,[sh,e],36,24); seg(c,[e,h],24,15); disc_c(c,h[0],h[1],12)
    c.save(); c.translate(0,-462); c.scale(.86,1); c.arc(0,0,36,0,TAU); c.restore(); c.fill()
    c.move_to(-32,-470); c.curve_to(-40,-515,18,-522,36,-494); c.curve_to(44,-478,34,-466,30,-466); c.close_path(); c.fill()
def disc_c(c,x,y,r): c.new_sub_path(); c.arc(x,y,r,0,TAU); c.fill()
def figure(c,x,y,s,pose,rim='ffc14d',fill='120a10',side=-1):
    c.save(); c.translate(x,y); c.scale(s,s); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for col,dx,dy in((rim,side*7,-6),(fill,0,0)):
        c.save(); c.translate(dx,dy); c.set_source_rgba(*hx(col)); body(c,**pose); c.restore()
    c.restore()
def stand(a=0):
    return dict(lh=(-92,-215),rh=(92,-215),le=(-86,-305),re_=(86,-305),lf=(-52,0),rf=(52,0),lk=(-40,-115),rk=(40,-115))
def arms(up,t):
    b=6*math.sin(t*3)
    p=stand(); p['le']=(-135,-385-55*up); p['re_']=(135,-385-55*up)
    p['lh']=(-205,-385-150*up+b); p['rh']=(205,-385-150*up+b); return p
def walk(t):
    s=math.sin(t*5.5)
    return dict(lh=(-70+s*50,-230),rh=(70+s*50,-230),le=(-78+s*24,-310),re_=(78+s*24,-310),
        lf=(-34-s*46,-max(0,s)*42),rf=(34+s*46,-max(0,-s)*42),lk=(-32-s*26,-118-max(0,s)*30),rk=(32+s*26,-118-max(0,-s)*30))
# ---------- money ----------
def bill_sprite(col):
    a=np.zeros((110,200,4),np.uint8); s=wrap(a); c=cairo.Context(s)
    c.move_to(10,20); c.curve_to(60,0,140,40,190,16); c.line_to(190,88); c.curve_to(140,112,60,72,10,94); c.close_path()
    g=cairo.LinearGradient(10,0,190,110); g.add_color_stop_rgba(0,*hx('2f8f46')); g.add_color_stop_rgba(.5,*hx(col)); g.add_color_stop_rgba(1,*hx('2a7a3c'))
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*hx('d9f5b0')); c.set_line_width(5); c.stroke()
    disc(c,100,54,24,hx('d9f5b0'))
    c.select_font_face(FONT,0,1); c.set_font_size(36); c.set_source_rgba(*hx('1f6b33')); c.move_to(90,67); c.show_text('$')
    s.flush(); return a,s
BILLS=[bill_sprite(x) for x in ('6fd36a','8fe07a','52bd63')]
def bill(c,x,y,ang,s,i=0,flip=1.0,a=1):
    c.save(); c.translate(x,y); c.rotate(ang); c.scale(s,s*max(.12,abs(flip))); c.set_source_surface(BILLS[i%3][1],-100,-55); c.paint_with_alpha(a); c.restore()
def rain(c,t,n,seed,speed=.16,smin=.35,smax=.9,y0=-80,y1=H+80):
    r=random.Random(seed)
    for j in range(n):
        u=(t*speed*r.uniform(.7,1.6)+r.random())%1; x=r.uniform(0,W); s=r.uniform(smin,smax)
        bill(c,x+40*math.sin(t*2+j),y0+u*(y1-y0),math.sin(t*1.4+j)*.9,s,j,math.cos(t*3+j))
def coin(c,x,y,r,spin=1.0):
    c.save(); c.new_path(); c.translate(x,y); c.scale(max(.12,abs(spin)),1)
    g=cairo.LinearGradient(-r,-r,r,r); g.add_color_stop_rgba(0,*hx('fff0a8')); g.add_color_stop_rgba(.5,*hx('f7b529')); g.add_color_stop_rgba(1,*hx('b86d0c'))
    c.arc(0,0,r,0,TAU); c.set_source(g); c.fill_preserve(); c.set_source_rgba(*hx('8a4f06')); c.set_line_width(r*.09); c.stroke()
    c.arc(0,0,r*.74,0,TAU); c.set_source_rgba(*hx('fff3b0')); c.set_line_width(r*.06); c.stroke()
    c.select_font_face(FONT,0,1); c.set_font_size(r*1.15); e=c.text_extents('$'); c.move_to(-e[4]/2,r*.4); c.set_source_rgba(*hx('8a4f06')); c.show_text('$'); c.restore()
    c.new_path()
# ---------- scenes: bg(c) drawn once, fg(c,t,d) per frame ----------
def bg0(c):
    vgrad(c,[(0,'070a1f'),(.45,'2a1a55'),(.7,'b0486a'),(.85,'f59a45'),(1,'3a1420')]); stars(c,260,900,1)
    halo(c,540,800,720,'ffcf6b',.75); disc(c,540,800,250,hx('ffd978'))
    city(c,1360,'3b1c46',5,120,420,.22); city(c,1500,'1d0e27',8,80,300,.35)
    c.rectangle(0,1600,W,320); c.set_source_rgba(*hx('0c0610')); c.fill()
def fg0(c,t,d):
    coin(c,540,800,205,math.cos(max(0,t-.2)*2.2) if t<1.6 else 1)
    r=random.Random(3)
    for j in range(30):
        u=(t*.5+r.random())%1; an=r.random()*TAU+u*1.5; rad=900*(1-u)+260
        bill(c,540+math.cos(an)*rad,800+math.sin(an)*rad,an+t*2,.3+.7*(1-u),j,math.cos(t*4+j))
    figure(c,540,1610,1.0,stand())
def bg1(c):
    vgrad(c,[(0,'12031f'),(.5,'6b1747'),(.8,'e8662f'),(1,'2a0c14')]); stars(c,150,700,2)
    halo(c,540,1000,800,'ffb84d',.7); ridge(c,1500,70,'45152e',4); ridge(c,1640,40,'1a0812',9)
def fg1(c,t,d):
    for k in range(4):
        u=(t*.6+k/4)%1; c.new_sub_path(); c.arc(540,1060,520*(1-u)+90,0,TAU); c.set_source_rgba(1,.82,.4,.5*math.sin(u*math.pi)); c.set_line_width(5); c.stroke()
    r=random.Random(11)
    for j in range(44):
        u=(t*r.uniform(.25,.5)+r.random())%1; an=r.random()*TAU+u*2.6; rad=1050*(1-u*u)+50
        bill(c,540+math.cos(an)*rad,1060+math.sin(an)*rad*1.1,an+math.pi/2,.2+.75*(1-u),j,math.cos(t*5+j),min(1,(1-u)*4))
    halo(c,540,1060,230+25*math.sin(t*6),'fff1b8',.8)
    figure(c,540,1530,1.2,arms(.45,t))
STEPS=[(30+i*150,1640-i*135) for i in range(8)]
def bg2(c):
    vgrad(c,[(0,'ffd57a'),(.3,'ef8a3c'),(.62,'7a2a52'),(1,'170a1e')]); halo(c,900,420,700,'fff3c4',.95); disc(c,900,420,110,hx('fff6d5'))
    city(c,1500,'8a3550',15,100,420); city(c,1700,'4a1c3d',16,80,300,.2)
    for x,y in STEPS:
        g=cairo.LinearGradient(0,y,0,y+500); g.add_color_stop_rgba(0,*hx('5b2b12')); g.add_color_stop_rgba(1,*hx('14070c'))
        c.rectangle(x,y,152,H-y); c.set_source(g); c.fill(); c.rectangle(x,y,152,16); c.set_source_rgba(*hx('ffd35c')); c.fill()
def fg2(c,t,d):
    p=min(5.6,1.2+t/d*4.2); i=int(p); f=p-i; k=min(1,f/.75); k=k*k*(3-2*k)
    x0,y0=STEPS[i]; x1,y1=STEPS[i+1]; x=x0+75+(x1-x0)*k; y=y0+(y1-y0)*k-70*math.sin(math.pi*k)
    halo(c,x1+75,y1,150,'fff0b0',.85)
    figure(c,x,y,.86,walk(t),side=1); rain(c,t,16,23,.12,.3,.6)
def bg3(c):
    vgrad(c,[(0,'0b0614'),(.6,'2b1020'),(1,'120608')]); halo(c,540,1000,900,'ff9d2e',.55)
    g=cairo.LinearGradient(0,470,0,1500); g.add_color_stop_rgba(0,*hx('fffdf0')); g.add_color_stop_rgba(1,*hx('ffc247'))
    c.move_to(260,1500); c.line_to(260,760); c.curve_to(260,400,820,400,820,760); c.line_to(820,1500); c.close_path(); c.set_source(g); c.fill_preserve()
    c.set_source_rgba(*hx('8a4a12')); c.set_line_width(30); c.stroke()
    c.rectangle(0,1500,W,420); c.set_source_rgba(*hx('1a0a0a')); c.fill()
def fg3(c,t,d):
    o=min(1,max(0,(t-.15)/(d*.6))); o=o*o*(3-2*o)
    c.move_to(260,1500); c.line_to(820,1500); c.line_to(820+260*o,1920); c.line_to(260-260*o,1920); c.close_path(); c.set_source_rgba(1,.78,.3,.55*o); c.fill()
    for side,x in((1,260),(-1,820)):
        w=280*(1-.72*o)
        c.move_to(x,1500); c.line_to(x,760); c.curve_to(x,615,x+side*w*.45,490,x+side*w,480-40*o); c.line_to(x+side*w,1500+90*o); c.close_path()
        g=cairo.LinearGradient(x,0,x+side*280,0); g.add_color_stop_rgba(0,*hx('3a1808')); g.add_color_stop_rgba(1,*hx('7d3c14')); c.set_source(g); c.fill_preserve()
        c.set_source_rgba(*hx('e0a13a')); c.set_line_width(8); c.stroke()
        disc(c,x+side*w*.86,1040,14,hx('ffd66b'))
    halo(c,540,900,250+420*o,'fff6cc',.55*o)
    r=random.Random(31)
    for j in range(22):
        u=(t*.4+r.random())%1; an=r.random()*TAU
        bill(c,540+math.cos(an)*u*700,950+math.sin(an)*u*800,an+t*2,.15+u*.9,j,math.cos(t*4+j),o)
    figure(c,540,1700-90*t/d,1.0-.06*t/d,walk(t*.7),side=1)
def bg4(c):
    vgrad(c,[(0,'031a1c'),(.55,'0e4a3c'),(.82,'c98a2e'),(1,'140c06')]); stars(c,170,800,7); halo(c,540,820,800,'ffd36b',.6)
    ridge(c,1560,30,'241205',21)
def fg4(c,t,d):
    g=min(1,.18+t/(d*.82))
    c.set_line_cap(cairo.LINE_CAP_ROUND); leaves=[]
    def branch(x,y,an,l,w,lv,born):
        k=min(1,max(0,(g-born)/.16))
        if k<=0: return
        x2=x+math.cos(an)*l*k; y2=y+math.sin(an)*l*k+0
        sway=math.sin(t*1.5+lv+x*.01)*3*lv; x2+=sway
        c.set_source_rgba(*hx('2a1305')); c.set_line_width(w); c.move_to(x,y); c.line_to(x2,y2); c.stroke()
        c.set_source_rgba(*hx('e9a63a',.8)); c.set_line_width(max(2,w*.18)); c.move_to(x-w*.3,y); c.line_to(x2-w*.2,y2); c.stroke()
        if lv>=4: leaves.append((x2,y2,k,born)); return
        for da,m in((-.55,.78),(.5,.74),(.02 if lv%2 else -.08,.62)):
            branch(x2,y2,an+da,l*m,w*.62,lv+1,born+.13)
    branch(540,1560,-math.pi/2,300,62,0,0)
    for i,(x,y,k,b) in enumerate(leaves):
        if (i*7)%3==0: coin(c,x,y,40*k,math.cos(t*2+i))
        else: coin(c,x+((i*37)%50-25),y+((i*53)%50-25),26*k,math.cos(t*1.6+i*.7))
    r=random.Random(44)
    for j in range(14):
        u=(t*.5+r.random())%1
        if g>.7: coin(c,r.uniform(200,880),700+u*900,18,math.cos(t*6+j))
    figure(c,250,1620,.62,arms(.2,t))
def bg5(c):
    vgrad(c,[(0,'1a1147'),(.35,'7a3f8c'),(.6,'f07a5a'),(.72,'ffc46b'),(1,'2a1030')]); stars(c,120,500,9)
    halo(c,540,1180,760,'fff0bd',.95); disc(c,540,1180,190,hx('fff2c4'))
    ridge(c,1330,90,'9c4a6a',31); ridge(c,1450,80,'5d2752',32); ridge(c,1590,60,'2c1032',33)
    c.move_to(230,1920); c.curve_to(300,1540,780,1540,850,1920); c.close_path(); c.set_source_rgba(*hx('10060f')); c.fill()
def lotus(c,x,y,s,t):
    c.save(); c.translate(x,y); c.scale(s,s); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for col,dy,dx in(('ffc86a',-7,-4),('150912',0,0)):
        c.save(); c.translate(dx,dy); c.set_source_rgba(*hx(col))
        seg(c,[(0,-75),(-120,-20),(-175,-12)],66,38); seg(c,[(-175,-12),(-60,15),(50,-5)],44,26)
        seg(c,[(0,-75),(120,-20),(175,-12)],66,38); seg(c,[(175,-12),(60,15),(-50,-5)],44,26)
        c.move_to(-68,-250); c.curve_to(-60,-290,60,-290,68,-250); c.curve_to(45,-170,40,-120,55,-50); c.line_to(-55,-50); c.curve_to(-40,-120,-45,-170,-68,-250); c.fill()
        for q in(-1,1): seg(c,[(q*62,-248),(q*100,-165)],34,24); seg(c,[(q*100,-165),(q*150,-55)],24,15)
        seg(c,[(0,-270),(0,-305)],28,26); disc_c(c,0,-335,40); c.restore()
    c.restore()
def fg5(c,t,d):
    br=1+.012*math.sin(t*2.4)
    for k in range(5):
        u=(t*.35+k/5)%1; c.new_sub_path(); c.arc(540,1420,100+650*u,0,TAU); c.set_source_rgba(1,.93,.7,.55*(1-u)); c.set_line_width(4+6*(1-u)); c.stroke()
    lotus(c,540,1660,1.15*br,t)
    r=random.Random(55)
    for j in range(18):
        u=(t*.13+r.random())%1; bill(c,r.uniform(60,1020)+50*math.sin(t+j),-60+u*1500,math.sin(t+j),r.uniform(.25,.55),j,math.cos(t*2+j),.9)
def bg6(c):
    vgrad(c,[(0,'ff9a2e'),(.45,'ffcf5e'),(.75,'c2452f'),(1,'220a14')]); halo(c,540,900,850,'ffffe0',.9)
    city(c,1620,'7c2a2a',41,80,330); ridge(c,1650,20,'2a0c10',42)
    c.move_to(150,1920); c.line_to(360,1560); c.line_to(540,1500); c.line_to(730,1570); c.line_to(940,1920); c.close_path(); c.set_source_rgba(*hx('16070b')); c.fill()
def pill(c,y,text,col,sc):
    c.save(); c.translate(540,y); c.scale(sc,sc); r=66; w=380
    c.new_sub_path(); c.arc(w-r,0,r,-math.pi/2,math.pi/2); c.arc(-w+r,0,r,math.pi/2,1.5*math.pi); c.close_path()
    c.set_source_rgba(*hx(col)); c.fill_preserve(); c.set_source_rgba(1,1,1,1); c.set_line_width(7); c.stroke()
    c.select_font_face(FONT,0,1); c.set_font_size(58); e=c.text_extents(text); c.move_to(-e[4]/2,21); c.show_text(text); c.restore()
def back(x): x=min(1,max(0,x)); x-=1; return 1+2.7*x**3+1.7*x**2
def fg6(c,t,d):
    rain(c,t,46,61,.2,.3,1.0)
    figure(c,540,1520+10*math.sin(t*6),1.12,arms(1,t))
    for k,(y,tx,col,at) in enumerate(((600,'SHARE TO CLAIM IT','d92b20',.2),(770,'FOLLOW FOR MORE','1f8a3b',1.5))):
        a=back((t-at)/.4)
        if t>at: pill(c,y,tx,col,a*(1+.035*math.sin(t*7+k*3)))
SCENES=[(bg0,fg0),(bg1,fg1),(bg2,fg2),(bg3,fg3),(bg4,fg4),(bg5,fg5),(bg6,fg6)]
# clauses: *word red, ^word green/gold
SCRIPT=[["*Stop scrolling.","^Money is looking for you."],
 ["Say it with me.","I am a ^magnet for ^money."],
 ["Every step I take","brings me a new ^opportunity."],
 ["Doors are ^opening for me,","even the ones I *can't see yet."],
 ["What I focus on, ^grows.","And I focus on ^abundance."],
 ["I am calm.","I am focused.","I am ready to ^receive."],
 ["*Share this to claim it.","Then ^follow for more."]]
def clean(s): return s.replace('*','').replace('^','')
def audio_plan():
    k=Kokoro(os.environ.get('KOKORO_MODEL','kokoro-v1.0.int8.onnx'),os.environ.get('KOKORO_VOICES','voices-v1.0.bin'))
    plan=[]
    for si,sc in enumerate(SCRIPT):
        at=.12 if si==0 else .25; cl=[]
        for s in sc:
            v=k.create(clean(s),voice='am_michael',speed=.92,lang='en-us')[0]
            nz=np.where(np.abs(v)>.012)[0]; v=v[max(0,nz[0]-300):nz[-1]+1200]
            cl.append((at,v,s)); at+=len(v)/SR+.16
        plan.append([at+.3,cl])
    tot=sum(p[0] for p in plan)
    for p in plan: p[0]=math.ceil((p[0]+max(0,31.5-tot)/len(plan))*F)/F
    return plan
def music(total):
    n=int(total*SR); m=np.zeros(n); drums=np.zeros(n); bpm=100; beat=60/bpm; bar=4*beat
    rng=np.random.default_rng(4)
    T=lambda d: np.arange(int(d*SR))/SR
    def add(buf,at,sig):
        i=int(at*SR); e=min(n,i+len(sig))
        if e>i: buf[i:e]+=sig[:e-i]
    note=lambda k: 440*2**((k-69)/12)
    chords=[(57,60,64),(53,57,60),(48,55,64),(55,59,62)]
    hook=[(0,76),(.75,79),(1.5,81),(2,79),(2.75,76),(3.5,74)]
    hook2=[(0,72),(.75,76),(1.5,79),(2,76),(3,74),(3.5,72)]
    u=T(.35); kick=np.sin(TAU*(48*u+4*(1-np.exp(-u*28))))*np.exp(-u*11)
    u=T(.22); snap=np.diff(rng.standard_normal(len(u)+1))*np.exp(-u*24)*.45+np.sin(TAU*190*u)*np.exp(-u*30)*.25
    u=T(.05); hat=np.diff(np.diff(rng.standard_normal(len(u)+2)))*np.exp(-u*110)*.1
    for b in range(int(total/bar)+1):
        t0=b*bar; ch=chords[b%4]
        u=T(bar); env=np.minimum(1,u*5)*np.minimum(1,(bar-u)*5)
        add(m,t0,sum(np.sin(TAU*note(k)*u)+.4*np.sin(TAU*note(k)*1.004*u*2) for k in ch)*env*.035)
        for pos,k in(hook if b%2==0 else hook2):
            v=T(.9); f=note(k)
            add(m,t0+pos*beat,(np.sin(TAU*f*v+1.6*np.exp(-v*9)*np.sin(TAU*f*2*v)))*np.exp(-v*5.5)*np.minimum(1,v*300)*.16)
        for pos,dur in((0,1.4),(1.75,.7),(2.5,1.4)):
            v=T(dur*beat); f=note(ch[0]-24)
            add(m,t0+pos*beat,(np.sin(TAU*f*v)+.25*np.sin(TAU*2*f*v))*np.minimum(1,v*100)*np.clip((dur*beat-v)*20,0,1)*.24)
        if b>0 or True:
            for pos in(0,1.75,2.5): add(drums,t0+pos*beat,kick*.55)
            for pos in(1,3): add(drums,t0+pos*beat,snap)
            for j in range(8): add(drums,t0+j*beat/2+(.03 if j%2 else 0),hat*(1 if j%2 else .6))
    m=m+drums
    d=int(beat*.75*SR); e=m.copy(); e[d:]+=m[:-d]*.18
    return e/np.abs(e).max()*np.clip((total-np.arange(n)/SR)/1.2,0,1)
def audio(plan):
    total=sum(p[0] for p in plan); n=int(total*SR); vo=np.zeros(n); fx=np.zeros(n); at=0
    rng=np.random.default_rng(9)
    def add(buf,when,s):
        i=max(0,int(when*SR)); e=min(n,i+len(s))
        if e>i: buf[i:e]+=s[:e-i]
    for si,(d,cl) in enumerate(plan):
        for a,v,_ in cl: add(vo,at+a,v)
        if si:
            u=np.arange(int(.55*SR))/SR; w=np.convolve(rng.standard_normal(len(u)),np.ones(10)/10,'same')*np.exp(-((u-.4)/.11)**2)*.35; add(fx,at-.4,w)
        u=np.arange(int(1.1*SR))/SR; add(fx,at,np.sin(TAU*(44*u+3*(1-np.exp(-u*14))))*np.exp(-u*3.5)*(.55 if si in(0,6) else .25))
        for a,v,s in cl:
            if '^' in s:
                u=np.arange(int(.7*SR))/SR; add(fx,at+a+len(v)/SR*.7,(np.sin(TAU*1760*u)+.6*np.sin(TAU*2637*u))*np.exp(-u*8)*.05)
        at+=d
    env=np.convolve((np.abs(vo)>.02).astype(float),np.ones(SR//4)/(SR//4),'same')
    mix=vo/np.abs(vo).max()*.9+music(total)*(.55-.33*np.clip(env*3,0,1))+fx
    sf.write('a.wav',np.tanh(mix*1.1)*.92,SR)
# ---------- captions ----------
def chunks(plan_scene):
    out=[]
    for a,v,s in plan_scene[1]:
        ws=s.split(); dur=len(v)/SR-.05
        wts=[len(clean(w))+2+(3 if w[-1] in '.,' else 0) for w in ws]; tot=sum(wts); acc=0; items=[]
        for w,wt in zip(ws,wts):
            col='ff453a' if w[0]=='*' else '4cff6a' if w[0]=='^' else None
            items.append((clean(w).upper().rstrip('.,'),col,a+dur*acc/tot)); acc+=wt
        # at most 3 words on screen
        while items:
            k=3 if len(items) not in(2,4) else 2
            out.append(items[:k]); items=items[k:]
    return out
def caption(c,ch,t):
    cur=None
    for g in ch:
        if t>=g[0][2]-.02: cur=g
    if not cur: return
    c.select_font_face(FONT,0,1); size=112
    while True:
        c.set_font_size(size); sp=size*.28; ws=[c.text_extents(w)[4] for w,_,_ in cur]; tot=sum(ws)+sp*(len(cur)-1)
        if tot<=940 or size<=60: break
        size-=4
    pop=back((t-cur[0][2]+.02)/.16)
    c.save(); c.translate(540,390); c.scale(.75+.25*pop,.75+.25*pop); x=-tot/2
    active=max([i for i,(_,_,a) in enumerate(cur) if t>=a-.02] or [0])
    for i,((w,col,a),ww) in enumerate(zip(cur,ws)):
        on=t>=a-.02; lift=-10*max(0,1-(t-a)/.14) if on else 0
        c.move_to(x,lift); c.text_path(w); c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_source_rgba(.05,.02,.05,.95 if on else .35); c.set_line_width(size*.2); c.stroke_preserve()
        fill=hx(col) if col else hx('ffe14d') if i==active else (1,1,1,1)
        c.set_source_rgba(fill[0],fill[1],fill[2],1 if on else .28); c.fill()
        x+=ww+sp
    c.restore()
def brand(c):
    c.select_font_face(FONT,0,1); c.set_font_size(38); s='W E A L T H Y   V I B E S'; e=c.text_extents(s)
    c.move_to(540-e[4]/2,190); c.text_path(s); c.set_source_rgba(0,0,0,.5); c.set_line_width(7); c.stroke_preserve(); c.set_source_rgba(1,.9,.6,.95); c.fill()
# ---------- composite ----------
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
V=np.clip(1-.42*np.clip(((xx-540)/760)**2+((yy-960)/1150)**2-.25,0,1),0,1); V=cv2.merge([(V*255).astype(np.uint8)]*3); del yy,xx
BG=[]
for b,_ in SCENES:
    a,s,c=new(); b(c); s.flush(); BG.append(a)
def motes(c,t,seed):
    r=random.Random(seed)
    for j in range(34):
        u=(t*r.uniform(.05,.14)+r.random())%1; x=r.uniform(0,W)+20*math.sin(t+j); y=H*(1-u); rad=r.uniform(3,9)
        a=math.sin(u*math.pi); disc(c,x,y,rad*2.4,(1,.8,.4,.12*a)); disc(c,x,y,rad*.7,(1,.95,.7,.75*a))
def render(plan,CH,i,t):
    d=plan[i][0]
    z=1.02+.07*t/d
    M=cv2.getRotationMatrix2D((540,1100),0,z)
    art=cv2.warpAffine(BG[i],M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    s=wrap(art); c=cairo.Context(s); s.mark_dirty()
    punch=max(0,1-t/.3)**2
    c.save(); c.translate(540,1100); c.scale(z+.012+.12*punch,z+.012+.12*punch); c.translate(-540,-1100)
    if punch>0 or (i==0 and t<.5): c.translate(9*math.sin(t*90)*punch,7*math.cos(t*75)*punch)
    SCENES[i][1](c,t,d); c.restore()
    motes(c,t,i+100); s.flush()
    rgb=cv2.cvtColor(art,cv2.COLOR_BGRA2BGR); rgb=cv2.multiply(rgb,V,scale=1/255)
    out=cv2.cvtColor(rgb,cv2.COLOR_BGR2BGRA)
    s=wrap(out); c=cairo.Context(s)
    brand(c); caption(c,CH[i],t)
    # progress bar
    done=(sum(p[0] for p in plan[:i])+t)/sum(p[0] for p in plan)
    c.rectangle(0,0,W*done,12); c.set_source_rgba(1,.84,.3,1); c.fill()
    s.flush()
    res=cv2.cvtColor(out,cv2.COLOR_BGRA2RGB)
    if i and t<.2:
        res=cv2.addWeighted(res,1,np.full_like(res,(255,240,205)),.8*(1-t/.2),0)
    return res
if __name__=='__main__':
    plan=audio_plan(); CH=[chunks(p) for p in plan]; print([p[0] for p in plan],sum(p[0] for p in plan))
    if sys.argv[1]=='still':
        shots=[cv2.resize(render(plan,CH,i,plan[i][0]*.7),(360,640),interpolation=cv2.INTER_AREA) for i in range(7)]+[cv2.resize(render(plan,CH,0,.6),(360,640))]
        sheet=np.vstack([np.hstack(shots[:4]),np.hstack(shots[4:])]); cv2.imwrite('sheet.jpg',cv2.cvtColor(sheet,cv2.COLOR_RGB2BGR))
    else:
        audio(plan)
        p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-i','a.wav','-c:v','libx264','-preset','veryfast','-crf','21','-maxrate','7M','-bufsize','14M','-pix_fmt','yuv420p','-af','loudnorm=I=-14:TP=-1.5','-ar','48000','-c:a','aac','-b:a','160k','-movflags','+faststart','-shortest','tmp.mp4'],stdin=subprocess.PIPE)
        first=render(plan,CH,0,0)
        for i,(d,_) in enumerate(plan):
            for n in range(round(d*F)):
                fr=render(plan,CH,i,n/F); left=d-n/F
                if i==6 and left<.3: fr=cv2.addWeighted(fr,left/.3,first,1-left/.3,0)
                p.stdin.write(fr.tobytes())
        p.stdin.close(); assert p.wait()==0
        import os; os.replace('tmp.mp4','Wealthy Vibes v4.mp4'); print('done')
