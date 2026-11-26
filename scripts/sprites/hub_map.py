"""Hub map: a stylised pixel map of the UK and northern Europe in the Hub palette.

Coastlines are hand-placed polygons (deliberately simple), with hills, a sand
edge and a textured sea. Pins, labels and the path are drawn in-game. Writes
hub_map.png and hub.json with the pin positions.
"""
import json
import random

from px import Canvas, LEVELS, UI

H = LEVELS['Hub map']
W, HGT = 480, 270

# Rough outlines in stage pixels (x right, y down). Not cartography: a friendly map.
GREAT_BRITAIN = [(150, 46), (168, 40), (176, 54), (168, 70), (178, 84), (170, 98), (186, 112), (192, 134), (184, 150), (196, 166), (190, 184), (176, 198), (156, 206), (140, 200), (126, 190), (120, 172), (128, 158), (116, 146), (122, 128), (112, 110), (124, 96), (118, 80), (132, 66), (138, 52)]
IRELAND = [(74, 126), (96, 118), (104, 132), (98, 150), (104, 168), (90, 180), (70, 176), (60, 160), (62, 140)]
SCANDINAVIA = [(290, 30), (330, 16), (380, 10), (430, 16), (478, 30), (480, 90), (470, 120), (440, 150), (404, 162), (376, 140), (352, 154), (328, 138), (310, 112), (300, 80), (284, 56)]
DENMARK = [(300, 150), (316, 146), (322, 166), (306, 176), (296, 166)]
CONTINENT = [(228, 230), (262, 216), (300, 200), (344, 186), (400, 182), (480, 176), (480, 270), (210, 270), (200, 250)]
CORSICA = [(292, 258), (298, 254), (302, 262), (296, 270), (290, 268)]

PINS = {
    'background': dict(x=160, y=132, name='Nottingham'),
    'football': dict(x=430, y=86, name='Helsinki'),
    'military': dict(x=130, y=172, name='Wales'),
    'pa': dict(x=176, y=186, name='London'),
}
MARKERS = {'germany': (300, 214), 'finland': (448, 70), 'corsica': (296, 262)}


def draw():
    rnd = random.Random(12)
    cv = Canvas((W, HGT), H['sea'])
    # sea texture: short dashes
    for _ in range(260):
        x, y = rnd.randint(0, W - 8), rnd.randint(16, HGT - 2)
        cv.R(x, y, x + rnd.randint(2, 6), y, H['sea_dk'])
    for poly in (CONTINENT, SCANDINAVIA, DENMARK, GREAT_BRITAIN, IRELAND, CORSICA):
        cv.polygon([(x, y + 3) for x, y in poly], H['land_dk'])  # south-facing shadow edge
        cv.polygon([(x + 1, y + 1) for x, y in poly], H['sand'])  # sand rim
        cv.polygon(poly, H['land'])
    # hills: little triangles
    for (x, y) in [(150, 90), (164, 80), (138, 112), (146, 150), (330, 60), (360, 44), (400, 40), (430, 50), (456, 100), (420, 120), (300, 240), (360, 230), (440, 220), (82, 150)]:
        cv.polygon([(x, y + 8), (x + 7, y - 4), (x + 14, y + 8)], H['hills'])
        cv.polygon([(x + 7, y - 4), (x + 10, y + 1), (x + 7, y + 1)], '#e8f0d8')
    # a few darker field patches
    for _ in range(40):
        x, y = rnd.randint(0, W - 6), rnd.randint(16, HGT - 6)
        if cv.img.getpixel((x, y))[:3] == tuple(int(H['land'][i:i + 2], 16) for i in (1, 3, 5)):
            cv.R(x, y, x + rnd.randint(2, 5), y + rnd.randint(1, 2), H['land_dk'])
    return cv


def build(out_dir):
    draw().save(out_dir / 'hub_map.png')
    layout = dict(pins=PINS, markers=MARKERS)
    (out_dir / 'hub.json').write_text(json.dumps(layout, indent=1))
    return layout
