import sys, random, math
sys.path.insert(0,'.')
from px import *
M = LEVELS['Military']; rnd = random.Random(21)
cv = Canvas(M['ops_bg'])
# back wall and floor
cv.R(0,16,W-1,128,M['ops_bg'])
cv.R(0,128,W-1,251,M['ops_panel'])
for y in range(136,251,16): cv.R(0,y,W-1,y,'#16233a')
for x in range(0,W,24): cv.R(x,128,x,251,'#16233a')
cv.R(0,124,W-1,128,'#2a3a55')
def screen(x0,y0,x1,y1):
    cv.R(x0-2,y0-2,x1+2,y1+2,'#2a3a55'); cv.R(x0-1,y0-1,x1+1,y1+1,UI['ink']); cv.R(x0,y0,x1,y1,'#0a1420')
# 1: map screen
screen(12,24,148,74)
cv.R(12,24,148,74,'#14301f')
for k in range(6):
    cv.d.arc([20+k*6,30+k*3,140-k*6,70-k*2],200,340,fill=C('#2a5a3a'))
cv.line([12,60,60,50,100,58,148,46],'#2a6a9a',2)
for (x,y) in [(40,40),(90,36),(120,62)]: cv.R(x-1,y-1,x+1,y+1,M['screen_cyan'])
cv.d.polygon([(76,44),(80,40),(84,44),(80,48)],fill=C(M['screen_amber']))
# 2: accuracy meter screen (cv.json stat: 40% -> 95% system accuracy)
screen(166,24,312,74)
cv.T(174,30,'SYSTEM ACCURACY',M['screen_cyan'])
cv.R(174,46,304,58,'#1d2c44'); cv.R(174,46,174+int(130*0.95),58,M['screen_green'])
cv.R(174+int(130*0.40),44,174+int(130*0.40),60,M['screen_amber'])
cv.T(174,63,'40%',M['screen_amber']); cv.T(272,63,'95%',M['screen_green'])
# 3: headline stats screen
screen(330,24,468,74)
cv.T(340,32,'£11.4M',M['screen_green'],PS16); cv.T(340,54,'600+',M['screen_cyan'],PS16)
# lower row: radar, graph, log
screen(12,86,100,118)
cv.ellipse([30,88,82,116],None,outline=M['screen_green']); cv.ellipse([44,95,68,109],None,outline='#2a6a4a')
cv.line([56,102,78,92],M['screen_green']); cv.P(70,98,M['screen_green']); cv.P(44,110,M['screen_amber'])
screen(118,86,250,118)
pts=[(122,112),(140,108),(156,110),(172,100),(190,102),(206,94),(224,96),(246,90)]
cv.line(sum(([x,y] for x,y in pts),[]),M['screen_amber'])
for x in range(122,250,16): cv.P(x,116,'#2a3a55')
screen(268,86,468,118)
for i,y in enumerate(range(90,116,5)):
    w = rnd.randint(60,180); cv.R(274,y,274+w,y+1,[M['screen_cyan'],M['screen_green'],'#6a8aa8'][i%3])
# desks with operators facing the screens
for x0 in (20,150,290):
    cv.R(x0,132,x0+150,142,'#3a4a62'); cv.R(x0,142,x0+150,144,UI['ink'])
    for k in range(3):
        mx = x0+12+k*48
        cv.R(mx,126,mx+18,133,UI['ink']); cv.R(mx+1,127,mx+17,132,[M['screen_cyan'],M['screen_green'],M['screen_amber']][(k+x0)%3])
        hx = mx+9                                   # operator seen from behind
        cv.ellipse([hx-6,146,hx+6,156],M['camo_b']); cv.ellipse([hx-4,140,hx+4,148],JACK['hair_dk'] if k%2 else '#3a2a22')
# screen glow on desks
for x in range(0,W,3):
    if rnd.random()<0.4: cv.P(x,131,'#2f5f7a')
# central map table
cv.R(150,170,330,222,UI['ink']); cv.R(152,172,328,218,'#6b4a30'); cv.R(156,176,324,214,'#3f6b3a')
for k in range(5): cv.d.arc([164+k*10,180+k*4,316-k*10,212-k*3],180,360,fill=C('#5e8c4a'))
cv.line([156,200,200,190,240,196,324,186],'#2a6a9a',2)
for (x,y,c) in [(190,186,UI['red']),(236,204,UI['red']),(282,184,'#3fd0e0'),(300,204,'#3fd0e0')]:
    cv.R(x-2,y-2,x+2,y+2,UI['ink']); cv.R(x-1,y-1,x+1,y+1,c)
cv.R(152,218,328,222,'#4e3826')
# Jack at the table
cv.ellipse([122,212,140,218],None,outline=UI['gold_lt'])
cv.paste(jack_topdown_military(), 125, 198); gold_star(cv,128,188)
# mini-game trays (game UI) and a task card being dragged
for i,lbl in enumerate(('PLAN','RESOURCE','DELIVER')):
    x0 = 24+i*148
    cv.R(x0,226,x0+132,250,UI['ink']); cv.R(x0+1,227,x0+131,249,UI['navy']); cv.d.rectangle([x0+3,229,x0+129,247],outline=C(UI['gold']))
    cv.T(x0+66-cv.tw(lbl)//2,234,lbl,UI['gold_lt'])
cv.R(352,160,446,190,UI['ink']); cv.R(350,158,442,186,UI['paper']); cv.R(350,158,442,165,M['screen_amber'])
cv.T(356,170,'NEW TASK',UI['ink']); cv.R(356,180,420,181,'#8b8794')
cv.d.polygon([(432,180),(432,194),(436,190),(440,197),(442,196),(438,189),(443,189)],fill=C('#ffffff'),outline=C(UI['ink']))
# HUD
cv.hud_bar(); cv.T(6,4,'3 OPS ROOM',UI['paper']); cv.T(176,4,'SORT THE TASKS',UI['gold_lt']); cv.T(380,4,'TIME 0:14',UI['paper'])
cv.bottom_buttons('DRAG TO A TRAY')
cv.save('out/military_opsroom.png'); print('ok')
