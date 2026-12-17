"""The pedestrian town. Reuse the fitted shop interiors, open all nine courts to the sky."""
from rooms import *


def ground():
    names = ['星灯广场','冬青花房','银湾渔港','姜饼食街','红炉工坊',
             '雪夜书院','暖灯旅舍','初雪玩具街','彩陶花窗馆','筑梦庭院']
    titles = ['冰场','花房','渔港','食街','工坊','书院','旅舍','玩具','花窗','创作']
    details = ['星顶雪松 · 环形冰场 · 四角小铺','花匠铺 · 多肉温室 · 睡莲池',
               '灯塔 · 码头鱼铺 · 果蔬市集','烘焙坊 · 暖锅食堂 · 榛果咖啡馆',
               '木作间 · 锻造厂 · 皮具铺','图书室 · 月桂药房 · 观星台',
               '六间客房 · 灯饰店 · 雪夜邮车','合奏厅 · 冬青礼物屋 · 铃雪站',
               '圣诞水晶球 · 花窗礼堂 · 陶瓦廊',Z[9][7]]
    for i, title in enumerate(names):
        x, z = Z[i][:2]
        if i < 9:
            x, z = x*3//2, z*3//2
        Z[i] = (x, z, title, titles[i], *Z[i][4:7], details[i])
    fill(-128, -2, -128, 128, -1, 128, 'stone')
    fill(-128, 0, -128, 128, 0, 128, 'snow')
    for i in range(9):
        field(i)
        s = hall(i)
        for u in span(-31, 31):
            for v in span(-31, 31):
                a, b = sorted((abs(u), abs(v)))
                if b <= 26:
                    if a > 4 and (i in [0, 6, 7] or b >= 24) and rng(u, i, v)%9:
                        s.p(u, 0, v, 'snow')
                    continue
                k = 'snow'
                if a <= 3:
                    k = ['oak_planks', 'spruce_planks', PLINTH, RIM][a]
                    if b == 30 and a == 2:
                        k = SUN
                elif b == 27:
                    k = 'andesite' if a % 4 else PLINTH
                elif b == 28 and a % 8 == 4:
                    k = LAMP
                s.p(u, 0, v, k)


def lanes():
    # Shop signs still have their original orientation. Small posts with overhanging
    # eaves replace the 20-block-high partition walls. Both sides can be browsed.
    for i in range(9):
        for q in range(4):
            a = hall(i).sub(0, 0, q)
            for u in (-24,-16,-8,8,16,24):
                if a.xyz(u, 3, -29) not in reserved:
                    continue
                a.col(u, -30, 1, 5, HARD)
                a.p(u, 1, -30, PLINTH)
                a.p(u, 5, -30, SUN)
                a.p(u, 6, -30, slab('spruce'))
                for t in [-1, 1]:
                    a.p(u+t, 1, -30, 'spruce_leaves')
                    a.p(u+t, 2, -30, 'snow')
                    a.stair(u+t, 4, -30, 'spruce', 1 if t < 0 else 3, True)
    # Gateways at the twelve interior crossings. Greenery is draped from the
    # warm lights at the shoulders, with the central five blocks always open.
    for q in [0, 1]:
        for row in [-48, 48]:
            for col in [-96, 0, 96]:
                a = L(0, 0, q).sub(col, row)
                for x in span(-4, 4):
                    a.p(x, 0, 0, MAPLE if abs(x) < 2 else PLINTH)
                for x in [-6, 6]:
                    a.col(x, 0, 1, 10, HARD)
                    for y in [1, 6, 9]:
                        a.p(x, y, 0, TRIM)
                    a.p(x, 10, 0, SUN)
                    a.p(x, 11, 0, 'snow')
                    for t in (-1, 1):
                        a.stair(x+t, 7, 0, 'spruce', 3 if t == 1 else 1, True)
                a.beam(-7, 8, 0, 7, 0, 'spruce')
                for x in span(-5, 5):
                    h = 6 + (x*x)//10
                    a.col(x, 0, h, 7, 'spruce_leaves')
                    a.p(x, 9, 0, 'snow')
                    if x % 2 == 0:
                        a.p(x, h-1, 0, HANG)
                    if abs(x) in (2, 5):
                        a.p(x, h, 0, 'red_wool' if col else GOLD)
                for f in (a, a.sub(0, 0, 2)):
                    f.d(210, 0, 7, 1, room='冬青拱门')
                    for x in (-4, 4):
                        f.d(225 if col else 224, x, 7, 1, room='冬青拱门')
    west = L(-128, 0, 1)
    west.flat(-3, -2, 3, 0, 0, PLINTH)
    for x in (-5, 5):
        west.col(x, 0, 1, 4, 'spruce_log')
        west.p(x, 5, 0, SUN)
        west.p(x, 6, 0, 'snow')
        west.sign(x, 3, -1, '圣诞水晶球\n直行 ↑\n指南针可观景', 2, 'darkoak', True)
    L().flat(-3, 127, 3, 128, 0, MAPLE)


def pine(a, h):
    a.col(0, 0, 1, h, 'spruce_log')
    for y in range(3, h+1):
        r = min(2, 1+(h-y)//3)
        if (h-y)%3 == 2:
            r -= 1
        for u in span(-r, r):
            for v in span(-r, r):
                if 0 < math.hypot(u, v) < r+.25:
                    a.p(u, y, v, 'spruce_leaves')
                    if rng(*a.xyz(u, y, v))%5 == 0:
                        a.p(u, y+1, v, 'snow')
    a.p(0, h+1, 0, 'snow')


def roofs():
    for j, (i, n, x, z, q, r, d, h, style) in enumerate(footprints):
        s = L(x, z, q, n)
        # Preserve the coloured window lights. Build snow cornices on top of
        # sloping roofs, with receding irregular edges that reveal each roof.
        for u in span(-r-1, r+1):
            for v in span(-d-1, d+1):
                col = V[s.xz(u, v)[0]+origin(), s.xz(u, v)[1]+origin(), :]
                ys = np.flatnonzero(col)
                if not len(ys):
                    continue
                y = int(ys[-1])-2
                k = s.get(u, y, v)
                if y < h or y > h+min(d, r)+4 or 'glass' in k or 'chain' in k:
                    continue
                eave = abs(u) > r or abs(v) > d
                pitch = abs(v) if style in ('long', 'barn') else abs(u)
                drift = math.sin((u+v)*.73+j)*.75+math.sin(v*.41-u*.33)*.8
                if not eave and (pitch <= 1 or drift > -.7) and k.endswith(('_stairs','_slab','_planks','_tiles','_bricks','_copper','prismarine','brick_block')):
                    s.p(u, y+1, v, 'snow')
        # Red berries and ribbons, gilt lights on the eaves, and two different
        # entrance stockings. Leave retractable awnings and primary signs clear.
        for u in span(-r, r):
            y = h
            if s.get(u, y, d+2) != 'air':
                continue
            if abs(u) > 1 and abs(u) < r-1:
                s.p(u, y, d+2, 'spruce_leaves')
                s.hollow(u, y+1, d+2, 'snow')
                if abs(u) in [3, r-3] and s.get(u, y-1, d+2)=='air':
                    s.p(u, y-1, d+2, HANG)
            elif abs(u) == 1:
                s.p(u, y, d+2, 'red_wool')
            elif not u:
                s.p(u, y, d+2, SUN)
            else:
                continue
            s.hollow(u, y, d+1, s.timber('spruce_log','z'))
        for u in (-3, 3):
            if s.get(u, h, d+3) == 'air':
                s.d(221+((u//3+j)%3), u, h, d+3)
        for u in (-1, 1):
            if s.get(u, 5, d+1) == 'air' and s.get(u, 5, d) != 'air':
                s.d(213 if u < 0 else 225, u, 5, d+1)
    # Close any decoration chain that once terminated against a high glass vault.
    for u, v, j in np.argwhere(V == B('iron_chain')):
        if V[u, v, j+1]:
            continue
        top = np.flatnonzero(V[u, v, j+1:])
        if len(top):
            V[u, v, j+1:j+1+top[0]] = B('iron_chain')


def clock_tower():
    # Open corners and a through passage to the four clock faces.
    for q in range(4):
        a = L(-48, -48, q)
        a.col(-4, 4, 1, 25, HARD)
        a.col(-3, 4, 1, 7, PLINTH)
        a.box(-4, 7, 4, 4, 24, 4, 'brick_block')
        for t in [-4, 4]:
            a.col(t, 4, 3, 25, HARD)
        for h in (7, 15, 25):
            a.beam(-5, h, 5, 5, 5, 'spruce')
            for x in [-4, 4]:
                a.p(x, h-1, 5, SUN)
        for t in (-2, 0, 2):
            a.col(t, 4, 10, 13, 'yellow_stained_glass')
            a.col(t, 3, 10, 13, SUN)
        dial(a, 0, 20, 5, 5)
        a.p(0, 26, 5, SUN)
        a.p(0, 6, 4, HANG)
    a = L(-48, -48)
    a.flat(-5, -5, 5, 5, 26, RIM)
    for t in [-3, 3]:
        for u in [-3, 3]:
            a.col(t, u, 27, 31, 'spruce_log')
    a.flat(-2, -2, 2, 2, 28, GOLD)
    a.box(-1, 29, -1, 1, 30, 1, SUN)
    a.p(0, 27, 0, RIM)
    spire(a, 0, 0, 31, 5, PATINA)
    a.spot(0, 27, 4, 43, 9, 48, '星灯钟楼')


def mill():
    a = L(48, -48)
    for y in span(1, 21):
        radius = 4.8-y*.095
        for x in span(-5, 5):
            for z in span(-5, 5):
                r = math.hypot(x, z)
                if r < radius:
                    k = 'brick_block' if y < 5 else CREME
                    if y in [5, 11, 19]:
                        k = RIM
                    if r >= radius-1 and (not x or not z) and y%7 in [0, 1, 2] and y > 5:
                        k = SUN
                    a.p(x, y, z, k)
    spire(a, 0, 0, 21, 4, 'brick_block')
    a.beam(0, 14, 0, 0, 7, 'dark_oak')
    for sx, sy in [(1,1),(-1,1),(-1,-1),(1,-1)]:
        for t in span(1, 9):
            a.p(t*sx, 14+t*sy, 6, 'spruce_planks')
            a.p((t-1)*sx, 14+t*sy, 6, 'dark_oak_planks')
            if t >= 3:
                for u in (1,2):
                    if sx == sy:
                        a.p((t+u)*sx, 14+(t-u)*sy, 6, 'white_wool' if t < 8 else 'red_wool')
                        a.p((t+u-1)*sx, 14+(t-u)*sy, 6, 'white_wool' if t < 8 else 'red_wool')
                    else:
                        a.p((t-u)*sx, 14+(t+u)*sy, 6, 'white_wool' if t < 8 else 'red_wool')
                        a.p((t-u)*sx, 14+(t+u-1)*sy, 6, 'white_wool' if t < 8 else 'red_wool')
    a.p(0, 14, 7, GOLD)
    a.p(0, 14, 8, SUN)
    a.spot(0, 1, 15, 0, 13, 0, '莓果风车')


def balloon():
    # A high vantage point with an actual floor; a red-and-ivory envelope,
    # brass ribs and a lit burner. The basket floats over the book district.
    a = L(48, 48)
    a.flat(-3, -3, 3, 3, 26, WALNUT)
    a.ring(3, 27, 3, 'oak_fence')
    for x in (-3, 3):
        for z in (-3, 3):
            a.col(x, z, 27, 36, 'dark_oak_fence')
            a.p(x, 31, z, SUN)
            a.p(x, 26, z, GOLD)
    a.flat(-2, -2, 2, 2, 33, RIM)
    a.box(-1, 34, -1, 1, 35, 1, SUN)
    profile = [3,3,4,5,6,7,8,8,9,9,9,9,9,8,8,7,6,5,3,1]
    for j, r in enumerate(profile):
        for x in span(-r, r):
            for z in span(-r, r):
                d = math.hypot(x, z)
                if d > r+.45 or d < r-1.15 and j not in (0,18,19):
                    continue
                t = math.atan2(x, z)*4/math.pi
                k = 'red_wool' if int(t+4)%2 else 'white_wool'
                if abs(t-round(t)) < .10:
                    k = 'red_terracotta'
                if j in (1,7,13,18):
                    k = GOLD if j != 1 else RIM
                if j == 10:
                    k = SUN if abs(t-round(t)-.41) < .1 else 'green_wool'
                a.p(x, 36+j, z, k)
    a.spot(0, 27, 0, -48, 10, -48, '夜航气球')


def lantern_kiosk():
    a = L(-48, 48, 2, '雪铃亭')
    a.flat(-4, -4, 4, 4, 0, MAPLE)
    for q in range(4):
        b = a.sub(0, 0, q)
        b.col(4, 4, 1, 8, HARD)
        b.beam(-4, 7, 4, 4, 4)
        b.hang(0, 4, 6, 5)
        b.p(3, 1, 3, WALNUT)
        b.d(219 if q%2 else 220, 3, 2, 3)
        b.d(213, 4, 4, 5)
        b.p(2, 1, 2, 'red_wool')
        b.d([171, 189, 165, 206][q], 2, 2, 2)
    hip(a, 4, 4, 8, 'dark_prismarine')
    for j, r in enumerate([3, 3, 2, 2, 2, 1, 1]):
        a.flat(-r, -r, r, r, 12+j, 'yellow_stained_glass' if j not in (0,6) else GOLD)
        a.p(0, 12+j, 0, SUN)
    a.col(0, 0, 19, 20, HARD)
    a.box(-3, 20, 0, 3, 21, 0, 'red_wool')
    a.box(0, 20, -3, 0, 21, 3, 'red_wool')
    a.col(0, 0, 20, 22, GOLD)
    a.spot(0, 1, 0, 2, 2, 2, '雪铃亭')
