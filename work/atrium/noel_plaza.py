"""Open-air Christmas market and skating circuit at the centre of the gallery."""
from rooms import *


def _rink(s):
    # A single flush skating surface. All of the inlay and railings sit outside it.
    for x in span(-26,26):
        for z in span(-26,26):
            r=math.hypot(x,z)
            u,v=sorted((abs(x),abs(z)))
            if r<7.5:
                b=RIM if r>=6.6 else 'red_wool' if r>=5.3 else WALNUT
                if r>=5.3 and (u==0 or u==v):b=SUN
            elif r<14.6:b='blue_ice'
            elif r<15.5:b=RIM
            elif r<16.4:b=SUN if u%4==0 else 'stripped_birch_log'
            elif r<17.3:b=WALNUT
            elif u<=4:
                b=('red_wool','red_wool','yellow_terracotta',WALNUT,RIM)[u]
                if u==3 and v%4==0:b=SUN
                if u<=1 and abs(v-22)+u==1:b='white_wool'
            else:
                b=ASH if (x+z)%6 else 'smooth_sandstone'
                if u==5 or v==26:b=PLINTH
                if u>8 and v>12:b='snow'
            if b.endswith('_log'):b=s.timber(b,'x' if abs(x)<abs(z) else 'z')
            s.p(x,0,z,b)
    for q in range(4):
        a=s.sub(0,0,q,'雪松冰场')
        # Three joined lengths of rail per side. Leave wide on/off ramps and
        # four sightlines, including the view from the guide desks.
        for side in (-1,1):
            for u,z in [(5,14),(6,14),(7,14),(7,13),(8,13),(9,13),(9,12),(10,12)]:
                x=side*u
                a.p(x,1,z,'spruce_fence')
                if u==5 or u==10:
                    a.p(x,1,z,'stripped_spruce_log')
                    a.p(x,2,z,'lantern')
            a.p(side*10,1,17,'chiseled_sandstone')
            a.d([132,134,136,142][q],side*10,2,17)
        # Two carved seats beneath a pair of peppermint lamps.
        for side in (-1,1):
            x=side*7
            a.row([33,32,33],x-1,1,20,1,2)
            a.p(x,1,22,PLINTH)
            for y in span(2,6):a.p(x,y,22,'red_wool' if y%2 else 'snow')
            a.p(x,7,22,COP)
            a.p(x,8,22,'snow')
            a.beam(x-side,7,22,x-2*side,22,'dark_oak')
            a.p(x-2*side,7,22,'red_wool')
            a.hang(x-2*side,22,6,5)
            a.d(225,x,6,21,2)
            a.d(315,x+side,1,22)


def _parcels(s):
    for q in range(4):
        a=s.sub(0,0,q,'树下礼物')
        wrapping=('red_wool',PATINA,'red_wool','green_wool')[q]
        ribbon=(GOLD,'white_wool',GOLD,'yellow_wool')[q]
        h=2+(q%2)
        a.box(-4,1,2,-2,h,4,wrapping)
        a.box(-3,1,2,-3,h,4,ribbon)
        a.box(-4,1,3,-2,h,3,ribbon)
        a.p(-3,h+1,3,SUN)
        for x in (-4,-2):a.stair(x,h+1,3,'birch',1 if x==-4 else 3)
        a.row([211,212,189 if q%2 else 206],-1,1,4)
        a.d(211,-3,1,5)
        a.p(0,1,3,BAR)
        a.d(219 if q%2 else 220,0,2,3)
        a.d(207 if q%2 else 208,2,1,5)
        a.d(212,1,1,6)


def _fir(s):
    # Narrow waists between tiers keep the boughs distinct in silhouette.
    # Each tier has its own scallop count so that branch tips don't stack.
    s.box(-1,1,-1,1,8,1,'spruce_log')
    s.col(0,0,9,22,'spruce_log')
    levels=((5,[9.2,8.7,7.9,6.8,5.6],14),
            (10,[7.7,7.1,6.2,5.2],12),
            (14,[6.1,5.6,4.6,3.7],10),
            (18,[4.05,3,1.8],8),
            (21,[1.5,.6],6))
    for tier,(h,widths,n) in enumerate(levels):
        for j,radius in enumerate(widths):
            y=h+j
            for x in span(-10,10):
                for z in span(-10,10):
                    t=math.atan2(x,z)
                    edge=radius+min(.65,radius*.16)*math.cos(n*t+tier*1.4)
                    r=math.hypot(x,z)
                    if r>edge:continue
                    seed=rng(x,y,z)
                    leaf='oak_leaves' if r>edge-1.3 and seed%4==0 else 'spruce_leaves'
                    s.hollow(x,y,z,leaf)
                    if j==0 and r>=edge-1.7 and seed%3:
                        s.hollow(x,y-1,z,'spruce_leaves')
    # The string follows the surface of the living tree. Each run droops
    # between its anchors and alternates dull brass and warm lit glass.
    for tier,(h,_,_) in enumerate(levels[:-1]):
        for y in span(h,h+2):
            for x in span(-10,10):
                for z in span(-10,10):
                    if not s.get(x,y,z).endswith('_leaves'):continue
                    t=math.atan2(x,z)
                    wave=(6 if tier<2 else 4)*t+tier*1.9
                    if y!=h+1-round(math.cos(wave)):continue
                    if not any(s.get(x+dx,y,z+dz)=='air' for dx,dz in zip(DX,DZ)):continue
                    s.p(x,y,z,SUN if (abs(x)+abs(z)+tier)%3==0 else GOLD)
    # Frost on exposed branch tips, never a solid white cone.
    for x in span(-10,10):
        for z in span(-10,10):
            for y in span(5,22):
                if s.get(x,y,z).endswith('_leaves') and s.get(x,y+1,z)=='air' and rng(x,y,z)%7==0:
                    s.p(x,y,z,'snow')
    for q in range(4):
        a=s.sub(0,0,q,'星灯雪松')
        # Wide scarlet ornaments are legible from the streets. The smaller
        # CIT glass baubles nestle within the boughs underneath each cap.
        for y,xs in [(5,(-5,-2,2,5)),(7,(-4,0,4)),(9,(-3,2)),(11,(-4,-1,3)),
                     (13,(-2,1)),(15,(-3,0,3))]:
            for j,x in enumerate(xs):
                z=10
                while z>=abs(x) and a.get(x,y,z)=='air':z-=1
                if z<abs(x) or a.get(x,y,z) not in ('spruce_leaves','oak_leaves','snow',SUN,GOLD):continue
                if (j+y//3)%2 or y in (5,11,15):
                    a.p(x,y,z+1,'red_wool')
                    a.d(210 if y%4==1 else 215,x,y,z+2)
                elif z>abs(x) and a.get(x,y+1,z)!='air':
                    a.p(x,y,z,0)
                    a.d((222,223,221)[(q+y+j)%3],x,y,z)
        # Warm lanterns hang at different lengths under the lowest branches.
        for x,z in [(-4,6),(0,7),(4,6)]:
            a.hang(x,z,4,3 if x else 4)
        for i,(x,z) in enumerate([(-4,7),(-1,8),(4,7)]):
            a.hollow(x,5,z+1,'spruce_leaves')
            a.p(x,4,z+1,0)
            a.p(x,4,z,0)
            a.d((221,222,223)[(q+i)%3],x,4,z)
    # A faceted star with two intersecting profiles reads from all four streets.
    profile=('...*...','..***..','*******','.*****.','..***..','.**.**.','.*...*.')
    for q in (0,1):
        a=s.sub(0,0,q)
        for j,row in enumerate(profile):
            for i,c in enumerate(row):
                if c=='*':a.p(i-3,27-j,0,SUN if i==3 or j==2 else GOLD)


def _stall(s,q):
    # Every stall opens towards the skating circuit with two unobstructed
    # side entries. A lit box gable sits over striped, scalloped canvas.
    title=('冬日书信','炉边热茶','北极邮局','冬青花舍')[q]
    shade=('red','green','cyan','red')[q]
    a=s.sub(0,0,q,title).sub(-18,-18)
    a.flat(-5,-4,5,4,0,WALNUT)
    for z in (-4,4):a.beam(-5,0,z,5,z,'dark_oak')
    rug(a,0,0,4,3,shade,'white')
    a.box(-4,1,-3,4,5,-3,CREME)
    a.box(-4,1,-3,4,1,-3,WALNUT)
    for x in (-4,-2,2,4):a.col(x,-3,1,5,'spruce_log')
    for x in (-3,3):
        a.tile(x,2,-3,x,4,-3,(1041,1042,1032,1036)[q])
        a.p(x,1,-4,WALNUT)
        a.d(228,x,2,-4,2)
    for x in (-4,4):
        a.col(x,3,1,5,'spruce_log')
        a.p(x,1,3,'chiseled_stone_bricks')
        a.beam(x,4,-3,x,3,'dark_oak')
        a.p(x,3,2,HANG)
        a.d(225 if q%2 else 224,x,4,4)
        a.d(215 if x<0 else 213,x,3,4)
    a.beam(-4,5,3,4,3)
    for z in (-3,3):
        for x in span(-4,4):
            a.col(x,z,6,10-abs(x),WALNUT if abs(x)%2==0 else CREME)
    for x in span(-5,5):
        y=11-abs(x)
        for z in span(-4,4):
            a.p(x,y,z,'snow')
            a.p(x,y-1,z,RIM)
        if abs(x)<4:
            a.p(x,5,4,('white' if x%2 else shade)+'_wool')
            a.box(x,4,4,x,4,5,('white' if x%2 else shade)+'_wool')
            if abs(x)==2:a.d(225 if q%2 else 226,x,4,6)
    # Gold ridge ends, masonry flue and tiny lit dormer at the back.
    a.box(0,12,-4,0,12,4,slab('spruce'))
    for z in (-4,4):
        a.p(0,12,z,GOLD)
        a.p(0,13,z,'lantern')
    a.col(3,-2,8,11,'brick_block')
    a.p(3,12,-2,slab('stone_brick'))
    a.p(0,8,-3,SUN)
    a.d(210,0,8,-4,2)
    a.p(0,8,3,SUN)
    a.d(210,0,8,4)
    a.sign(0,4,6,'✦ '+title+' ✦',wood='darkoak',glow=True)
    a.d((822,816,823,818)[q],-4,2,4)
    a.beam(-4,5,0,4,0,'dark_oak')
    a.p(0,5,0,SUN)
    a.d(122,-3,4,0)
    a.d(122,2,4,0)
    a.d(682 if q%2==0 else 217,0,3,-2)
    if q==0:
        desk(a,-2,1,[614,628,626,638,615],'spruce',style='open')
        a.row([961,962,963],-1,1,-2)
        a.row([610,611,608],-1,2,-2)
        a.d(219,3,1,-2)
        a.d(211,-3,1,-2)
    elif q==1:
        desk(a,-1,0,[518,516,519],'spruce',style='open')
        a.row([33,32,33],-1,1,2,1,2)
        desk(a,-2,-2,[412,448,452,450,440],'dark_oak')
        a.d(497,-2,3,-2)
        a.d(217,2,3,-2)
    elif q==2:
        desk(a,-2,1,[130,627,637,629,303],'dark_oak')
        a.row([33,33],-1,1,-1,2)
        for x in (-3,3):
            a.p(x,1,-2,BAR)
            a.d(211 if x<0 else 212,x,2,-2)
    else:
        a.d(298,0,1,0)
        desk(a,-2,-2,[315,317,287,292,326],'birch')
        a.row([258,282,246],-2,1,2,2)
        # A single lily beneath the flower shop's warm roof.
        a.p(-3,0,0,'water')
        a.p(-3,-1,0,LAMP)
        a.d(994,-3,1,0)
    for x in (-3,3):
        a.p(x,1,4,BAR)
        a.d(227 if x<0 else 228,x,2,4)


def _desks(s):
    for x,z,kind,title in [(-4,16,'guide','展区导览'),(4,16,'music','音乐音量'),
                           (-8,16,'studio','筑梦庭院'),(8,16,'search','展品查询')]:
        a=s.sub(x,z)
        a.box(-1,1,0,1,1,0,WALNUT)
        text=('自由建造\n'+title+'\n指南针可选\n点击前往' if kind=='studio'
              else Z[0][2]+'\n'+title+'\n点击使用')
        a.labelpoint(0,2,0,text,kind=kind)
        for side in (-1,1):
            a.p(side,2,0,SUN)
            a.p(side,3,0,slab('spruce'))
        a.p(0,3,0,WALNUT)
        a.d(225,0,3,1)
        a.p(0,4,0,'lantern')
    # Readable at spawn, with three blocks clear between the two desk ends.
    for x,kind,title,size in [(-2,'studio','筑梦庭院','草坪 128×128'),
                              (2,'snowfield','东岭雪原','雪地 128×96')]:
        s.p(x,1,16,WALNUT)
        s.labelpoint(x,2,16,'自由建造\n'+title+'\n'+size+'\n点击前往',kind=kind)


def plaza():
    s=hall(0)
    _rink(s)
    _parcels(s)
    _fir(s)
    for q in range(4):_stall(s,q)
    _desks(s)
    s.spot(0,1,20,0,10,0,Z[0][2])
    s.spot(-17,1,-9,-18,4,-18,'冬日书信')
    s.spot(18,1,-7,0,9,0,'雪松冰场')
