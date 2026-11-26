"""Map and ops room for the Military level ("Operations").

A port of docs/art/source/scene_military.py and scene_opsroom.py: the Welsh
hills in the rain across a 1200px strip (hills and mist along the top, fields
with dry-stone walls, a mud track, sheep, sandbagged positions, tents, the
Sandhurst gate on the left and the ops bunker on the right), a lane in from
the left edge that becomes the track at a cattle grid in the boundary wall
(the rain starts once Jack crosses it), four small fingerposts named after
places on the Brecon training area, the ops-room
backdrop, two rain tiles (heavy and light) and military.json with every
position the scene needs. Objectives are referenced by cv.json item id only.
"""
import json
import math
import random

from PIL import Image

from px import Canvas, LEVELS, UI, JACK, C, tiny_text, tiny_width

M = LEVELS['Military']
H = 270
WORLD_W = 1200
FIELD_TOP, FIELD_BOTTOM = 72, 251
WALK_TOP, WALK_BOTTOM = 104, 246

# Primary objectives in LEVEL_DESIGN order (1-6), then bonus intel. Ids only.
PRIMARY = [
    dict(id='targeting', kind='sandbags', x=300, y=200),
    dict(id='adventurous-training', kind='tent', x=440, y=118),
    dict(id='wales', kind='sandbags', x=590, y=196),
    dict(id='specialist-equipment', kind='tent', x=720, y=120),
    dict(id='wessex-storm', kind='sandbags', x=860, y=206),
    dict(id='nato', kind='tent', x=1000, y=124),
]
INTEL = [dict(x=150, y=100), dict(x=260, y=224), dict(x=520, y=226), dict(x=582, y=98), dict(x=930, y=100), dict(x=1080, y=226)]
TRACK = [(0, 178), (40, 182), (180, 204), (300, 164), (420, 196), (560, 142), (700, 206), (840, 152), (980, 204), (1100, 172), (1160, 140)]
WALLS = [  # segments [(x0,y0),(x1,y1)]; collision rects are derived
    [(380, 72), (380, 150)], [(380, 212), (380, 251)],
    [(780, 72), (780, 170)], [(780, 206), (780, 251)],
    [(500, 128), (560, 130)], [(600, 132), (700, 134)],
    [(0, 140), (106, 147)], [(1030, 112), (1110, 118)],
    # boundary of the training area, with the cattle grid in the gap
    [(110, 72), (110, 176)], [(110, 208), (110, 251)],
]
# Cattle grid across the lane where it meets the boundary wall. Crossing it
# starts the rain (Military.js). x0..x1 straddles the wall at x 110-113.
GRID = dict(x=104, y=181, w=16, h=26)
# Fingerposts (post foot x, y; arm points +1 right or -1 left). Scenery only:
# place names on the Brecon training area, no claims about Jack.
SIGNS = [
    dict(text='DIXIES CORNER', x=452, y=176, dir=-1),
    dict(text='FARM 7', x=650, y=118, dir=1),
    dict(text='X-RANGE HILL', x=800, y=104, dir=1),
    dict(text='THE TRAVELATOR', x=1112, y=192, dir=1),
]
PUDDLES = [(130, 214, 9), (285, 178, 7), (392, 132, 6), (60, 200, 6), (640, 172, 8), (900, 226, 7), (1050, 196, 6)]
GATE = dict(x=200, y=140, w=12, h=110)  # pillars above and below the track; Jack walks between them
BUNKER = dict(x=1128, y=78, w=52, h=30)


def draw_map():
    rnd = random.Random(9)
    cv = Canvas((WORLD_W, H), M['grass'])
    W = WORLD_W
    # distant hills under mist (top band)
    cv.R(0, 16, W - 1, 70, '#9aa6ab')

    def ridge(base, amp, freq, phase, col):
        for x in range(W):
            h = int(base - amp * math.sin(x * freq + phase) - amp * 0.5 * math.sin(x * freq * 2.3 + phase * 1.7))
            cv.R(x, h, x, 70, col)

    ridge(46, 10, 0.018, 0.5, '#8a9a94'); ridge(56, 9, 0.025, 2.0, '#6f8a6a'); ridge(66, 6, 0.03, 4.0, M['grass_dk'])
    for y in range(30, 62, 2):
        for x in range((y // 2) % 2, W, 3 if y < 46 else 5):
            cv.P(x, y, M['mist'])
    # fields: patchwork tones
    cv.R(0, 70, W - 1, FIELD_BOTTOM, M['grass'])
    tones = [M['grass'], M['grass_lt'], '#557f43', M['grass']]
    xs = [0, 380, 780, W]
    for i in range(3):
        cv.polygon([(xs[i], 70), (xs[i + 1], 70), (xs[i + 1], 150 + i * 10), (xs[i], 160 - i * 10)], tones[(i + 1) % 4])
        cv.polygon([(xs[i], 160 - i * 10), (xs[i + 1], 150 + i * 10), (xs[i + 1], FIELD_BOTTOM), (xs[i], FIELD_BOTTOM)], tones[(i + 2) % 4])
    for y in range(70, FIELD_BOTTOM):
        for x in range(0, W):
            r = rnd.random()
            if r < 0.03:
                cv.P(x, y, M['grass_dk'])
            elif r < 0.045:
                cv.P(x, y, M['grass_lt'])

    # mud track with puddles
    for (x0, y0), (x1, y1) in zip(TRACK, TRACK[1:]):
        cv.line([x0, y0, x1, y1], '#8a6a4a', 13)
    for (x0, y0), (x1, y1) in zip(TRACK, TRACK[1:]):
        cv.line([x0, y0, x1, y1], M['mud'], 9)
    for (x0, y0), (x1, y1) in zip(TRACK, TRACK[1:]):
        for t in (0.3, 0.7):
            cv.R(int(x0 + (x1 - x0) * t) - 1, int(y0 + (y1 - y0) * t) - 1, int(x0 + (x1 - x0) * t) + 1, int(y0 + (y1 - y0) * t), '#4e3826')
    # outside the boundary the track is a tarmac lane: redraw it up to the grid
    gx0, gx1 = GRID['x'], GRID['x'] + GRID['w'] - 1
    (ax, ay), (bx, by) = TRACK[1], TRACK[2]
    lane = [TRACK[0], TRACK[1], (gx0 + 2, ay + (by - ay) * (gx0 + 2 - ax) / (bx - ax))]
    for a, b in zip(lane, lane[1:]):
        cv.line([*a, *b], UI['shadow'], 13)
    for a, b in zip(lane, lane[1:]):
        cv.line([*a, *b], M['slate_dk'], 9)
    for x in range(2, gx0, 5):
        cy = int(round(lane[0][1] + (x / 40) * 4 if x < 40 else ay + (by - ay) * (x - ax) / (bx - ax)))
        cv.P(x, cy + rnd.choice((-2, 0, 2)), M['slate'])
    # cattle grid: concrete frame, dark pit, steel bars across the direction of travel
    gy0, gy1 = GRID['y'], GRID['y'] + GRID['h'] - 1
    cv.R(gx0 - 1, gy0 - 1, gx1 + 1, gy1 + 1, UI['ink'])
    cv.R(gx0, gy0, gx1, gy1, '#a9a69b')
    cv.R(gx0, gy0, gx1, gy0, '#c3c0b4')
    cv.R(gx0 + 1, gy0 + 2, gx1 - 1, gy1 - 2, UI['ink'])
    for x in range(gx0 + 1, gx1, 2):
        cv.R(x, gy0 + 2, x, gy1 - 2, UI['mid'])
        cv.P(x, gy0 + 2, '#c3c0b4')
    for (x, y, w) in PUDDLES:
        cv.ellipse([x - w, y - w // 2, x + w, y + w // 2], M['slate']); cv.ellipse([x - w + 2, y - w // 2 + 1, x + w - 3, y + w // 2 - 2], '#8a989e')

    # dry-stone walls
    wall_rects = []

    def wall(p0, p1):
        n = int(max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1])) / 3) + 1
        for i in range(n):
            x = int(p0[0] + (p1[0] - p0[0]) * i / n); y = int(p0[1] + (p1[1] - p0[1]) * i / n)
            c = M['wall'] if i % 2 else '#a9a69b'
            cv.R(x, y + 2, x + 3, y + 3, UI['ink']); cv.R(x, y, x + 3, y + 2, c); cv.P(x, y, '#c3c0b4')
        x0, y0 = min(p0[0], p1[0]), min(p0[1], p1[1])
        x1, y1 = max(p0[0], p1[0]) + 4, max(p0[1], p1[1]) + 4
        wall_rects.append(dict(x=x0, y=y0, w=x1 - x0, h=y1 - y0))

    for a, b in WALLS:
        wall(a, b)

    # sheep and gorse
    def sheep(x, y, face_right=True):
        cv.ellipse([x - 1, y - 1, x + 9, y + 6], UI['ink']); cv.ellipse([x, y, x + 8, y + 5], '#ece8dc'); cv.P(x + 2, y + 1, '#ffffff'); cv.P(x + 5, y + 1, '#ffffff')
        hx = x + 8 if face_right else x - 2
        cv.R(hx, y + 1, hx + 2, y + 3, '#2a2a2e'); cv.R(x + 1, y + 6, x + 1, y + 7, '#2a2a2e'); cv.R(x + 6, y + 6, x + 6, y + 7, '#2a2a2e')

    for (x, y, f) in [(40, 96, True), (134, 112, False), (238, 94, True), (250, 232, False), (318, 226, True), (470, 210, False), (610, 90, True), (640, 236, False), (820, 232, True), (960, 94, False), (1100, 230, True), (1130, 236, False)]:
        sheep(x, y, f)
    for (x, y) in [(20, 128), (94, 128), (200, 118), (488, 152), (260, 242), (600, 240), (760, 100), (900, 240), (1060, 120), (1180, 230)]:
        cv.ellipse([x - 6, y - 4, x + 6, y + 4], '#2f5a2e'); cv.ellipse([x - 5, y - 4, x + 3, y + 1], M['grass_dk']); cv.P(x - 1, y - 2, '#e0c040'); cv.P(x + 2, y, '#e0c040')

    # objectives
    solids = list(wall_rects)
    soldiers = []

    def sandbags(cx, cy):
        for k in range(18):
            a = k * 2 * math.pi / 18; x = int(cx + 34 * math.cos(a)); y = int(cy + 20 * math.sin(a))
            if 1.2 < a < 1.9:
                continue
            cv.ellipse([x - 5, y - 3, x + 5, y + 3], UI['ink']); cv.ellipse([x - 4, y - 3, x + 4, y + 2], '#a8946a'); cv.R(x - 2, y - 2, x + 1, y - 2, '#c2ae82')
        for (x, y) in [(cx - 18, cy - 8), (cx - 8, cy - 8), (cx - 18, cy + 2)]:
            cv.R(x, y, x + 8, y + 7, '#9a7048'); cv.rect_outline(x, y, x + 8, y + 7, '#6b4a30'); cv.line([x, y, x + 8, y + 7], '#6b4a30')
        cv.R(cx + 4, cy - 6, cx + 24, cy + 6, '#6b4a30'); cv.R(cx + 5, cy - 5, cx + 23, cy + 4, '#d8d0a8'); cv.line([cx + 7, cy - 2, cx + 20, cy], '#5e8c4a'); cv.P(cx + 12, cy - 1, UI['red'])
        soldiers.append(dict(x=cx + 30, y=cy + 2, flip=True)); soldiers.append(dict(x=cx + 12, y=cy - 14, flip=True))

    def tent(cx, cy):
        cv.R(cx - 20, cy - 12, cx + 20, cy + 10, UI['ink']); cv.R(cx - 19, cy - 11, cx + 19, cy - 1, '#8c7f5e'); cv.R(cx - 19, cy - 1, cx + 19, cy + 9, '#7a6e50'); cv.R(cx - 19, cy - 2, cx + 19, cy - 1, '#5e5a3e')
        for x in (cx - 18, cx + 18):
            cv.R(x, cy + 10, x, cy + 14, '#5e5a3e')
        for (x, y) in [(cx + 24, cy + 2), (cx + 24, cy + 10)]:
            cv.R(x, y, x + 8, y + 7, '#9a7048'); cv.rect_outline(x, y, x + 8, y + 7, '#6b4a30'); cv.line([x, y, x + 8, y + 7], '#6b4a30')
        solids.append(dict(x=cx - 20, y=cy - 12, w=41, h=22))
        soldiers.append(dict(x=cx - 28, y=cy + 12, flip=False))

    for o in PRIMARY:
        (sandbags if o['kind'] == 'sandbags' else tent)(o['x'], o['y'])
    # intel crates with a map case on top
    for c in INTEL:
        x, y = c['x'], c['y']
        cv.R(x - 5, y - 4, x + 5, y + 4, UI['ink']); cv.R(x - 4, y - 3, x + 4, y + 3, '#9a7048'); cv.line([x - 4, y - 3, x + 4, y + 3], '#6b4a30'); cv.R(x - 2, y - 6, x + 2, y - 4, '#3a3644')

    # Sandhurst gate: a stone pillar above and below the track, a chain between, a brass plate
    g = GATE
    for py in (g['y'], g['y'] + g['h'] - 32):
        cv.R(g['x'], py, g['x'] + g['w'] - 1, py + 31, UI['ink']); cv.R(g['x'] + 1, py + 1, g['x'] + g['w'] - 2, py + 30, '#a9a69b'); cv.R(g['x'] + 1, py + 1, g['x'] + g['w'] - 2, py + 4, '#c3c0b4')
        solids.append(dict(x=g['x'], y=py, w=g['w'], h=32))
    for y in range(g['y'] + 32, g['y'] + g['h'] - 32, 3):
        cv.P(g['x'] + g['w'] // 2, y, '#6a6a6a')
    cv.R(g['x'] + 3, g['y'] + 8, g['x'] + g['w'] - 4, g['y'] + 14, UI['gold'])

    # fingerposts: wooden post, paper arm with an arrow tip, tiny ink lettering
    signs = []
    for sg in SIGNS:
        px_, py_ = sg['x'], sg['y']
        top = py_ - 18
        cv.ellipse([px_ - 4, py_ - 2, px_ + 3, py_ + 1], M['grass_dk'])
        cv.R(px_ - 2, top, px_ + 1, py_, UI['ink']); cv.R(px_ - 1, top + 1, px_, py_ - 1, '#8a6a4a'); cv.R(px_ - 1, top + 1, px_ - 1, py_ - 1, '#a8865e')
        tw = tiny_width(sg['text']); aw = tw + 6; ah = 9; ay0 = top + 1
        if sg['dir'] > 0:
            ax0 = px_ + 2; ax1 = ax0 + aw - 1; tip = range(1, 5); tx = ax0 + 3
        else:
            ax1 = px_ - 3; ax0 = ax1 - aw + 1; tip = range(-1, -5, -1); tx = ax0 + 3
        cv.R(ax0, ay0, ax1, ay0 + ah - 1, UI['ink']); cv.R(ax0 + 1, ay0 + 1, ax1 - 1, ay0 + ah - 2, UI['paper'])
        edge = ax1 if sg['dir'] > 0 else ax0
        for k in tip:
            d = abs(k)
            cv.R(edge + k, ay0 + d, edge + k, ay0 + ah - 1 - d, UI['ink'])
            if d < 4:
                cv.R(edge + k - (1 if k > 0 else -1), ay0 + d, edge + k - (1 if k > 0 else -1), ay0 + ah - 1 - d, UI['paper'])
        cv.R(ax0 + 1, ay0 + ah - 2, ax1 - 1, ay0 + ah - 2, '#d9d2bf')  # shade under the lettering
        tiny_text(cv, tx, ay0 + 2, sg['text'], UI['ink'])
        x_lo = min(ax0, edge + min(tip)); x_hi = max(ax1, edge + max(tip))
        signs.append(dict(text=sg['text'], x=px_, y=py_, arm=dict(x=x_lo, y=ay0, w=x_hi - x_lo + 1, h=ah)))

    # ops room bunker (finale) on the right
    b = BUNKER
    cv.R(b['x'], b['y'], b['x'] + b['w'], b['y'] + b['h'], UI['ink']); cv.R(b['x'] + 1, b['y'] + 1, b['x'] + b['w'] - 1, b['y'] + b['h'] - 2, '#6e7a80'); cv.R(b['x'] + 1, b['y'] + 1, b['x'] + b['w'] - 1, b['y'] + 5, '#8a989e')
    for x in range(b['x'] + 4, b['x'] + b['w'] - 2, 6):
        cv.R(x, b['y'] + 6, x, b['y'] + b['h'] - 2, '#5a656b')
    dx = b['x'] + b['w'] // 2
    cv.R(dx - 6, b['y'] + 12, dx + 6, b['y'] + b['h'] - 1, '#2a3440'); cv.R(dx - 5, b['y'] + 14, dx + 5, b['y'] + b['h'] - 2, M['screen_cyan'])
    cv.R(dx - 14, b['y'] + 2, dx + 14, b['y'] + 12, UI['navy'])
    solids.append(dict(x=b['x'], y=b['y'], w=b['w'] + 1, h=b['h'] - 6))
    door = dict(x=dx - 10, y=b['y'] + b['h'] - 6, w=20, h=14)

    # overcast tint, baked in
    cv.img = Image.blend(cv.img, Image.new('RGBA', cv.img.size, C('#4a5868') + (255,)), 0.16)
    cv.refresh()
    return cv, dict(solids=solids, soldiers=soldiers, door=door, signs=signs, opsSign=dict(x=dx - 11, y=b['y'] + 4))


def draw_ops():
    rnd = random.Random(21)
    W = 480
    cv = Canvas((W, H), M['ops_bg'])
    cv.R(0, 16, W - 1, 128, M['ops_bg'])
    cv.R(0, 128, W - 1, 251, M['ops_panel'])
    for y in range(136, 251, 16):
        cv.R(0, y, W - 1, y, '#16233a')
    for x in range(0, W, 24):
        cv.R(x, 128, x, 251, '#16233a')
    cv.R(0, 124, W - 1, 128, '#2a3a55')

    def screen(x0, y0, x1, y1):
        cv.R(x0 - 2, y0 - 2, x1 + 2, y1 + 2, '#2a3a55'); cv.R(x0 - 1, y0 - 1, x1 + 1, y1 + 1, UI['ink']); cv.R(x0, y0, x1, y1, '#0a1420')

    screen(12, 24, 148, 74)
    cv.R(12, 24, 148, 74, '#14301f')
    for k in range(6):
        cv.d.arc([20 + k * 6, 30 + k * 3, 140 - k * 6, 70 - k * 2], 200, 340, fill=C('#2a5a3a') + (255,))
    cv.line([12, 60, 60, 50, 100, 58, 148, 46], '#2a6a9a', 2)
    for (x, y) in [(40, 40), (90, 36), (120, 62)]:
        cv.R(x - 1, y - 1, x + 1, y + 1, M['screen_cyan'])
    cv.polygon([(76, 44), (80, 40), (84, 44), (80, 48)], M['screen_amber'])
    screen(166, 24, 312, 74)  # accuracy meter: drawn in-game
    screen(330, 24, 468, 74)  # headline stats: lettered in-game
    screen(12, 86, 100, 118)
    cv.ellipse([30, 88, 82, 116], None, outline=M['screen_green']); cv.ellipse([44, 95, 68, 109], None, outline='#2a6a4a')
    cv.line([56, 102, 78, 92], M['screen_green']); cv.P(70, 98, M['screen_green']); cv.P(44, 110, M['screen_amber'])
    screen(118, 86, 250, 118)
    pts = [(122, 112), (140, 108), (156, 110), (172, 100), (190, 102), (206, 94), (224, 96), (246, 90)]
    cv.line(sum(([x, y] for x, y in pts), []), M['screen_amber'])
    for x in range(122, 250, 16):
        cv.P(x, 116, '#2a3a55')
    screen(268, 86, 468, 118)
    for i, y in enumerate(range(90, 116, 5)):
        w = rnd.randint(60, 180); cv.R(274, y, 274 + w, y + 1, [M['screen_cyan'], M['screen_green'], '#6a8aa8'][i % 3])
    for x0 in (20, 150, 290):
        cv.R(x0, 132, x0 + 150, 142, '#3a4a62'); cv.R(x0, 142, x0 + 150, 144, UI['ink'])
        for k in range(3):
            mx = x0 + 12 + k * 48
            cv.R(mx, 126, mx + 18, 133, UI['ink']); cv.R(mx + 1, 127, mx + 17, 132, [M['screen_cyan'], M['screen_green'], M['screen_amber']][(k + x0) % 3])
            hx = mx + 9
            cv.ellipse([hx - 6, 146, hx + 6, 156], M['camo_b']); cv.ellipse([hx - 4, 140, hx + 4, 148], JACK['hair_dk'] if k % 2 else '#3a2a22')
    for x in range(0, W, 3):
        if rnd.random() < 0.4:
            cv.P(x, 131, '#2f5f7a')
    cv.R(150, 170, 330, 222, UI['ink']); cv.R(152, 172, 328, 218, '#6b4a30'); cv.R(156, 176, 324, 214, '#3f6b3a')
    for k in range(5):
        cv.d.arc([164 + k * 10, 180 + k * 4, 316 - k * 10, 212 - k * 3], 180, 360, fill=C('#5e8c4a') + (255,))
    cv.line([156, 200, 200, 190, 240, 196, 324, 186], '#2a6a9a', 2)
    for (x, y, c) in [(190, 186, UI['red']), (236, 204, UI['red']), (282, 184, '#3fd0e0'), (300, 204, '#3fd0e0')]:
        cv.R(x - 2, y - 2, x + 2, y + 2, UI['ink']); cv.R(x - 1, y - 1, x + 1, y + 1, c)
    cv.R(152, 218, 328, 222, '#4e3826')
    trays = []
    for i in range(3):
        x0 = 24 + i * 148
        cv.R(x0, 226, x0 + 132, 250, UI['ink']); cv.R(x0 + 1, 227, x0 + 131, 249, UI['navy']); cv.rect_outline(x0 + 3, 229, x0 + 129, 247, UI['gold'])
        trays.append(dict(x=x0, y=226, w=133, h=25))
    layout = dict(
        meter=dict(x=174, y=46, w=130, h=12, title=dict(x=174, y=30), lo=dict(x=174, y=63), hi=dict(x=304, y=63)),
        stats=dict(x=340, y=32, lineH=22),
        trays=trays,
        spawn=dict(x=350, y=158, w=92, h=28),
        jack=dict(x=131, y=216),
    )
    return cv, layout


def draw_rain(density, seed):
    rnd = random.Random(seed)
    cv = Canvas((64, 64))
    for _ in range(density):
        x = rnd.randint(0, 63); y = rnd.randint(0, 63)
        for k in range(4):
            cv.P((x - k // 2) % 64, (y + k) % 64, M['rain'])
    return cv


def build(out_dir):
    cv, info = draw_map(); cv.save(out_dir / 'mil_map.png')
    ops, ops_layout = draw_ops(); ops.save(out_dir / 'mil_ops.png')
    draw_rain(26, 3).save(out_dir / 'rain_heavy.png')
    draw_rain(7, 4).save(out_dir / 'rain_light.png')
    layout = dict(
        width=WORLD_W, height=H,
        walk=dict(top=WALK_TOP, bottom=WALK_BOTTOM, left=8, right=WORLD_W - 8),
        start=dict(x=58, y=189),
        grid=GRID,
        signs=info['signs'],
        gate=dict(x=GATE['x'], y=GATE['y'], w=GATE['w'], h=GATE['h']),
        primary=PRIMARY,
        intel=INTEL,
        puddles=[dict(x=x, y=y, w=w) for (x, y, w) in PUDDLES],
        solids=info['solids'],
        soldiers=info['soldiers'],
        door=info['door'],
        opsSign=info['opsSign'],
        ops=ops_layout,
    )
    (out_dir / 'military.json').write_text(json.dumps(layout, indent=1))
    return layout
