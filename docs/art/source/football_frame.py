import sys, random
sys.path.insert(0, '.')
from PIL import Image, ImageDraw, ImageFont
from palettes import UI, SKIN, LEVELS, TEAMS, JACK, rgb
OUT = sys.argv[1]; LOGO = sys.argv[2]
random.seed(7)
W, H = 480, 270
F = LEVELS['Football']
img = Image.new('RGB', (W, H), rgb(UI['ink']))
d = ImageDraw.Draw(img); d.fontmode = '1'
PS8 = ImageFont.truetype('fonts/PressStart2P.ttf', 8)
PS16 = ImageFont.truetype('fonts/PressStart2P.ttf', 16)
PX = ImageFont.truetype('fonts/PixelifySans.ttf', 8)
def R(x0,y0,x1,y1,c): d.rectangle([x0,y0,x1,y1], fill=rgb(c))
def P(x,y,c): img.putpixel((x,y), rgb(c))

# ---- stands and crowd (y 16..61)
R(0,16,W-1,61,'#2a2c34')
fan_cols = [TEAMS['GB']['J'],TEAMS['GB']['H'],'#f4f4f4',TEAMS['SWE']['J'],TEAMS['SWE']['H'],'#8b8794','#c8283c']
for row,y in enumerate((18,28,38,48)):
    R(0,y+8,W-1,y+9, F['stand'] if row%2==0 else F['stand_dk'])
    off = (row%2)*2
    for x in range(off, W-3, 5):
        if random.random()<0.08: continue
        skin = random.choice(SKIN)[0]; shirt = random.choice(fan_cols)
        bob = random.choice((0,0,1))
        R(x+1,y+1-bob,x+2,y+2-bob,skin)                  # head
        R(x,y+3-bob,x+3,y+7,shirt)                        # body
        if random.random()<0.15: P(x+(0 if random.random()<.5 else 3), y-bob, skin)  # arm up
# floodlight rigs
# ---- advertising boards (y 62..71)
R(0,62,W-1,71,UI['navy'])
logo = Image.open(LOGO).convert('RGBA')
small = Image.open(LOGO.replace('_64','_16')).convert('RGBA') if '_64' in LOGO else logo.resize((16,16))
for bx in range(0, W, 160):
    R(bx,62,bx,71,UI['ink'])
    img.paste(small.resize((8,8),Image.NEAREST), (bx+22,63), small.resize((8,8),Image.NEAREST))
    d.text((bx+34,63), 'GREAT BRITAIN', font=PS8, fill=rgb(UI['paper']))
# ---- sideline (y 72..84)
R(0,72,W-1,84,F['pitch_dk'])
def mini(x,y,shirt,legs='#1d2b5a',skin=None):
    skin = skin or random.choice(SKIN)[0]
    R(x+1,y,x+3,y+2,skin); R(x,y+3,x+4,y+7,shirt); R(x+1,y+8,x+1,y+10,legs); R(x+3,y+8,x+3,y+10,legs)
for x in range(96, 380, 9):
    if 220 < x < 250: continue
    mini(x, 73, random.choice([TEAMS['GB']['J'], TEAMS['GB']['J'], UI['navy']]))
# referee
for k in range(3): R(232,76+k*2,236,76+k*2,'#f4f4f4'); R(232,77+k*2,236,77+k*2,UI['ink'])
R(233,73,235,75,SKIN[1][0]); R(233,82,233,84,UI['ink']); R(235,82,235,84,UI['ink'])
# ---- pitch (y 85..250)
T, B = 86, 249
for i,x0 in enumerate(range(0, W, 48)):
    R(x0, T, min(x0+47, W-1), B, F['pitch_a'] if i%2==0 else F['pitch_b'])
R(0,85,W-1,85,F['line']); R(0,250,W-1,251,F['line'])
for x in range(0, W+1, 48):
    if 0 < x < W: R(x, T, x, B, F['line'])
# hash marks every yard (9.6px)
for k in range(0, 51):
    x = int(round(k*9.6))
    if x>=W: break
    for y0 in (T+1, 136, 196, B-3):
        R(x, y0, x, y0+2, F['line'])
# yard numbers: "4|0" split by the line, top row upside down
def number(cx, y, text, flip):
    layer = Image.new('RGBA', (40, 18), (0,0,0,0)); ld = ImageDraw.Draw(layer); ld.fontmode='1'
    ld.text((0,1), text[0], font=PS16, fill=rgb(F['line'])); ld.text((24,1), text[1], font=PS16, fill=rgb(F['line']))
    if flip: layer = layer.rotate(180)
    img.paste(layer, (cx-20, y), layer)
for cx, t in ((48,'30'),(144,'40'),(240,'50'),(336,'40'),(432,'30')):
    number(cx, 96, t, True); number(cx, 224, t, False)
# midfield logo
lg = Image.open(LOGO).convert('RGBA')
img.paste(lg, (240-32, 168-32), lg)
# line of scrimmage and first-down line
SCRIM, FD = 128, 186
R(SCRIM, T, SCRIM, B, F['scrimmage']); R(FD, T, FD, B, F['first_down'])

# ---- players
TPL = [
"...ooooo....",
"..oHHHHHo...",
".oHTHHHHSMo.",
".oHTHHHSSMo.",
".ohHHHHsSMo.",
"..ohhhhhoo..",
".oJJJJJJJJo.",
"oJJTTJJJJJJo",
"oJJTTJJJJJJo",
"oSJJJJJJJJSo",
"oSjJJJJJJjSo",
".ojjjjjjjjo.",
"..oPPPPPPo..",
"..oPPPpPPo..",
"..oPPo.oPPo.",
"..oKKo.oKKo.",
"..oKKo.oKKo.",
".oBBBo.oBBBo",
]
def player(cx, by, team, face_right, skin=None):
    kit = dict(TEAMS[team]); s = skin or random.choice(SKIN)
    kit.update(S=s[0], s=s[1], M='#b8bcc8', B=UI['ink'], o=UI['ink'])
    spr = Image.new('RGBA', (12,18), (0,0,0,0))
    for y,row in enumerate(TPL):
        for x,ch in enumerate(row):
            if ch != '.': spr.putpixel((x,y), rgb(kit[ch])+(255,))
    if not face_right: spr = spr.transpose(Image.FLIP_LEFT_RIGHT)
    # shadow
    R(cx-5, by, cx+5, by+1, F['pitch_dk'])
    img.paste(spr, (cx-6, by-17), spr)
def dotted(points, colour, gap=3):
    for (x0,y0),(x1,y1) in zip(points, points[1:]):
        n = max(abs(x1-x0), abs(y1-y0))
        for i in range(0, n+1):
            if (i//gap)%2==0:
                P(int(round(x0+(x1-x0)*i/n)), int(round(y0+(y1-y0)*i/n)), colour)
def arrow(points, colour):
    for (x0,y0),(x1,y1) in zip(points, points[1:]):
        d.line([x0,y0,x1,y1], fill=rgb(colour), width=2)
    (x0,y0),(x1,y1) = points[-2], points[-1]
    if abs(y1-y0) >= abs(x1-x0):
        sgn = 1 if y1>y0 else -1; d.polygon([(x1-3,y1-3*sgn),(x1+3,y1-3*sgn),(x1,y1+2*sgn)], fill=rgb(colour))
    else:
        sgn = 1 if x1>x0 else -1; d.polygon([(x1-3*sgn,y1-3),(x1-3*sgn,y1+3),(x1+2*sgn,y1)], fill=rgb(colour))
# predicted offensive routes (the "read")
ROUTE = '#d6ecff'
dotted([(122,104),(300,104),(330,96)], ROUTE)
dotted([(122,208),(168,208),(168,236)], ROUTE)
dotted([(98,186),(110,226),(170,232)], ROUTE)
# Jack's pursuit path
arrow([(162,176),(162,214),(168,226)], UI['gold'])
# offence: Sweden, facing right
for y in (152,161,170,179,188): player(122, y+8, 'SWE', True)
player(104, 178, 'SWE', True)   # QB
player(96, 192, 'SWE', True)    # RB
player(122, 112, 'SWE', True)   # WR top
player(122, 214, 'SWE', True)   # TE
player(116, 238, 'SWE', True)   # WR bottom
# defence: GB, facing left
for y in (156,166,178,188): player(136, y+8, 'GB', False)
player(160, 146, 'GB', False); player(180, 204, 'GB', False)
player(142, 112, 'GB', False); player(142, 238, 'GB', False)
player(204, 124, 'GB', False); player(198, 230, 'GB', False)
# Jack, #3, middle linebacker with highlight ring and star
d.ellipse([153,174,171,180], outline=rgb(UI['gold_lt']), width=1)
player(162, 178, 'GB', False, skin=(JACK['skin'],JACK['skin_dk']))
star = ["..o..","..o..","ooooo",".ooo.",".o.o."]
for y,row in enumerate(star):
    for x,ch in enumerate(row):
        if ch=='o': P(160+x, 154+y, UI['gold_lt'])
d.text((167,152), '#3', font=PS8, fill=rgb(UI['gold_lt']))

# ---- HUD bar (y 0..15)
R(0,0,W-1,15,UI['ink'])
def flag_gb(x,y):
    R(x,y,x+11,y+7,UI['navy'])
    d.line([x,y,x+11,y+7], fill=rgb('#ffffff')); d.line([x,y+7,x+11,y], fill=rgb('#ffffff'))
    R(x,y+3,x+11,y+4,'#ffffff'); R(x+5,y,x+6,y+7,'#ffffff'); R(x,y+3,x+11,y+3,UI['red']); R(x+5,y,x+5,y+7,UI['red'])
def flag_se(x,y):
    R(x,y,x+11,y+7,'#2a5db0'); R(x,y+3,x+11,y+4,'#f2c230'); R(x+3,y,x+4,y+7,'#f2c230')
flag_gb(6,4); d.text((22,4),'GB 0', font=PS8, fill=rgb(UI['paper']))
flag_se(64,4); d.text((80,4),'SWE 0', font=PS8, fill=rgb(UI['paper']))
d.text((168,4),'DRIVE 1/3  3RD & 6', font=PS8, fill=rgb(UI['gold_lt']))
d.text((352,4),'CAPS 0/3', font=PS8, fill=rgb(UI['paper']))
cap_empty = small.copy(); px = cap_empty.load()
for yy in range(16):
    for xx in range(16):
        if px[xx,yy][3]: px[xx,yy] = rgb('#6d6a78')+(255,)
for i in range(3):
    ic = cap_empty
    img.paste(ic.resize((12,12),Image.NEAREST), (424+i*16,2), ic.resize((12,12),Image.NEAREST))

# ---- bottom strip (y 252..269)
R(0,252,W-1,H-1,F['pitch_dk'])
for x in range(0,W,8): R(x,258,x+4,258,F['line']); R(x+2,262,x+6,262,F['first_down'])
def button(x0,y0,x1,y1,text,fg):
    R(x0,y0,x1,y1,UI['ink']); R(x0+1,y0+1,x1-1,y1-1,UI['navy']); d.rectangle([x0+2,y0+2,x1-2,y1-2], outline=rgb(UI['gold']))
    d.text((x0+5,y0+4), text, font=PS8, fill=rgb(fg))
button(4,253,104,268,'SKIP TO CV',UI['paper'])
button(340,253,476,268,'SPACE = TACKLE',UI['gold_lt'])

img.save(OUT+'_gameplay_480.png'); img.resize((W*4,H*4), Image.NEAREST).save(OUT+'_gameplay.png')

# ---- FactCard frame
ov = Image.blend(img, Image.new('RGB',(W,H),rgb(UI['navy_dk'])), 0.55)
d = ImageDraw.Draw(ov); d.fontmode='1'
def R2(x0,y0,x1,y1,c): d.rectangle([x0,y0,x1,y1], fill=rgb(c))
x0,y0,x1,y1 = 100,70,380,196
R2(x0+3,y0+3,x1+3,y1+3,UI['ink'])           # drop shadow
R2(x0,y0,x1,y1,UI['ink']); R2(x0+2,y0+2,x1-2,y1-2,UI['paper'])
R2(x0+2,y0+2,x1-2,y0+17,UI['navy']); d.text((x0+24,y0+7),'FIRST DOWN  1/3', font=PS8, fill=rgb(UI['gold_lt']))
ov.paste(small, (x0+5,y0+2), small)
d.rectangle([x0+4,y0+19,x1-4,y1-4], outline=rgb(UI['gold']))
d.text((x0+12,y0+30),'NTU RENEGADES', font=PS16, fill=rgb(UI['navy']))
PX10 = ImageFont.truetype('fonts/PixelifySans.ttf', 11)
d.text((x0+12,y0+60),'President of the NTU Renegades', font=PX10, fill=rgb(UI['ink']))
d.text((x0+12,y0+74),'American Football Team.', font=PX10, fill=rgb(UI['ink']))
d.text((x0+12,y1-20),'SPACE / TAP TO CONTINUE', font=PS8, fill=rgb(UI['red']))
ov.resize((W*4,H*4), Image.NEAREST).save(OUT+'_factcard.png')
print('saved')
