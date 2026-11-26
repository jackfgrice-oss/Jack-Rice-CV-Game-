"""Pixel-art helpers for the sprite generator.

Ported from docs/art/source/px.py (the scripts that drew the style frames),
minus the font loading, so it runs without the TTF files. Colours come from
docs/art/art-spec.json so the game and the frames share one source of truth.
"""
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SPEC = json.loads((ROOT / 'docs' / 'art' / 'art-spec.json').read_text())
UI = SPEC['palettes']['UI']
LEVELS = SPEC['palettes']
TEAMS = SPEC['kits']
JACK = SPEC['jack']
SKIN = [tuple(r) for r in SPEC['skin_ramps']]


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def C(c):
    return rgb(c) if isinstance(c, str) else c


class Canvas:
    """RGBA drawing surface with 1px-precise helpers."""

    def __init__(self, size, bg=None):
        self.img = Image.new('RGBA', size, (C(bg) + (255,)) if bg else (0, 0, 0, 0))
        self.refresh()

    def refresh(self):
        self.d = ImageDraw.Draw(self.img)
        self.d.fontmode = '1'

    @property
    def w(self):
        return self.img.width

    @property
    def h(self):
        return self.img.height

    def R(self, x0, y0, x1, y1, c):
        if x1 >= x0 and y1 >= y0:
            self.d.rectangle([x0, y0, x1, y1], fill=C(c) + (255,))

    def P(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.img.putpixel((x, y), C(c) + (255,))

    def ellipse(self, box, c, outline=None, width=1):
        self.d.ellipse(box, fill=(C(c) + (255,)) if c else None, outline=(C(outline) + (255,)) if outline else None, width=width)

    def polygon(self, pts, c):
        self.d.polygon(pts, fill=C(c) + (255,))

    def line(self, pts, c, w=1):
        self.d.line(pts, fill=C(c) + (255,), width=w)

    def rect_outline(self, x0, y0, x1, y1, c):
        self.d.rectangle([x0, y0, x1, y1], outline=C(c) + (255,))

    def paste(self, spr, x, y, flip=False):
        if flip:
            spr = spr.transpose(Image.FLIP_LEFT_RIGHT)
        self.img.alpha_composite(spr, (x, y))

    def dither_band(self, y0, y1, c_top, c_bot, x0=0, x1=None):
        """Two-colour band with a checker dither row at the boundary."""
        x1 = self.w - 1 if x1 is None else x1
        mid = (y0 + y1) // 2
        self.R(x0, y0, x1, mid - 1, c_top)
        self.R(x0, mid, x1, y1, c_bot)
        for x in range(x0, x1 + 1, 2):
            self.P(x + (mid % 2), mid, c_top)

    def save(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.img.save(path)


def gold_star(cv, x, y, c=None):
    c = c or UI['gold_lt']
    for yy, row in enumerate(['..o..', '.ooo.', 'ooooo', '.ooo.', 'o...o']):
        for xx, ch in enumerate(row):
            if ch == 'o':
                cv.P(x + xx, y + yy, c)


# Tiny 5px-high capitals for in-world signs that must stay small (the
# Military fingerposts). Press Start 2P is the game's pixel font, but at its
# smallest crisp size (8px) a sign would be as big as a tent. Anything lettered
# this small is also shown full size in an in-game label when Jack is close.
TINY = {
    'A': ['.#.', '#.#', '###', '#.#', '#.#'], 'B': ['##.', '#.#', '##.', '#.#', '##.'],
    'C': ['.##', '#..', '#..', '#..', '.##'], 'D': ['##.', '#.#', '#.#', '#.#', '##.'],
    'E': ['###', '#..', '##.', '#..', '###'], 'F': ['###', '#..', '##.', '#..', '#..'],
    'G': ['.##', '#..', '#.#', '#.#', '.##'], 'H': ['#.#', '#.#', '###', '#.#', '#.#'],
    'I': ['#', '#', '#', '#', '#'], 'J': ['..#', '..#', '..#', '#.#', '.#.'],
    'K': ['#.#', '#.#', '##.', '#.#', '#.#'], 'L': ['#..', '#..', '#..', '#..', '###'],
    'M': ['#...#', '##.##', '#.#.#', '#...#', '#...#'], 'N': ['#..#', '##.#', '#.##', '#..#', '#..#'],
    'O': ['.##.', '#..#', '#..#', '#..#', '.##.'], 'P': ['##.', '#.#', '##.', '#..', '#..'],
    'Q': ['.##.', '#..#', '#..#', '#.##', '.###'], 'R': ['##.', '#.#', '##.', '#.#', '#.#'],
    'S': ['.##', '#..', '.#.', '..#', '##.'], 'T': ['###', '.#.', '.#.', '.#.', '.#.'],
    'U': ['#.#', '#.#', '#.#', '#.#', '###'], 'V': ['#.#', '#.#', '#.#', '#.#', '.#.'],
    'W': ['#...#', '#...#', '#.#.#', '##.##', '#...#'], 'X': ['#.#', '#.#', '.#.', '#.#', '#.#'],
    'Y': ['#.#', '#.#', '.#.', '.#.', '.#.'], 'Z': ['###', '..#', '.#.', '#..', '###'],
    '0': ['.#.', '#.#', '#.#', '#.#', '.#.'], '1': ['.#', '##', '.#', '.#', '.#'],
    '2': ['##.', '..#', '.#.', '#..', '###'], '3': ['##.', '..#', '.#.', '..#', '##.'],
    '4': ['#.#', '#.#', '###', '..#', '..#'], '5': ['###', '#..', '##.', '..#', '##.'],
    '6': ['.##', '#..', '##.', '#.#', '.#.'], '7': ['###', '..#', '.#.', '.#.', '.#.'],
    '8': ['.#.', '#.#', '.#.', '#.#', '.#.'], '9': ['.#.', '#.#', '.##', '..#', '##.'],
    '-': ['...', '...', '###', '...', '...'], ' ': ['..', '..', '..', '..', '..'],
}


def tiny_width(text):
    glyphs = [TINY[ch] for ch in text.upper()]
    return sum(len(g[0]) for g in glyphs) + len(glyphs) - 1


def tiny_text(cv, x, y, text, c):
    for ch in text.upper():
        g = TINY[ch]
        for yy, row in enumerate(g):
            for xx, on in enumerate(row):
                if on == '#':
                    cv.P(x + xx, y + yy, c)
        x += len(g[0]) + 1


def outline(spr, col=None):
    """Add a 1px outline around opaque pixels (4-neighbour)."""
    col = col or UI['ink']
    w, h = spr.size
    px = spr.load()
    out = spr.copy()
    o = out.load()
    for y in range(h):
        for x in range(w):
            if px[x, y][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and px[xx, yy][3]:
                    o[x, y] = C(col) + (255,)
                    break
    return out


def from_map(rows, legend):
    spr = Image.new('RGBA', (len(rows[0]), len(rows)), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.':
                spr.putpixel((x, y), C(legend[ch]) + (255,))
    return spr


def camo(spr, region_colour, colours, seed=3, blob=2, density=0.35):
    """Replace pixels of region_colour with a blotchy camo pattern."""
    rnd = random.Random(seed)
    px = spr.load()
    w, h = spr.size
    target = C(region_colour)
    cells = {}
    for y in range(h):
        for x in range(w):
            if px[x, y][:3] == target:
                key = (x // blob + (y // blob) % 2, y // blob)
                if key not in cells:
                    cells[key] = rnd.choice(colours) if rnd.random() < density * len(colours) else colours[0]
                px[x, y] = C(cells[key]) + (255,)
    return spr


def sheet(frames):
    """Lay frames out left to right in one strip."""
    w = sum(f.width for f in frames)
    h = max(f.height for f in frames)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    x = 0
    for f in frames:
        out.alpha_composite(f, (x, 0))
        x += f.width
    return out
