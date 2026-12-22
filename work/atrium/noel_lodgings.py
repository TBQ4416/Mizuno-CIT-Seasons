"""Six suites and the music, toy, painting, pottery and glass halls."""
from scene import L, footprints, slab, span


# Bed curtains, rug ground, woven motif, and the objects above the washstand.
# Motifs are oriented towards someone standing in the doorway.
ROOMS = (
    ('晨橡房', 'oak', 'orange', 'brown', ('..*..', '.*.*.', '*.*.*', '.*.*.', '..*..'), (516, 608)),
    ('松影房', 'spruce', 'green', 'brown', ('..*..', '.***.', '..*..', '*****', '..*..'), (315, 219)),
    ('小熊房', 'birch', 'pink', 'red', ('*...*', '.***.', '*.*.*', '.***.', '..*..'), (184, 211)),
    ('铁艺房', 'jungle', 'gray', 'cyan', ('*****', '.***.', '..*..', '..*..', '.***.'), (575, 578)),
    ('风铃房', 'acacia', 'cyan', 'blue', ('..*..', '.***.', '.*.*.', '*****', '..*..'), (589, 587)),
    ('夜航房', 'dark_oak', 'blue', 'purple', ('..*..', '..**.', '.*.*.', '*****', '.***.'), (638, 608)),
)


def _suite(a, scheme):
    name, wood, tone, hem, emblem, objects = scheme
    a.room = name
    # Turn the front valance into a real half tester with a gathered lining.
    for x in span(-2, 2):
        for z in (-6, -5, -4):
            cloth = 'white' if abs(x) == 1 or (x == 0 and z == -6) else tone
            a.p(x, 5, z, cloth+'_wool')
        a.p(x, 0, -4, hem+'_wool')
        a.p(x, 0, 3, hem+'_wool' if x % 2 else 'white_wool')
    for z, row in enumerate(emblem, -2):
        for x, symbol in enumerate(row, -2):
            a.p(x, 0, z, ('white' if symbol == '*' else hem if abs(x) == 2 else tone)+'_wool')
    # Open brackets make room for the existing picture and wall shelf.
    for side, ornament in zip((-1, 1), objects):
        a.p(6, 4, 2*side, slab(wood, True))
        a.p(6, 4, side, slab(wood, True))
        a.d(ornament, 6, 5, side, 1)
        a.p(6, 5, side*2, wood+'_log')
        a.p(-6, 5, side, slab(wood, True))
        a.p(-6, 5, 2*side, 'bookshelf' if tone in ('orange','green','blue') else wood+'_planks')
    a.beam(6, 6, -2, 6, 2, wood)
    a.p(-6, 5, 0, 'ochre_froglight')
    a.beam(-6, 6, -2, -5, -2, wood)
    a.beam(-6, 6, 2, -5, 2, wood)
    a.beam(-6, 6, -1, -6, 1, wood)


def _orchestra(s):
    # Two strips of keys between the four toy stages. Keep existing floor lamps.
    for z in (-2, 4):
        for x in span(-5, 5):
            s.p(x, 0, z, 'quartz_block')
            if abs(x) != 4:
                s.p(x, 0, z-1, 'polished_blackstone' if x in (-5,-3,0,2,5) else 'quartz_block')
    for z, y in ((-5, 5), (1, 4)):
        for x, colour in ((-4, 'green'), (4, 'blue')):
            a = s.sub(x,z)
            # Brocade strip under the existing hem, a lit crest on each arch.
            for i in span(-1,1):
                a.p(i, 0, 0, colour+'_wool')
            for side in (-1,1):
                a.stair(side, y+1, 0, 'dark_oak', 3 if side < 0 else 1)
                if a.get(side*2,y+1,0) == 'air':
                    a.p(side*2, y+1, 0, slab('dark_oak'))
                a.p(side*3, 2, 0, colour+'_wool')
            a.p(0, y+1, 0, 'chiseled_sandstone')
            if z == 1:
                a.p(0, 6, 0, 'ochre_froglight')
    s.beam(-6, 5, -7, 6, -7, 'spruce')
    for x in (-6,-5,5,6):
        s.p(x, 4, -7, 'spruce_leaves')


def _post(s):
    # Sort parcels on the low return counter below the existing garland.
    counter = s.sub(-7, 0, -1)
    for x, parcel in [(-3, 211), (-2, 212), (0, 635), (2, 211), (3, 212)]:
        counter.p(x, 1, 0, 'stripped_spruce_log' if abs(x)==3 else 'spruce_planks')
        counter.d(parcel, x, 2, 0)
    for x in (-1,1):
        counter.p(x, 1, 0, slab('spruce', True))
    # Holly over the long wrapping counter, two short swags above the ribbons.
    for side in (-1, 1):
        s.col(side*5, -5, 4, 5, 'spruce_log')
        s.p(side*3, 5, -5, 'ochre_froglight')
        s.d(225, side*3, 5, -4)
        s.p(side, 5, -5, 'spruce_leaves')
        s.p(side*3, 1, -5, 'dark_oak_planks')
    s.beam(-4, 4, -5, 4, -5, 'spruce')
    for x in (0,-2,2,-4,4):
        s.p(x, 5, -5, 'spruce_leaves')
    s.d(226, 0, 4, -4)
    for z in span(-4,4):
        s.p(7, 5, z, slab('spruce', True))
        if z%3:
            s.p(7, 4, z, ('red' if z%2 else 'white')+'_wool')
    # A red gift with a crossing ribbon, flush with the wood floor.
    for x in span(-2,2):
        for z in span(1,5):
            s.p(x, 0, z, ('yellow' if not x or z==3 else 'red' if (x+z)%2 else 'green')+'_wool')


def _atelier(s):
    # The original partitions remain the backing of all sixteen paintings.
    # Draw the tall frames out at the ends and rake light across the canvases.
    for side in (-1,1):
        for z in span(-4,3):
            s.p(3*side, 1, z, 'dark_oak_planks')
            s.p(3*side, 4, z, 'stripped_oak_log')
            if z in (-4,3):
                s.col(3*side, z, 1, 4, 'dark_oak_log')
            for x in (2,4):
                s.p(x*side, 5, z, slab('oak', True))
                if z in (-3,1):
                    s.p(x*side, 5, z, 'ochre_froglight')
            if z%2:
                s.p(side, 0, z, 'waxed_weathered_cut_copper')
        s.p(3*side, 5, 4, 'dark_oak_planks')
        s.beam(3*side, 6, 3, 3*side, 4, 'dark_oak')
        s.p(3*side, 6, 5, 'oak_leaves')
    for x in span(-6,6):
        s.p(x, 5, -8, slab('dark_oak', True))
        if x%3 == 0:
            s.p(x, 5, -8, 'ochre_froglight')
            s.p(x, 6, -8, 'dark_oak_log')
    for x, colour in zip(span(-2,2), ('red','orange','yellow','green','blue')):
        s.p(x, 0, 5, colour+'_terracotta')
        s.p(x, 0, 6, 'white_terracotta')


def _kiln(s):
    # The crockery shelf picks up the brick kiln and blue-glazed pottery.
    for x in span(-6,6):
        if x%3 == 0:
            s.p(x, 1, -5, 'brick_block')
        else:
            s.p(x, 1, -5, slab('stone_brick', True))
        if not x%3:
            s.p(x, 4, -5, 'chiseled_sandstone')
        else:
            s.p(x, 4, -5, slab('acacia', True))
    for x in (-6,0,6):
        s.p(x, 5, -5, 'brick_block')
    for x in (-4,-2,2,4):
        s.d(587 if abs(x)==4 else 589, x, 5, -5)
    for x in span(-6,6):
        for z in (3,4):
            tile = 'cyan' if (x+z)%2 else 'white'
            s.p(x, 0, z, tile+'_terracotta')
    for side in (-1,1):
        s.beam(side*4, 5, -2, side*6, -2, 'acacia')
        s.hang(side*6, -2, 4, 4)
        s.d(232, side*4, 4, -2)


def _chapel(s):
    for side in (-1,1):
        # Gold and lapis borders around the carpet, interrupted at pews.
        for z in span(-6,6):
            if z%3:
                s.p(side, 0, z, 'purple_wool')
                if z != 1:
                    s.p(side*6, 0, z, 'dark_prismarine')
            else:
                s.p(0, 0, z, 'yellow_wool')
                s.p(side*6, 0, z, 'chiseled_quartz_block')
        for z in (-6,-2,2,6):
            # Brass keys in the stone ribs and fir sprigs facing the pews.
            s.p(8*side, 4, z, 'chiseled_quartz_block')
            s.p(8*side, 1, z, 'dark_prismarine')
            s.d(224, 7*side, 4, z, side)
            s.p(6*side, 6, z, slab('dark_oak', True))
            s.p(5*side, 7, z, 'dark_oak_planks')
        for z in (-4,0,4):
            s.beam(7*side, 7, z-1, 7*side, z+1, 'dark_oak')
            s.hang(7*side, z, 6, 5)
        s.col(side*5, -7, 5, 7, 'quartz_pillar')
        s.p(side*5, 4, -7, 'ochre_froglight')
        s.p(side*5, 5, -6, slab('dark_oak', True))


def furnish():
    rooms = {'羊毛合奏厅': _orchestra, '冬青礼物屋': _post, '风色画室': _atelier,
             '陶匠之家': _kiln, '虹彩礼堂': _chapel}
    for _, title, x, z, q, *_ in footprints:
        s = L(x, z, q, title)
        if title in ('西翼客舍', '东翼客舍'):
            side = 0 if title == '西翼客舍' else 3
            for i, u in enumerate((-14,0,14)):
                _suite(s.sub(u,0), ROOMS[side+i])
        elif title in rooms:
            rooms[title](s)
