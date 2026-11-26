"""Small UI icons.

icon_star.png: the gold star shown in the title bar of every card (FactCard,
SummaryCard). 12x12, drawn 2x in the page.
"""
from px import UI, from_map, outline

STAR = [
    '.....oo.....',
    '.....oo.....',
    '....oGGo....',
    '....oGGo....',
    'oooooGGooooo',
    'oGGGGGGGGGGo',
    '.oGGGGGGGGo.',
    '..oGGGGGGo..',
    '..oGGGGGGo..',
    '.oGGGooGGGo.',
    '.oGGo..oGGo.',
    'ooo......ooo',
]


def build(out_dir):
    legend = {'o': UI['ink'], 'G': UI['gold']}
    spr = from_map(STAR, legend)
    # light edge on the upper-left faces
    px = spr.load()
    for (x, y) in [(5, 2), (5, 3), (2, 5), (3, 5), (4, 5), (5, 5), (2, 6), (3, 6), (3, 7)]:
        px[x, y] = tuple(int(UI['gold_lt'][i:i + 2], 16) for i in (1, 3, 5)) + (255,)
    spr.save(out_dir / 'icon_star.png')
