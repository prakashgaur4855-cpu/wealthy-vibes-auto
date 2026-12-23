import cairocffi as cairo, math, subprocess, sys, json, wave, array
from PIL import Image, ImageDraw, ImageFont, features
W,H,F=1080,1920,30
FB='/usr/share/fonts/truetype/freefont/FreeSansBold.ttf'
def rgb(c,h,a=1): c.set_source_rgba(int(h[0:2],16)/255,int(h[2:4],16)/255,int(h[4:],16)/255,a)
def circ(c,x,y,r,col): rgb(c,col); c.arc(x,y,r,0,7); c.fill()
def rr(c,x,y,w,h,r,col):
    rgb(c,col); c.new_sub_path()
    for cx,cy,a in((x+w-r,y+r,-1),(x+w-r,y+h-r,0),(x+r,y+h-r,1),(x+r,y+r,2)): c.arc(cx,cy,r,a*math.pi/2,(a+1)*math.pi/2)
    c.close_path(); c.fill()
def line(c,pts,col,w):
    rgb(c,col); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.stroke()
def arjun(c,x,y,mood,hand):
    line(c,[(x-55,y+250),(x-70,y+470)],'26324A',58); line(c,[(x+55,y+250),(x+70,y+470)],'26324A',58)
    rr(c,x-120,y-20,240,300,80,'F2A93B')
    line(c,[(x-105,y+40),(x-185,y+150),(x-95,y+190)],'F2A93B',52)
    line(c,[(x+105,y+40),hand],'F2A93B',52); circ(c,*hand,32,'C98A5E'); circ(c,x-95,y+190,32,'C98A5E')
    circ(c,x,y-160,140,'C98A5E')
    rgb(c,'1E1712'); c.arc(x,y-175,142,math.pi*0.98,math.pi*2.02); c.curve_to(x+60,y-215,x-50,y-240,x-139,y-165); c.fill()
    for s in(-1,1):
        circ(c,x+s*48,y-160,15,'1E1712')
        line(c,[(x+s*25,y-205-(15 if mood<0 else 0)),(x+s*75,y-205+(8 if mood<0 else 0))],'1E1712',10)
    rgb(c,'5A2A1E'); c.set_line_width(12)
    if mood>0: c.arc(x,y-125,50,0.35,math.pi-0.35)
    else: c.arc(x,y-55,45,math.pi+0.5,2*math.pi-0.5)
    c.stroke()
def note(c,x,y,a):
    c.save(); c.translate(x,y); c.rotate(a); rr(c,-80,-42,160,84,10,'5FBF77'); circ(c,0,0,27,'D9F2DD'); c.restore()
DUR=[4,8,10,8]
PAL=[('14213D','0A1022'),('5B2333','2A0F1A'),('0F5E5A','072E2C'),('F28C28','7A2E5C'),('2D1B69','120A2E'),('1F4E79','0B2038'),('6A3B12','2B1707'),('245C36','0E2A18')]
ALL=json.load(open('scripts.json',encoding='utf-8'))
N=int(sys.argv[2])
S=[(DUR[i],*PAL[(N*3+i*(1+N%3))%len(PAL)],ALL[N][i]) for i in range(4)]
assert features.check('raqm'),'Hindi shaping (raqm) missing'
def text(s,size,col):
    im=Image.new('RGBA',(W,360)); d=ImageDraw.Draw(im); f=ImageFont.truetype(FB,size)
    while size>40 and d.multiline_textbbox((0,0),s,font=f,spacing=28,stroke_width=5)[2]>1000:
        size-=2; f=ImageFont.truetype(FB,size)
    d.multiline_text((W/2,180),s,font=f,fill=col,anchor='mm',align='center',spacing=28,stroke_width=5,stroke_fill=(0,0,0,210))
    b=im.tobytes('raw','BGRa'); return cairo.ImageSurface(cairo.FORMAT_ARGB32,W,360,bytearray(b)),im
caps=[text(s[3],70,'white')[0] for s in S]
brand=text('WEALTHY VIBES',50,'#FFD666')[0]
follow=text('Follow करें Wealthy Vibes',68,'#FFD666')[0]
def paste(c,s,y,a): c.set_source_surface(s,0,y); c.paint_with_alpha(max(0,min(1,a)))
def frame(i,t):
    d,c1,c2,_=S[i]; p=t/d
    s=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); c=cairo.Context(s)
    g=cairo.LinearGradient(0,0,0,H)
    for k,h in((0,c1),(1,c2)): g.add_color_stop_rgb(k,*(int(h[j:j+2],16)/255 for j in(0,2,4)))
    c.set_source(g); c.paint()
    if i==3:
        sy=1250-420*min(1,t/6)
        for r,a in((420,.12),(340,.18),(260,1)): rgb(c,'FFD666',a); c.arc(540,sy,r,0,7); c.fill()
    rr(c,-50,1600,1180,400,40,'10141C')
    b=8*math.sin(t*3)
    if i==0:
        arjun(c,540,1130+b,-1,(720,1150))
        rr(c,660,1130,200,140,20,'6B4226'); rr(c,682,1105,156,42,10,'2B1A10'); circ(c,825,1200,18,'D9A441')
        for k in range(3):
            y=900-((t*60+k*80)%240); rgb(c,'FFFFFF',.5); c.set_line_width(6); c.arc(760+k*45,y,9,0,7); c.stroke()
    elif i==1:
        arjun(c,540,1130+b,-1,(770,990))
        for k in range(14):
            u=(t*0.45+k/14)%1
            note(c,770+math.sin(k*2.3)*360*u,990-250*math.sin(u*3.14)+700*u*u,u*7+k)
    elif i==2:
        drop=(t%1.6)/1.6
        arjun(c,330,1130+b,1,(610,960))
        rr(c,560,1120,260,200,100,'F27C9B'); circ(c,815,1200,55,'F27C9B'); circ(c,832,1192,9,'4A1525')
        for lx in(610,750): rr(c,lx,1290,40,60,12,'F27C9B')
        rr(c,650,1118,80,16,8,'4A1525')
        if drop<.75: circ(c,690,930+drop*250,38,'FFD666'); circ(c,690,930+drop*250,24,'E8A72E')
        h=90+430*p
        rr(c,860,1450,170,160,20,'B5562F'); line(c,[(945,1450),(945,1450-h)],'7ED957',20)
        for k in range(int(p*6)+1):
            y=1450-h*(k+1)/7-40; sd=-1 if k%2 else 1
            c.save(); c.translate(945+sd*48,y); c.rotate(-sd*.5); c.scale(2,1); circ(c,0,0,28,'7ED957'); c.restore()
    else:
        arjun(c,540,1130+b,1,(760,820+25*math.sin(t*5)))
    paste(c,brand,30,.9)
    paste(c,caps[i],230-30*max(0,1-t*2),t*2.5 if i else 1)
    if i==3: paste(c,follow,1590,(t-3)*2)
    s.flush(); return bytes(s.get_data())
def enc(out):
    return subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgra','-s','1080x1920','-r','30','-i','-','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
def music(path):
    R=44100; d=array.array('h'); key=2**(((N*5)%7-3)/12)
    chords=[(220,261.6,329.6),(174.6,220,261.6),(261.6,329.6,392),(196,246.9,293.7)]
    for n in range(30*R):
        t=n/R; ch=[f*key for f in chords[(int(t/2.5)+N)%4]]; u=t%2.5
        pad=sum(math.sin(2*math.pi*f*t) for f in ch)*min(1,u*3,(2.5-u)*3)*.06
        k=int(t/.3125); v=t%.3125
        pl=math.sin(2*math.pi*ch[k%3]*2*t)*math.exp(-v*12)*.15
        d.append(int((pad+pl)*min(1,t,(30-t)/2)*32767*.8))
    w=wave.open(path,'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(R);w.writeframes(d.tobytes());w.close()
if sys.argv[1]=='still':
    sheet=Image.new('RGB',(1440,640))
    for i,s in enumerate(S): sheet.paste(Image.frombuffer('RGBA',(W,H),frame(i,s[0]*.8),'raw','BGRA').convert('RGB').resize((360,640)),(i*360,0))
    sheet.save('sheet.png')
else:
    p=enc('silent.mp4')
    for i,s in enumerate(S):
        for n in range(s[0]*F): p.stdin.write(frame(i,n/F))
    p.stdin.close(); assert p.wait()==0
    music('music.wav')
    subprocess.run(['ffmpeg','-y','-v','error','-i','silent.mp4','-i','music.wav','-c:v','copy','-c:a','aac','-shortest','video.mp4'],check=True)
    title=ALL[N][0].replace('\n',' ')+' | Wealthy Vibes #shorts'
    open('title.txt','w',encoding='utf-8').write(title)
    open('description.txt','w',encoding='utf-8').write(' '.join(ALL[N][3].split('\n'))+'\n\n#money #paisa #motivation #shorts')
