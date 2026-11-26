import sys, random
sys.path.insert(0,'.')
from px import *
B = LEVELS['Background']; rnd = random.Random(4)
cv = Canvas(B['sky'])
# sky with dithered bands and clouds
cv.R(0,16,W-1,119,B['sky']); cv.dither_band(110,175,B['sky'],B['sky_lt'])
def cloud(x,y,w):
    for i in range(0,w,6):
        r = 5 + (3 if 0<i<w-6 else 0)
        cv.ellipse([x+i,y-r,x+i+12,y+r//2],'#ffffff')
    cv.R(x+2,y,x+w+8,y+2,'#e8f6fc')
cloud(30,40,40); cloud(200,30,54); cloud(380,48,36)
# far layer: London skyline in soft blue
FAR, FAR2 = B['tower'], '#7d8fbd'
for x0,w,h in [(0,40,60),(36,30,80),(70,44,52),(118,26,96),(150,40,70),(196,30,88),(230,50,64),(286,26,104)]:
    cv.R(x0,190-h,x0+w,190,FAR2)
cv.R(330,92,340,190,FAR); cv.R(328,104,342,108,FAR); cv.R(333,80,337,92,FAR); cv.P(335,78,FAR)   # clock tower
cv.ellipse([331,110,339,118],B['stone']); cv.P(335,112,FAR); cv.P(336,114,FAR)
cv.d.ellipse([380,96,440,156],outline=C(FAR),width=2)                                             # wheel
for k in range(8):
    import math; a=k*math.pi/4; cv.line([410,126,410+int(29*math.cos(a)),126+int(29*math.sin(a))],FAR)
cv.R(408,150,412,190,FAR)
cv.d.polygon([(450,70),(432,190),(470,190)],fill=C(FAR))                                         # shard-like spire
for x0,w,h in [(348,26,70),(470,10,60)]: cv.R(x0,190-h,x0+w,190,FAR)
# mid layer: red-brick campus (left)
def brick_wall(x0,y0,x1,y1):
    cv.R(x0,y0,x1,y1,B['brick'])
    for y in range(y0,y1,4):
        cv.R(x0,y,x1,y,B['brick_dk'])
        off = 0 if (y//4)%2 else 4
        for x in range(x0+off,x1,8): cv.P(x,y+1,B['brick_dk']); cv.P(x,y+2,B['brick_dk'])
def window(x,y,w=10,h=16,arch=True):
    cv.R(x-1,y-1,x+w,y+h,B['stone']); cv.R(x,y,x+w-1,y+h-1,B['window']); cv.R(x,y,x+2,y+h-1,'#a8dcef')
    cv.R(x+w//2,y,x+w//2,y+h-1,B['stone']); cv.R(x,y+h//2,x+w-1,y+h//2,B['stone'])
    if arch: cv.ellipse([x-1,y-5,x+w,y+4],B['stone']); cv.ellipse([x,y-4,x+w-1,y+3],B['window'])
brick_wall(0,110,170,215); cv.R(0,104,170,110,'#5a5c66'); cv.R(0,110,170,112,B['stone']); cv.R(0,160,170,162,B['stone'])
brick_wall(66,62,104,110); cv.d.polygon([(62,62),(85,40),(108,62)],fill=C('#5a5c66')); cv.R(66,62,104,64,B['stone'])
cv.ellipse([77,72,93,88],B['stone']); cv.ellipse([79,74,91,86],'#ffffff'); cv.line([85,80,85,76],UI['ink']); cv.line([85,80,88,80],UI['ink'])
for x in range(10,170,22):
    if 64<x<104: continue
    window(x,122); window(x,172)
window(80,94,10,12)
cv.R(60,186,110,215,B['brick_dk']); cv.R(64,190,106,215,'#3a2a2a'); cv.ellipse([60,178,110,198],B['stone']); cv.ellipse([64,182,106,200],'#3a2a2a')
cv.R(52,170,118,177,UI['navy']); cv.T(58,170,'CAMPUS',UI['paper'])
# gym
cv.R(186,120,296,215,'#4b4d55'); cv.R(186,116,296,120,'#3a3644')
cv.R(194,150,288,205,'#9fd3e8'); 
for x in range(194,289,24): cv.R(x,150,x+1,205,'#3a3644')
for x in (204,228,252,272):                                                      # dumbbell racks inside
    cv.R(x,186,x+10,188,'#3a3644'); cv.R(x,183,x+1,191,'#3a3644'); cv.R(x+9,183,x+10,191,'#3a3644')
cv.R(200,196,284,198,'#6d6f78')
cv.R(206,126,276,142,UI['red']); cv.T(224,131,'GYM',UI['paper']); 
cv.R(254,132,266,134,UI['paper']); cv.R(253,129,255,137,UI['paper']); cv.R(265,129,267,137,UI['paper'])
cv.R(186,144,296,147,UI['navy'])                                                 # awning (platform)
for x in range(186,297,8): cv.R(x,147,x+3,150,UI['navy'])
# city terrace (right)
for i,(col,top) in enumerate([('#d9735a',128),(B['stone'],118),('#5fb3a8',132),('#b5473a',122),(B['stone'],128)]):
    x0 = 304+i*36
    cv.R(x0,top,x0+35,215,col); cv.R(x0,top-3,x0+35,top,'#5a5c66')
    for yy in (top+8, top+30):
        window(x0+5,yy,10,14,False); window(x0+21,yy,10,14,False)
    cv.R(x0+2,186,x0+33,190,['#2f8a4f',UI['red'],UI['navy'],'#2f8a4f',UI['red']][i])
    cv.R(x0+4,192,x0+31,213,'#9fd3e8'); cv.R(x0+16,192,x0+19,213,'#5a5c66')
# trees
def tree(x,y):
    cv.R(x-1,y-10,x+1,y,'#6b4f36'); cv.ellipse([x-10,y-30,x+10,y-8],B['tree_dk']); cv.ellipse([x-8,y-30,x+7,y-12],B['tree']); cv.P(x-3,y-24,'#7fd07f')
tree(30,215); tree(150,215); tree(300,215)
# pavement and road
cv.R(0,215,W-1,229,'#d9d2c0'); 
for x in range(0,W,16): cv.R(x,216,x,228,'#bfb6a2')
cv.R(0,229,W-1,231,'#8b8794'); cv.R(0,232,W-1,269,B['road'])
for x in range(0,W,32): cv.R(x,245,x+15,246,'#f4f4f4')
# bench and crates (platforms)
cv.R(112,204,140,206,'#a47d57'); cv.R(112,200,140,201,'#a47d57'); cv.R(114,207,115,214,'#3a3644'); cv.R(137,207,138,214,'#3a3644')
for (x,y) in ((340,199),(356,199),(348,183)):
    cv.R(x,y,x+15,y+15,'#c9a27a'); cv.d.rectangle([x,y,x+15,y+15],outline=C('#8a6a4a')); cv.line([x,y,x+15,y+15],'#8a6a4a')
# pickups
def trait_token(x,y,filled=True):
    cv.ellipse([x-7,y-7,x+7,y+7],'#fff6c8' if filled else None); cv.ellipse([x-6,y-6,x+6,y+6],UI['gold']); cv.ellipse([x-4,y-4,x+4,y+4],UI['gold_lt'])
    gold_star(cv,x-2,y-2,UI['gold'])
trait_token(128,176); trait_token(242,124)
def mortarboard(x,y):
    cv.d.polygon([(x-8,y),(x,y-4),(x+8,y),(x,y+4)],fill=C(UI['ink'])); cv.R(x-4,y+2,x+4,y+6,UI['ink']); cv.line([x,y,x+7,y+3],UI['gold']); cv.R(x+7,y+3,x+7,y+7,UI['gold'])
cv.ellipse([344,152,370,174],'#fff6c8'); mortarboard(356,163)
def bullseye(x,y):
    for r,c in ((7,UI['red']),(5,'#ffffff'),(3,UI['red']),(1,'#ffffff')): cv.ellipse([x-r,y-r,x+r,y+r],c)
bullseye(430,190)
# collected popup text
cv.T(150,92,'+ PERFORMANCE',UI['ink']); cv.T(149,91,'+ PERFORMANCE',UI['gold_lt'])
cv.T(158,102,'OPTIMISATION',UI['ink']); cv.T(157,101,'OPTIMISATION',UI['gold_lt'])
for (x,y) in ((176,120),(184,116),(168,118)): gold_star(cv,x,y)
# Jack mid-jump
cv.paste(hero('casual'), 160, 150)
for (x,y) in ((156,175),(153,178),(158,181)): cv.R(x,y,x+3,y,'#ffffff')               # motion lines
cv.ellipse([162,212,180,216],'#bfb6a2')                                                 # shadow on pavement
# HUD
cv.hud_bar(); cv.T(6,4,'1 PRE-SEASON',UI['paper'])
cv.T(200,4,'TRAITS',UI['paper'])
for i in range(3):
    c = UI['gold_lt'] if i==0 else '#6d6a78'; gold_star(cv,254+i*9,5,c)
cv.T(360,4,'ITEMS 0/3',UI['paper'])
cv.bottom_buttons('SPACE = JUMP')
cv.save('out/background_gameplay.png'); print('ok')
