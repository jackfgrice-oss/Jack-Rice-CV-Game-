import sys
sys.path.insert(0,'.')
from PIL import Image, ImageDraw, ImageFont
from palettes import UI, LEVELS, TEAMS, SKIN, rgb
PS = ImageFont.truetype('fonts/PressStart2P.ttf', 16)
PX = ImageFont.truetype('fonts/PixelifySans.ttf', 13)
rows = [('UI / shared', UI)] + list(LEVELS.items()) + [(f'Kit: {k}', {kk:v for kk,v in t.items() if kk in 'HJTP'}) for k,t in TEAMS.items()]
SW, GAP, LW = 72, 16, 250
maxn = max(len(r[1]) for r in rows)
W = LW + maxn*(SW+GAP) + 20; H = 40 + len(rows)*(SW+44)
img = Image.new('RGB',(W,H),rgb(UI['paper'])); d = ImageDraw.Draw(img); d.fontmode='1'
d.text((20,12),'CV GAME - LEVEL PALETTES', font=PS, fill=rgb(UI['navy']))
names = {'H':'helmet','J':'jersey','T':'trim','P':'pants'}
for i,(label,pal) in enumerate(rows):
    y = 44 + i*(SW+44)
    d.text((20,y+20), label, font=PS if len(label)<14 else PX, fill=rgb(UI['ink']))
    for j,(k,v) in enumerate(pal.items()):
        x = LW + j*(SW+GAP)
        d.rectangle([x,y,x+SW,y+SW], fill=rgb(v), outline=rgb(UI['ink']))
        d.text((x,y+SW+4), names.get(k,k)[:11], font=PX, fill=rgb(UI['ink']))
        d.text((x,y+SW+20), v, font=PX, fill=rgb(UI['shadow']))
img.save(sys.argv[1]); print(img.size)
