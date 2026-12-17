"""Walks across the 33-block gaps between neighbourhoods. The four junctions
are public gardens. Each connects eight paths, without a step on the main route.
"""
from rooms import *
from noel_streets import pine


def creek(s, seed):
    # The water is one block below the deck. A thin gold band under the ice
    # reflects the lanterns. Close the banks in the snow before reaching a plaza.
    for x in span(-31, 31):
        centre = round(2*math.sin((abs(x)-4)*.22+seed))
        radius = min(31-abs(x), 4+round(1.2*math.sin(x*.34+seed)))
        for v in span(-radius, radius):
            z = centre+v
            n = rng(x, seed, z)
            if abs(v)==radius:
                s.p(x, 0, z, 'snow' if n%3 else 'smooth_basalt')
                if abs(x)>9 and not n%7:
                    s.p(x, 1, z, 'snow')
                continue
            s.p(x, 0, z, 0)
            s.p(x, -1, z, 'ice' if n%9 else 'packed_ice')
            s.p(x, -2, z, LAMP if x%8==0 and v==0 else
                'cyan_wool' if abs(v)<radius-2 else 'light_blue_wool')
    for side in (-1,1):
        s.beam(4*side, 0, -8, 4*side, 8, 'dark_oak')
        s.box(4*side, 1, -8, 4*side, 1, 8, 'spruce_fence')
        for j in (-8, -4, 0, 4, 8):
            s.col(4*side, j, -1, 1, HARD)
            s.p(4*side, 2, j, 'lantern' if j%8==0 else slab('spruce'))
        for j in (-6, -2, 2, 6):
            s.stair(5*side, 0, j, 'dark_oak', 3 if side>0 else 1, True)
    s.flat(-3,-8,3,8,0,WALNUT)


def arbor(s, shade):
    # A pair of open-sided gables. There is a skylight between the two ridges.
    for side in (-1, 1):
        for v in (4, 12):
            for x in [-5, 5]:
                s.col(x, v*side, 1, 6, 'spruce_log')
                s.p(x, 1, v*side, PLINTH)
                s.p(x, 5, v*side, TRIM)
            s.beam(-5, 6, v*side, 5, v*side)
            s.hang(0, side*v, 5, 4)
        for x in span(-6, 6):
            y = 10-abs(x)//2
            s.box(x,y,3*side,x,y,13*side, shade if abs(x)%3 else RIM)
            s.box(x,y+1,3*side,x,y+1,13*side, 'snow')
            if abs(x) < 5:
                s.col(x,12*side,7,y-1,'yellow_stained_glass' if x%2 else HARD)
        for x in [-5,5]:
            s.beam(x,6,4*side,x,12*side)
            s.box(x,1,5*side,x,1,11*side,'spruce_fence')
            for v in [6,10]:
                s.p(x, 5, v*side, HANG)


def resting(s, seed):
    # A timber bench looking over the brook or garden and a flask for two.
    s.flat(-4,-1,4,1,0,PLINTH)
    s.beam(-3,1,-1,3,-1)
    for x in (-3,3):
        s.col(x,-1,1,3,HARD)
        s.p(x,4,-1,SUN)
        s.p(x,5,-1,slab('dark_oak'))
    for x in (-2,-1,1,2):
        s.stair(x,1,0,'spruce',0)
    s.p(0,1,0,BAR)
    s.d([516, 219, 211, 146, 212, 519][seed%6],0,2,0)
    for x in (-4,4):
        s.p(x,1,0,'spruce_leaves')
        s.p(x,2,0,'snow')


def walk(s, seed):
    wet = seed in (1, 2, 4, 6, 9, 10)
    if wet:
        creek(s,seed)
    elif seed in (0, 5, 7):
        arbor(s,['dark_prismarine','brick_block','spruce_planks'][seed%3])
    colour = ['red','cyan','brown','pink','green','blue'][seed%6]
    for z in span(-16,16):
        for x in span(-3,3):
            edge=abs(x)
            k = (MAPLE,WALNUT,PLINTH,RIM)[edge]
            if abs(z)<=8:
                k = (WALNUT,MAPLE,RIM,WALNUT)[edge] if wet else (
                    colour+'_wool' if edge<2 else TRIM if edge==2 else PLINTH)
            if edge==2 and z%6==0:
                k=SUN
            s.p(x,0,z,k)
    for side in (-1,1):
        for d in (-1,1):
            a = s.sub(0,0,0 if d==-1 else 2)
            # Side lanes cross the road and lead unbroken to all four squares.
            for x in span(4,32):
                for z in (-10,-9,-8):
                    k = WALNUT if z==-9 else 'andesite' if (x+z)%4 else PLINTH
                    a.p(x*side,0,z,SUN if x%10==0 and z==-9 else k)
            if (side*d>0)==bool(seed%2):
                resting(a.sub(13*side,-12,room='松林歇脚处'),seed+d)
                pine(a.sub(23*side,-13),11+seed%4)
                pine(a.sub(29*side,-12),8)
            else:
                pine(a.sub(11*side,-13),10+seed%5)
                pine(a.sub(17*side,-12),7)
                resting(a.sub(26*side,-12,room='松林歇脚处'),seed-d)
            if not wet:
                pine(a.sub(22*side,-4),7)
                pine(a.sub(11*side,-4),8+seed%3)
                a.p(15*side,1,-4, PLINTH)
                a.d(207 if side<0 else 208,15*side,2,-4,room='雪人花径')
        if not wet:
            for x in range(10,32):
                a=s.sub(side*x,0)
                a.p(0,0,0, 'moss_block')
                a.p(0,1,0, 'spruce_leaves')
                a.p(0,2,0, 'snow' if x%5 else SUN)
                if x%5==0:
                    a.p(0,3,0,slab('spruce'))
    # A clear 5-wide floor between district boundaries is a build invariant.
    for x in span(-2,2):
        for z in span(-16,16):
            assert s.get(x,0,z) not in passthru and all(s.get(x,y,z)=='air' for y in (1,2))


def garden(s,seed):
    for u in span(-16,16):
        for v in span(-16,16):
            a,b=sorted([abs(u),abs(v)])
            dist=math.hypot(u,v)
            if 8<=a<=10 or 8<=b<=10 or a<2 and b<=9 or dist<7:
                k=PLINTH if a==8 or b==8 else 'andesite'
                if 6<=dist<7 or a==9 or b==9:
                    k = WALNUT
                if a==9 and b in (9,15):
                    k = SUN
                s.p(u,0,v,k)
            elif seed==3 and dist<8:
                s.p(u,0,v,'packed_ice')
    if seed==3:
        # The balloon casts its reflection into a star shaped rink.
        for x in span(-7,7):
            for z in span(-7,7):
                if x*x+z*z>52:
                    continue
                s.p(x,-1,z, SUN if abs(x*z)<=2 and x*x+z*z<30 else 'blue_wool')
                s.p(x,0,z,'ice')
    for q in range(4):
        a=s.sub(0,0,q)
        pine(a.sub(13,13),10+(q+seed*3)%6)
        a.flat(-5,12,5,12,1,'spruce_leaves')
        a.flat(-5,12,5,12,2,'snow')
        for x in [-5,5]:
            a.col(x,12,1,3,HARD)
            a.p(x,4,12,SUN)
            a.p(x,5,12,slab('spruce'))
        a.p(6,1,6,TRIM)
        a.d([220,219,211,212][(q+seed)%4],6,2,6,room='四角花园')


def crossings():
    for q in (0,1):
        for r,row in enumerate((-48,48)):
            for c,col in enumerate((-96,0,96)):
                walk(L(q=q).sub(col,row),6*q+3*r+c)
    for i,(x,z) in enumerate([(-48,-48),(48,-48),(-48,48),(48,48)]):
        garden(L(x,z),i)
