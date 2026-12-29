import math, random, subprocess, sys, os, numpy as np, cv2, cairocffi as cairo
import v4 as b
from v4 import hx,vgrad,disc,halo,stars,city,ridge,figure,stand,arms,walk,bill,rain,coin,W,H
def rr(c,x,y,w,h,r):
    c.new_sub_path()
    for cx,cy,a in((x+w-r,y+r,-1),(x+w-r,y+h-r,0),(x+r,y+h-r,1),(x+r,y+r,2)): c.arc(cx,cy,r,a*math.pi/2,(a+1)*math.pi/2)
    c.close_path()
def fill(c,col,a=1): c.set_source_rgba(*hx(col,a)); c.fill()
def poly(c,pts,col,a=1):
    c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path(); fill(c,col,a)
def palm(c,x,y,h,s=1):
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*hx('160a14')); c.set_line_width(22*s)
    c.move_to(x,y); c.curve_to(x+10*s,y-h*.4,x+40*s,y-h*.7,x+30*s,y-h); c.stroke()
    for dx,dy in((-170,40),(-120,-60),(-20,-100),(100,-70),(160,30),(-60,80),(80,90)):
        tx,ty=x+30*s,y-h
        c.move_to(tx,ty); c.curve_to(tx+dx*s*.4,ty+(dy-60)*s*.6,tx+dx*s*.8,ty+(dy-50)*s*.7,tx+dx*s,ty+dy*s)
        c.curve_to(tx+dx*s*.7,ty+(dy-10)*s*.6,tx+dx*s*.3,ty+(dy)*s*.3,tx,ty); c.fill()
# mansion with pool
def bgM(c):
    vgrad(c,[(0,'0d1038'),(.35,'53307a'),(.55,'ef7d5c'),(.66,'ffc978'),(1,'1a0e1c')]); stars(c,120,520,12)
    halo(c,540,1150,800,'ffd08a',.6)
    for x,y,w,h in((200,880,680,200),(120,1080,840,240)):
        c.rectangle(x,y,w,h); fill(c,'241428'); c.rectangle(x-30,y-24,w+60,28); fill(c,'f4e6d0')
        for i in range(int(w//135)):
            wx=x+28+i*135
            g=cairo.LinearGradient(0,y+36,0,y+h); g.add_color_stop_rgba(0,*hx('fff3c0')); g.add_color_stop_rgba(1,*hx('ffad3b'))
            c.rectangle(wx,y+36,105,h-58); c.set_source(g); c.fill()
            c.rectangle(wx+50,y+36,6,h-58); fill(c,'241428')
    c.rectangle(0,1320,W,600); fill(c,'1b0f1c'); poly(c,[(150,1380),(930,1380),(1040,1800),(40,1800)],'0f7fa8')
    poly(c,[(175,1395),(905,1395),(990,1760),(90,1760)],'25b4d0')
    for i in range(int(820//135)):
        poly(c,[(160+i*135,1400),(245+i*135,1400),(250+i*137,1600),(150+i*137,1600)],'ffd27a',.28)
    palm(c,80,1420,620); palm(c,990,1400,520,.9)
def fgM(c,t,d):
    r=random.Random(3); c.set_line_width(4)
    for j in range(40):
        x=r.uniform(170,910); y=r.uniform(1420,1760); c.set_source_rgba(1,1,1,.15+.35*max(0,math.sin(t*3+j)))
        c.move_to(x,y); c.line_to(x+r.uniform(30,90),y); c.stroke()
    rain(c,t,22,71,.14,.3,.7)
    figure(c,540,1880,.8,arms(.55,t))
# sports car
def bgC(c):
    vgrad(c,[(0,'12062b'),(.45,'7a1f5c'),(.66,'ff6a45'),(.72,'ffb45a'),(1,'0c0610')]); halo(c,540,1150,700,'ffd27a',.8); disc(c,540,1150,230,hx('ffe29a'))
    city(c,1330,'2a1038',52,90,360,.25)
    c.rectangle(0,1330,W,590); fill(c,'130a16')
    for x in(-500,0,500,1000): poly(c,[(540+(x-540)*.08,1335),(560+(x-540)*.08,1335),(x+90,1920),(x,1920)],'ffc45a',.35)
    palm(c,60,1340,520,.8); palm(c,1030,1340,430,.7)
def wheel(c,x,y,t):
    disc(c,x,y,112,hx('0a0608')); disc(c,x,y,72,hx('d9dde6'))
    c.set_source_rgba(*hx('4a4f5c')); c.set_line_width(14)
    for k in range(5):
        a=t*7+k*math.tau/5; c.move_to(x,y); c.line_to(x+68*math.cos(a),y+68*math.sin(a)); c.stroke()
    disc(c,x,y,20,hx('ffcf5e'))
def car(c,x,t):
    c.save(); c.translate(x,1560)
    c.save(); c.scale(1,.14); disc(c,0,900,520,(0,0,0,.6)); c.restore()
    c.move_to(-500,40); c.curve_to(-505,-50,-430,-80,-330,-100); c.curve_to(-200,-125,-150,-235,30,-240)
    c.curve_to(170,-240,230,-160,310,-110); c.curve_to(420,-95,505,-55,505,40); c.curve_to(505,80,470,90,440,90); c.line_to(-460,90); c.curve_to(-495,88,-500,70,-500,40); c.close_path()
    g=cairo.LinearGradient(0,-240,0,90); g.add_color_stop_rgba(0,*hx('ff5a4a')); g.add_color_stop_rgba(.5,*hx('d5121f')); g.add_color_stop_rgba(1,*hx('5a0610'))
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*hx('ffd9a0')); c.set_line_width(6); c.stroke()
    poly(c,[(-190,-115),(-90,-205),(25,-212),(25,-112)],'1b2440'); poly(c,[(55,-212),(140,-200),(240,-112),(55,-112)],'1b2440')
    c.set_source_rgba(1,1,1,.55); c.set_line_width(5); c.move_to(-440,-45); c.curve_to(-150,-80,200,-70,460,-35); c.stroke()
    poly(c,[(440,-40),(500,-20),(498,6),(450,-2)],'fff6c8'); poly(c,[(-500,-20),(-455,-30),(-458,5),(-500,10)],'ff9a3a')
    for wx in(-300,305): wheel(c,wx,90,t)
    halo(c,500,-15,190,'fff3c0',.9); c.restore()
def fgC(c,t,d):
    k=min(1,t/1.1); car(c,-560+1100*(1-(1-k)**3)+8*math.sin(t*2),t if k<1 else 0); rain(c,t,26,72,.18,.3,.75)
# private jet
def cloud(c,x,y,s,col,a):
    for dx,dy,r in((-120,10,60),(-50,-25,85),(40,-10,75),(120,14,55),(0,25,90)): disc(c,x+dx*s,y+dy*s,r*s,hx(col,a))
def bgJ(c):
    vgrad(c,[(0,'0b2a63'),(.4,'3f74b8'),(.65,'ffb27a'),(.78,'ffdf9e'),(1,'2a1830')]); halo(c,880,1250,700,'fff0c0',.9); disc(c,880,1250,130,hx('fff6d8'))
    c.rectangle(0,1500,W,420); fill(c,'241a2e'); c.rectangle(0,1500,W,10); fill(c,'ffd27a')
def jet(c,x,y,ang):
    c.save(); c.translate(x,y); c.rotate(ang)
    poly(c,[(-40,0),(-230,190),(-150,195),(130,10)],'b9c4d6')
    poly(c,[(-330,-20),(-450,-190),(-380,-190),(-230,-40)],'d9a441')
    c.move_to(440,5); c.curve_to(400,-75,250,-65,100,-65); c.line_to(-330,-45); c.line_to(-430,-10); c.curve_to(-300,45,0,62,250,55); c.curve_to(370,48,430,30,440,5); c.close_path()
    g=cairo.LinearGradient(0,-70,0,60); g.add_color_stop_rgba(0,*hx('ffffff')); g.add_color_stop_rgba(1,*hx('9aa8c0')); c.set_source(g); c.fill()
    c.rectangle(-320,8,690,12); fill(c,'d9a441')
    for i in range(8): disc(c,-150+i*55,-22,13,hx('2a3a5c'))
    poly(c,[(330,-45),(385,-28),(390,-12),(330,-18)],'2a3a5c')
    rr(c,-300,-38,150,52,26); fill(c,'c3cddd'); poly(c,[(0,20),(-190,250),(-105,252),(170,25)],'e3e9f2')
    c.restore()
def fgJ(c,t,d):
    for i,(y,s,sp) in enumerate(((760,1.0,25),(1150,1.5,45),(1380,1.2,70))):
        cloud(c,(i*430+t*sp)%1500-200,y,s,'fff1e4',.55)
    k=t/d; jet(c,180+720*k,1130-380*k,-.22); rain(c,t,16,73,.12,.25,.6)
    figure(c,240,1780,.62,arms(.8,t))
# yacht
def bgY(c):
    vgrad(c,[(0,'170b3d'),(.4,'8a2f78'),(.62,'ff8a55'),(.66,'ffd37a'),(1,'ffd37a')]); stars(c,90,420,14); halo(c,540,1240,800,'ffe6a0',.85); disc(c,540,1240,210,hx('fff0b8'))
    g=cairo.LinearGradient(0,1270,0,1920); g.add_color_stop_rgba(0,*hx('c85a6a')); g.add_color_stop_rgba(.3,*hx('45307a')); g.add_color_stop_rgba(1,*hx('0a0c2a'))
    c.rectangle(0,1270,W,650); c.set_source(g); c.fill()
def fgY(c,t,d):
    r=random.Random(8); c.set_line_width(5)
    for j in range(70):
        y=r.uniform(1290,1880); sp=(1920-y)*.12; x=540+r.uniform(-300,300)*(y-1200)/300
        c.set_source_rgba(1,.86,.5,.2+.4*max(0,math.sin(t*3+j))); c.move_to(x-sp*.2,y); c.line_to(x+sp*.2+25,y); c.stroke()
    c.save(); c.translate(520+40*t/d,1500+9*math.sin(t*2)); c.rotate(.012*math.sin(t*1.6))
    c.move_to(-430,-40); c.line_to(470,-60); c.curve_to(420,40,330,110,260,120); c.line_to(-340,120); c.curve_to(-390,100,-420,30,-430,-40); fill(c,'f7f3ee')
    poly(c,[(-420,20),(440,0),(415,35),(-400,55)],'d9a441')
    poly(c,[(-300,-45),(-260,-160),(150,-165),(270,-52)],'ffffff'); poly(c,[(-190,-160),(-150,-250),(40,-252),(110,-163)],'e8e4f0')
    for x in range(-240,140,75): rr(c,x,-130,52,40,10); fill(c,'ffbf4a')
    for x in range(-260,240,70): disc(c,x,65,14,hx('26305a'))
    figure(c,340,-58,.34,arms(.6,t)); c.restore()
    rain(c,t,20,74,.13,.3,.65)
def bgH(c): b.bg0(c)
def fgH(c,t,d):
    b.fg0(c,t,d); rain(c,t,26,75,.28,.3,.8)
def fgNY(c,t,d):
    fgM(c,t,d)
    for k,(x,y,col,at) in enumerate(((250,720,'ffd27a',-.35),(830,640,'ff6a9a',.25),(540,850,'8fe0ff',.8))):
        u=((t-at)%1.9)/1.5
        if u<1:
            c.set_line_width(9*(1-u)+2); c.set_line_cap(cairo.LINE_CAP_ROUND)
            for j in range(22):
                a=j*math.tau/22+k; r=40+270*(1-(1-u)**3); dy=110*u*u
                c.set_source_rgba(*hx(col,1-u*u)); c.move_to(x+r*.65*math.cos(a),y+r*.65*math.sin(a)+dy); c.line_to(x+r*math.cos(a),y+r*math.sin(a)+dy); c.stroke()
import json
SC={'newyear':(bgM,fgNY),'city':(bgH,fgH),'magnet':(b.bg1,b.fg1),'stairs':(b.bg2,b.fg2),'door':(b.bg3,b.fg3),'tree':(b.bg4,b.fg4),'meditate':(b.bg5,b.fg5),
    'mansion':(bgM,fgM),'car':(bgC,fgC),'jet':(bgJ,fgJ),'yacht':(bgY,fgY),'cta':(b.bg6,b.fg6)}
# optional "topic": a label on screen from frame 1 during the opening two scenes
def with_topic(render):
    def r(plan,CH,i,t):
        res=render(plan,CH,i,t)
        if i<2 and CFG.get('topic'):
            a=np.dstack([res[:,:,::-1],np.full(res.shape[:2],255,np.uint8)]).copy(); s=b.wrap(a); c=cairo.Context(s)
            c.select_font_face(b.FONT,0,1); c.set_font_size(62); e=c.text_extents(CFG['topic'])
            rr(c,540-e[4]/2-36,612,e[4]+72,104,52); fill(c,'ffd27a')
            c.move_to(540-e[4]/2,688); c.set_source_rgba(*hx('1a0e1c')); c.show_text(CFG['topic']); s.flush()
            res=cv2.cvtColor(a,cv2.COLOR_BGRA2RGB)
        return res
    return r
b.render=with_topic(b.render)
# usage: python v5.py still|full script.json out.mp4
CFG=json.load(open(sys.argv[2])); OUT=sys.argv[3]
assert len(CFG['lines'])==7 and len(CFG['scenes'])==7 and CFG['scenes'][-1]=='cta'
b.SCENES=[SC[k] for k in CFG['scenes']]; b.SCRIPT=CFG['lines']
b.BG=[]
for bgf,_ in b.SCENES:
    a,s,c=b.new(); bgf(c); s.flush(); b.BG.append(a)
plan=b.audio_plan(); CH=[b.chunks(p) for p in plan]; print(round(sum(p[0] for p in plan),1))
if sys.argv[1]=='still':
    sh=[cv2.resize(b.render(plan,CH,i,plan[i][0]*.72),(360,640),interpolation=cv2.INTER_AREA) for i in range(7)]
    sh.append(np.zeros_like(sh[0]))
    cv2.imwrite('sheet5.jpg',cv2.cvtColor(np.vstack([np.hstack(sh[:4]),np.hstack(sh[4:])]),cv2.COLOR_RGB2BGR))
else:
    b.audio(plan)
    p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-i','a.wav','-c:v','libx264','-preset','veryfast','-crf','21','-maxrate','4M','-bufsize','8M','-pix_fmt','yuv420p','-af','loudnorm=I=-14:TP=-1.5','-ar','48000','-c:a','aac','-b:a','160k','-movflags','+faststart','-shortest','tmp5.mp4'],stdin=subprocess.PIPE)
    first=b.render(plan,CH,0,0)
    for i,(d,_) in enumerate(plan):
        for n in range(round(d*30)):
            fr=b.render(plan,CH,i,n/30); left=d-n/30
            if i==6 and left<.3: fr=cv2.addWeighted(fr,left/.3,first,1-left/.3,0)
            p.stdin.write(fr.tobytes())
    p.stdin.close(); assert p.wait()==0
    os.replace('tmp5.mp4',OUT); print('done')
