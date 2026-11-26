"""Office backdrop and board pieces for the PA level ("Delivery").

A port of docs/art/source/scene_pa.py: the bright office with windows onto
London, desks, plants, the glass meeting room and the empty whiteboard. Also
the sticky-note textures (four colours, plus blocked and done marks), the two
power-up badges, and pa.json with the board geometry the scene uses.
Column headers, ticket labels and progress bars are drawn in-game.
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from px import Canvas, LEVELS, UI, C

P_ = LEVELS['PA Consulting']
W, H = 480, 270
FONT8 = ImageFont.truetype(str(Path(__file__).parent / 'fonts' / 'PressStart2P.ttf'), 8)
BOARD = dict(x0=130, y0=34, x1=338, y1=206)
NOTE_COLOURS = {'y': P_['note_yellow'], 'p': P_['note_pink'], 'b': P_['note_blue'], 'g': P_['note_green']}
NOTE_DARK = {'y': '#d9b83a', 'p': '#d97a9a', 'b': '#5aa6d9', 'g': '#7cc477'}


def draw_office():
    cv = Canvas((W, H), P_['wall'])
    cv.R(0, 16, W - 1, 22, P_['wall_dk'])
    for x in range(20, W, 90):
        cv.R(x, 22, x + 50, 24, '#ffffff'); cv.R(x, 24, x + 50, 24, P_['wall_dk'])
    cv.R(0, 25, W - 1, 232, P_['wall'])
    cv.R(0, 228, W - 1, 232, P_['wall_dk'])
    cv.R(0, 233, W - 1, 269, P_['wood'])
    for y in range(237, 270, 5):
        cv.R(0, y, W - 1, y, P_['wood_dk'])
    for x in range(0, W, 40):
        for y in range(233, 251, 5):
            cv.P(x + ((y // 5) % 2) * 20, y + 1, P_['wood_dk'])

    def window(x0, x1):
        cv.R(x0, 36, x1, 196, P_['wall_dk']); cv.R(x0 + 3, 39, x1 - 3, 193, P_['window'])
        far = '#a9c8dc'; near = '#8fb4cc'
        for bx, bw, bh in [(0, 14, 50), (16, 10, 80), (28, 18, 40), (48, 12, 96), (62, 20, 60), (84, 14, 70), (100, 10, 44), (112, 16, 88)]:
            if x0 + 3 + bx + bw < x1 - 3:
                cv.R(x0 + 3 + bx, 193 - bh, x0 + 3 + bx + bw, 193, far)
        cv.R(x0 + 3, 176, x1 - 3, 193, near)
        for x in range(x0 + 3, x1 - 3, 26):
            cv.R(x, 39, x + 1, 193, P_['wall_dk'])
        cv.R(x0, 196, x1, 199, '#ffffff')

    window(8, 136); window(344, 472)
    cv.polygon([(100, 193), (110, 118), (120, 193)], '#a9c8dc')
    cv.ellipse([380, 120, 420, 160], None, outline='#8fb4cc', width=2)
    # glass meeting room
    cv.R(352, 96, 472, 228, '#d6eef7'); cv.R(352, 140, 472, 152, '#eef6fa')
    for x in (352, 412, 472):
        cv.R(x, 96, x + 1, 228, '#9aa6b2')
    cv.R(352, 96, 472, 97, '#9aa6b2')
    cv.R(372, 196, 452, 200, P_['wood']); cv.R(380, 201, 382, 228, P_['wood_dk']); cv.R(442, 201, 444, 228, P_['wood_dk'])

    def desk(x0, y0):
        cv.R(x0, y0, x0 + 56, y0 + 3, P_['wood']); cv.R(x0 + 2, y0 + 4, x0 + 3, 232, '#9aa6b2'); cv.R(x0 + 53, y0 + 4, x0 + 54, 232, '#9aa6b2')
        cv.R(x0 + 18, y0 - 18, x0 + 40, y0 - 4, UI['ink']); cv.R(x0 + 19, y0 - 17, x0 + 39, y0 - 5, P_['suit'])
        cv.R(x0 + 21, y0 - 15, x0 + 30, y0 - 14, P_['accent']); cv.R(x0 + 21, y0 - 12, x0 + 36, y0 - 11, '#8fd0ff'); cv.R(x0 + 28, y0 - 3, x0 + 30, y0, '#9aa6b2')

    desk(12, 204)

    def plant(x, y):
        cv.R(x - 7, y - 10, x + 7, y, P_['accent']); cv.R(x - 7, y - 10, x + 7, y - 9, '#178a82')
        for (dx, dy, r) in [(-6, -16, 6), (5, -18, 6), (0, -24, 7), (-4, -30, 5), (4, -30, 5)]:
            cv.ellipse([x + dx - r, y + dy - r, x + dx + r, y + dy + r], P_['plant_dk']); cv.ellipse([x + dx - r + 1, y + dy - r, x + dx + r - 2, y + dy + r - 2], P_['plant'])

    plant(88, 232); plant(334, 232)
    # the empty whiteboard
    b = BOARD
    cv.R(b['x0'] - 3, b['y0'] - 3, b['x1'] + 3, b['y1'] + 3, UI['ink']); cv.R(b['x0'] - 2, b['y0'] - 2, b['x1'] + 2, b['y1'] + 2, '#9aa6b2'); cv.R(b['x0'], b['y0'], b['x1'], b['y1'], '#ffffff')
    cv.R(b['x0'] + 10, b['y1'] + 3, b['x1'] - 10, b['y1'] + 6, '#9aa6b2'); cv.R(b['x0'] + 30, b['y1'] + 1, b['x0'] + 42, b['y1'] + 2, UI['red']); cv.R(b['x0'] + 46, b['y1'] + 1, b['x0'] + 58, b['y1'] + 2, '#1f4fa0')
    for i in range(1, 3):
        x = b['x0'] + 70 * i
        cv.R(x - 1, b['y0'] + 4, x - 1, b['y1'] - 26, '#dde2e8')
    cv.R(b['x0'] + 4, b['y0'] + 18, b['x1'] - 4, b['y0'] + 18, '#dde2e8')
    return cv


def draw_notes(out_dir):
    for key, col in NOTE_COLOURS.items():
        cv = Canvas((26, 20))
        cv.R(1, 1, 25, 19, '#c9ccd4'); cv.R(0, 0, 24, 18, col)
        dk = NOTE_DARK[key]
        cv.R(0, 0, 24, 2, dk); cv.R(3, 6, 19, 6, dk); cv.R(3, 10, 15, 10, dk); cv.R(3, 14, 11, 14, dk)
        cv.save(out_dir / f'note_{key}.png')
    cv = Canvas((13, 13))  # blocker badge
    cv.ellipse([0, 0, 12, 12], UI['ink']); cv.ellipse([1, 1, 11, 11], UI['red']); cv.R(6, 3, 6, 7, '#ffffff'); cv.P(6, 9, '#ffffff')
    cv.save(out_dir / 'blocker.png')
    cv = Canvas((8, 6))  # done tick
    for (dx, dy) in [(0, 2), (1, 3), (2, 4), (3, 3), (4, 2), (5, 1), (6, 0)]:
        cv.R(dx, dy, dx, dy + 1, '#178a3a')
    cv.save(out_dir / 'tick.png')


def draw_badge(text):
    tw = int(ImageDraw.Draw(Image.new('RGBA', (1, 1))).textlength(text, font=FONT8))
    w = tw + 14
    cv = Canvas((w + 6, 21))
    x, y = 3, 3
    cv.ellipse([x - 2, y - 2, x + w + 2, y + 16], '#fff6c8'); cv.R(x + 6, y, x + w - 6, y + 14, UI['ink']); cv.ellipse([x, y, x + 14, y + 14], UI['ink']); cv.ellipse([x + w - 14, y, x + w, y + 14], UI['ink'])
    cv.R(x + 7, y + 1, x + w - 7, y + 13, UI['gold']); cv.ellipse([x + 1, y + 1, x + 13, y + 13], UI['gold']); cv.ellipse([x + w - 13, y + 1, x + w - 1, y + 13], UI['gold'])
    cv.R(x + 7, y + 2, x + w - 7, y + 3, UI['gold_lt'])
    cv.d.fontmode = '1'
    cv.d.text((x + 7, y + 4), text, font=FONT8, fill=C(UI['ink']) + (255,))
    return cv


def build(out_dir):
    draw_office().save(out_dir / 'pa_office.png')
    draw_notes(out_dir)
    draw_badge('CSM').save(out_dir / 'badge_csm.png')
    draw_badge('CMI L7').save(out_dir / 'badge_cmi.png')
    b = BOARD
    layout = dict(
        board=b,
        columns=[dict(x=b['x0'] + 70 * i, w=70) for i in range(3)],
        headerY=b['y0'] + 6,
        noteGrid=dict(x=6, y=24, dx=30, dy=24, perRow=2, rows=5),
        note=dict(w=25, h=19),
        bars=dict(x=b['x0'] + 6, barX=b['x0'] + 68, barW=(b['x1'] - 8) - (b['x0'] + 68), y=b['y1'] - 22, dy=10),
        badges=[dict(x=372, y=58), dict(x=380, y=82)],
        jack=dict(x=116, y=233),
    )
    (out_dir / 'pa.json').write_text(json.dumps(layout, indent=1))
    return layout
