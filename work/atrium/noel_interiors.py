"""Small stories at the windows and seasonal dressings on the existing tie beams."""
from rooms import *


# Position along the shop window, joinery, work in progress, wall fitting,
# woven colour, hanging details (left to right), motif on the beam.
SHOPS = {
    '晨露花房':    (-5, 'oak',      'open',  (570, 290, 315), 645, 'green',      (244, 247), 226),
    '郁金香苗圃':  ( 4, 'birch',    'bar',   (287, 252, 289), 108, 'pink',       (253, 256), 225),
    '海风鲜铺':    (-6, 'spruce',   'crate', (433, 417, 493), 502, 'cyan',       (418, 419), 231),
    '果蔬商行':    ( 5, 'oak',      'crate', (372, 494, 377), 641, 'green',      (373, 378), 233),
    '麦穗烘焙坊':  (-5, 'spruce',   'open',  (406, 447, 514), 217, 'orange',     (234, 234), 225),
    '榛果咖啡馆':  ( 4, 'dark_oak', 'bar',   (521, 520, 519), 496, 'brown',      (247, 247), 224),
    '暖锅食堂':    (-6, 'oak',      'stone', (490, 473),      498, 'red',        (423, 424), 229),
    '葡萄气泡屋':  ( 5, 'spruce',   'crate', (534, 545, 552), 109, 'purple',     (238, 238), 224),
    '木作间':      (-5, 'oak',      'bar',   (721, 701, 711), 706, 'brown',      (230, 230), 694),
    '赤炉锻造厂':  ( 6, 'dark_oak', 'stone', (720, 755, 712), 710, 'gray',       (242, 242), 758),
    '行囊皮具铺':  ( 4, 'spruce',   'open',  (728, 635, 576), 729, 'orange',     (234, 242), 725),
    '矿石陈列室':  (-4, 'dark_oak', 'stone', (723, 759, 719), 127, 'light_blue', (232, 232), 210),
    '星尘图书室':  ( 5, 'dark_oak', 'open',  (608, 606, 126), 115, 'red',        (240, 240), 224),
    '航图与信笺':  (-4, 'spruce',   'open',  (625, 637, 634), 641, 'blue',       (232, 236), 682),
    '月桂药房':    ( 4, 'dark_oak', 'bar',   (592, 600, 595), 500, 'purple',     (259, 250), 226),
    '星轨观象台':  ( 4, 'spruce',   'open',  (638, 620, 154), 645, 'blue',       (232, 238), 210),
    '羊毛合奏厅':  (-5, 'spruce',   'open',  (165, 606, 184),  42, 'pink',       (230, 236), 213),
    '冬青礼物屋':  ( 4, 'spruce',   'bar',   (211, 633, 212), 213, 'red',        (240, 240), 217),
    '风色画室':    (-4, 'oak',      'open',  (713, 714, 716), 647, 'cyan',       (253, 259), 226),
    '陶匠之家':    ( 5, 'acacia',   'stone', (580, 586, 588), 478, 'orange',     (234, 230), 476),
    '虹彩礼堂':    (-5, 'dark_oak', 'open',  (144, 601, 146), 210, 'purple',     (238, 232), 224),
}


# A breakfast tray, a botanist's notes, milk for a toy rabbit,
# a smith's toolkit, a tea service and a traveller writing home.
SUITES = {
    '西翼客舍': (
        ('晨橡房', 'oak',      (466, 510, 518), 119, 'orange'),
        ('松影房', 'spruce',   (303, 607, 625), 645, 'green'),
        ('小熊房', 'birch',    (184, 514, 446), 217, 'pink'),
    ),
    '东翼客舍': (
        ('铁艺房', 'jungle',   (712, 702, 130), 705, 'gray'),
        ('风铃房', 'acacia',   (516, 523, 517), 108, 'cyan'),
        ('夜航房', 'dark_oak', (636, 628, 630), 682, 'blue'),
    ),
}


def _window(a, wood, style, items, fitting, colour):
    # Keep the middle pane clear. The fitting sits over the first cabinet.
    lo = -1 if len(items) == 3 else 0
    for u in span(lo, 1):
        assert all(a.get(u, y, 0) == 'air' for y in (1, 2)), (a.room, u)
        assert a.get(u, 1, -1) not in passthru
    assert a.get(lo, 3, -1) not in passthru
    desk(a, lo, 0, items, wood, style=style)
    a.d(fitting, lo, 3, 0)
    if style == 'bar':
        a.d(94 + ['oak','spruce','birch','jungle','acacia','dark_oak'].index(wood), 0, 1, 1)
    # Flush woven runner, preserving the floor height of the walkable aisle.
    for u in span(lo, 1):
        if a.get(u, 0, 1).endswith('_planks'):
            a.p(u, 0, 1, ('white' if u == 0 else colour) + '_wool')


def _truss(s, r, h, wood, left, right, motif):
    # Preserve the high atriums, telescope and paintings at the three tall halls.
    z = {'星尘图书室': -3, '星轨观象台': 4, '风色画室': -5}.get(s.room, 0)
    a = s.sub(0, z)
    y = h - 1
    if z:
        for sign in (-1, 1):
            assert a.get(sign*(r-3), y, 0).endswith('_log')
            assert all(a.get(sign*k, y, 0) == 'air' for k in span(1, r-4))
            a.beam(sign, y, 0, sign*(r-4), 0, wood)
    for sign, hanging in ((-1, left), (1, right)):
        assert all(a.get(sign*u, y, 0).endswith('_log') for u in (2, 4))
        assert all(a.get(sign*2, h0, 0) == 'air' for h0 in (y-1, y-2))
        a.d(hanging, sign*4, y-1, 0)
        a.hang(sign*2, 0, y-1, y-2)
        a.d(motif, sign*2, y, 1)


def _hearth(a, stone='brick_block', wood='dark_oak', mantel=225):
    # A luminous firebox behind a grate: no open flame near a timber wall.
    a.box(-1, 1, 0, 1, 3, 0, stone)
    a.p(0, 1, 0, 'shroomlight')
    a.p(0, 2, 0, SUN)
    a.col(0, 1, 1, 2, 'iron_bars')
    a.col(0, 0, 4, 5, stone)
    a.box(-1, 3, 1, 1, 3, 1, slab(wood, True))
    for side in (-1, 1):
        a.col(side, 1, 1, 2, 'chiseled_stone_bricks')
        a.stair(side, 4, 0, 'brick' if stone == 'brick_block' else 'stone_brick', 3 if side < 0 else 1)
        a.d(154 if side < 0 else 219, side, 4, 1)
    a.d(mantel, 0, 4, 1)


def _settle(a, wood, colour, tea):
    # A deep window seat with raised arms, contrasting cushions and tied curtains.
    a.beam(-2, 5, 0, 2, 0, wood)
    for side in (-1, 1):
        a.col(2*side, 0, 1, 4, colour+'_wool')
        a.p(2*side, 3, 0, 'yellow_terracotta')
        a.p(side, 4, 0, colour+'_wool')
        a.p(2*side, 1, 1, wood+'_planks')
        a.p(2*side, 2, 1, slab(wood))
        a.p(side, 1, 0, wood+'_planks')
        a.p(side, 2, 0, colour+'_wool')
        a.stair(side, 1, 1, wood, 0)
    a.col(0, 0, 1, 2, 'white_wool')
    a.stair(0, 1, 1, wood, 0)
    a.hang(0, 0, 4, 4)
    if tea:
        a.p(0, 1, 3, slab(wood, True))
        a.d(tea, 0, 2, 3, 2)


def _awning(a, half, colour):
    for side in (-half, half):
        a.beam(side, 6, 1, side, 2, 'oak')
        a.col(side, 1, 5, 5, 'iron_chain')
    a.beam(-half, 4, 0, half, 0, 'oak')
    for u in span(-half, half):
        a.p(u, 4, 1, ('white' if u%2 else colour)+'_wool')
        a.p(u, 5, 0, ('white' if u%2 else colour)+'_wool')
    a.d(122, -1, 3, 0)


def _greenhouse(s):
    # Two raised propagation beds. The opening between them keeps a long view.
    tulips = s.room == '郁金香苗圃'
    for side in (-1, 1):
        a = s.sub(4*side, -2)
        a.p(0, 1, 0, 'moss_block')
        a.d((265 if side < 0 else 277) if tulips else (315 if side < 0 else 317), 0, 2, 0)
        for u in (-1, 1):
            a.p(u, 1, 0, 'stripped_birch_log' if tulips else 'stripped_oak_log')
            a.p(u, 2, 0, 'azalea_leaves_flowered' if u == side else 'azalea_leaves')
        a.col(side, 0, 3, 4, 'azalea_leaves')
        a.p(0, 4, 0, 'azalea_leaves_flowered')
        a.p(side, 5, 0, 'azalea_leaves_flowered')
        a.p(side, 4, 1, 'azalea_leaves')
        a.p(side, 4, -1, 'azalea_leaves')
    if tulips:
        _settle(s.sub(5, 6, 2), 'birch', 'pink', None)
    else:
        a = s.sub(-5, 6, 2)
        a.beam(-1, 4, 0, 1, 0, 'oak')
        a.d(304, 1, 3, 0)
        a.p(-1, 1, 0, B('cauldron', fill_level=6))
        a.p(0, 1, 0, 'moss_block')
        a.d(315, 0, 2, 0)
        a.hang(-1, 0, 3, 3)


def _market(s):
    if s.room == '海风鲜铺':
        for side in (-1, 1):
            a = s.sub(4*side, -1)
            a.box(-1, 1, 0, 1, 1, 0, 'packed_ice')
            for u in (-1, 1):
                a.p(u, 1, 1, slab('spruce'))
            a.p(0, 1, 1, 'spruce_planks')
            a.d(434 if side < 0 else 436, 0, 2, 1)
            a.row([427, 0, 417] if side < 0 else [431, 0, 426], -1, 2, 0)
        a = s.sub(-6, 7, 2)
        a.p(-1, 1, 0, BAR)
        a.p(0, 1, 0, 'packed_ice')
        a.p(1, 1, 0, BAR)
        a.p(-1, 2, 0, BAR)
        a.d(130, -1, 3, 0)
        a.d(435, 1, 2, 0)
    else:
        for side in (-1, 1):
            s.beam(side, 6, 3, side*5, 3, 'oak')
        _awning(s.sub(-3, 1), 2, 'green')
        _awning(s.sub(3, 1), 1, 'orange')
        for u, item in ((-5, 372), (-3, 377), (4, 372)):
            s.p(u, 1, -2, BAR)
            s.d(item, u, 2, -2)
        for u in (-5, 5):
            s.beam(u-1, 0, -2, u+1, -2, 'oak')


def _restaurant(s):
    if s.room == '麦穗烘焙坊':
        _settle(s.sub(-5, 6, 2), 'spruce', 'orange', None)
        for u in (-3, 3):
            a = s.sub(u, -1)
            for x in (-2, 2):
                a.p(x, 5, 0, 'iron_chain')
            a.beam(-2, 6, 0, 2, 0, 'spruce')
            a.beam(-2, 4, 0, 2, 0, 'birch')
            a.d(122, -1, 3, 0)
            a.d(217, 0, 4, 1)
    elif s.room == '榛果咖啡馆':
        _hearth(s.sub(4, 7, 2))
        # Carved gantry with a narrow crockery shelf over the coffee bar.
        for side in (-5, 5):
            s.col(side, -3, 1, 4, 'dark_oak_log')
            s.p(side, 2, -3, 'waxed_cut_copper')
        s.beam(-5, 5, -3, 5, -3, 'dark_oak')
        for u in (-3, 3):
            s.hang(u, -3, 4, 4)
            s.d(119, u, 5, -2)
    elif s.room == '暖锅食堂':
        for side in (-1, 1):
            # Lacquered table runners and individual pools of light.
            for z in (-2, 3):
                a = s.sub(side*3, z)
                a.flat(-1, -1, 1, 1, 0, 'red_wool')
                a.box(-1, 0, 0, 1, 0, 0, 'white_wool')
                a.p(0, 0, 0, 'yellow_wool')
                a.beam(0, 6, 0, side, 0, 'oak')
                a.hang(0, 0, 5, 4)
                a.d(476, side, 6, 1)
        s.p(-6, 1, 6, B('cauldron', fill_level=6))
        s.p(-5, 1, 6, 'cut_sandstone')
        s.d(474, -5, 2, 6, 2)
        s.d(504, -6, 3, 6, 2)
    else:
        a = s.sub(5, 6, 2)
        for u in (-1, 0, 1):
            a.p(u, 1, 0, B('barrel', facing_direction=[3,4,2,5][a.q]))
            a.p(u, 2, 0, slab('dark_oak', True))
        a.d(551, -1, 3, 0)
        a.d(545, 1, 3, 0)
        a.beam(-2, 5, 0, 2, 0, 'dark_oak')
        for side in (-2, 2):
            a.col(side, 0, 1, 4, 'dark_oak_log')
            a.d(224, side, 4, 1)
        a.hang(0, 0, 4, 4)


def _workshop(s):
    if s.room == '木作间':
        # Sawhorses and a stepped stack of fresh timber.
        a = s.sub(4, -5)
        for u in (-1, 1):
            a.p(u, 1, 0, 'spruce_fence')
        a.beam(-2, 2, 0, 2, 0, 'stripped_oak')
        a.d(704, 1, 3, 0)
        a = s.sub(-4, -5)
        for z in (0, 1):
            a.beam(-2, 1, z, 2, z, 'spruce')
        a.beam(-2, 2, 0, 1, 0, 'oak')
        a.beam(-1, 3, 0, 1, 0, 'stripped_spruce')
        a.d(130, 2, 2, 1)
        for u in (-4, 4):
            s.p(u-1, 1, -2, 'crafting_table')
            s.p(u+1, 1, -2, BAR)
    elif s.room == '赤炉锻造厂':
        # Water-filled quenching troughs beside the anvils.
        for side in (-1, 1):
            a = s.sub(side*5, 1)
            a.p(side, 1, 0, B('cauldron', fill_level=6))
            a.p(side, 1, 1, 'polished_deepslate')
            a.p(side, 1, 2, B('cauldron', fill_level=4))
            a.p(side, 2, 1, 'iron_bars')
            a.p(side, 3, 1, 'waxed_cut_copper')
            a.hang(side, 2, 6, 5)
            a.d(720, -side, 1, 2)
    elif s.room == '行囊皮具铺':
        for side, colour in ((-1, 'brown'), (1, 'orange')):
            a = s.sub(side*4, -3)
            a.p(-1, 1, 0, 'loom')
            a.p(0, 1, 0, 'crafting_table')
            a.p(1, 1, 0, 'spruce_planks')
            a.p(1, 2, 0, colour+'_wool')
            a.d(728 if side < 0 else 576, 0, 2, 0)
            a.d(32, -1, 1, 1)
        _settle(s.sub(5, 6, 2), 'spruce', 'brown', 633)
    else:
        # Paired geodes with glow from below and an open centre aisle.
        for side, stone in ((-1, 'amethyst_block'), (1, 'raw_copper_block')):
            a = s.sub(side*4, 1)
            a.box(-1, 1, 0, 1, 1, 0, 'polished_deepslate')
            a.p(0, 1, 0, LAMP)
            a.p(0, 2, 0, stone)
            a.p(side, 2, 0, 'calcite')
            a.p(side, 3, 0, stone)
            a.d(759, -side, 2, 0)
            a.p(side, 0, 1, 'calcite')
            a.p(0, 0, 1, stone)


def _academy(s):
    if s.room == '星尘图书室':
        _hearth(s.sub(5, 7, 2), 'stone_bricks', mantel=224)
        # A stepped gallery edge framing the existing full-height bookshelves.
        for side in (-1, 1):
            a = s.sub(side*7, 0, side)
            for u in (-6, -3, 0, 3, 6):
                a.stair(u, 5, 0, 'dark_oak', 0, True)
            a.box(-6, 6, 0, 6, 6, 0, slab('dark_oak', True))
        s.d(33, 4, 1, 5, 2)
    elif s.room == '航图与信笺':
        # A pigeonhole sorting rack with labelled drawer fronts.
        a = s.sub(-4, 7, 2)
        for side in (-1, 1):
            a.col(side, 0, 1, 4, 'stripped_spruce_log')
            a.d(95, side, 1, 1)
            a.d(89, side, 2, 1)
            a.d(641 if side < 0 else 644, side, 3, 1)
        a.beam(-1, 5, 0, 1, 0, 'spruce')
        a.p(0, 1, 0, 'spruce_planks')
        a.d(635, 0, 2, 0)
        a.hang(0, 0, 4, 4)
        for u in (-4, 4):
            s.p(u, 1, -3, 'cartography_table')
            s.d(639 if u > 0 else 626, u, 2, -3)
    elif s.room == '月桂药房':
        a = s.sub(7, -1, 1)
        for u in (-2, 2):
            a.p(u, 1, 0, 'mud_bricks')
            a.d(219 if u < 0 else 317, u, 2, 0)
        a.p(0, 1, 0, B('cauldron', fill_level=5))
        a.p(1, 1, 0, 'waxed_weathered_cut_copper')
        a.p(-1, 1, 0, 'waxed_weathered_cut_copper')
        for side in (-1, 1):
            a = s.sub(3*side, -2)
            a.beam(-1, 5, 0, 1, 0, 'dark_oak')
            a.p(side, 6, 0, 'iron_chain')
            a.beam(0, 7, 0, side, 0, 'dark_oak')
            a.d(304 if side < 0 else 307, 0, 4, 0)
            a.d(500, side, 5, 1)
    else:
        # Floor compass around the armillary. Keep its skylight unobstructed.
        for q in range(4):
            a = s.sub(0, 0, q)
            a.box(-2, 0, -4, 2, 0, -4, 'dark_prismarine')
            a.p(0, 0, -4, GOLD)
            for side in (-1, 1):
                a.p(3*side, 0, -3, LAMP)
                a.p(2*side, 0, -3, 'waxed_exposed_cut_copper')
            a.p(0, 0, -2, 'waxed_cut_copper')
        _settle(s.sub(5, 6, 2), 'spruce', 'blue', None)


def _bedroom(room, wood, colour, name):
    # A half tester frames the mattress without occupying either bed cell.
    room.beam(-3, 5, -3, 3, -3, wood)
    for side in (-1, 1):
        u = side*3
        room.beam(u, 5, -6, u, -4, wood)
        room.col(u, -3, 1, 4, colour+'_wool')
        room.p(u, 2, -3, 'yellow_terracotta')
        room.p(side*2, 4, -3, colour+'_wool')
        room.stair(side, 4, -3, wood, 3 if side < 0 else 1, True)
    room.d(226 if colour in ('blue','gray','green') else 224, 0, 5, -2)
    a = room.sub(-4, 8, 2)
    if name in ('小熊房', '铁艺房'):
        _hearth(a, 'brick_block' if name == '小熊房' else 'stone_bricks', wood, 213)
    elif name in ('晨橡房', '夜航房'):
        _settle(a, wood, colour, None)
    else:
        a.beam(-1, 5, 0, 1, 0, wood)
        a.d(307 if name == '松影房' else 250, 1, 4, 0)
        a.p(0, 1, 0, wood+'_planks')
        a.d(315 if name == '松影房' else 587, 0, 2, 0)
        a.p(-1, 1, 0, B('cauldron', fill_level=4))
        a.d(81, -1, 1, 1)
    room.d(33, 4, 1, 7, 0)


def _festival(s):
    if s.room == '羊毛合奏厅':
        # Four scalloped theatre prosceniums frame the four little ensembles.
        for z in (-5, 1):
            for u in (-4, 4):
                a = s.sub(u, z)
                y = 5 if z < 0 else 4
                for side in (-1, 1):
                    a.col(side*3, 0, 1, y, 'red_wool')
                    a.p(side*3, 3, 0, 'yellow_terracotta')
                    a.p(side*2, y-1, 0, 'red_wool')
                a.beam(-2, y, 0, 2, 0, 'dark_oak')
                a.p(0, y-1, 0, SUN)
                a.d(224, 0, y, 1)
    else:
        _hearth(s.sub(5, 6, 2), mantel=213)
        for side in (-1, 1):
            a = s.sub(4*side, -3)
            a.p(0, 1, 0, 'spruce_log')
            a.col(0, 0, 2, 4, 'spruce_leaves')
            a.p(0, 5, 0, SUN)
            for q in range(4):
                b = a.sub(0, 0, q)
                b.p(0, 2, 1, 'spruce_leaves')
                if q%2:
                    b.p(0, 3, 1, 'spruce_leaves')
                else:
                    b.d(211 if side < 0 else 212, 0, 1, 1)
                    b.d(225, 0, 3, 1)


def _gallery(s):
    if s.room == '风色画室':
        a = s.sub(-5, 6)
        a.col(0, 0, 1, 4, 'stripped_oak_log')
        a.p(0, 2, 1, slab('oak', True))
        a.d(648, 0, 3, 1)
        for side in (-1, 1):
            a.beam(side, 1, 0, side, 1, 'oak')
        for u in (-1, 0, 1):
            s.stair(u, 1, -1, 'spruce', 2)
        for u in (-2, 2):
            s.p(u, 1, -1, slab('spruce', True))
    elif s.room == '陶匠之家':
        _hearth(s.sub(5, 6, 2), wood='acacia', mantel=478)
        for side in (-1, 1):
            a = s.sub(side*4, -2)
            a.p(0, 1, 0, 'stripped_acacia_log')
            a.p(0, 2, 0, slab('stone_brick', True))
            a.d(588 if side < 0 else 584, 0, 3, 0)
            a.d(32, 0, 1, 1)
            a.p(side, 1, 0, 'clay')
            a.p(side*2, 1, 0, B('cauldron', fill_level=4))
    else:
        # Vault ribs sit between the leaded lights. Only the altar occupies
        # the end of the aisle, below the clear area of the rose window.
        for z in (-6, -2, 2, 6):
            for side in (-1, 1):
                a = s.sub(side*8, z, side)
                a.col(0, 0, 1, 6, 'quartz_pillar')
                a.stair(0, 5, 1, 'quartz', 0, True)
                a.p(0, 6, 1, 'chiseled_quartz_block')
                a.p(0, 7, 1, 'quartz_pillar')
                a.stair(0, 7, 2, 'quartz', 0, True)
                a.beam(0, 8, 3, 0, 7, 'dark_oak')
                a.hang(0, 4, 7, 6)
        s.box(-2, 1, -6, 2, 1, -6, 'quartz_block')
        s.p(0, 1, -6, 'chiseled_quartz_block')
        s.row([146, 252, 602, 252, 146], -2, 2, -6)
        for u in (-2, 2):
            for z in span(-6, 7):
                s.p(u, 0, z, GOLD if z%3 == 0 else 'dark_oak_planks')


def interiors():
    assert {f[1] for f in footprints} == SHOPS.keys() | SUITES.keys()
    for _, title, x, z, q, r, d, h, _ in footprints:
        s = L(x, z, q, title)
        if title in SUITES:
            for offset, (name, wood, items, fitting, colour) in zip((-14, 0, 14), SUITES[title]):
                room = s.sub(offset, 0, 0, name)
                _window(room.sub(4, d-1, 2), wood, 'open', items, fitting, colour)
                assert room.get(-2, h-1, 0).endswith('_log')
                assert all(room.get(-2, y, 0) == 'air' for y in (h-2, h-3))
                room.hang(-2, 0, h-2, h-3)
                _bedroom(room, wood, colour, name)
        else:
            u, wood, style, items, fitting, colour, pendants, motif = SHOPS[title]
            _window(s.sub(-u, d-1, 2), wood, style, items, fitting, colour)
            _truss(s, r, h, wood, *pendants, motif)
            if title in ('晨露花房', '郁金香苗圃'):
                _greenhouse(s)
            elif title in ('海风鲜铺', '果蔬商行'):
                _market(s)
            elif title in ('麦穗烘焙坊', '榛果咖啡馆', '暖锅食堂', '葡萄气泡屋'):
                _restaurant(s)
            elif title in ('木作间', '赤炉锻造厂', '行囊皮具铺', '矿石陈列室'):
                _workshop(s)
            elif title in ('星尘图书室', '航图与信笺', '月桂药房', '星轨观象台'):
                _academy(s)
            elif title in ('羊毛合奏厅', '冬青礼物屋'):
                _festival(s)
            else:
                _gallery(s)
