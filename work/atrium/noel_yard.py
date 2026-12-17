"""A continuous, snow-capped forest ridge around the 128 x 128 creative yard."""
from math import cos, hypot, sin
import random
from rooms import V, L, fill, put, span, lantern, slab, SUN, WALNUT, COP
from noel_forest import _fir


def _mountain(x, z):
    # Leave the original lawn, hedge, lamps and three workrooms entirely intact.
    # The southern garden extends ten blocks farther than the other sides.
    u = max(308-x, x-459, 0)
    v = max(-76-z, z-86, 0)
    if not u and not v:
        return None
    h = 31 + 5*sin(.111*x + .085*z) + 4*cos(.14*z - .173*x)
    h += 2.9*sin(.31*x - .23*z) + 1.6*cos(.58*z + .32*x)
    # Wind the ridge in plan as well as in elevation. At the four corners the
    # slopes meet on a radial arc, avoiding a hard diagonal valley.
    slope = hypot(u / (15.5 + 1.6*cos(.18*z)),
                  v / ((7.5 if z > 0 else 15.5) + .9*sin(.23*x)))
    t = min(slope, 1.)
    climb = t*t*(3-2*t)
    crag = sin(.69*x + .53*z) + .8*cos(.31*x-.83*z)
    return round(max(23, h)*climb + t*crag - max(0, slope-1)*6)


def yard_rim():
    offset = V.shape[1] // 2
    heights = {}
    for x in span(289, 478):
        for z in span(-95, 95):
            y = _mountain(x, z)
            if y is None:
                continue
            # A handful of existing birch branches overhang the garden boundary.
            column = V[x+offset, z+offset]
            occupied = column.nonzero()[0]
            if len(occupied):
                y = min(y, int(occupied[0])-3)
            if y >= 0:
                heights[x,z] = y

    # Seed two or three staggered belts of trees, favouring benches and crests.
    # A tree is at most four blocks wide on either side of its leader.
    rng = random.Random(251224)
    sites = []
    for x,z in heights:
        if not (293 <= x <= 474 and -91 <= z <= 91):
            continue
        if 304 <= x <= 463 and -80 <= z <= 90:
            continue
        if V[x+offset-4:x+offset+5,z+offset-4:z+offset+5].any():
            continue
        sites.append((x,z))
    rng.shuffle(sites)
    planted, blocked = set(), set()
    for x,z in sites:
        if (x,z) in blocked:
            continue
        size = rng.choice((7,8,9,10,11,12,13,14,16))
        _fir(x, heights[x,z], z, size)
        planted.add((x,z))
        gap = 5 if size < 11 else 6
        blocked.update((x+a,z+b) for a in span(-gap,gap)
                       for b in span(-gap,gap) if a*a+b*b < gap*gap)

    # The southern ridge has half the usual depth behind the test rooms.
    # A second row of small firs fits on the lower ledges, with the boughs
    # ending just outside the wooden deck and its approach.
    for x in range(308, 460, 4):
        z = rng.choice((89, 89, 90))
        if any((x+a,z+b) in planted for a in (-1,0,1) for b in (1,2)):
            continue
        _fir(x, heights[x,z], z, rng.choice((6,7,8,9)))
        planted.add((x,z))

    _shell(heights, planted, rng)


def _shell(heights, planted, rng):
    # Rebuild the slopes over the roots. A three-block stone shell extends down
    # to the lowest adjacent column, so even a cliff has a closed rock face.
    for (x,z), top in heights.items():
        low = min(heights.get((x+a,z+b), -2)
                  for a,b in ((1,0),(-1,0),(0,1),(0,-1)))
        base = max(-2, min(top-2, low))
        k = 'andesite' if sin(x*.25 + z*.41 + top*.29) > .3 else 'stone'
        if base > -2:
            put(x, -2, z, 'stone')
        fill(x, base, z, x, top-1, z, k)
        if top-low < 3:
            put(x, top-1, z, 'snow' if top > 9 or rng.random()<.6 else 'dirt')
        put(x, top, z, 'dirt' if (x,z) in planted else 'snow')


def _timber_shed():
    """Open joinery bench facing the field, with sample wall bays."""
    s = L(312, -160, 3, '东岭木工棚')
    s.flat(-7, -4, 7, 6, 0, WALNUT)
    for u in (-6, 6):
        for v in (-3, 3):
            s.col(u, v, 1, 6, 'spruce_log')
            s.p(u, 1, v, 'stone_bricks')
            s.p(u, 5, v, COP)
        s.beam(u, 6, -4, u, 4, 'dark_oak')
    for v in (-3, 3):
        s.beam(-7, 6, v, 7, v, 'dark_oak')
        for u in (-5, 5):
            s.stair(u, 5, v, 'spruce', 1 if u > 0 else 3, True)
    for v in span(-4, 4):
        y = 7 + 4 - abs(v)
        s.beam(-7, y, v, 7, v, 'spruce')
        if v:
            s.box(-6, y, v, 6, y, v, 'dark_prismarine')
        if abs(v) < 4:
            s.box(-7, y+1, v, 7, y+1, v, 'snow')
    for u in (-6, 6):
        for v in span(-2, 2):
            s.col(u, v, 7, 10-abs(v), 'yellow_stained_glass' if v else 'spruce_log')
    for u in (-2, 2):
        s.col(u, -3, 1, 5, 'dark_oak_log')
        s.hang(u, 3, 5, 4)
    for u, wood, wall in [(-4, 'birch', 'smooth_sandstone'), (0, 'oak', 'brick_block'),
                           (4, 'spruce', 'stone_bricks')]:
        s.box(u-1, 1, -3, u+1, 4, -3, wall)
        s.beam(u-1, 5, -3, u+1, -3, wood)
        s.col(u, -3, 2, 3, 'yellow_stained_glass')
        s.box(u-1, 1, -2, u+1, 1, -2, wood+'_planks')
        s.p(u, 2, -2, 'lantern')
        s.p(u-1, 2, -2, slab(wood))
        s.stair(u+1, 2, -2, wood, 0)
    s.sign(0, 6, 4, '东岭木工棚\n木材与砌法', wood='darkoak', glow=True)


def east_field():
    """Eastern snow plot. The whole 128 by 96 build surface is unobstructed."""
    rng = random.Random(122508)
    heights, sites = {}, []
    for x in span(288, 479):
        for z in span(-223, -97):
            u = max(320-x, x-447, 0)
            v = max(-208-z, z+113, 0)
            slope = min(1., hypot(max(0,u-13)/17, max(0,v-6)/9))
            peak = 22 + 4*sin(x*.133+z*.09) + 3*cos(x*.27-z*.14) + 2*sin((x+z)*.51)
            heights[x,z] = round(peak * slope*slope*(3-2*slope))
            if (292 <= x <= 475 and -219 <= z <= -101 and
                    (u >= 17 or v >= 10)):
                sites.append((x,z))
    planted, blocked = set(), set()
    rng.shuffle(sites)
    for x,z in sites:
        if (x,z) in blocked:
            continue
        _fir(x, heights[x,z], z, rng.choice((7,9,10,12,14,16)))
        planted.add((x,z))
        blocked.update((x+a,z+b) for a in span(-5,5) for b in span(-5,5)
                       if a*a+b*b < 27)
    _shell(heights, planted, rng)
    s = L(room='东岭雪原')
    # Flush measuring strips with 16-block light markers, entirely outside.
    for x in (319, 448):
        s.beam(x, 0, -209, x, -112)
        for z in range(-208, -111, 16):
            s.p(x, 0, z, SUN)
    for z in (-209, -112):
        s.beam(319, 0, z, 448, z)
        for x in range(320, 449, 16):
            s.p(x, 0, z, SUN)
    _timber_shed()
    s.flat(376, -111, 392, -107, 0, WALNUT)
    for x in (376, 380, 388, 392):
        s.beam(x, 0, -111, x, -107, 'dark_oak')
    for x in (377, 391):
        lantern(s, x, -109)
    s.stand(379, 1, -110, '东岭雪原\n128 × 96\n边灯间隔 16 格\n潜行用指南针返回')
    s.spot(384, 1, -108, 384, 1, -158, '东岭雪原')
