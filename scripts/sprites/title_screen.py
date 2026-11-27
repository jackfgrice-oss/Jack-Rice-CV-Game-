"""Title screen scenery: a side-scrolling day scene through the four stages.

Three looping strips, scrolled by the Title scene at different speeds:
- title_clouds.png  480 wide: pixel clouds (slowest).
- title_ridge.png   a distant pale-blue ridge, 480 wide (slow, for depth).
- title_far.png     pale silhouettes, one segment per stage, at FAR_FACTOR of
                    the ground's speed (looping in step with it): near enough
                    to full speed that one screen shows about one stage, so each
                    backdrop changes over as Jack passes that stage's sign.
- title_ground.png  the ground Jack walks on, with props: grass and earth on
                    campus, turf at the football ground, moorland with a cattle
                    grid in the Welsh hills, pavement in London. A wooden sign
                    with the stage number marks the start of each stage.
Every prop has the 1px ink outline; textures are flat (no gradients).
"""
import json
import math
import random

from PIL import Image

from px import Canvas, LEVELS, UI, outline, tiny_text, tiny_width

STAGES = ['background', 'football', 'military', 'pa']
STAGE_W = 480                      # ground pixels per stage
GROUND_W = STAGE_W * len(STAGES)   # one loop
GROUND_H = 130                     # strip covers screen y 140..270
GROUND_TOP = 66                    # row of the walking surface (screen y 206)
FAR_FACTOR = 0.8
FAR_W = int(GROUND_W * FAR_FACTOR)  # 1536: loops in step with the ground
FAR_H = 100                        # strip covers screen y 106..206
SEG = FAR_W // len(STAGES)         # 384 per stage in the far layer
RIDGE_FACTOR = 0.25

BG = LEVELS['Background']
FB = LEVELS['Football']
MI = LEVELS['Military']
PA = LEVELS['PA Consulting']
HUB = LEVELS['Hub map']
WHITE = '#f4f4f4'


def sprite(w, h):
    return Canvas((w, h))


def put(cv, spr, x, y_bottom, outlined=True):
    """Paste a prop so its bottom sits on y_bottom (wrapping round the loop)."""
    img = outline(spr.img) if outlined else spr.img
    for dx in (0, -cv.w):
        if x + dx + img.width > 0 and x + dx < cv.w:
            cv.img.alpha_composite(img, (x + dx, y_bottom - img.height))
    cv.refresh()


# ---- props -------------------------------------------------------------------
def signpost(number):
    s = sprite(24, 26)
    s.R(10, 10, 12, 25, PA['wood_dk']); s.R(10, 10, 10, 25, PA['wood'])               # post
    s.R(1, 1, 22, 12, PA['wood']); s.R(1, 12, 22, 12, PA['wood_dk']); s.R(22, 1, 22, 12, PA['wood_dk'])
    s.R(2, 2, 21, 2, '#dcbf98')                                                         # lit top edge
    tiny_text(s, 4, 4, str(number), UI['ink'])
    for i, (x0, x1) in enumerate([(13, 13), (13, 14), (9, 15), (9, 16), (9, 15), (13, 14), (13, 13)]):  # red arrow
        s.R(x0, 3 + i, x1, 3 + i, UI['red'])
    s.R(5, 22, 9, 25, MI['mist']); s.R(13, 23, 17, 25, MI['mist']); s.R(6, 22, 8, 22, WHITE)  # rocks
    return s


def round_tree(h=40):
    s = sprite(30, h)
    s.R(13, h - 14, 16, h - 1, PA['wood_dk']); s.R(13, h - 14, 13, h - 1, PA['wood'])
    for (cx, cy, r) in [(15, 12, 11), (8, 18, 7), (22, 18, 7), (15, 20, 8)]:
        s.ellipse([cx - r, cy - r, cx + r, cy + r], BG['tree'])
    s.ellipse([5, 3, 17, 13], HUB['land'])                                             # light top-left
    for (x, y) in [(20, 22), (9, 24), (16, 26), (24, 14)]:
        s.R(x, y, x + 2, y + 1, BG['tree_dk'])
    return s


def bench(c=None, c_dk=None):
    c, c_dk = c or PA['wood'], c_dk or PA['wood_dk']
    s = sprite(26, 12)
    s.R(1, 1, 24, 2, c); s.R(1, 5, 24, 6, c); s.R(1, 6, 24, 6, c_dk)
    s.R(3, 7, 4, 11, UI['shadow']); s.R(21, 7, 22, 11, UI['shadow']); s.R(3, 2, 4, 5, UI['shadow']); s.R(21, 2, 22, 5, UI['shadow'])
    return s


def brick_gate():
    s = sprite(46, 34)
    for x0 in (0, 34):
        s.R(x0, 4, x0 + 11, 33, BG['brick']); s.R(x0, 4, x0 + 11, 5, BG['brick_lt']); s.R(x0 + 10, 4, x0 + 11, 33, BG['brick_dk'])
        for y in range(9, 33, 4):
            s.R(x0, y, x0 + 11, y, BG['brick_dk'])
            s.P(x0 + (3 if (y // 4) % 2 else 7), y + 1, BG['brick_dk']); s.P(x0 + (3 if (y // 4) % 2 else 7), y + 2, BG['brick_dk'])
        s.R(max(0, x0 - 1), 1, x0 + 11, 3, BG['stone']); s.R(max(0, x0 - 1), 3, x0 + 11, 3, '#d8c49a')
    s.R(12, 8, 33, 9, UI['ink'])                                                       # iron arch bar
    return s


def flowers(rnd):
    s = sprite(14, 5)
    for x in range(1, 13, 3):
        s.R(x, 2, x, 4, BG['tree_dk']); s.P(x, 1, rnd.choice([UI['red'], WHITE, FB['first_down']]))
    return s


def goalpost():
    y_ = FB['first_down']
    s = sprite(36, 64)
    s.R(17, 34, 18, 63, y_); s.R(17, 34, 17, 63, '#fbe98a')                             # gooseneck post
    s.R(13, 60, 22, 63, UI['shadow'])                                                  # padded base
    s.R(2, 32, 33, 34, y_); s.R(2, 32, 33, 32, '#fbe98a')                               # crossbar
    s.R(2, 0, 3, 32, y_); s.R(32, 0, 33, 32, y_); s.R(2, 0, 2, 32, '#fbe98a'); s.R(32, 0, 32, 32, '#fbe98a')
    s.R(2, 0, 3, 3, UI['red']); s.R(32, 0, 33, 3, UI['red'])                           # wind flags
    return s


def football_ball():
    s = sprite(11, 7)
    s.ellipse([0, 0, 10, 6], '#8a5a3a'); s.R(3, 1, 7, 1, '#a8744e'); s.R(4, 3, 6, 3, WHITE); s.P(5, 2, WHITE); s.P(5, 4, WHITE)
    return s


def players_bench():
    s = sprite(40, 14)
    s.R(0, 2, 39, 6, UI['navy']); s.R(0, 2, 39, 2, '#3a4f8c'); s.R(0, 7, 39, 8, UI['navy_dk'])
    s.R(2, 9, 3, 13, UI['shadow']); s.R(36, 9, 37, 13, UI['shadow'])
    return s


def stone_wall(w=64):
    s = sprite(w, 15)
    rnd = random.Random(w)
    for y in range(1, 15, 3):
        x = -rnd.randint(0, 3)
        while x < w:
            sw = rnd.randint(4, 7)
            s.R(max(0, x), y, min(w - 1, x + sw - 2), y + 1, MI['wall'])
            s.R(max(0, x), y, min(w - 1, x + sw - 2), y, '#a9a69b')
            x += sw
    s.R(0, 0, w - 1, 0, MI['slate_dk'])                                                # cope stones
    return s


def sheep(flip=False):
    s = sprite(16, 11)
    s.ellipse([1, 0, 13, 7], WHITE); s.R(3, 1, 9, 1, '#ffffff'); s.R(2, 6, 12, 6, MI['mist'])
    s.R(11, 1, 15, 4, UI['ink']); s.P(13, 2, WHITE)                                    # face
    for x in (3, 5, 9, 11):
        s.R(x, 8, x, 10, UI['ink'])
    if flip:
        s.img = s.img.transpose(Image.FLIP_LEFT_RIGHT)
        s.refresh()
    return s


def sandbags():
    s = sprite(30, 13)
    for (y, xs) in [(7, range(0, 28, 7)), (1, range(3, 24, 7))]:
        for x in xs:
            s.R(x, y, x + 6, y + 5, MI['camo_a']); s.R(x, y + 5, x + 6, y + 5, MI['camo_b']); s.P(x + 3, y + 2, MI['camo_b'])
    return s


def fingerpost(text):
    tw = tiny_width(text)
    s = sprite(tw + 18, 24)
    s.R(3, 2, 4, 23, PA['wood_dk']); s.R(3, 2, 3, 23, PA['wood'])
    s.R(6, 3, 6 + tw + 5, 11, UI['ink']); s.R(7, 4, 6 + tw + 4, 10, UI['paper'])
    for k in range(1, 5):                                                              # arrow tip
        s.R(6 + tw + 5 + k, 3 + k, 6 + tw + 5 + k, 11 - k, UI['ink'])
        if k < 4:
            s.R(6 + tw + 4 + k, 3 + k, 6 + tw + 4 + k, 11 - k, UI['paper'])
    tiny_text(s, 9, 5, text, UI['ink'])
    return s


def lamppost():
    s = sprite(12, 44)
    s.R(5, 6, 6, 43, UI['shadow']); s.R(5, 6, 5, 43, UI['mid'])
    s.R(3, 40, 8, 43, UI['shadow'])
    s.R(2, 2, 9, 6, UI['ink']); s.R(3, 3, 8, 5, UI['gold_lt']); s.R(4, 0, 7, 1, UI['shadow'])
    return s


def phone_box():
    s = sprite(16, 34)
    s.R(1, 3, 14, 33, UI['red']); s.R(1, 3, 2, 33, '#e0505f'); s.R(13, 3, 14, 33, '#9c1e2e')
    s.R(2, 1, 13, 3, UI['red']); s.R(4, 0, 11, 0, UI['red'])
    s.R(3, 5, 12, 6, UI['ink'])                                                        # sign band (blank)
    for y in range(9, 27, 4):
        s.R(4, y, 6, y + 2, PA['window']); s.R(9, y, 11, y + 2, PA['window'])
    s.R(1, 30, 14, 33, '#9c1e2e')
    return s


def planter_tree():
    s = sprite(18, 30)
    s.R(3, 22, 14, 29, UI['mid']); s.R(3, 22, 14, 22, MI['mist'])
    s.R(8, 12, 9, 22, PA['wood_dk'])
    s.ellipse([1, 0, 16, 14], PA['plant']); s.ellipse([3, 1, 10, 7], '#6cc786')
    s.R(10, 9, 12, 10, PA['plant_dk'])
    return s


# ---- ground ------------------------------------------------------------------
def ground_strip(rnd):
    cv = Canvas((GROUND_W, GROUND_H))
    top = GROUND_TOP
    # earth body for the whole loop (cross-section, as in a platformer)
    cv.R(0, top + 8, GROUND_W - 1, GROUND_H - 1, MI['mud'])
    cv.R(0, top + 38, GROUND_W - 1, GROUND_H - 1, UI['shadow'])
    for x in range(0, GROUND_W, 2):                                       # dither into the deep layer
        cv.P(x + (x // 2) % 2, top + 37, UI['shadow'])
    for _ in range(520):                                                  # pebbles
        x, y = rnd.randrange(GROUND_W - 4), rnd.randint(top + 10, top + 34)
        cv.R(x, y, x + rnd.randint(1, 3), y + 1, PA['wood_dk'])
        cv.P(x, y, PA['wood'])
    for i, stage in enumerate(STAGES):
        x0, x1 = i * STAGE_W, (i + 1) * STAGE_W - 1
        if stage == 'background':
            cv.R(x0, top, x1, top + 7, BG['tree']); cv.R(x0, top, x1, top, HUB['land'])
            for x in range(x0, x1, 6):                                    # grass hanging into the earth
                cv.R(x, top + 8, x + 2, top + 9 + (x // 6) % 3, BG['tree_dk']); cv.P(x + 1, top + 1, HUB['land'])
        elif stage == 'football':
            for x in range(x0, x1 + 1):
                cv.R(x, top, x, top + 7, FB['pitch_a'] if ((x - x0) // 16) % 2 else FB['pitch_b'])
            cv.R(x0, top + 1, x1, top + 1, FB['line'])                     # sideline chalk
            for x in range(x0, x1, 6):
                cv.R(x, top + 8, x + 2, top + 9 + (x // 6) % 2, FB['pitch_dk'])
        elif stage == 'military':
            cv.R(x0, top, x1, top + 7, MI['grass']); cv.R(x0, top, x1, top, MI['grass_lt'])
            for x in range(x0, x1, 5):
                cv.R(x, top + 8, x + 2, top + 9 + (x // 5) % 3, MI['grass_dk']); cv.P(x + 2, top + 2, MI['grass_dk'])
            for x in range(x0, x1 - 12, 23):                              # stones in the peat
                cv.R(x + 7, top + 16, x + 10, top + 18, MI['slate']); cv.R(x + 7, top + 16, x + 10, top + 16, MI['mist'])
        else:  # London pavement
            cv.R(x0, top, x1, top + 6, PA['wall_dk']); cv.R(x0, top, x1, top, '#ffffff')
            for x in range(x0, x1, 16):
                cv.R(x, top + 1, x, top + 6, PA['carpet'])
            cv.R(x0, top + 7, x1, top + 8, UI['mid'])                     # kerb
    # props, standing on the surface (ground row = top)
    base = top + 1
    for i in range(len(STAGES)):
        put(cv, signpost(i + 1), i * STAGE_W + 6, base)
    # campus
    put(cv, round_tree(42), 70, base); put(cv, flowers(rnd), 112, base); put(cv, brick_gate(), 170, base)
    put(cv, bench(), 262, base); put(cv, round_tree(36), 330, base); put(cv, flowers(rnd), 372, base); put(cv, round_tree(44), 410, base)
    # football ground
    F = STAGE_W
    put(cv, players_bench(), F + 60, base); put(cv, goalpost(), F + 190, base); put(cv, football_ball(), F + 300, base)
    put(cv, players_bench(), F + 380, base)
    # Welsh hills: cattle grid in the ground, walls, sheep, sandbags, a fingerpost
    W = 2 * STAGE_W
    gx = W + 70
    cv.R(gx, top, gx + 15, top + 6, UI['ink'])
    for x in range(gx + 1, gx + 15, 2):
        cv.R(x, top, x, top + 5, UI['mid']); cv.P(x, top, '#c3c0b4')
    put(cv, stone_wall(56), W + 100, base); put(cv, sheep(), W + 172, base); put(cv, sheep(True), W + 196, base)
    put(cv, fingerpost('THE TRAVELATOR'), W + 250, base); put(cv, sandbags(), W + 350, base); put(cv, stone_wall(40), W + 410, base)
    # London
    L = 3 * STAGE_W
    put(cv, lamppost(), L + 70, base); put(cv, planter_tree(), L + 130, base); put(cv, phone_box(), L + 200, base)
    put(cv, bench(UI['shadow'], UI['ink']), L + 262, base); put(cv, lamppost(), L + 330, base); put(cv, planter_tree(), L + 400, base)
    return cv


# ---- far layer (pale silhouettes, no outline) ----------------------------------
def far_strip(rnd):
    cv = Canvas((FAR_W, FAR_H))
    near_green, far_green = HUB['land'], PA['note_green']
    pale, paler = MI['mist'], MI['rain']
    hb = FAR_H - 1                                                       # horizon row

    def pale_tree(x, h, c):
        cv.R(x + 3, hb - h // 3, x + 4, hb, c)
        cv.ellipse([x, hb - h, x + 8, hb - h // 3 + 2], c)

    # campus: buildings and a clock tower behind trees
    for (x, w, h) in [(40, 46, 26), (96, 26, 34), (134, 52, 22), (196, 40, 30), (250, 54, 24), (316, 30, 32)]:
        cv.R(x, hb - h, x + w, hb, pale)
        for wy in range(hb - h + 4, hb - 3, 6):
            for wx in range(x + 3, x + w - 2, 6):
                cv.R(wx, wy, wx + 2, wy + 2, paler)
    cv.R(108, hb - 52, 116, hb - 34, pale); cv.R(110, hb - 58, 114, hb - 52, pale); cv.R(110, hb - 48, 114, hb - 44, paler)  # tower
    for x in range(4, SEG - 8, 14):
        pale_tree(x + rnd.randint(0, 4), rnd.randint(14, 22), far_green)
    # football ground: stadium bowl and floodlights
    s0 = SEG
    cv.R(s0 + 70, hb - 24, s0 + 310, hb, pale)
    cv.polygon([(s0 + 70, hb - 24), (s0 + 92, hb - 36), (s0 + 288, hb - 36), (s0 + 310, hb - 24)], pale)
    for x in range(s0 + 80, s0 + 302, 5):
        cv.R(x, hb - 31, x + 2, hb - 31, paler); cv.R(x, hb - 20, x + 2, hb - 20, paler)
    for fx in (s0 + 62, s0 + 140, s0 + 240, s0 + 318):
        cv.R(fx, hb - 62, fx + 1, hb, pale); cv.R(fx - 4, hb - 66, fx + 5, hb - 61, pale)
        for k in range(3):
            cv.R(fx - 3 + k * 3, hb - 65, fx - 2 + k * 3, hb - 64, '#ffffff')
    for x in list(range(s0 + 6, s0 + 56, 14)) + list(range(s0 + 330, s0 + SEG - 8, 14)):
        pale_tree(x, rnd.randint(14, 20), far_green)
    # Welsh hills: rolling ridges, a few turbines
    m0 = 2 * SEG
    for x in range(m0, m0 + SEG):
        t = (x - m0) / SEG
        edge = min(1.0, min(t, 1 - t) * 8)                              # hills rise from and settle to the edges
        h1 = (30 + 12 * math.sin((x - m0) / 29.0) + 6 * math.sin((x - m0) / 11.0)) * edge
        h2 = (16 + 8 * math.sin((x - m0) / 19.0 + 1.3)) * edge
        if h1 > 1:
            cv.R(x, int(hb - h1), x, hb, far_green)
        if h2 > 1:
            cv.R(x, int(hb - h2), x, hb, near_green)
    for tx in (m0 + 90, m0 + 112, m0 + 270):
        cv.R(tx, hb - 70, tx, hb - 38, paler); cv.R(tx - 7, hb - 71, tx + 7, hb - 71, paler); cv.R(tx, hb - 78, tx, hb - 64, paler)
    # London: a skyline with a few landmark shapes (no logos)
    l0 = 3 * SEG
    for (x, w, h) in [(30, 18, 30), (50, 14, 44), (66, 22, 26), (92, 12, 58), (106, 20, 36), (130, 26, 24), (200, 16, 48),
                      (218, 30, 30), (250, 10, 40), (262, 24, 52), (288, 18, 28), (310, 22, 38), (334, 14, 24)]:
        cv.R(l0 + x, hb - h, l0 + x + w, hb, pale)
        for wy in range(hb - h + 3, hb - 2, 5):
            cv.R(l0 + x + 2, wy, l0 + x + w - 2, wy, paler)
    cv.polygon([(l0 + 92, hb - 58), (l0 + 98, hb - 74), (l0 + 104, hb - 58)], pale)            # a pointed tower
    cv.ellipse([l0 + 158, hb - 64, l0 + 194, hb - 28], None, pale, 2)                          # a big wheel
    for a in range(0, 360, 45):
        cv.line([l0 + 176, hb - 46, l0 + 176 + 17 * math.cos(math.radians(a)), hb - 46 + 17 * math.sin(math.radians(a))], pale)
    cv.ellipse([l0 + 136, hb - 44, l0 + 156, hb - 26], pale)                                  # a dome
    return cv


def ridge_strip():
    """A distant pale-blue ridge right across the horizon (seamless, 480 wide)."""
    cv = Canvas((480, 40))
    for x in range(480):
        h = 14 + 6 * math.sin(2 * math.pi * x / 480 * 3) + 4 * math.sin(2 * math.pi * x / 480 * 7 + 0.8)
        cv.R(x, int(39 - h), x, 39, BG['window'])
    return cv


def clouds_strip(rnd):
    cv = Canvas((480, 80))

    def cloud(x, y, w):
        for (dx, dy, rw, rh) in [(0, 6, w, 7), (w * 0.15, 2, w * 0.4, 7), (w * 0.45, 0, w * 0.35, 8), (w * 0.7, 4, w * 0.25, 6)]:
            cv.ellipse([x + dx, y + dy, x + dx + rw, y + dy + rh], '#ffffff')
        cv.R(int(x + 2), int(y + 12), int(x + w - 2), int(y + 13), BG['sky_lt'])                # shaded underside
    for (x, y, w) in [(20, 12, 70), (150, 40, 52), (250, 8, 90), (380, 34, 60)]:
        cloud(x, y, w)
    return cv


def build(out_dir):
    rnd = random.Random(11)
    ground_strip(rnd).save(out_dir / 'title_ground.png')
    far_strip(rnd).save(out_dir / 'title_far.png')
    ridge_strip().save(out_dir / 'title_ridge.png')
    clouds_strip(rnd).save(out_dir / 'title_clouds.png')
    info = dict(stageWidth=STAGE_W, groundWidth=GROUND_W, groundTop=GROUND_TOP, farFactor=FAR_FACTOR, ridgeFactor=RIDGE_FACTOR, stages=STAGES)
    (out_dir / 'title.json').write_text(json.dumps(info, indent=1))
    return info


if __name__ == '__main__':
    from pathlib import Path
    build(Path('/tmp'))
