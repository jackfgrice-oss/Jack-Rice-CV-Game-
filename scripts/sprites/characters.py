"""Jack's 24x32 side-view outfits and the 12x18 top-down players, with poses.

The drawing is docs/art/source/px.py's hero() and topdown(), extended with a
`pose` so the same pixel maps produce idle, walk, jump and tackle frames.
"""
import random

from PIL import Image

from px import C, JACK, LEVELS, TEAMS, UI, SPEC, camo, from_map, outline

M = LEVELS['Military']

# ---- side-view hero 24x32 (faces right) ------------------------------------
# pose: back/front = x offset of each leg, bob = whole-body y offset,
# tuck = legs drawn bent (jump), arm = front-arm y offset
IDLE = dict(back=0, front=0, bob=0, tuck=False, arm=0)
WALK = [
    dict(back=-1, front=1, bob=0, tuck=False, arm=0),
    dict(back=0, front=0, bob=-1, tuck=False, arm=0),
    dict(back=1, front=-1, bob=0, tuck=False, arm=0),
    dict(back=0, front=0, bob=-1, tuck=False, arm=0),
]
JUMP = dict(back=-1, front=2, bob=0, tuck=True, arm=-2)


def hero(outfit, pose=IDLE):
    J = JACK
    spr = Image.new('RGBA', (24, 32), (0, 0, 0, 0))
    p = spr.load()
    bob = pose['bob']

    def f(x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if 0 <= x < 24 and 0 <= y + bob < 32:
                    p[x, y + bob] = C(c) + (255,)

    def d(x, y, c):
        f(x, y, x, y, c)

    top = {'casual': (J['hoodie'], J['hoodie_dk']), 'football': (TEAMS['GB']['J'], TEAMS['GB']['j']),
           'military': (M['camo_a'], M['camo_b']), 'suit': (J['suit'], J['suit_dk'])}[outfit]
    legs = {'casual': (J['jeans'], J['jeans_dk']), 'football': (TEAMS['GB']['P'], TEAMS['GB']['p']),
            'military': (M['camo_a'], M['camo_b']), 'suit': (J['suit'], J['suit_dk'])}[outfit]
    shoe = {'casual': J['trainer'], 'football': UI['ink'], 'military': J['boot'], 'suit': J['shoe']}[outfit]
    b, fr = pose['back'], pose['front']

    # hips
    f(9, 23, 16, 24, legs[0])
    if pose['tuck']:
        # bent legs: shorter, feet apart
        f(9 + b, 25, 11 + b, 27, legs[1]); f(13 + fr, 25, 15 + fr, 27, legs[0])
        f(8 + b, 28, 11 + b, 29, shoe); f(13 + fr, 28, 17 + fr, 29, shoe)
        if outfit == 'casual':
            f(8 + b, 29, 11 + b, 29, J['sole']); f(13 + fr, 29, 17 + fr, 29, J['sole'])
    else:
        f(9 + b, 25, 11 + b, 29, legs[1]); f(13 + fr, 25, 15 + fr, 29, legs[0])
        if outfit == 'football':
            f(9 + b, 27, 11 + b, 29, '#f4f4f4'); f(13 + fr, 27, 15 + fr, 29, '#f4f4f4'); f(15, 23, 15, 26, J['gb_gold'])
        f(9 + b, 30, 12 + b, 31, shoe); f(13 + fr, 30, 17 + fr, 31, shoe)
        if outfit == 'casual':
            f(9 + b, 31, 12 + b, 31, J['sole']); f(13 + fr, 31, 17 + fr, 31, J['sole'])
    # torso (broad shoulders)
    f(8, 13, 16, 13, top[0]); f(7, 14, 17, 15, top[0]); f(8, 16, 16, 22, top[0]); f(7, 14, 8, 22, top[1])
    if outfit == 'football':
        f(7, 14, 17, 14, TEAMS['GB']['T']); f(7, 15, 17, 15, '#f4f4f4')
        for yy, row in enumerate(['###', '..#', '.##', '..#', '###']):
            for xx, ch in enumerate(row):
                if ch == '#':
                    d(9 + xx, 16 + yy, '#f4f4f4')
        f(8, 22, 16, 22, '#f4f4f4')
    if outfit == 'suit':
        f(14, 13, 16, 17, J['shirt']); d(15, 18, J['shirt']); f(13, 14, 13, 18, J['suit_dk'])
        f(8, 21, 16, 22, J['suit_dk'])
    if outfit == 'casual':
        f(8, 12, 10, 13, J['hoodie_dk']); d(15, 16, '#f4f4f4'); d(15, 17, '#f4f4f4')
    if outfit == 'military':
        f(9, 15, 16, 21, '#8c7f5e'); f(10, 17, 15, 17, '#7a6e50'); f(10, 19, 15, 19, '#7a6e50')
    # front arm and hand
    a = pose['arm']
    f(12, 14 + a, 14, 20 + a, top[0]); f(12, 14 + a, 12, 20 + a, top[1])
    if outfit == 'football':
        f(12, 14 + a, 14, 14 + a, TEAMS['GB']['T']); f(12, 15 + a, 14, 15 + a, '#f4f4f4')
    hand = J['glove'] if outfit == 'military' else J['skin']
    f(13, 21 + a, 14, 22 + a, hand)
    # neck
    f(11, 12, 14, 12, J['skin_dk'])
    # head
    f(9, 2, 15, 2, J['skin']); f(8, 3, 17, 9, J['skin']); f(9, 10, 17, 10, J['skin']); f(10, 11, 16, 11, J['skin'])
    f(18, 7, 18, 8, J['skin'])
    f(9, 10, 10, 10, J['skin_dk']); f(10, 11, 11, 11, J['skin_dk'])
    if outfit in ('casual', 'suit'):
        f(9, 1, 15, 1, J['hair_lt']); f(8, 2, 16, 2, J['hair']); f(7, 3, 17, 3, J['hair']); f(7, 4, 16, 4, J['hair']); f(7, 5, 11, 5, J['hair'])
        f(7, 6, 9, 8, J['hair_dk']); f(10, 2, 13, 2, J['hair_lt'])
    f(10, 6, 11, 7, J['skin_dk']); d(11, 8, J['skin_dk'])
    d(15, 6, J['eye']); f(14, 5, 16, 5, J['hair_dk'])
    f(14, 9, 18, 9, J['tache']); d(14, 10, J['tache']); f(15, 10, 17, 10, J['mouth'])
    if outfit == 'football':
        f(9, 0, 15, 0, '#f4f4f4'); f(8, 1, 16, 1, '#f4f4f4'); f(7, 2, 17, 5, '#f4f4f4'); f(7, 6, 12, 10, '#f4f4f4')
        f(7, 1, 8, 10, '#c9ccd4'); f(9, 0, 10, 0, '#c9ccd4'); f(13, 2, 16, 2, '#ffffff')
        f(10, 3, 11, 4, J['gb_gold']); d(12, 8, '#c9ccd4')
        f(18, 6, 18, 10, '#9aa0ac'); f(14, 8, 18, 8, '#9aa0ac'); f(14, 10, 18, 10, '#9aa0ac')
    if outfit == 'military':
        f(7, 1, 17, 5, J['helmet_scrim_a']); f(6, 5, 18, 5, J['helmet_scrim_b'])
        rnd = random.Random(11)
        for x in range(7, 18):
            if rnd.random() < 0.6:
                d(x, 0, rnd.choice([J['helmet_scrim_a'], J['helmet_scrim_b'], M['camo_c']]))
        for _ in range(14):
            d(rnd.randint(7, 17), rnd.randint(1, 4), rnd.choice([J['helmet_scrim_b'], M['camo_c'], M['camo_a']]))
        f(16, 7, 17, 7, J['face_cam_g']); f(9, 8, 11, 8, J['face_cam_b']); f(13, 4, 13, 4, J['helmet_scrim_b'])
        d(11, 9, J['face_cam_g'])
        # rifle at low ready: muzzle down and forward, never aimed
        for i, x in enumerate(range(8, 22)):
            y = 16 + (i * 6) // 13 + a
            d(x, y, J['rifle']); d(x, y + 1, J['rifle_lt'] if i % 4 == 0 else J['rifle'])
        f(14, 19 + a, 15, 21 + a, J['rifle']); d(8, 17 + a, J['rifle'])
        f(12, 17 + a, 13, 18 + a, J['glove'])
    spr = outline(spr)
    if outfit == 'military':
        camo(spr, M['camo_a'], [M['camo_a'], M['camo_b'], M['camo_c'], M['camo_d']], seed=2, blob=2, density=0.18)
    return spr


def hero_frames(outfit):
    """idle, walk x4, jump"""
    return [hero(outfit, IDLE)] + [hero(outfit, p) for p in WALK] + [hero(outfit, JUMP)]


# ---- top-down 12x18 player (faces right) ----------------------------------
TPL = SPEC['sprites']['player_topdown']['template']

# Walk frames swap which leg is extended; tackle leans the body forward.
TPL_WALK_A = TPL[:14] + ['..oPPo..oPPo', '..oKKo..oKKo', '..oKKo......', '.oBBBo......']
TPL_WALK_B = TPL[:14] + ['..oPPo.oPPo.', '..oKKo.oKKo.', '......oKKo..', '......oBBBo.']
TPL_TACKLE = [
    '............',
    '............',
    '.....ooooo..',
    '....oHHHHHo.',
    '...oHTHHHSMo',
    '...oHTHHSSMo',
    '...ohHHHsSMo',
    '..ooohhhhoo.',
    '.oJJJJJJJJSo',
    'oJJTTJJJJJJS',
    'oJJTTJJJJJJo',
    'oSJJJJJJJJo.',
    '.ojjjjjjjjo.',
    '..oPPPPPPo..',
    '.oPPPo.oPPo.',
    'oKKo..oKKo..',
    'oKKo..oKKo..',
    'oBBo..oBBBo.',
]


def topdown(team=None, kit=None, skin=None, tpl=None):
    k = dict(kit or TEAMS[team])
    s = skin or (JACK['skin'], JACK['skin_dk'])
    k.update(S=s[0], s=s[1], M=k.get('M', '#b8bcc8'), B=k.get('B', UI['ink']), o=UI['ink'])
    return from_map(tpl or TPL, k)


def topdown_frames(team=None, kit=None, skin=None):
    """idle, walk A, walk B, tackle"""
    return [topdown(team, kit, skin, t) for t in (TPL, TPL_WALK_A, TPL_WALK_B, TPL_TACKLE)]


MIL_KIT = dict(H=JACK['helmet_scrim_a'], h=JACK['helmet_scrim_b'], T=M['camo_c'], M=JACK['face_cam_g'],
               J=M['camo_a'], j=M['camo_b'], P=M['camo_a'], p=M['camo_b'], K=JACK['boot'], B=UI['ink'])


def soldier_frames(skin=None, seed=5, rifle=True):
    frames = []
    for t in (TPL, TPL_WALK_A, TPL_WALK_B):
        spr = topdown(kit=MIL_KIT, skin=skin, tpl=t)
        camo(spr, M['camo_a'], [M[c] for c in ('camo_a', 'camo_b', 'camo_c', 'camo_d')], seed=seed, blob=1, density=0.2)
        if rifle:
            px = spr.load()
            for (x, y) in [(2, 12), (3, 12), (4, 11), (5, 11), (6, 10), (7, 10), (8, 9), (9, 9), (10, 8), (11, 8)]:
                px[x, y] = C(JACK['rifle']) + (255,)
            px[6, 11] = C(JACK['rifle']) + (255,)
        frames.append(spr)
    return frames
