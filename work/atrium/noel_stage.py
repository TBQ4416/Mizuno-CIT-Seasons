"""Four painted sets for the north theatre, viewed from the south.

Local (0, 0, 0) is at the centre of the backdrop, one block above the
stage boards. Only the exported edits use absolute Bedrock coordinates.
Everything that moves is a solid block with default states.
"""
from functools import lru_cache

import scene
from noel_timing import CLOCK, CHAPEL, TREE, BOW, TICKS


GOLD = 'gold_block'
SUN = 'ochre_froglight'
MOON = 'sea_lantern'
SNOW = 'snow'
RED = 'red_concrete'
WINE = 'red_wool'
ROSE = 'red_terracotta'
TIMBER = 'dark_oak_planks'
PINE = 'green_wool'
JADE = 'dark_prismarine'


def _hem():
    """The swags, tiebacks and tassels stay in front of both moving panels."""
    cloth = {}
    for x in range(-16, 17):
        u = abs(x)
        edge = (16, 16, 17, 17, 16, 16, 15, 15, 15, 15, 16, 16, 17, 16, 15, 14, 13)[u]
        for y in range(edge, 19):
            cloth[x, y, 13] = (RED, ROSE, RED, WINE)[u % 4]
        cloth[x, edge, 13] = SUN if u in (3, 12) else GOLD
        if u in (7, 10):
            cloth[x, edge-1, 13] = 'yellow_wool'
        if u >= 14:
            for y in range(19):
                cloth[x, y, 11] = WINE
                cloth[x, y, 12] = (RED if u == 15 else WINE)
                if y < edge and (u == 16 or u == 15 and abs(y-8) > 1
                                 or u == 14 and abs(y-8) > 5):
                    cloth[x, y, 13] = (ROSE, RED, WINE)[u-14]
    for side in (-1, 1):
        for x, y, material in [(13, 8, SUN), (14, 8, GOLD), (15, 9, GOLD),
                               (16, 9, 'yellow_wool'), (13, 7, 'yellow_terracotta'),
                               (13, 6, GOLD), (13, 5, 'yellow_wool'), (14, 5, GOLD)]:
            cloth[side*x, y, 13] = material
    for x, y in [(0, 18), (0, 17), (0, 15), (0, 14), (-1, 16), (1, 16)]:
        cloth[x, y, 13] = 'yellow_wool'
    cloth[0, 16, 13] = SUN
    return cloth


def _velvet():
    # A continuous lining stops the footlights leaking between real folds.
    cloth = {}
    for x in range(-13, 14):
        u = abs(x)
        for y in range(19):
            cloth[x, y, 11] = (RED, RED, WINE, WINE)[u % 4]
            front = 11
            if u % 4 in (0, 1):
                front = 12
                cloth[x, y, 12] = ROSE if u % 4 == 0 else RED
            if y == 1 or u == 0 and y % 4 != 3:
                cloth[x, y, front] = GOLD
            if (u % 4 == 2 and y == 2) or abs(u-7)+abs(y-8) == 2:
                cloth[x, y, front] = 'yellow_terracotta'
            if (u, y) in ((7, 8), (2, 1), (10, 1)):
                cloth[x, y, front] = SUN
    return cloth


def _winter(show=False):
    s = _hem()
    for x in range(-16, 17):
        for y in range(19):
            s[x, y, 0] = 'blue_wool' if y > 11 else 'blue_concrete'
        # Two staggered ridges, with a snow line below the silhouettes.
        top = max(4, 10-abs(x+4), 8-abs(x-3), 10-abs(x-12), 7-abs(x+14))
        for y in range(top+1):
            s[x, y, 1] = (SNOW if top-y <= (x % 3 == 0)
                          else 'light_blue_terracotta' if y >= 5 else 'cyan_terracotta')
        for z in range(2, 11):
            stream = abs(x) <= 1 + (z > 7)
            s[x, 0, z] = 'light_blue_concrete' if stream else SNOW
    # The travelling sky moves the moon away from the chapel spire. The
    # parked set stays identical to the one in the original theatre shell.
    moon_x, moon_y = (7, 14) if show else (-9, 13)
    for dx, dy in [(-1, 2), (0, 2), (1, 2), (-2, 1), (-1, 1), (-2, 0),
                   (-1, 0), (-2, -1), (-1, -1), (1, -2), (-1, -2), (0, -2)]:
        s[moon_x+dx, moon_y+dy, 0] = SUN if dx < -1 else 'white_wool'
    east = [(3, 17), (5, 10), (11, 16), (13, 13)] if show else [(4, 16), (6, 10), (9, 15), (12, 13)]
    for x, y in [(-15, 13), (-13, 17), (-6, 16), (-4, 12), (-2, 15),
                 (2, 12), *east, (15, 16)]:
        s[x, y, 0] = MOON if x % 3 else 'white_wool'
    if show:
        # Wrap the sky round both wings and overhead to hide the theatre
        # walls when viewed from the front rows and the side aisles.
        for z in range(1, 11):
            for x in range(-16, 17):
                s[x, 18, z] = 'blue_wool'
            for x in (-16, 16):
                for y in range(1, 18):
                    s[x, y, z] = 'blue_wool' if y > 11 else 'blue_concrete' if y > 4 else JADE
        for x, y, z in [(-16, 13, 4), (16, 10, 6), (-16, 8, 8), (16, 15, 8),
                        (-9, 18, 6), (0, 18, 3), (7, 18, 7), (-3, 18, 8)]:
            s[x, y, z] = MOON
        for x in (-13, 13):
            for y in range(1, 4):
                s[x, y, 5] = TIMBER
            s[x, 4, 5] = SUN
            s[x, 5, 5] = GOLD
    for x, h in [(-15, 6), (-12, 5), (-5, 4), (-2, 5), (3, 6), (6, 4), (13, 6), (15, 4)]:
        for j, r in enumerate((0, 1, 1, 2, 1, 2)[:h]):
            for dx in range(-r, r+1):
                if abs(x+dx) <= 16:
                    s[x+dx, h-j, 2] = SNOW if abs(dx) == r and j % 2 else JADE
    # A little arched footbridge, in front of the middle flypiece.
    for x in range(-4, 5):
        y = 1 if abs(x) >= 3 else 2
        for z in ((6, 7) if abs(x) < 4 else (7,)):
            s[x, y, z] = TIMBER
            if abs(x) > 1:
                s[x, 1, z] = 'spruce_planks'
        s[x, y+1, 7] = SNOW
    for x in (-4, 4):
        s[x, 2, 7] = TIMBER
        s[x, 3, 7] = GOLD
    for x in (-12, -8, 8, 12):
        s[x, 0, 10] = SUN
    return s


# Raised wooden scenery. Each line is a horizontal row, from roof to floor.
# Upper-case accents project one block in front of the flats.
INK = {
    's': SNOW, 'w': 'white_wool', 'v': WINE, 'r': RED, 'g': PINE,
    't': TIMBER, 'p': 'spruce_planks', 'b': 'brick_block', 'o': 'oak_planks',
    'j': JADE, 'a': GOLD, 'm': 'yellow_terracotta', 'h': 'light_blue_terracotta',
    'i': 'cyan_terracotta', 'c': 'white_terracotta', 'k': 'black_terracotta',
    'u': 'cyan_wool', 'e': 'green_concrete', 'y': 'yellow_wool', 'l': SUN,
}


def _flat(cx, z, rows):
    cells = {}
    for y, row in enumerate(reversed(rows), 1):
        assert len(row) % 2
        for i, symbol in enumerate(row):
            if symbol == '.':
                continue
            x = cx+i-len(row)//2
            color = INK[symbol.lower()]
            cells[x, y, z] = TIMBER if symbol.isupper() else color
            if symbol.isupper():
                cells[x, y, z+1] = color
    return cells


def _cabin(cx):
    roof = 'r' if cx < 0 else 'j'
    rows = [
        '....S..s.',
        '...SRS.b.',
        '..SRtRSb.',
        '.SRohaRS.',
        'SRtttttRS',
        '.TompooT.',
        '.ThpoohT.',
        '.ThpoohT.',
        '.TttpttT.',
    ]
    return _flat(cx, 5, [row.replace('R', roof.upper())[::1 if cx < 0 else -1]
                         for row in rows])


def _clock():
    return _flat(0, 4, [
        '...A...',
        '..SAS..',
        '.SJJJS.',
        'SJJJJJS',
        'ATTTTTA',
        'TawwwaT',
        'TwwkwwT',
        'TkkawwT',
        'TwwwwwT',
        'TawwwaT',
        'TTAAATT',
        '.ThchT.',
        '.ThphT.',
        '.TopoT.',
        '.TtptT.',
    ])


def _chapel():
    return _flat(-8, 5, [
        '....A....',
        '...aAa...',
        '....A....',
        '...SJS...',
        '..SJJJS..',
        '...TaT...',
        '..STiTS..',
        '.SJTTTJS.',
        'SJwcicwJS',
        '.TciricT.',
        '.TwcicwT.',
        '.ThppphT.',
        '.ThppphT.',
        '.TcptpcT.',
    ])


def _bakery():
    return _flat(8, 5, [
        '.S..S....',
        '.b.SRS...',
        '.bSRoRS..',
        '.SRohoRS.',
        'SRoohooRS',
        '.TaaaaaT.',
        'rwrwrwrwr',
        '.ThhphhT.',
        '.ThhphhT.',
        '.Tooptot.',
    ])


def _fir():
    # The branches form a shallow chevron. Return faces where the contour
    # steps backward keep the painted tree solid from seats off the aisle.
    tree = {}
    rows = [
        '......A......',
        '.....aaa.....',
        '......A......',
        '.....seg.....',
        '....gereS....',
        '.....ggg.....',
        '....seegg....',
        '...gerggre...',
        '..sgggggggs..',
        '....ggggg....',
        '...geerseg...',
        '..sggrggrgg..',
        '.ggggggggggs.',
        '.....ttt.....',
    ]
    for y, row in enumerate(reversed(rows), 1):
        for i, symbol in enumerate(row):
            if symbol == '.':
                continue
            x = i-6
            z = 9-int(abs(x) > 1)
            tree[x, y, z] = INK[symbol.lower()]
            if abs(x) == 1:
                tree[x, y, z-1] = PINE
    return tree


def _presents():
    boxes = {}
    for x, h, color, ribbon in [(-5, 2, RED, GOLD), (-2, 1, JADE, 'yellow_wool'),
                                (2, 2, 'yellow_terracotta', RED), (5, 1, WINE, 'white_wool')]:
        for y in range(1, h+1):
            for dx in (-1, 0, 1):
                boxes[x+dx, y, 10] = ribbon if dx == 0 else color
        boxes[x, h+1, 10] = ribbon
    return boxes


def _show():
    """The four tableaux share one timeline with the 144-second score."""
    village = _winter()
    homes = [_cabin(-8), _cabin(8)]
    for house in homes:
        village.update(house)
    cues = {}

    def cue(tick, points):
        cues.setdefault(tick, {}).update(points)

    # Matching ornaments change above the wings on the four musical phrases.
    # Keep the centre open for the clock, the tree and the dancers.
    previous = {}
    for tick, rows in [
        (64,  ['..g..','.rrr.','.rgr.','rrrrr','..*..']),
        (CLOCK+18, ['..ggg','..g.g','..g.g','.*g*g','gg.gg']),
        (CHAPEL+16,['..*..','g.*.g','.***.','g.*.g','..*..']),
        (TREE+18,['g...g','rg.gr','rr*rr','.g.g.','g...g'])
    ]:
        motif = {(side*(9+i),14-j,10): {'g':GOLD, 'r':RED, '*':SUN}[ch]
                 for side in (-1,1) for j,row in enumerate(rows)
                 for i,ch in enumerate(row) if ch != '.'}
        cue(tick,{**dict.fromkeys(previous, 'air'),**motif})
        previous = motif

    def lift(tick, flat, up=True, step=8):
        # Clip the set at the snow line as it enters or leaves the stage.
        height = max(y for x, y, z in flat)
        before = {} if up else flat
        for i in range(1, height+1):
            shift = height-i if up else i
            after = {(x, y-shift, z): v for (x, y, z), v in flat.items() if y > shift}
            cue(tick+(i-1)*step, {**dict.fromkeys(before, 'air'), **after})
            before = after

    # 0:00 · 月下初雪. The first candles appear in the two houses.
    cue(96, {(-4, 3, 7): SUN, (4, 3, 7): SUN})
    for i, x in enumerate((-10, -6, 6, 10)):
        cue(128+i*64, {(x, y, 5): SUN for y in (2, 3)})
    cue(CLOCK-64, {(x, 6, 5): SUN for x in (-8, 8)})

    # 0:22.4 · 雪镇报时. The clock rises behind the bridge.
    clock = _clock()
    lift(CLOCK, clock)
    cue(CLOCK+128, {(0, 15, 5): SUN, (-3, 11, 5): SUN, (3, 11, 5): SUN})
    cue(CLOCK+256, {(x, y, 4): SUN for x, y in [(-1, 10), (1, 10), (-1, 6), (1, 6)]})
    cue(CLOCK+448, {(x, y, 4): SUN for x in (-1, 1) for y in (3, 4)})
    cue(CLOCK+640, {(x, 5, 5): SUN for x in (-1, 1)})

    # 1:00.8 · 礼拜堂的灯. The wings change together on the orchestral bridge.
    for j, house in enumerate(homes):
        lift(CHAPEL+j*3, house, up=False, step=5)
    lift(CHAPEL+48, _chapel(), step=5)
    lift(CHAPEL+51, _bakery(), step=5)
    cue(CHAPEL+192, {(-8, 13, 6): SUN, (-8, 8, 5): SUN, (-8, 5, 5): 'pearlescent_froglight'})
    cue(CHAPEL+320, {(x, y, 5): SUN for x in (-10, -6) for y in (2, 3)})
    cue(CHAPEL+512, {(x, y, 5): SUN for x in (6, 7, 9, 10) for y in (2, 3)})
    cue(CHAPEL+608, {(8, 7, 5): SUN, (8, 6, 5): SUN})
    cue(CHAPEL+704, {(x, 5, 5): SUN for x in (6, 8, 10)})

    # 1:39.2 · 树顶一颗星. The final set rises, then the lights climb the tree.
    lift(TREE, clock, up=False, step=4)
    tree = _fir()
    lift(TREE+64, tree, step=4)
    cue(TREE+192, _presents())
    for i, lights in enumerate((
        [(-4, 3), (-1, 3), (1, 4), (3, 4)],
        [(-3, 7), (0, 6), (3, 7)],
        [(-2, 10), (0, 9), (1, 11)],
    )):
        cue(TREE+256+i*160, {(x, y, 9-int(abs(x) > 1)): SUN for x, y in lights})
    cue(BOW, {(x, y, z): SUN for (x, y, z), v in tree.items() if v == GOLD})
    return village, cues


def _edits(values):
    rows = []
    for (x, y, z), material in sorted(values.items()):
        assert -16 <= x <= 16 and 0 <= y < 19 and 0 <= z < 14, (x, y, z)
        rows.append([x, scene.Y+6+y, -186+z, 'minecraft:'+material])
    return rows


@lru_cache(maxsize=1)
def _compile():
    village, cues = _show()
    panels = _velvet()
    assert panels.keys().isdisjoint(village)
    initial = {**village, **panels}
    live = initial.copy()
    touched = set()

    def move(patch):
        delta = {p: v for p, v in patch.items() if live.get(p, 'air') != v}
        live.update(delta)
        touched.update(delta)
        assert 0 < len(delta) <= 80, len(delta)
        return _edits(delta)

    def batches(patch):
        changes = [(p, v) for p, v in patch.items() if live.get(p, 'air') != v]
        return [move(dict(changes[i:i+80])) for i in range(0, len(changes), 80)]

    # Keep the curtain closed for the first 30 opening ticks and the last
    # 30 closing ticks. The angular blue wings are only needed on stage.
    folds = [{p: v for p, v in panels.items() if abs(p[0]) == i} for i in range(14)]
    setup = batches(_winter(show=True))
    opening = [[.3*i/len(setup), edits] for i, edits in enumerate(setup)]
    opening.extend([.3+.7*i/13, move(dict.fromkeys(fold, 'air'))] for i, fold in enumerate(folds))
    music = [[tick/TICKS, move(cues[tick])] for tick in sorted(cues)]
    closing = [[.75*i/13, move(fold)] for i, fold in enumerate(reversed(folds))]
    # Reset only after the drapes meet. No flashing scenery at the final chord.
    packed = batches({p: initial.get(p, 'air') for p in sorted(touched)})
    closing.extend([.75+.25*i/len(packed), edits] for i, edits in enumerate(packed, 1))
    assert all(live[p] == initial.get(p, 'air') for p in touched)
    return initial, opening, music, closing, _edits({p: initial.get(p, 'air') for p in touched})


def stage():
    """Build the closed stage after the theatre shell and its y=5 platform."""
    scene.fill(-16, 6, -186, 16, 24, -173, 'air')
    for (x, y, z), material in _compile()[0].items():
        scene.put(x, 6+y, -186+z, material)


def opening():
    return _compile()[1]


def frames():
    return _compile()[2]


def closing():
    return _compile()[3]


def reset():
    """All and only the cells a performance can touch, for an interrupted show."""
    return _compile()[4]
