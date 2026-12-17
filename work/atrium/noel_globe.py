"""The walk-in snow globe. Local +Z is the approach from the glass gallery."""
from rooms import *
from scipy.ndimage import label

CYAN = 'mzc:glass_cyan'
RADIUS = 24
CX, CY, CZ = -158, 20, 0


def glass_skin(s):
    # A voxel is on the skin if the analytic sphere crosses its unit box.
    # Merely rounding the radius makes isolated diagonal strips that CTM cannot join.
    for u in span(-24, 24):
        for z in span(-24, 24):
            for y in span(3, 44):
                offsets = [abs(u), abs(y-CY), abs(z)]
                if (sum(max(d-.5, 0)**2 for d in offsets) < RADIUS**2
                        < sum((d+.5)**2 for d in offsets)):
                    if z > 0 and abs(u) <= 2 and y <= 8 - abs(u):
                        continue
                    s.p(u, y, z, CYAN)


def verify_shell():
    # Check the *final* surface after fitting the entrance, stars and village.
    shell = V[CX+origin()-24:CX+origin()+25, origin()-24:origin()+25, 5:47]
    glass = np.array([k == CYAN for k, st in pal])[shell]
    assert label(glass)[1] == 1
    for x, z, y in np.argwhere(glass):
        assert abs(math.dist((x, z, y), (24, 24, CY-3))-RADIUS) < .87
    assert int(glass.sum()) == 9356
    for y in range(3, 9):
        for z in span(15, 24):
            assert at(CX+z, y, 0) == 'air'
    print('Cyan globe, face-connected panes:', int(glass.sum()))


def plinth(s):
    # A walnut music box on a snowy shelf. The bottom tapers into the flat world.
    for x in span(-28, 28):
        for z in span(-31, 29):
            radius = math.hypot(x, z)
            edge = min(28-abs(x), z+31)
            if edge < 2 and abs(x) < 26:
                s.col(x, z, -2, edge-1, 'snow')
                continue
            s.col(x, z, -2, 0, 'snow')
            if radius < 20:
                t = math.atan2(x, z)
                s.p(x, 0, z, RIM)
                if radius < 19.4:
                    s.p(x, 1, z, SUN if math.cos(t*24) > .86 else 'red_terracotta')
                if radius < 18.7:
                    b = GOLD if radius > 17.9 else WALNUT if radius > 16 else 'snow'
                    if radius < 15 and (abs(x) <= 1 or 7 < radius < 9):
                        b = 'spruce_planks' if abs(x) == 1 else 'oak_planks'
                    if 10 <= radius <= 11 and math.cos(12*t) > .92:
                        b = LAMP
                    s.p(x, 2, z, b)
            elif radius < 21.5:
                s.p(x, 0, z, 'packed_ice')
    s.flat(-3, 20, 3, 29, 0, 'stone_bricks')
    for z, y in [(24, 1), (23, 2)]:
        for x in span(-3, 3):
            s.col(x, z, 0, y-1, RIM)
            s.stair(x, y, z, 'spruce', 0)
    s.box(-3, 0, 17, 3, 2, 22, WALNUT)
    s.flat(-1, 0, 1, 22, 2, 'red_wool')
    # Frame the cut in the sphere without punching extra holes through the skin.
    for side in [-1, 1]:
        for z in [17, 22]:
            s.col(3*side, z, 3, 6, HARD)
            for y in [3, 6]:
                s.p(3*side, y, z, TRIM)
        s.p(3*side, 4, 23, SUN)
        s.p(3*side, 5, 23, slab('dark_oak'))
        for z in [23, 25, 27, 29]:
            s.p(side*2, 0, z, LAMP)
        lantern(s, 4*side, 25, 0, tall=3)
        s.p(3*side, 1, 27, WALNUT)
        s.d(219, 3*side, 2, 27)
    for x in span(-3, 3):
        y = 9 - abs(x)
        for z in span(19, 22):
            s.hollow(x, y, z, 'spruce_log' if z == 22 else WALNUT)
        s.p(x, y+1, 23, 'snow')
        s.p(x, y, 23, SUN if x == 0 else RIM)
    s.sign(3, 5, 23, '圣诞水晶球\n雪村礼拜堂\n↑', wood='darkoak', glow=True)
    s.spot(0, 3, 14, -2, 9, -7, '圣诞水晶球')


def chapel(a):
    a.flat(-5, -5, 5, 5, 2, MAPLE)
    a.flat(-1, -4, 1, 6, 2, 'red_wool')
    for q in range(4):
        b = a.sub(0, 0, q)
        b.box(-5, 3, -5, 5, 10, -5, LIME)
        for u in [-5, -2, 2, 5]:
            b.col(u, -5, 3, 10, 'spruce_log')
            b.p(u, 3, -5, PLINTH)
        for u in [-4, -3, -1, 0, 1, 3, 4]:
            b.col(u, -5, 5, 8 if u == 0 else 7, 'yellow_stained_glass' if q != 0 else 'red_stained_glass')
        for y in (4, 9):
            b.beam(-5, y, -5, 5, -5, 'dark_oak')
        for u in (-3, 3):
            b.hang(u, -4, 9, 7)
            b.beam(u, 10, -5, u, -3)
    for u in span(-6, 6):
        y = 16-abs(u)
        if abs(u) < 6:
            for v in [-5, 5]:
                a.col(u, v, 10, y-1, HARD if not u else CREME)
        a.box(u, y, -6, u, y, 6, 'dark_prismarine')
        a.box(u, y+1, -5, u, y+1, 5, 'snow')
        for v in (-7, 7):
            a.p(u, y, v, 'dark_oak_planks')
            a.p(u, y+1, v, 'snow')
    a.box(-1, 3, 5, 1, 7, 5, 0)
    for side in (-1, 1):
        a.col(2*side, 6, 3, 8, HARD)
        a.d(225, 2*side, 6, 7)
        a.p(2*side, 5, 7, SUN)
        for z in [0, 2]:
            for x in [2, 3]:
                a.stair(side*x, 3, z, 'spruce', 2)
    a.beam(-2, 8, 6, 2, 6, 'spruce')
    a.d(210, 0, 8, 7)
    # Bell lantern, gilded spire, four-sided star.
    for side in [-1, 1]:
        a.box(-2, 10, 4+2*side, 2, 17, 4+2*side, ASH)
        a.box(2*side, 10, 2, 2*side, 17, 6, ASH)
        a.col(side, 6, 12, 15, 'yellow_stained_glass')
        a.col(side, 5, 12, 15, SUN)
        for z in [2, 6]:
            a.col(side*2, z, 10, 21, HARD)
    a.flat(-2, 2, 2, 6, 17, RIM)
    a.flat(-1, 3, 1, 5, 18, GOLD)
    a.col(0, 4, 19, 20, GOLD)
    a.p(0, 20, 4, SUN)
    spire(a, 0, 4, 21, 2, 'dark_prismarine')
    a.box(-1, 29, 4, 1, 29, 4, GOLD)
    a.box(0, 29, 3, 0, 29, 5, GOLD)
    a.col(0, 4, 28, 30, SUN)
    a.box(-3, 3, -4, 3, 3, -3, 'spruce_planks')
    a.row([171, 189, 165, 206, 173], -2, 4, -3)
    for x in (-3, 3):
        a.d(132, x, 4, -3)
    # Organ pipes behind the miniature choir. Chancel steps, hymnals,
    # and an evergreen and brass chandelier below exposed roof ties.
    for x in span(-3,3):
        h = 7+abs(x-1) if x%2==0 else 6
        a.col(x,-4,4,h,'waxed_cut_copper' if x%2 else 'gold_block')
        a.p(x,h+1,-4,slab('dark_oak'))
    for v in (-2,2):
        a.beam(-4,10,v,4,v)
        for side in (-1,1):
            for t in (0,1,2):
                a.stair((4-t)*side,7+t,v,'spruce',1 if side>0 else 3,True)
            a.p(side*4,3,v, WALNUT)
            a.d(146 if v<0 else 219,4*side,4,v)
            a.col(side*4, v, 9, 10, HARD)
            a.p(side*4,8,v,HARD)
    for q in range(4):
        b = a.sub(0,0,q)
        b.beam(-2,8,2,2,2)
        b.p(-2,8,2,SUN)
        b.p(-2,7,2,HANG)
        b.col(-2,2,9,9,'iron_chain')
        b.p(0,7,2,'spruce_leaves')
        b.d(225,0,7,3)
    a.hang(0, -1, 14, 9)
    a.spot(0, 3, 4, 0, 4, -3, '雪村礼拜堂')


def cottage(a, shade, parcel):
    for q in range(4):
        b = a.sub(0, 0, q)
        b.box(-3, 3, -3, 3, 7, -3, shade)
        b.col(-3, -3, 3, 7, HARD)
        for x in [-2, 2]:
            b.col(x, -3, 4, 5, 'yellow_stained_glass')
        b.beam(-3, 7, -3, 3, -3, 'spruce')
    for u in span(-4, 4):
        y = 11-abs(u)
        if abs(u) < 4:
            for z in [-3, 3]:
                a.col(u, z, 7, y-1, LIME if u else HARD)
        a.beam(u, y, -4, u, 4, 'dark_oak')
        a.box(u, y+1, -4, u, y+1, 4, 'snow')
    a.col(0, 3, 3, 5, 0)
    a.flat(-3, -3, 3, 3, 2, 'birch_planks')
    a.d(213, 0, 6, 4)
    for x in (-2, 2):
        a.beam(x, 7, 3, x, 4)
        a.p(x, 6, 4, HANG)
    a.col(2, -1, 8, 12, 'brick_block')
    a.p(2, 13, -1, slab('stone_brick'))
    a.p(0, 7, 0, SUN)
    a.box(-2, 3, -2, 2, 3, -2, WALNUT)
    a.row(parcel, -2, 4, -2)
    a.d(33, -1, 3, 0)
    a.d(219, 2, 3, 2)
    post = a.room == '雪村邮局'
    for x in (-2,2):
        a.beam(x,6,-2,x,2)
        a.hang(x,1,5,5)
    a.flat(-1,-1,1,2,2,'cyan_wool' if post else 'red_wool')
    for x in (-1,1):
        a.p(x,2,1,TRIM)
    if post:
        # Sorting cubbies, wrapping counter and a chair for writing cards.
        for x in span(-2,2):
            a.p(x,5,-2,BAR if x%2 else 'bookshelf')
            a.p(x,6,-2,slab('spruce'))
        a.p(-2,3,0,WALNUT)
        a.d(625,-2,4,0,3)
        a.box(2,3,-1,2,3,0,BAR)
        a.d(634,2,4,-1,1)
        a.d(211,2,4,0,1)
        a.d(640,2,5,0,1)
    else:
        # Bread oven, illuminated hearth and a two-seat window table.
        a.box(2,3,-1,2,5,0,'brick_block')
        a.p(2,4,0,SUN)
        a.stair(1,3,0,'brick',1,True)
        a.d(217,1,5,0,1)
        a.col(2,-1,6,7,'brick_block')
        a.box(-2,3,-1,-2,3,1,'spruce_planks')
        for v,i in enumerate([516,519,518],-1):
            a.d(i,-2,4,v,3)
        a.stair(-1,3,1,'spruce',1)
        a.d(215,-2,5,-1,3)
    a.spot(0,3,2,0,4,-2,a.room)


def snow_globe():
    s = L(CX, CZ, 3, '圣诞水晶球')
    plinth(s)
    glass_skin(s)
    chapel(s.sub(-2, -7, 0, '雪村礼拜堂'))
    cottage(s.sub(10, -3, 1, '雪村邮局'), 'red_terracotta', [211, 626, 636, 627, 212])
    cottage(s.sub(-10, 5, 3, '姜饼小屋'), 'mud_bricks', [219, 518, 516, 519, 220])
    for x, z, h in [(7, 6, 13), (-12, -5, 9), (-6, 11, 7), (4, -12, 7)]:
        a = s.sub(x, z)
        a.col(0, 0, 3, h, 'spruce_log')
        for y in span(5, h+1):
            r = min(3, 1+(h-y)//3)
            if (h-y)%3 == 2:
                r -= 1
            for u in span(-r, r):
                for v in span(-r, r):
                    if 0 < math.hypot(u, v) < r+.35:
                        a.p(u, y, v, 'spruce_leaves')
                        if (u+2*v+y)%5 == 1:
                            a.p(u, y, v, SUN if (u+y)%2 else 'red_wool')
        a.p(0, h+1, 0, GOLD)
        a.p(0, h+2, 0, SUN)
        a.d(211, 1, 3, 0)
        a.d(212, 0, 3, 1)
    # Four-point glass stars on fine chains, at staggered heights inside the ice.
    for x, z, y in [(-12, 6, 19), (11, 9, 24), (8, -12, 27), (-9, -9, 31)]:
        top = min(v for v in span(y, 44) if s.get(x, v, z) == 'glass_cyan')
        s.col(x, z, y+2, top-1, 'iron_chain')
        s.box(x-1, y, z, x+1, y, z, GOLD)
        s.box(x, y, z-1, x, y, z+1, GOLD)
        s.col(x, z, y-1, y+1, SUN)
    # A suspended crescent between the spire and the eastern lantern.
    for u in range(-3, 4):
        for v in range(-4, 5):
            if math.hypot(u, v) < 3.65 and math.hypot(u-1.6, v-.8) > 2.94:
                s.p(6+u, 24+v, -7, GOLD if (u+v)%3 else SUN)
    top = min(y for y in span(28, 44) if s.get(5, y, -7) == 'glass_cyan')
    s.col(5, -7, 28, top-1, 'iron_chain')
    # Snow-dusted pines stand behind the globe. Leave the curved glass untouched.
    from noel_streets import pine
    for x in [-23, -17, -11, -5, 2, 9, 15, 21]:
        pine(s.sub(x, -27), 9 + rng(x, 2, 1)%7)
    # A bridge between two roofs, set back far enough for the whole dome to fit.
    a = L(-105, 0, 1, '水晶球观景台')
    a.flat(-6, -2, 6, 2, 18, WALNUT)
    a.flat(-4, -1, 4, 1, 18, CYAN)
    for t in [-6, 6]:
        for z in [-2, 2]:
            base = max(h for h in span(1, 14) if a.get(t, h, z) != 'air')
            a.col(t, z, base+1, 19, HARD)
            a.p(t, 20, z, 'lantern')
            a.p(t, 14, z, TRIM)
            for step in (1, 2):
                a.stair(t - (step if t > 0 else -step), 14+step, z, 'spruce', 1 if t>0 else 3, True)
        a.box(t, 19, -1, t, 19, 1, 'spruce_fence')
        a.beam(t, 17, -2, t, 2)
    for z in [-2, 2]:
        a.box(-5, 19, z, 5, 19, z, 'spruce_fence')
        a.beam(-6, 17, z, 6, z, 'dark_oak')
        a.hang(0, z, 16, 12)
        a.p(0, 13, z, SUN)
    a.spot(0, 19, 1, 0, 20, 53, '水晶球观景台')
    verify_shell()
