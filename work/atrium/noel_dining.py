"""Cabinetry, suspended displays and inlaid floors for the first eight snow-town shops."""
from scene import L, HANG, footprints, slab


def _inlay(s, x, z, rows, colours):
    """Flush mosaics leave the exhibit approaches and stool heights unchanged."""
    for dz, row in enumerate(rows):
        for dx, mark in enumerate(row):
            if mark == ' ':
                continue
            before = s.get(x+dx, 0, z+dz)
            assert before.endswith(('_planks', '_wool')), (s.room, before)
            s.p(x+dx, 0, z+dz, colours[mark])


def _rack(s, x, y, z, wood, items):
    # Upper half slabs are flush with the feet of the pots and jars.
    edge = len(items)//2
    for i, item in enumerate(items):
        u = x+i-edge
        if i in (0, len(items)-1):
            s.stair(u, y, z, wood, 3 if i == 0 else 1, True)
        else:
            s.p(u, y, z, slab(wood, True))
        if item:
            s.d(item, u, y+1, z)


def _greenhouse(s):
    # A copper ridge between two living arch supports. The raised centre
    # preserves the line of sight to the original row of hanging plants.
    for side in (-1, 1):
        s.beam(side*5, 6, -2, side, -2, 'oak')
        s.p(side*3, 5, -2, 'azalea_leaves')
        s.p(side*4, 5, -2, 'azalea_leaves_flowered')
        s.p(side*4, 5, -3, 'azalea_leaves')
        s.p(side*3, 4, -2, 'azalea_leaves_flowered')
        s.stair(side, 5, -2, 'oak', 1 if side > 0 else 3, True)
        s.d(226, side, 6, -1)
        # The side walls have potting tables. Add separate oak hoods.
        a = s.sub(side*8, 0, side)
        a.beam(-3, 5, 0, 3, 0, 'oak')
        for u in (-2, 2):
            a.stair(u, 4, 0, 'oak', 3 if u<0 else 1, True)
        a.d(107 if side < 0 else 106, 0, 5, 1)
    s.p(0, 6, -2, 'waxed_weathered_cut_copper')
    s.p(0, 5, -2, HANG)
    _inlay(s, -2, -4, ['ggwgg','gwywg','ggwgg',' g g ','  g  ',' g g ','ggwgg','gwywg','ggwgg'],
           {'g':'green_wool', 'w':'white_wool', 'y':'yellow_wool'})


def _nursery(s):
    # Two birch nursery shelves under the rafters, leaving the centre open.
    for side, items in [(-1, (None, 315, 290, 315, None)),
                        (1, (None, 290, 315, 290, None))]:
        _rack(s, side*3, 4, -5, 'birch', items)
        for x in (side, 5*side):
            s.p(x, 5, -5, 'stripped_oak_log')
        s.p(side, 6, -5, 'birch_planks')
        s.d(225, side*3, 4, -4)
        s.p(side*3, 1, -5, 'stripped_birch_log')
        s.p(side*3, 1, -2, 'pink_terracotta')
    s.p(0, 5, -5, HANG)
    _inlay(s, -2, -2, [' p p ', ' prp ', '  p  ', 'g g g',' gg g','  gg ','  g  '],
           {'p':'pink_wool','r':'red_wool','g':'green_wool'})


def _fishmonger(s):
    # Cold storage bays frame the five existing buckets. The fish are
    # suspended above them, leaving room for the bucket animations.
    s.beam(-8, 5, -4, -8, 4, 'spruce')
    for z in (-2, 0, 2):
        s.d(430, -8, 4, z)
    for z in (-4,4):
        s.p(-8, 4, z, HANG)
    for z in (-3,-1,1,3):
        if abs(z)==1:
            s.p(-8, 1, z, 'blue_ice')
        s.p(-8, 4, z, 'waxed_exposed_cut_copper')
    for z in (-5,5):
        s.col(-8, z, 1, 5, 'stripped_spruce_log')
        s.p(-8, 3, z, 'sea_lantern')
    # Suspended blue and white sailcloth over the two ice counters. Each
    # spar is tied to the nearest longitudinal beam with a chain.
    for side in (-1, 1):
        a = s.sub(side*4, -2)
        a.beam(-2, 6, 0, 2, 0, 'spruce')
        a.p(side*2, 5, 0, 'iron_chain')
        a.p(side*2, 4, 0, HANG)
        for x in (-1, 0, 1):
            a.p(x, 5, 0, 'light_blue_wool' if x else 'white_wool')
            a.p(x, 5, 1, 'cyan_wool' if x else 'white_wool')
        a.d(231, -side, 5, 2)
        a.p(0, 1, 2, 'stripped_spruce_log')
        a.p(0, 1, 1, 'blue_ice')
        a.d(130, 0, 2, 1)
        for x in (-1, 1):
            a.p(x, 1, 2, slab('dark_prismarine'))
    _inlay(s, -2, -4, ['  b  ',' bcb ','bcwcb',' bcb ','  b  ','  w  ','b w b',' bbb ','  b  '],
           {'b':'dark_prismarine','c':'prismarine_bricks','w':'calcite'})


def _grocer(s):
    # A narrow top shelf for the scales and surplus harvest. Leave the
    # hanging produce in the middle of the long rear beam visible.
    for side, item in [(-1, 372), (1, 377)]:
        s.p(side*6, 4, -5, slab('oak', True))
        s.d(item, side*6, 5, -5)
        s.stair(side*7, 4, -5, 'oak', 3 if side < 0 else 1, True)
        s.p(side*7, 5, -5, 'stripped_oak_log')
        s.d(235 if side < 0 else 233, side*6, 4, -4)
    # Framed slatted floor beneath the two existing stalls.
    for x, length, colour in [(-5, 5, 'green_terracotta'), (2, 3, 'orange_terracotta')]:
        for u in range(x, x+length):
            s.p(u, 0, 1, s.timber('stripped_oak_log'))
            s.p(u, 0, 2, colour if (u-x)%2 == 0 else 'white_terracotta')
    _inlay(s, -2, -4, ['  l  ','rr rr', 'rrrrr',' rrr ', '  r  '],
           {'l':'green_wool','r':'red_terracotta'})


def _bakery(s):
    # The kiln sits flush against the back wall. Bracket the two alcoves
    # with bread baskets, flour and honey at different heights.
    for side, trays in [(-1,(None, 442, 406)), (1,(510, 446, None))]:
        a = s.sub(side*5, -5)
        _rack(a, 0, 5, -1, 'spruce', trays)
        a.p(side*2, 5, -1, slab('spruce', True))
        a.p(-side*2, 4, 0, 'brick_block')
        a.stair(-side*2, 5, 0, 'brick', 1 if side<0 else 3)
        a.p(side*2, 5, 0, slab('spruce', True))
        a.d(217, -side*2, 4, 1)
        # Break the sandstone counters into individually framed cake bays.
        for x in (side, side*5):
            s.p(x, 1, -1, 'stripped_spruce_log')
        s.p(side*3, 1, -1, 'chiseled_sandstone')
        s.p(side*3, 5, -1, 'ochre_froglight')
        s.p(side*3, 5, 0, slab('spruce'))
    _inlay(s, -1, -4, ['owo','wow','owo',' w ','owo','wow','owo','wow','owo','wow'],
           {'o':'orange_terracotta','w':'white_terracotta'})


def _coffee(s):
    # Copper espresso counter. The central arch frames the mill, filter
    # and porcelain. Narrow bottle shelves step up behind the barista.
    for side, tools in [(-1, (None, 532, 529)), (1, (514, 516, None))]:
        wall = s.sub(side*7, 0, side)
        wall.beam(-4, 5, 0, 4, 0, 'dark_oak')
        wall.d(119 if side < 0 else 118, 0, 5, 1)
        for u in (-3, 3):
            wall.p(u, 4, 0, HANG)
        for u in (-2, 2):
            wall.d(225, u, 5, 1)
        for u in (-4, -1, 1, 4):
            wall.stair(u, 4, 0, 'dark_oak', 1 if u > 0 else 3, True)
        _rack(s, 4*side, 5, -6, 'dark_oak', tools)
        s.p(5*side, 6, -6, 'iron_chain')
        s.p(2*side, 5, -6, slab('dark_oak', True))
        s.stair(2*side, 4, -3, 'dark_oak', 1 if side>0 else 3, True)
        s.stair(4*side, 4, -3, 'dark_oak', 1 if side>0 else 3, True)
        s.p(5*side, 3, -3, 'waxed_exposed_cut_copper')
        s.p(3*side, 1, -3, 'stripped_dark_oak_log')
        for dz in range(1, 6):
            s.p(side*5, 0, dz, 'brown_wool' if dz%2 else 'orange_wool')
    s.p(0, 5, -3, 'waxed_cut_copper')
    s.d(476, 0, 5, -2)
    s.p(0, 1, -3, 'dark_oak_planks')
    _inlay(s, -1, 0, [' b ','bwb','wyw','bwb',' b '],
           {'w':'white_wool','y':'yellow_wool','b':'brown_wool'})


def _supper(s):
    # A red lacquer hood is echoed by the four sets of table lanterns.
    for side, fitting in [(-1, 498), (1, 500)]:
        _rack(s, side*5, 4, -6, 'dark_oak', (None, 516, None))
        s.d(fitting, side*5, 4, -5)
        for x in (4, 6):
            s.p(side*x, 1, -6, 'red_terracotta')
        for z in (-2, 3):
            s.p(side*3, 1, z, 'stripped_dark_oak_log')
            for dx in (-1, 1):
                s.stair(side*3+dx, 1, z, 'dark_oak', 3 if dx < 0 else 1, True)
                s.p(side*3+dx, 5, z, 'red_wool')
            s.p(side*3, 5, z, 'stripped_dark_oak_log')
    for x in range(-2, 3):
        s.p(x, 5, -5, 'red_terracotta' if x else 'ochre_froglight')
        s.p(x, 6, -5, slab('dark_oak', True) if x else 'dark_oak_log')
    s.d(476, 0, 5, -4)
    _inlay(s, -1, -3, [' b ','brb',' b ','   ',' b ','brb',' b '],
           {'b':'brown_wool','r':'red_wool'})


def _vineyard(s):
    # Copper ties, leaves and clusters of amethyst above the tasting bar.
    s.beam(-6, 6, -2, 6, -2, 'dark_oak')
    for side in (-1, 1):
        for x in (1, 3, 4, 5):
            s.p(x*side, 5, -2, 'oak_leaves')
        s.p(2*side, 5, -2, 'waxed_cut_copper')
        s.p(2*side, 4, -2, HANG)
        s.p(4*side, 5, -1, 'azalea_leaves')
        s.p(4*side, 4, -2, 'amethyst_block')
        s.p(4*side, 1, -2, 'stripped_dark_oak_log')
        s.d(224, side*3, 6, -1)
    s.d(545, 0, 2, -2)
    _inlay(s, -2, -1, [' g g ','  y  ',' w w ','  p  ',' w w ','  y  '],
           {'g':'green_wool','w':'white_wool','p':'pink_wool','y':'yellow_wool'})


def furnish():
    rooms = {'晨露花房': _greenhouse, '郁金香苗圃': _nursery, '海风鲜铺': _fishmonger,
             '果蔬商行': _grocer, '麦穗烘焙坊': _bakery, '榛果咖啡馆': _coffee,
             '暖锅食堂': _supper, '葡萄气泡屋': _vineyard}
    for _, name, x, z, q, *_ in footprints:
        if name in rooms:
            rooms[name](L(x, z, q, name))
