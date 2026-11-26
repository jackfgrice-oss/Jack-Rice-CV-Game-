import sys, random, math
sys.path.insert(0,'.')
from px import *
M = LEVELS['Military']; rnd = random.Random(9)
cv = Canvas(M['grass'])
# distant hills under mist (top band, y16..70)
cv.R(0,16,W-1,70,'#9aa6ab')
def ridge(base, amp, freq, phase, col):
    for x in range(W):
        h = int(base - amp*math.sin(x*freq+phase) - amp*0.5*math.sin(x*freq*2.3+phase*1.7))
        cv.R(x,h,x,70,col)
ridge(46,10,0.018,0.5,'#8a9a94'); ridge(56,9,0.025,2.0,'#6f8a6a'); ridge(66,6,0.03,4.0,M['grass_dk'])
for y in range(30,62,2):                                   # mist dither
    for x in range((y//2)%2, W, 3 if y<46 else 5): cv.P(x,y,M['mist'])
# fields: patchwork with dry-stone walls
cv.R(0,70,W-1,251,M['grass'])
fields = [[(0,70),(180,70),(150,150),(0,170)], [(180,70),(480,70),(480,120),(300,140),(150,150)],
          [(0,170),(150,150),(210,251),(0,251)], [(150,150),(300,140),(480,120),(480,251),(210,251)]]
tones = [M['grass'], M['grass_lt'], '#557f43', M['grass']]
for poly,t in zip(fields,tones): cv.d.polygon(poly, fill=C(t))
for y in range(70,251):                                    # grass texture
    for x in range(0,W):
        r = rnd.random()
        if r<0.03: cv.P(x,y,M['grass_dk'])
        elif r<0.045: cv.P(x,y,M['grass_lt'])
def wall(p0,p1):
    n = int(max(abs(p1[0]-p0[0]),abs(p1[1]-p0[1]))/3)+1
    for i in range(n):
        x = int(p0[0]+(p1[0]-p0[0])*i/n); y = int(p0[1]+(p1[1]-p0[1])*i/n)
        c = M['wall'] if i%2 else '#a9a69b'
        cv.R(x,y+2,x+3,y+3,UI['ink']); cv.R(x,y,x+3,y+2,c); cv.P(x,y,'#c3c0b4')
for a,b in [((180,70),(150,150)),((150,150),(0,170)),((150,150),(210,251)),((150,150),(300,140)),((300,140),(480,120))]: wall(a,b)
# mud track with puddles
track = [(20,262),(90,224),(170,206),(240,196),(300,170),(360,150),(420,112),(448,96)]
for (x0,y0),(x1,y1) in zip(track,track[1:]): cv.line([x0,y0,x1,y1],'#8a6a4a',13)
for (x0,y0),(x1,y1) in zip(track,track[1:]): cv.line([x0,y0,x1,y1],M['mud'],9)
for (x0,y0),(x1,y1) in zip(track,track[1:]):
    for t in (0.3,0.7): cv.R(int(x0+(x1-x0)*t)-1,int(y0+(y1-y0)*t)-1,int(x0+(x1-x0)*t)+1,int(y0+(y1-y0)*t),'#4e3826')
def puddle(x,y,w):
    cv.ellipse([x-w,y-w//2,x+w,y+w//2],M['slate']); cv.ellipse([x-w+2,y-w//2+1,x+w-3,y+w//2-2],'#8a989e')
    cv.d.ellipse([x-3,y-2,x+3,y+2],outline=C(M['rain']))
puddle(130,214,9); puddle(285,178,7); puddle(392,132,6); puddle(60,200,6)
# sheep
def sheep(x,y,face_right=True):
    cv.ellipse([x-1,y-1,x+9,y+6],UI['ink']); cv.ellipse([x,y,x+8,y+5],'#ece8dc'); cv.P(x+2,y+1,'#ffffff'); cv.P(x+5,y+1,'#ffffff')
    hx = x+8 if face_right else x-2
    cv.R(hx,y+1,hx+2,y+3,'#2a2a2e'); cv.R(x+1,y+6,x+1,y+7,'#2a2a2e'); cv.R(x+6,y+6,x+6,y+7,'#2a2a2e')
for (x,y,f) in [(40,96,True),(62,104,False),(96,90,True),(250,232,False),(318,226,True),(470,210,False)]: sheep(x,y,f)
# gorse bushes
for (x,y) in [(20,140),(110,128),(200,118),(456,160),(260,242)]:
    cv.ellipse([x-6,y-4,x+6,y+4],'#2f5a2e'); cv.ellipse([x-5,y-4,x+3,y+1],M['grass_dk']); cv.P(x-1,y-2,'#e0c040'); cv.P(x+2,y,'#e0c040')
# objective 1: sandbagged position
cx,cy = 360,186
for k in range(18):
    a = k*2*math.pi/18; x = int(cx+34*math.cos(a)); y = int(cy+20*math.sin(a))
    if 1.2<a<1.9: continue                                   # entrance gap facing the track
    cv.ellipse([x-5,y-3,x+5,y+3],UI['ink']); cv.ellipse([x-4,y-3,x+4,y+2],'#a8946a'); cv.R(x-2,y-2,x+1,y-2,'#c2ae82')
for (x,y) in [(342,178),(352,178),(342,188)]:
    cv.R(x,y,x+8,y+7,'#9a7048'); cv.d.rectangle([x,y,x+8,y+7],outline=C('#6b4a30')); cv.line([x,y,x+8,y+7],'#6b4a30')
cv.R(364,180,384,192,'#6b4a30'); cv.R(365,181,383,190,'#d8d0a8'); cv.line([367,184,380,186],'#5e8c4a'); cv.P(372,185,UI['red'])  # map table
cv.paste(topdown(kit=dict(H=JACK['helmet_scrim_a'],h=JACK['helmet_scrim_b'],T=M['camo_c'],M=JACK['skin_dk'],J=M['camo_a'],j=M['camo_b'],P=M['camo_a'],p=M['camo_b'],K=JACK['boot']), skin=SKIN[1]), 388,176, flip=True)
cv.paste(topdown(kit=dict(H=JACK['helmet_scrim_a'],h=JACK['helmet_scrim_b'],T=M['camo_c'],M=JACK['skin_dk'],J=M['camo_a'],j=M['camo_b'],P=M['camo_a'],p=M['camo_b'],K=JACK['boot']), skin=SKIN[2]), 370,160, flip=True)
# objective 2: tent
cv.R(222,100,262,122,UI['ink']); cv.R(223,101,261,111,'#8c7f5e'); cv.R(223,111,261,121,'#7a6e50'); cv.R(223,110,261,111,'#5e5a3e')
for x in (224,260): cv.R(x,122,x,126,'#5e5a3e')
# ops room bunker (finale) top right
cv.R(426,74,476,100,UI['ink']); cv.R(427,75,475,98,'#6e7a80'); cv.R(427,75,475,79,'#8a989e')
for x in range(430,474,6): cv.R(x,80,x,98,'#5a656b')
cv.R(444,86,456,99,'#2a3440'); cv.R(436,76,464,86,UI['navy']); cv.T(439,78,'OPS',UI['gold_lt'])
cv.R(445,88,455,98,'#3fd0e0')                                # glow through door
# Jack on the track with highlight
cv.ellipse([286,184,304,190],None,outline=UI['gold_lt'])
cv.paste(jack_topdown_military(), 289, 170)

# overcast tint, then rain
cv.img = Image.blend(cv.img, Image.new('RGB',cv.img.size,C('#4a5868')), 0.16); cv.refresh()
for _ in range(300):
    x = rnd.randint(-10,W); y = rnd.randint(16,250)
    for k in range(4): cv.P(x-k//2, y+k, M['rain'])
for _ in range(40):                                          # splashes
    x = rnd.randint(0,W); y = rnd.randint(80,250); cv.P(x,y,'#ffffff'); cv.P(x-1,y+1,M['rain']); cv.P(x+1,y+1,M['rain'])
# objective markers
def marker(x,y,n,done=False):
    col = M['screen_green'] if done else UI['gold_lt']
    cv.d.polygon([(x,y-10),(x+10,y),(x,y+10),(x-10,y)],fill=C(UI['ink'])); cv.d.polygon([(x,y-9),(x+9,y),(x,y+9),(x-9,y)],fill=C(col))
    cv.T(x-3,y-3,str(n),UI['ink'])
marker(360,148,1); marker(242,86,2); marker(450,60,'!')
# label above objective 1 (cv.json label)
lbl='PRECISION TARGETING SYSTEM'; w=cv.tw(lbl)+10
x0=min(360-w//2, 474-w); cv.R(x0,120,x0+w,133,UI['ink']); cv.R(x0+1,121,x0+w-1,132,UI['navy']); cv.T(x0+5,123,lbl,UI['gold_lt'])
gold_star(cv,292,160)
# HUD
cv.hud_bar(); cv.T(6,4,'3 OPERATIONS',UI['paper']); cv.T(178,4,'OBJECTIVES 0/6',UI['gold_lt'])
cv.T(348,4,'£11.4M',UI['paper']); cv.T(412,4,'600+',UI['paper'])
cv.bottom_buttons('SPACE = INTERACT')
cv.save('out/military_gameplay.png'); print('ok')
