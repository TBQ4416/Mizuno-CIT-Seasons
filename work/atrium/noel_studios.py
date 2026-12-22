"""Interior joinery for the craft quarter and academy, in each building's local frame."""
from scene import L, footprints, slab, span


def _joiner(s):
    # A drying rack above the saw bench. Bare spaces separate timber lengths,
    # spare chisels and the pots used for the samples on the table below.
    for x in (-6, -2, 2, 6):
        if abs(x) == 2:
            s.beam(x, 6, -6, x//2, -6, 'oak')
        s.stair(x, 5, -6, 'spruce', 0, True)
    s.box(-6, 4, -7, 6, 4, -7, slab('oak', True))
    for x in (-6, -2, 2, 6):
        s.p(x, 4, -7, 'stripped_spruce_log')
    s.beam(-5, 5, -7, -3, -7, 'stripped_birch')
    s.beam(3, 5, -7, 5, -7, 'stripped_oak')
    s.d(712, -1, 5, -7)
    s.d(713, 1, 5, -7)
    s.d(716, 0, 5, -7)
    for side in (-1, 1):
        # Over the saw horses, a sliding rail with a pendant and a pulley.
        s.beam(side*2, 5, -4, side*6, -4, 'spruce')
        s.hang(3*side, -4, 4, 4)
        s.p(5*side, 4, -4, 'stripped_oak_log')
        s.d(130, 5*side, 2, -2)
        for x in range(2, 7):
            s.p(x*side, 0, 3, s.timber('stripped_spruce_log'))
            s.p(x*side, 0, 1, s.timber('stripped_birch_log'))
        for z in range(-5, 5):
            s.p(side, 0, z, s.timber('stripped_spruce_log', 'z'))
            if z % 3 == 0:
                s.p(0, 0, z, 'stripped_birch_log')


def _smith(s):
    # Hood with copper cheeks, a dark rim and a throat joining the flue.
    for x in span(-3, 3):
        s.p(x, 5, -6, 'waxed_cut_copper' if x % 2 == 0 else 'waxed_exposed_cut_copper')
    s.box(-1, 6, -6, 1, 6, -6, 'deepslate_tiles')
    s.p(0, 6, -7, 'deepslate_tiles')
    s.p(0, 5, -5, 'chiseled_stone_bricks')
    for side in (-1, 1):
        s.stair(side, 5, -5, 'stone_brick', 0, True)
        s.beam(4*side, 6, -6, 4*side, -1, 'dark_oak')
        s.beam(4*side, 6, 1, 4*side, 2, 'dark_oak')
        for z in (-6, -2, 2):
            s.p(4*side, 7, z, 'waxed_cut_copper')
            s.p(5*side, 7, z, 'dark_oak_planks')
            s.p(4*side, 5, z, 'iron_chain')
            s.p(4*side, 4, z, 'iron_bars' if z == 2 else 'ochre_froglight')
        # Copper-rimmed stone benches and their heat-resistant aprons.
        for x in (3, 4, 5):
            s.p(x*side, 1, 1, ('polished_blackstone' if x == 4 else 'waxed_exposed_cut_copper'))
            for z in (0, 2):
                s.p(x*side, 0, z, 'deepslate_bricks')
        for z in span(-5, 5):
            s.p(side*2, 0, z, 'waxed_exposed_cut_copper' if z % 4 == 0 else 'polished_deepslate')
        for x in range(1, 4):
            s.p(x*side, 0, -5, 'polished_blackstone')
        s.d(719 if side > 0 else 720, 2*side, 6, -6, 0)


def _leather(s):
    # A low bench for the two work bays, with a hide draped at each end.
    s.p(0, 1, -6, 'spruce_planks')
    for side, material in [(-1, 728), (1, 576)]:
        s.p(2*side, 1, -6, 'stripped_spruce_log')
        s.stair(side, 1, -6, 'spruce', 1 if side>0 else 3, True)
        s.d(material, 2*side, 2, -6)
        s.p(5*side, 1, -6, 'spruce_planks')
        s.d(728, 5*side, 2, -6)
    # Folds of fabric suspended over the five pairs of matching hides.
    for x in span(-6, 6):
        s.p(x, 5, -6, 'spruce_planks' if x % 3 == 0 else slab('spruce', True))
        if x % 3 == 0:
            s.p(x, 4, -6, 'stripped_spruce_log')
        else:
            s.p(x, 4, -6, 'orange_wool' if abs(x) == 1 else 'brown_wool')
    for side in (-1, 1):
        s.beam(2*side, 5, -3, 5*side, -3, 'spruce')
        s.p(2*side, 5, -4, 'spruce_planks')
        s.p(2*side, 5, -5, 'spruce_planks')
        s.hang(3*side, -3, 4, 4)
        s.d(234, 4*side, 4, -3)
        for z in range(1, 5):
            s.p(2*side, 0, z, 'brown_wool')
            s.p(side, 0, z, 'yellow_wool' if z in (1,4) else 'orange_wool')
            s.p(0, 0, z, 'red_wool' if z in (1,4) else 'white_wool')


def _minerals(s):
    # One cutaway geode each for the copper and amethyst worktables.
    for side, ore in ((-1,'amethyst_block'), (1,'raw_copper_block')):
        x = 4*side
        s.beam(x, 7, 1, side*5, 1, 'dark_oak')
        s.p(x, 6, 1, 'polished_deepslate')
        for dx in (-1, 1):
            s.p(x+dx, 6, 1, 'smooth_basalt')
            s.p(x+dx, 5, 1, ore)
            if side != dx:
                s.p(x+dx*2, 5, 1, 'calcite')
                s.p(x+dx*2, 4, 1, slab('polished_blackstone', True))
        s.p(x, 5, 1, 'sea_lantern')
        # Wall tools are framed by cornices with alternating sample inlays.
        for u in span(1, 6):
            s.p(u*side, 5, -7, slab('polished_blackstone', True))
            if u % 2:
                s.p(u*side, 6, -7, ore)
            s.p(u*side, 0, -3, 'smooth_basalt' if u % 2 == 0 else 'calcite')
        for z in span(-2, 4):
            s.p(side*2, 0, z, 'polished_deepslate' if z % 3 else ore)
    s.p(0, 5, -7, 'chiseled_stone_bricks')
    s.p(0, 6, -7, 'sea_lantern')


def _library(s):
    # A second tier of books wraps the three existing low wall racks.
    s.box(-5, 5, -7, 5, 5, -7, slab('dark_oak', True))
    s.beam(-5, 6, -7, 5, -7, 'dark_oak')
    for side in (-1, 1):
        for x in (1, 2, 3):
            s.p(x*side, 4, -7, 'bookshelf')
        s.stair(5*side, 4, -7, 'dark_oak', 0, True)
        s.p(5*side, 3, -7, 'stripped_dark_oak_log')
        s.p(5*side, 6, -7, 'stripped_oak_log')
        # A reading lamp hangs over each group of books and quills.
        for z in (-2, 2):
            s.beam(5*side, 6, z, 7*side, z, 'dark_oak')
            s.hang(6*side, z, 5, 4)
            s.p(7*side, 5, z, 'stripped_dark_oak_log')
        for z in span(-5, 5):
            s.p(side, 0, z, 'yellow_wool' if z % 3 == 0 else 'brown_wool')
        for x in (3,4,5):
            s.p(side*x, 0, 3, 'red_wool' if x == 4 else 'brown_wool')
    s.d(224, 0, 6, -6)


def _charts(s):
    # Standing desk for tracing charts, with two tall pigeonholes.
    desk = s.sub(7, 0, 1)
    for x in (-3, -2, 2, 3):
        desk.col(x, 0, 1, 3 if abs(x)==3 else 2, 'bookshelf')
        desk.p(x, 4 if abs(x)==3 else 3, 0, slab('dark_oak'))
    for x, tool in [(-1, 636), (0, 626), (1, 633)]:
        desk.p(x, 1, 0, 'dark_oak_planks' if x else slab('dark_oak', True))
        desk.d(tool, x, 2, 0)
    # Rigged schooner cut in relief above the map and chart table.
    s.beam(-4, 5, -7, 4, -7, 'dark_oak')
    for x in (-5, 5):
        s.p(x, 5, -7, slab('spruce', True))
        s.p(x, 6, -7, 'stripped_spruce_log')
    for x in (-2, 2):
        s.p(x, 6, -7, 'stripped_oak_log')
        s.p(x-1, 6, -7, 'white_wool')
        s.p(x+1, 6, -7, 'white_wool')
        s.p(x, 7, -7, 'red_wool')
    s.d(224, 0, 5, -6)
    for side in (-1, 1):
        # Brass lamp brackets over the typewriter.
        s.beam(5*side, 6, -1, 3*side, -1, 'spruce')
        s.p(side*4, 5, -1, 'waxed_cut_copper')
        s.hang(3*side, -1, 5, 4)
        for x in span(1, 5):
            s.p(side*x, 0, -2, 'blue_wool' if x % 2 else 'white_wool')
            s.p(side*x, 0, 0, 'red_wool' if x % 2 else 'white_wool')
    s.d(634, -3, 2, -1)
    s.d(635, 3, 2, -1)


def _herbalist(s):
    # Distilling coils over the copper sink and a stone-topped pharmacy.
    for i in span(-2, 2):
        s.p(7, 5, i-1, 'waxed_weathered_cut_copper' if i % 2 else 'waxed_cut_copper')
    for z in (-2, -1):
        s.p(7, 4, z, 'iron_bars')
    for x in range(-6, 7):
        if x % 3 == 0:
            s.p(x, 1, -5, 'waxed_weathered_cut_copper')
        s.p(x, 5, -6, 'dark_oak_planks' if x % 2 == 0 else slab('dark_oak', True))
    for x, jar in ((-4, 588), (-3, 592), (-2, 594), (2, 306), (3, 317), (4, 290)):
        s.d(jar, x, 6, -6)
    for side in (-1, 1):
        for z in range(-2, 5):
            s.p(side, 0, z, 'green_wool' if z % 2 else 'lime_terracotta')
        s.hang(side*2, -2, 4, 4)


def _stars(s):
    # Brass links, stars and lamp-lit ends surround the central armillary.
    for side in (-1, 1):
        for z in span(-5, 5):
            if z == 0:
                continue
            s.p(side*6, 6, z, slab('dark_oak', True))
            if abs(z) in (1, 5):
                s.p(side*6, 7, z, 'waxed_exposed_cut_copper')
            if abs(z) == 3:
                s.p(side*6, 8, z, s.timber('spruce_log'))
                s.p(side*6, 7, z, 'iron_chain')
                s.p(side*6, 6, z, 'dark_oak_planks')
                s.p(side*6, 5, z, 'sea_lantern')
                s.d(210, side*5, 5, z, side)
        for z in (-4, 4):
            s.p(side*4, 0, z, 'waxed_exposed_cut_copper')
            s.p(side*3, 0, z, 'dark_prismarine')
        s.p(2*side, 1, -5, 'stripped_spruce_log')
        s.d(154, side, 2, -5)


ROOMS = {'木作间': _joiner, '赤炉锻造厂': _smith, '行囊皮具铺': _leather,
         '矿石陈列室': _minerals, '星尘图书室': _library, '航图与信笺': _charts,
         '月桂药房': _herbalist, '星轨观象台': _stars}


def furnish():
    for _, title, x, z, rotation, *_ in footprints:
        if title in ROOMS:
            ROOMS[title](L(x, z, rotation, title))
