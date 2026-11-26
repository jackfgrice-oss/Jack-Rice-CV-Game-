"""Field, stands and crowd for the Football level ("Game day").

A port of docs/art/source/football_frame.py across a full 100-yard field
(9.6px per yard, 48px stripes, 5-yard end zones) in three lightings: day,
dusk and floodlit night. Also writes football.json with the geometry the
scene uses. Players, routes, markers and HUD are drawn in-game.
"""
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from px import ROOT, Canvas, LEVELS, SKIN, TEAMS, UI, C

F = LEVELS['Football']
H = 270
PX_PER_YARD = 9.6
EZ = 48  # end zone depth in px (5 yards)
FIELD_W = int(100 * PX_PER_YARD)  # 960
WORLD_W = FIELD_W + 2 * EZ  # 1056
TOP, BOTTOM = 86, 249  # pitch rows
FONT = ImageFont.truetype(str(Path(__file__).parent / 'fonts' / 'PressStart2P.ttf'), 16)
LOGO = ROOT / 'public' / 'assets' / 'brand' / 'helmet_64.png'

LIGHT = {
    'day': dict(stand='#2a2c34', pitch_a=F['pitch_a'], pitch_b=F['pitch_b'], pitch_dk=F['pitch_dk'], crowd_dim=0, sky=None, lights=False),
    'dusk': dict(stand='#23232e', pitch_a='#357f36', pitch_b='#3d8c3f', pitch_dk='#245f28', crowd_dim=1, sky='#5a3f6e', lights=False),
    'night': dict(stand='#12141e', pitch_a=F['night_a'], pitch_b='#2a6e30', pitch_dk='#1d4a22', crowd_dim=3, sky=F['night_sky'], lights=True),
}


def shade(hexcol, k):
    """Darken a colour by k steps (each ~18%)."""
    r, g, b = C(hexcol)
    f = 0.82 ** k
    return (int(r * f), int(g * f), int(b * f))


def yard_x(yard):
    return EZ + yard * PX_PER_YARD


def draw_field(mode):
    L = LIGHT[mode]
    line = F['line'] if mode == 'day' else ('#d8dfd2' if mode == 'dusk' else '#c4ccc0')
    rnd = random.Random(7)
    cv = Canvas((WORLD_W, H), UI['ink'])
    d = cv.d
    W = WORLD_W

    # ---- stands and crowd (y 16..61)
    cv.R(0, 16, W - 1, 61, L['stand'])
    if L['sky']:
        cv.R(0, 16, W - 1, 21, L['sky'])
    fan_cols = [TEAMS['GB']['J'], TEAMS['GB']['H'], '#f4f4f4', TEAMS['SWE']['J'], TEAMS['SWE']['H'], '#8b8794', '#c8283c']
    for row, y in enumerate((18, 28, 38, 48)):
        cv.R(0, y + 8, W - 1, y + 9, shade(F['stand'] if row % 2 == 0 else F['stand_dk'], L['crowd_dim']))
        off = (row % 2) * 2
        for x in range(off, W - 3, 5):
            if rnd.random() < 0.08:
                continue
            skin = shade(rnd.choice(SKIN)[0], L['crowd_dim'])
            shirt = shade(rnd.choice(fan_cols), L['crowd_dim'])
            bob = rnd.choice((0, 0, 1))
            cv.R(x + 1, y + 1 - bob, x + 2, y + 2 - bob, skin)
            cv.R(x, y + 3 - bob, x + 3, y + 7, shirt)
            if rnd.random() < 0.15:
                cv.P(x + (0 if rnd.random() < 0.5 else 3), y - bob, skin)
    if L['lights']:
        # floodlight rigs along the top of the stand
        for lx in range(60, W, 240):
            cv.R(lx, 16, lx + 1, 30, UI['mid'])
            cv.R(lx - 6, 16, lx + 7, 19, '#f4f4f4')
            for k in range(-6, 8, 2):
                cv.P(lx + k, 20, '#fff6c8')

    # ---- advertising boards (y 62..71); the text is lettered in-game
    cv.R(0, 62, W - 1, 71, UI['navy'])
    small = Image.open(LOGO).convert('RGBA').resize((8, 8), Image.NEAREST)
    boards = []
    for bx in range(0, W, 176):
        cv.R(bx, 62, bx, 71, UI['ink'])
        cv.img.alpha_composite(small, (bx + 22, 63))
        boards.append(dict(x=bx + 34, y=63))

    # ---- sideline with bench (y 72..84)
    cv.R(0, 72, W - 1, 84, L['pitch_dk'])

    def mini(x, y, shirt, legs='#1d2b5a'):
        skin = rnd.choice(SKIN)[0]
        cv.R(x + 1, y, x + 3, y + 2, skin); cv.R(x, y + 3, x + 4, y + 7, shirt); cv.R(x + 1, y + 8, x + 1, y + 10, legs); cv.R(x + 3, y + 8, x + 3, y + 10, legs)

    for x in range(EZ + 100, W - EZ - 100, 9):
        if (x // 9) % 7 == 0:
            continue
        mini(x, 73, rnd.choice([TEAMS['GB']['J'], TEAMS['GB']['J'], UI['navy']]))
    # referee near midfield
    rx = int(yard_x(50)) - 2
    for k in range(3):
        cv.R(rx, 76 + k * 2, rx + 4, 76 + k * 2, '#f4f4f4'); cv.R(rx, 77 + k * 2, rx + 4, 77 + k * 2, UI['ink'])
    cv.R(rx + 1, 73, rx + 3, 75, SKIN[1][0]); cv.R(rx + 1, 82, rx + 1, 84, UI['ink']); cv.R(rx + 3, 82, rx + 3, 84, UI['ink'])

    # ---- pitch (y 86..249): stripes every 5 yards, end zones darker
    for i in range(0, FIELD_W // 48):
        x0 = EZ + i * 48
        cv.R(x0, TOP, x0 + 47, BOTTOM, L['pitch_a'] if i % 2 == 0 else L['pitch_b'])
    cv.R(0, TOP, EZ - 1, BOTTOM, L['pitch_dk']); cv.R(W - EZ, TOP, W - 1, BOTTOM, L['pitch_dk'])
    cv.R(0, 85, W - 1, 85, line); cv.R(0, 250, W - 1, 251, line)
    for yard in range(0, 101, 5):
        x = int(round(yard_x(yard)))
        cv.R(x, TOP, x, BOTTOM, line)
    for yard in range(0, 101):
        x = int(round(yard_x(yard)))
        for y0 in (TOP + 1, 136, 196, BOTTOM - 3):
            cv.R(x, y0, x, y0 + 2, line)

    def number(cx, y, text, flip):
        layer = Image.new('RGBA', (40, 18), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer); ld.fontmode = '1'
        ld.text((0, 1), text[0], font=FONT, fill=C(line) + (255,)); ld.text((24, 1), text[1], font=FONT, fill=C(line) + (255,))
        if flip:
            layer = layer.rotate(180)
        cv.img.alpha_composite(layer, (cx - 20, y))

    for yard in range(10, 100, 10):
        t = str(yard if yard <= 50 else 100 - yard)
        cx = int(round(yard_x(yard)))
        number(cx, 96, t, True); number(cx, 224, t, False)
    lg = Image.open(LOGO).convert('RGBA')
    cv.img.alpha_composite(lg, (int(yard_x(50)) - 32, 168 - 32))
    return cv, boards


def build(out_dir):
    boards = None
    for mode in LIGHT:
        cv, boards = draw_field(mode)
        cv.save(out_dir / f'fb_{mode}.png')
    layout = dict(
        width=WORLD_W,
        height=H,
        pxPerYard=PX_PER_YARD,
        endZone=EZ,
        fieldTop=TOP,
        fieldBottom=BOTTOM,
        boards=boards,
        lightings=list(LIGHT.keys()),
    )
    (out_dir / 'football.json').write_text(json.dumps(layout, indent=1))
    return layout
