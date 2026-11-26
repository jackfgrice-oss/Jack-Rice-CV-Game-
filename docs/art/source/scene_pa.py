import sys, random
sys.path.insert(0,'.')
from px import *
P_ = LEVELS['PA Consulting']; rnd = random.Random(5)
cv = Canvas(P_['wall'])
# ceiling lights, wall, skirting, floor
cv.R(0,16,W-1,22,P_['wall_dk'])
for x in range(20,W,90): cv.R(x,22,x+50,24,'#ffffff'); cv.R(x,24,x+50,24,P_['wall_dk'])
cv.R(0,25,W-1,232,P_['wall'])
cv.R(0,228,W-1,232,P_['wall_dk'])
cv.R(0,233,W-1,269,P_['wood'])
for y in range(237,270,5): cv.R(0,y,W-1,y,P_['wood_dk'])
for x in range(0,W,40):
    for y in range(233,251,5): cv.P(x+((y//5)%2)*20,y+1,P_['wood_dk'])
# windows onto London (left and right)
def window(x0,x1):
    cv.R(x0,36,x1,196,P_['wall_dk']); cv.R(x0+3,39,x1-3,193,P_['window'])
    sky = P_['window']; far = '#a9c8dc'; near = '#8fb4cc'
    for bx,bw,bh in [(0,14,50),(16,10,80),(28,18,40),(48,12,96),(62,20,60),(84,14,70),(100,10,44),(112,16,88)]:
        if x0+3+bx+bw < x1-3: cv.R(x0+3+bx,193-bh,x0+3+bx+bw,193,far)
    cv.R(x0+3,176,x1-3,193,near)
    for x in range(x0+3,x1-3,26): cv.R(x,39,x+1,193,P_['wall_dk'])
    cv.R(x0,196,x1,199,'#ffffff')
window(8,136); window(344,472)
cv.d.polygon([(100,193),(110,118),(120,193)],fill=C('#a9c8dc'))                    # spire in the left view
cv.d.ellipse([380,120,420,160],outline=C('#8fb4cc'),width=2)                       # wheel in the right view
# glass meeting room partition (right, in front of window)
cv.R(352,96,472,228,'#d6eef7'); cv.R(352,140,472,152,'#eef6fa')
for x in (352,412,472): cv.R(x,96,x+1,228,'#9aa6b2')
cv.R(352,96,472,97,'#9aa6b2')
cv.R(372,196,452,200,P_['wood']); cv.R(380,201,382,228,P_['wood_dk']); cv.R(442,201,444,228,P_['wood_dk'])
# desks and plants (left)
def desk(x0,y0):
    cv.R(x0,y0,x0+56,y0+3,P_['wood']); cv.R(x0+2,y0+4,x0+3,232,'#9aa6b2'); cv.R(x0+53,y0+4,x0+54,232,'#9aa6b2')
    cv.R(x0+18,y0-18,x0+40,y0-4,UI['ink']); cv.R(x0+19,y0-17,x0+39,y0-5,P_['suit'])
    cv.R(x0+21,y0-15,x0+30,y0-14,P_['accent']); cv.R(x0+21,y0-12,x0+36,y0-11,'#8fd0ff'); cv.R(x0+28,y0-3,x0+30,y0,'#9aa6b2')
desk(12,204)
def plant(x,y,h=30):
    cv.R(x-7,y-10,x+7,y,P_['accent']); cv.R(x-7,y-10,x+7,y-9,'#178a82')
    for (dx,dy,r) in [(-6,-16,6),(5,-18,6),(0,-24,7),(-4,-30,5),(4,-30,5)]:
        cv.ellipse([x+dx-r,y+dy-r,x+dx+r,y+dy+r],P_['plant_dk']); cv.ellipse([x+dx-r+1,y+dy-r,x+dx+r-2,y+dy+r-2],P_['plant'])
plant(88,232); plant(334,232)
# the Scrum board
bx0,by0,bx1,by1 = 130,34,338,206
cv.R(bx0-3,by0-3,bx1+3,by1+3,UI['ink']); cv.R(bx0-2,by0-2,bx1+2,by1+2,'#9aa6b2'); cv.R(bx0,by0,bx1,by1,'#ffffff')
cv.R(bx0+10,by1+3,bx1-10,by1+6,'#9aa6b2'); cv.R(bx0+30,by1+1,bx0+42,by1+2,UI['red']); cv.R(bx0+46,by1+1,bx0+58,by1+2,'#1f4fa0')
cols = [('TO DO',bx0),('IN PROG',bx0+70),('DONE',bx0+140)]
for i,(name,x) in enumerate(cols):
    if i: cv.R(x-1,by0+4,x-1,by1-26,'#dde2e8')
    cv.T(x+35-cv.tw(name)//2, by0+6, name, P_['suit'])
cv.R(bx0+4,by0+18,bx1-4,by0+18,'#dde2e8')
NOTE = {'y':P_['note_yellow'],'p':P_['note_pink'],'b':P_['note_blue'],'g':P_['note_green']}
def note(x,y,c,blocked=False,done=False):
    cv.R(x+1,y+1,x+25,y+19,'#c9ccd4'); cv.R(x,y,x+24,y+18,NOTE[c])
    dk = {'y':'#d9b83a','p':'#d97a9a','b':'#5aa6d9','g':'#7cc477'}[c]
    cv.R(x,y,x+24,y+2,dk); cv.R(x+3,y+6,x+19,y+6,dk); cv.R(x+3,y+10,x+15,y+10,dk); cv.R(x+3,y+14,x+11,y+14,dk)
    if blocked:
        cv.ellipse([x+16,y-4,x+28,y+8],UI['ink']); cv.ellipse([x+17,y-3,x+27,y+7],UI['red']); cv.R(x+22,y-1,x+22,y+3,'#ffffff'); cv.P(x+22,y+5,'#ffffff')
    if done:
        for (dx,dy) in [(15,12),(16,13),(17,14),(18,13),(19,12),(20,11),(21,10)]: cv.R(x+dx,y+dy,x+dx,y+dy+1,'#178a3a')
for i,(c,b) in enumerate([('y',False),('p',True),('b',False),('g',False),('y',False)]):
    note(bx0+6+(i%2)*30, by0+24+(i//2)*24, c, blocked=b)
for i,c in enumerate('bpy'): note(bx0+76+(i%2)*30, by0+24+(i//2)*24, c)
for i,c in enumerate('gybp'): note(bx0+146+(i%2)*30, by0+24+(i//2)*24, c, done=True)
# epic progress bars on the board (game UI shorthand for the two project roles)
for i,(lbl,frac) in enumerate((('ARCHIVE',0.6),('ROADMAP',0.35))):
    y = by1-22+i*10
    cv.T(bx0+6,y,lbl,P_['suit'])
    cv.R(bx0+68,y+1,bx1-8,y+6,'#dde2e8'); cv.R(bx0+68,y+1,bx0+68+int((bx1-76-bx0)*frac),y+6,P_['accent'])
# a ticket being dragged, with its skill label from cv.json
lx,ly = 222,116
cv.R(lx+3,ly+3,lx+29,ly+23,'#9aa6b2'); note(lx,ly,'y')
cv.d.polygon([(lx+20,ly+14),(lx+20,ly+28),(lx+24,ly+24),(lx+28,ly+31),(lx+30,ly+30),(lx+26,ly+23),(lx+31,ly+23)],fill=C('#ffffff'),outline=C(UI['ink']))
lbl='STAKEHOLDER MANAGEMENT'; w=cv.tw(lbl)+10
cv.R(lx-60,ly-16,lx-60+w,ly-3,UI['ink']); cv.R(lx-59,ly-15,lx-61+w,ly-4,UI['navy']); cv.T(lx-55,ly-13,lbl,UI['gold_lt'])
# power-up tokens
def token(x,y,text):
    w = cv.tw(text)+14
    cv.ellipse([x-2,y-2,x+w+2,y+16],'#fff6c8'); cv.R(x+6,y,x+w-6,y+14,UI['ink']); cv.ellipse([x,y,x+14,y+14],UI['ink']); cv.ellipse([x+w-14,y,x+w,y+14],UI['ink'])
    cv.R(x+7,y+1,x+w-7,y+13,UI['gold']); cv.ellipse([x+1,y+1,x+13,y+13],UI['gold']); cv.ellipse([x+w-13,y+1,x+w-1,y+13],UI['gold'])
    cv.R(x+7,y+2,x+w-7,y+3,UI['gold_lt']); cv.T(x+7,y+4,text,UI['ink'])
token(372,58,'CSM'); token(380,82,'CMI L7')
# Jack in his suit beside the board
cv.paste(hero('suit'), 104, 201)
# HUD
cv.hud_bar(); cv.T(6,4,'4 DELIVERY',UI['paper']); cv.T(176,4,'SPRINT 0:42',UI['gold_lt']); cv.T(368,4,'DONE 4/14',UI['paper'])
cv.bottom_buttons('DRAG TO MOVE')
cv.save('out/pa_gameplay.png'); print('ok')
