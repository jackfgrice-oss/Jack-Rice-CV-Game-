"""Scenery and layout for the Background level ("Pre-season").

A port of docs/art/source/scene_background.py stretched across a 1440px world
(three 480px screens: campus, gym, London). Writes three parallax layers, the
pickup icons and a layout JSON that the Phaser scene reads for collisions,
pickups, the gym door, checkpoints and the flag. No CV text lives here: pickups
are referenced by cv.json key only.
"""
import json
import math
import random

from px import Canvas, LEVELS, UI, gold_star

B = LEVELS['Background']
W, H = 480, 270
WORLD_W = 1440
GROUND = 215  # pavement top: the player's feet rest here


# ---- sky (fixed behind everything) ------------------------------------------
def draw_sky():
    cv = Canvas((W, H), B['sky'])
    cv.dither_band(110, 175, B['sky'], B['sky_lt'])
    cv.R(0, 176, W - 1, H - 1, B['sky_lt'])

    def cloud(x, y, w):
        for i in range(0, w, 6):
            r = 5 + (3 if 0 < i < w - 6 else 0)
            cv.ellipse([x + i, y - r, x + i + 12, y + r // 2], '#ffffff')
        cv.R(x + 2, y, x + w + 8, y + 2, '#e8f6fc')

    cloud(30, 40, 40); cloud(200, 30, 54); cloud(380, 48, 36)
    return cv


# ---- far skyline (parallax 0.5, 960 wide) -----------------------------------
def draw_far():
    cv = Canvas((960, H))
    FAR, FAR2 = B['tower'], '#7d8fbd'
    rnd = random.Random(7)
    x = 0
    while x < 600:
        w = rnd.choice([26, 30, 36, 40, 44, 50])
        h = rnd.choice([52, 60, 64, 70, 80, 88, 96, 104])
        cv.R(x, 190 - h, x + w, 190, FAR2)
        x += w + rnd.choice([2, 4, 8])
    # London landmarks sit in the right half so they appear over the last zone
    ox = 560
    for x0, w, h in [(0, 40, 60), (36, 30, 80), (70, 44, 52), (118, 26, 96), (150, 40, 70), (196, 30, 88), (230, 50, 64), (286, 26, 104)]:
        cv.R(ox + x0, 190 - h, ox + x0 + w, 190, FAR2)
    cv.R(ox + 330, 92, ox + 340, 190, FAR); cv.R(ox + 328, 104, ox + 342, 108, FAR); cv.R(ox + 333, 80, ox + 337, 92, FAR); cv.P(ox + 335, 78, FAR)
    cv.ellipse([ox + 331, 110, ox + 339, 118], B['stone']); cv.P(ox + 335, 112, FAR); cv.P(ox + 336, 114, FAR)
    cv.ellipse([ox + 380, 96, ox + 440, 156], None, outline=FAR, width=2)
    for k in range(8):
        a = k * math.pi / 4
        cv.line([ox + 410, 126, ox + 410 + int(29 * math.cos(a)), 126 + int(29 * math.sin(a))], FAR)
    cv.R(ox + 408, 150, ox + 412, 190, FAR)
    cv.polygon([(ox + 450, 70), (ox + 432, 190), (ox + 470, 190)], FAR)
    for x0, w, h in [(348, 26, 70), (470, 10, 60)]:
        cv.R(ox + x0, 190 - h, ox + x0 + w, 190, FAR)
    # ground haze under the skyline so the mid layer's gaps don't show sky
    cv.R(0, 190, 959, H - 1, FAR2)
    return cv


# ---- mid layer: buildings, street furniture, pavement, road -----------------
def draw_mid():
    cv = Canvas((WORLD_W, H))
    solids = []
    decor = {}

    def brick_wall(x0, y0, x1, y1):
        cv.R(x0, y0, x1, y1, B['brick'])
        for y in range(y0, y1, 4):
            cv.R(x0, y, x1, y, B['brick_dk'])
            off = 0 if (y // 4) % 2 else 4
            for x in range(x0 + off, x1, 8):
                cv.P(x, y + 1, B['brick_dk']); cv.P(x, y + 2, B['brick_dk'])

    def window(x, y, w=10, h=16, arch=True):
        cv.R(x - 1, y - 1, x + w, y + h, B['stone']); cv.R(x, y, x + w - 1, y + h - 1, B['window']); cv.R(x, y, x + 2, y + h - 1, '#a8dcef')
        cv.R(x + w // 2, y, x + w // 2, y + h - 1, B['stone']); cv.R(x, y + h // 2, x + w - 1, y + h // 2, B['stone'])
        if arch:
            cv.ellipse([x - 1, y - 5, x + w, y + 4], B['stone']); cv.ellipse([x, y - 4, x + w - 1, y + 3], B['window'])

    def tree(x, y):
        cv.R(x - 1, y - 10, x + 1, y, '#6b4f36'); cv.ellipse([x - 10, y - 30, x + 10, y - 8], B['tree_dk']); cv.ellipse([x - 8, y - 30, x + 7, y - 12], B['tree']); cv.P(x - 3, y - 24, '#7fd07f')

    def bench(x):
        cv.R(x, 204, x + 28, 206, '#a47d57'); cv.R(x, 200, x + 28, 201, '#a47d57'); cv.R(x + 2, 207, x + 3, 214, '#3a3644'); cv.R(x + 25, 207, x + 26, 214, '#3a3644')
        solids.append(dict(x=x, y=200, w=29, h=15, kind='bench'))

    def crate(x, y):
        cv.R(x, y, x + 15, y + 15, '#c9a27a'); cv.rect_outline(x, y, x + 15, y + 15, '#8a6a4a'); cv.line([x, y, x + 15, y + 15], '#8a6a4a')
        solids.append(dict(x=x, y=y, w=16, h=16, kind='crate'))

    # ---------------- campus (0-480)
    brick_wall(0, 110, 170, 215); cv.R(0, 104, 170, 110, '#5a5c66'); cv.R(0, 110, 170, 112, B['stone']); cv.R(0, 160, 170, 162, B['stone'])
    brick_wall(66, 62, 104, 110); cv.polygon([(62, 62), (85, 40), (108, 62)], '#5a5c66'); cv.R(66, 62, 104, 64, B['stone'])
    cv.ellipse([77, 72, 93, 88], B['stone']); cv.ellipse([79, 74, 91, 86], '#ffffff'); cv.line([85, 80, 85, 76], UI['ink']); cv.line([85, 80, 88, 80], UI['ink'])
    for x in range(10, 170, 22):
        if 64 < x < 104:
            continue
        window(x, 122); window(x, 172)
    window(80, 94, 10, 12)
    cv.R(60, 186, 110, 215, B['brick_dk']); cv.R(64, 190, 106, 215, '#3a2a2a'); cv.ellipse([60, 178, 110, 198], B['stone']); cv.ellipse([64, 182, 106, 200], '#3a2a2a')
    cv.R(52, 170, 118, 177, UI['navy'])
    decor['campus_sign'] = dict(x=58, y=170)  # "CAMPUS" is lettered in-game with the pixel font
    # a second, plainer campus block so the zone fills its screen
    brick_wall(176, 140, 290, 215); cv.R(176, 134, 290, 140, '#5a5c66'); cv.R(176, 140, 290, 142, B['stone'])
    for x in range(184, 284, 22):
        window(x, 150, 10, 14, False); window(x, 180, 10, 14, False)
    cv.R(222, 192, 246, 215, '#3a2a2a'); cv.R(224, 194, 244, 215, '#5a4a4a')
    tree(30, 215); tree(150, 215); tree(300, 215); tree(430, 215)
    bench(112)
    crate(300, 199); crate(316, 199); crate(308, 183)
    # low wall with railings between campus and gym
    cv.R(340, 196, 470, 215, B['stone']); cv.R(340, 194, 470, 196, '#bfb6a2')
    for x in range(346, 470, 8):
        cv.R(x, 182, x, 194, '#3a3644')
    cv.R(340, 181, 470, 182, '#3a3644')

    # ---------------- gym (480-960)
    gx = 540
    cv.R(gx, 120, gx + 110, 215, '#4b4d55'); cv.R(gx, 116, gx + 110, 120, '#3a3644')
    cv.R(gx + 8, 150, gx + 102, 205, '#9fd3e8')
    for x in range(gx + 8, gx + 103, 24):
        cv.R(x, 150, x + 1, 205, '#3a3644')
    for x in (gx + 18, gx + 42, gx + 66, gx + 86):
        cv.R(x, 186, x + 10, 188, '#3a3644'); cv.R(x, 183, x + 1, 191, '#3a3644'); cv.R(x + 9, 183, x + 10, 191, '#3a3644')
    cv.R(gx + 14, 196, gx + 98, 198, '#6d6f78')
    # entrance door (the role card trigger)
    cv.R(gx + 8, 176, gx + 30, 215, '#3a3644'); cv.R(gx + 10, 178, gx + 28, 215, '#bfe4f7'); cv.R(gx + 19, 178, gx + 19, 215, '#3a3644'); cv.R(gx + 24, 196, gx + 25, 200, UI['gold'])
    door = dict(x=gx + 8, y=176, w=22, h=39)
    cv.R(gx + 20, 126, gx + 90, 142, UI['red'])
    decor['gym_sign'] = dict(x=gx + 38, y=131)
    cv.R(gx + 68, 132, gx + 80, 134, UI['paper']); cv.R(gx + 67, 129, gx + 69, 137, UI['paper']); cv.R(gx + 79, 129, gx + 81, 137, UI['paper'])
    cv.R(gx, 144, gx + 110, 147, UI['navy'])
    for x in range(gx, gx + 111, 8):
        cv.R(x, 147, x + 3, 150, UI['navy'])
    solids.append(dict(x=gx, y=144, w=111, h=4, kind='awning'))
    # shops either side of the gym
    for i, (col, top, x0) in enumerate([('#d9735a', 130, 480), (B['stone'], 124, 660), ('#5fb3a8', 134, 700), ('#b5473a', 128, 740)]):
        w = 60 if i == 0 else 40
        cv.R(x0, top, x0 + w - 1, 215, col); cv.R(x0, top - 3, x0 + w - 1, top, '#5a5c66')
        for yy in (top + 8, top + 30):
            window(x0 + 6, yy, 10, 14, False)
            if w > 40:
                window(x0 + 30, yy, 10, 14, False)
        cv.R(x0 + 2, 186, x0 + w - 3, 190, ['#2f8a4f', UI['red'], UI['navy'], '#2f8a4f'][i])
        cv.R(x0 + 4, 192, x0 + w - 5, 213, '#9fd3e8'); cv.R(x0 + w // 2 - 1, 192, x0 + w // 2 + 1, 213, '#5a5c66')
    tree(820, 215); tree(930, 215)
    crate(780, 199)
    bench(860)

    # ---------------- London (960-1440)
    for i, (col, top) in enumerate([('#d9735a', 128), (B['stone'], 118), ('#5fb3a8', 132), ('#b5473a', 122), (B['stone'], 128), ('#5fb3a8', 124), ('#d9735a', 130)]):
        x0 = 1000 + i * 36
        cv.R(x0, top, x0 + 35, 215, col); cv.R(x0, top - 3, x0 + 35, top, '#5a5c66')
        for yy in (top + 8, top + 30):
            window(x0 + 5, yy, 10, 14, False); window(x0 + 21, yy, 10, 14, False)
        cv.R(x0 + 2, 186, x0 + 33, 190, ['#2f8a4f', UI['red'], UI['navy'], '#2f8a4f', UI['red'], UI['navy'], '#2f8a4f'][i])
        cv.R(x0 + 4, 192, x0 + 31, 213, '#9fd3e8'); cv.R(x0 + 16, 192, x0 + 19, 213, '#5a5c66')
    # park railings and trees before the finish
    cv.R(1260, 181, 1440, 182, '#3a3644')
    for x in range(1264, 1440, 8):
        cv.R(x, 182, x, 214, '#3a3644')
    cv.R(1260, 213, 1440, 215, '#3a3644')
    tree(1290, 215); tree(1360, 215); tree(1420, 215)
    crate(1120, 199); crate(1136, 199); crate(1128, 183)
    bench(1220)

    # ---------------- pavement and road (whole world)
    cv.R(0, 215, WORLD_W - 1, 229, '#d9d2c0')
    for x in range(0, WORLD_W, 16):
        cv.R(x, 216, x, 228, '#bfb6a2')
    cv.R(0, 229, WORLD_W - 1, 231, '#8b8794'); cv.R(0, 232, WORLD_W - 1, 269, B['road'])
    for x in range(0, WORLD_W, 32):
        cv.R(x, 245, x + 15, 246, '#f4f4f4')
    return cv, solids, door, decor


# ---- pickups, flag -----------------------------------------------------------
def draw_tokens():
    out = {}
    cv = Canvas((16, 16))
    cv.ellipse([0, 0, 14, 14], '#fff6c8'); cv.ellipse([1, 1, 13, 13], UI['gold']); cv.ellipse([3, 3, 11, 11], UI['gold_lt'])
    gold_star(cv, 5, 5, UI['gold'])
    out['token_trait'] = cv

    cv = Canvas((28, 24))
    cv.ellipse([0, 0, 26, 22], '#fff6c8')
    x, y = 13, 11
    cv.polygon([(x - 8, y), (x, y - 4), (x + 8, y), (x, y + 4)], UI['ink']); cv.R(x - 4, y + 2, x + 4, y + 6, UI['ink']); cv.line([x, y, x + 7, y + 3], UI['gold']); cv.R(x + 7, y + 3, x + 7, y + 7, UI['gold'])
    out['token_ba'] = cv

    cv = Canvas((16, 16))
    for r, c in ((7, UI['red']), (5, '#ffffff'), (3, UI['red']), (1, '#ffffff')):
        cv.ellipse([7 - r, 7 - r, 7 + r, 7 + r], c)
    out['token_target'] = cv

    cv = Canvas((16, 16))  # a signed contract: paper, lines, gold seal
    cv.R(2, 0, 13, 15, UI['ink']); cv.R(3, 1, 12, 14, UI['paper'])
    for yy in (4, 7, 10):
        cv.R(5, yy, 10, yy, UI['mid'])
    cv.ellipse([8, 10, 12, 14], UI['gold'])
    out['token_contract'] = cv

    cv = Canvas((24, 120))  # finish flag
    cv.R(2, 0, 4, 119, UI['mid']); cv.R(2, 0, 2, 119, UI['paper'])
    cv.polygon([(5, 2), (23, 10), (5, 18)], UI['red']); cv.polygon([(5, 4), (19, 10), (5, 16)], UI['gold_lt'])
    out['flag'] = cv
    return out


def build(out_dir):
    sky = draw_sky(); sky.save(out_dir / 'bg_sky.png')
    far = draw_far(); far.save(out_dir / 'bg_far.png')
    mid, solids, door, decor = draw_mid(); mid.save(out_dir / 'bg_mid.png')
    for name, cv in draw_tokens().items():
        cv.save(out_dir / f'{name}.png')

    # Collectable positions (centre x, bottom y). Keys are cv.json keys.
    pickups = [
        dict(key='tagline:0', icon='token_trait', x=128, y=190),
        dict(key='qual:ba', icon='token_ba', x=316, y=176),
        dict(key='tagline:1', icon='token_trait', x=624, y=134),
        dict(key='item:dw-targets', icon='token_target', x=788, y=193),
        dict(key='item:dw-partnerships', icon='token_contract', x=1136, y=176),
        dict(key='tagline:2', icon='token_trait', x=1234, y=190),
    ]
    layout = dict(
        width=WORLD_W,
        height=H,
        ground=GROUND,
        zones=[dict(id='campus', from_=0, to=480), dict(id='gym', from_=480, to=960), dict(id='london', from_=960, to=WORLD_W)],
        checkpoints=[24, 500, 980],
        solids=solids,
        door=dict(**door, role='dw-sales'),
        flag=dict(x=1400),
        pickups=pickups,
        decor=decor,
        far=dict(width=far.w, factor=0.5),
    )
    for z in layout['zones']:
        z['from'] = z.pop('from_')
    (out_dir / 'background.json').write_text(json.dumps(layout, indent=1))
    return layout
