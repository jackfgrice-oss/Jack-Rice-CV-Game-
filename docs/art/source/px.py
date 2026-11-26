"""Shared drawing helpers for CV game style frames (480x270 pixel art)."""
import random, sys
sys.path.insert(0,'.')
from PIL import Image, ImageDraw, ImageFont
from palettes import UI, SKIN, LEVELS, TEAMS, JACK, rgb
W, H = 480, 270
FONT = 'fonts/'
PS8 = ImageFont.truetype(FONT+'PressStart2P.ttf', 8)
PS16 = ImageFont.truetype(FONT+'PressStart2P.ttf', 16)
PX8 = ImageFont.truetype(FONT+'PixelifySans.ttf', 8)
PX11 = ImageFont.truetype(FONT+'PixelifySans.ttf', 11)
PXB11 = ImageFont.truetype(FONT+'PixelifySans-Bold.ttf', 11)

def C(c): return rgb(c) if isinstance(c,str) else c

class Canvas:
    def __init__(self, bg=UI['ink'], size=(W,H)):
        self.img = Image.new('RGB', size, C(bg)); self.refresh()
    def refresh(self):
        self.d = ImageDraw.Draw(self.img); self.d.fontmode = '1'
    def R(self,x0,y0,x1,y1,c):
        if x1>=x0 and y1>=y0: self.d.rectangle([x0,y0,x1,y1], fill=C(c))
    def P(self,x,y,c):
        if 0<=x<self.img.width and 0<=y<self.img.height: self.img.putpixel((x,y), C(c))
    def T(self,x,y,s,c,font=PS8): self.d.text((x,y), s, font=font, fill=C(c))
    def tw(self,s,font=PS8): return int(self.d.textlength(s, font=font))
    def paste(self, spr, x, y, flip=False, scale=1):
        if flip: spr = spr.transpose(Image.FLIP_LEFT_RIGHT)
        if scale != 1: spr = spr.resize((spr.width*scale, spr.height*scale), Image.NEAREST)
        self.img.paste(spr, (x,y), spr)
    def ellipse(self,box,c,outline=None):
        self.d.ellipse(box, fill=C(c) if c else None, outline=C(outline) if outline else None)
    def line(self,pts,c,w=1): self.d.line(pts, fill=C(c), width=w)
    def dither_band(self, y0, y1, c_top, c_bot):
        """Two-colour band with a checker dither row at the boundary."""
        mid = (y0+y1)//2
        self.R(0,y0,self.img.width-1,mid-1,c_top); self.R(0,mid,self.img.width-1,y1,c_bot)
        for x in range(0,self.img.width,2): self.P(x+(mid%2),mid,c_top)
    # ---- UI kit
    def hud_bar(self):
        self.R(0,0,W-1,15,UI['ink'])
    def button(self,x0,y0,x1,y1,text,fg=UI['paper']):
        self.R(x0,y0,x1,y1,UI['ink']); self.R(x0+1,y0+1,x1-1,y1-1,UI['navy'])
        self.d.rectangle([x0+2,y0+2,x1-2,y1-2], outline=C(UI['gold']))
        self.T(x0+5,y0+4,text,fg)
    def bottom_buttons(self, hint):
        self.button(4,253,104,268,'SKIP TO CV')
        w = self.tw(hint)+10; self.button(476-w,253,476,268,hint,UI['gold_lt'])
    def panel(self,x0,y0,x1,y1,title=None,icon=None):
        self.R(x0+3,y0+3,x1+3,y1+3,UI['ink']); self.R(x0,y0,x1,y1,UI['ink']); self.R(x0+2,y0+2,x1-2,y1-2,UI['paper'])
        if title:
            self.R(x0+2,y0+2,x1-2,y0+17,UI['navy']); self.T(x0+(24 if icon else 8),y0+7,title,UI['gold_lt'])
            if icon: self.paste(icon,x0+5,y0+2)
        self.d.rectangle([x0+4,y0+19 if title else y0+4,x1-4,y1-4], outline=C(UI['gold']))
    def dim(self, amount=0.55):
        self.img = Image.blend(self.img, Image.new('RGB',self.img.size,C(UI['navy_dk'])), amount); self.refresh()
    def save(self, path, scale=4):
        self.img.save(path.replace('.png','_480.png'))
        self.img.resize((self.img.width*scale,self.img.height*scale),Image.NEAREST).save(path)

def gold_star(cv, x, y, c=UI['gold_lt']):
    for yy,row in enumerate(["..o..",".ooo.","ooooo",".ooo.","o...o"]):
        for xx,ch in enumerate(row):
            if ch=='o': cv.P(x+xx,y+yy,c)

def outline(spr, col=UI['ink']):
    """Add a 1px outline around opaque pixels (4-neighbour)."""
    w,h = spr.size; px = spr.load(); out = spr.copy(); o = out.load()
    for y in range(h):
        for x in range(w):
            if px[x,y][3]: continue
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                xx,yy=x+dx,y+dy
                if 0<=xx<w and 0<=yy<h and px[xx,yy][3]:
                    o[x,y] = C(col)+(255,); break
    return out

def from_map(rows, legend):
    spr = Image.new('RGBA',(len(rows[0]),len(rows)),(0,0,0,0))
    for y,row in enumerate(rows):
        for x,ch in enumerate(row):
            if ch!='.': spr.putpixel((x,y), C(legend[ch])+(255,))
    return spr

def camo(spr, region_colour, colours, seed=3, blob=2, density=0.35):
    """Replace pixels of region_colour with a blotchy camo pattern."""
    rnd = random.Random(seed); px = spr.load(); w,h = spr.size
    target = C(region_colour)
    cells = {}
    for y in range(h):
        for x in range(w):
            if px[x,y][:3]==target:
                key=(x//blob + (y//blob)%2, y//blob)
                if key not in cells: cells[key] = rnd.choice(colours) if rnd.random()<density*len(colours) else colours[0]
                px[x,y] = C(cells[key])+(255,)
    return spr

# ---- top-down 12x18 player template (faces right)
TPL = [
"...ooooo....","..oHHHHHo...",".oHTHHHHSMo.",".oHTHHHSSMo.",".ohHHHHsSMo.","..ohhhhhoo..",
".oJJJJJJJJo.","oJJTTJJJJJJo","oJJTTJJJJJJo","oSJJJJJJJJSo","oSjJJJJJJjSo",".ojjjjjjjjo.",
"..oPPPPPPo..","..oPPPpPPo..","..oPPo.oPPo.","..oKKo.oKKo.","..oKKo.oKKo.",".oBBBo.oBBBo"]
def topdown(team=None, kit=None, skin=None):
    k = dict(kit or TEAMS[team]); s = skin or (JACK['skin'],JACK['skin_dk'])
    k.update(S=s[0], s=s[1], M=k.get('M','#b8bcc8'), B=k.get('B',UI['ink']), o=UI['ink'])
    return from_map(TPL, k)

def jack_topdown_military():
    kit = dict(H=JACK['helmet_scrim_a'],h=JACK['helmet_scrim_b'],T=LEVELS['Military']['camo_c'],M=JACK['face_cam_g'],
               J=LEVELS['Military']['camo_a'],j=LEVELS['Military']['camo_b'],P=LEVELS['Military']['camo_a'],p=LEVELS['Military']['camo_b'],
               K=JACK['boot'],B=UI['ink'])
    spr = topdown(kit=kit)
    camo(spr, LEVELS['Military']['camo_a'], [LEVELS['Military'][c] for c in ('camo_a','camo_b','camo_c','camo_d')], seed=5, blob=1, density=0.2)
    px = spr.load()
    for (x,y) in [(2,12),(3,12),(4,11),(5,11),(6,10),(7,10),(8,9),(9,9),(10,8),(11,8)]:   # rifle across the body, muzzle low-forward
        px[x,y] = C(JACK['rifle'])+(255,)
    px[6,11] = C(JACK['rifle'])+(255,)  # magazine
    return spr

# ---- side-view hero 24x32 (faces right)
def hero(outfit):
    J = JACK; M = LEVELS['Military']
    spr = Image.new('RGBA',(24,32),(0,0,0,0)); p = spr.load()
    def f(x0,y0,x1,y1,c):
        for y in range(y0,y1+1):
            for x in range(x0,x1+1): p[x,y] = C(c)+(255,)
    def d(x,y,c): p[x,y] = C(c)+(255,)
    top = {'casual':(J['hoodie'],J['hoodie_dk']),'football':(TEAMS['GB']['J'],TEAMS['GB']['j']),
           'military':(M['camo_a'],M['camo_b']),'suit':(J['suit'],J['suit_dk'])}[outfit]
    legs = {'casual':(J['jeans'],J['jeans_dk']),'football':(TEAMS['GB']['P'],TEAMS['GB']['p']),
            'military':(M['camo_a'],M['camo_b']),'suit':(J['suit'],J['suit_dk'])}[outfit]
    # legs and feet
    f(9,23,16,24,legs[0]); f(9,25,11,29,legs[1]); f(13,25,15,29,legs[0])
    if outfit=='football':
        f(9,27,11,29,'#f4f4f4'); f(13,27,15,29,'#f4f4f4'); f(15,23,15,26,J['gb_gold'])
    shoe = {'casual':J['trainer'],'football':UI['ink'],'military':J['boot'],'suit':J['shoe']}[outfit]
    f(9,30,12,31,shoe); f(13,30,17,31,shoe)
    if outfit=='casual': f(9,31,12,31,J['sole']); f(13,31,17,31,J['sole'])
    # torso (broad shoulders)
    f(8,13,16,13,top[0]); f(7,14,17,15,top[0]); f(8,16,16,22,top[0]); f(7,14,8,22,top[1])
    if outfit=='football':
        f(7,14,17,14,TEAMS['GB']['T']); f(7,15,17,15,'#f4f4f4')       # shoulder stripes
        for yy,row in enumerate(['###','..#','.##','..#','###']):        # number 3
            for xx,ch in enumerate(row):
                if ch=='#': d(9+xx,16+yy,'#f4f4f4')
        f(8,22,16,22,'#f4f4f4')
    if outfit=='suit':
        f(14,13,16,17,J['shirt']); d(15,18,J['shirt']); f(13,14,13,18,J['suit_dk'])   # open collar and lapel
        f(8,21,16,22,J['suit_dk'])
    if outfit=='casual':
        f(8,12,10,13,J['hoodie_dk']); d(15,16,'#f4f4f4'); d(15,17,'#f4f4f4')            # hood and drawstrings
    if outfit=='military':
        f(9,15,16,21,'#8c7f5e'); f(10,17,15,17,'#7a6e50'); f(10,19,15,19,'#7a6e50')     # plate carrier and pouches
    # front arm and hand
    f(12,14,14,20,top[0]); f(12,14,12,20,top[1])
    if outfit=='football': f(12,14,14,14,TEAMS['GB']['T']); f(12,15,14,15,'#f4f4f4')
    hand = J['glove'] if outfit=='military' else J['skin']
    f(13,21,14,22,hand)
    # neck
    f(11,12,14,12,J['skin_dk'])
    # head
    f(9,2,15,2,J['skin']); f(8,3,17,9,J['skin']); f(9,10,17,10,J['skin']); f(10,11,16,11,J['skin'])
    f(18,7,18,8,J['skin'])                                      # nose
    f(9,10,10,10,J['skin_dk']); f(10,11,11,11,J['skin_dk'])     # jaw shade
    if outfit in ('casual','suit'):
        f(9,1,15,1,J['hair_lt']); f(8,2,16,2,J['hair']); f(7,3,17,3,J['hair']); f(7,4,16,4,J['hair']); f(7,5,11,5,J['hair'])
        f(7,6,9,8,J['hair_dk']); f(10,2,13,2,J['hair_lt'])
    f(10,6,11,7,J['skin_dk']); d(11,8,J['skin_dk'])             # ear
    d(15,6,J['eye']); f(14,5,16,5,J['hair_dk'])                 # eye and brow
    f(14,9,18,9,J['tache']); d(14,10,J['tache']); f(15,10,17,10,J['mouth'])   # moustache and smile
    if outfit=='football':
        f(9,0,15,0,'#f4f4f4'); f(8,1,16,1,'#f4f4f4'); f(7,2,17,5,'#f4f4f4'); f(7,6,12,10,'#f4f4f4')   # helmet shell
        f(7,1,8,10,'#c9ccd4'); f(9,0,10,0,'#c9ccd4'); f(13,2,16,2,'#ffffff')                         # shade and shine
        f(10,3,11,4,J['gb_gold']); d(12,8,'#c9ccd4')                                                  # logo, ear hole
        f(18,6,18,10,'#9aa0ac'); f(14,8,18,8,'#9aa0ac'); f(14,10,18,10,'#9aa0ac')                    # facemask cage
    if outfit=='military':
        f(7,1,17,5,J['helmet_scrim_a']); f(6,5,18,5,J['helmet_scrim_b'])
        rnd = random.Random(11)
        for x in range(7,18):                                                   # scrim bumps on top
            if rnd.random()<0.6: d(x,0,rnd.choice([J['helmet_scrim_a'],J['helmet_scrim_b'],M['camo_c']]))
        for _ in range(14): d(rnd.randint(7,17), rnd.randint(1,4), rnd.choice([J['helmet_scrim_b'],M['camo_c'],M['camo_a']]))
        f(16,7,17,7,J['face_cam_g']); f(9,8,11,8,J['face_cam_b']); f(13,4,13,4,J['helmet_scrim_b'])  # face cam paint
        d(11,9,J['face_cam_g'])
        for i,x in enumerate(range(8,22)):                                       # rifle at low ready, muzzle down-forward
            y = 16 + (i*6)//13
            d(x,y,J['rifle']); d(x,y+1,J['rifle_lt'] if i%4==0 else J['rifle'])
        f(14,19,15,21,J['rifle']); d(8,17,J['rifle'])                            # magazine, stock
        f(12,17,13,18,J['glove'])                                                # rear hand
    spr = outline(spr)
    if outfit=='military':
        camo(spr, M['camo_a'], [M['camo_a'],M['camo_b'],M['camo_c'],M['camo_d']], seed=2, blob=2, density=0.18)
    return spr
