"""The plaza market and the three interiors behind the cyan glass."""
from scene import L, hall, slab, span
from noel_globe import CX, CZ


def _market(a, style):
    # A stepped rack at the back with different proportions for each trade.
    # Never put a new support in either side entrance of the kiosks.
    wood, trim, colour = (
        ('spruce', 'dark_oak', 'red'),
        ('dark_oak', 'spruce', 'green'),
        ('oak', 'spruce', 'cyan'),
        ('birch', 'oak', 'pink'),
    )[style]
    for side in [-1, 1]:
        x = side * 3
        a.beam(x, 5, -2, x, -1, wood)
        a.stair(x, 4, -2, trim, 0, True)
        a.stair(x, 4, 2, trim, 2, True)
        a.hang(x, 1, 4, 3)
        a.p(side*2, 5, -1, slab(wood, True))
        a.p(side*3, 0, 1, wood+'_planks')
        a.p(side*3, 0, -1, wood+'_planks')
        a.p(side*4, 0, 0, 'stripped_'+wood+'_log')
        a.p(side*3, 5, 1, trim+'_planks')
    a.beam(-3, 5, 2, 3, 2, trim)
    a.beam(-3, 5, -2, 3, -2, wood)
    a.p(0, 5, 2, 'waxed_cut_copper')
    for side in (-1,1):
        a.p(side*2, 5, 2, colour+'_wool')
        a.d([234,240,232,234][style], 2*side,4,2)
    a.d([226,225,224,226][style], 0,4,3,2)
    # Keep the existing painting or gingerbread figure framed by the rack.
    if style == 0:  # Books, quills and stationery.
        for x in (-2,2):
            a.col(x,-2,1,3,'bookshelf')
            a.p(x,4,-2,slab(trim))
        a.box(-1,4,-2,1,4,-2,slab(wood,True))
        for x in (-1,1):
            a.stair(x,3,-2,wood,3 if x<0 else 1,True)
    elif style == 1:  # Cup rail with a pair of porcelain serving sets.
        a.box(-2,4,-2,2,4,-2,slab(wood,True))
        a.d(497,0,4,-1)
        for x in (-1,1):
            a.p(x,3,-2,'bookshelf')
        a.p(0,4,-2,'chiseled_sandstone')
        for x in (-2,2):
            a.p(x,1,-2,'brick_block')
        a.p(0,1,-2,'chiseled_sandstone')
    elif style == 2:  # Parcel lockers above the original post desk.
        for x in (-1,1):
            a.p(x,3,-2,'bookshelf')
        for x in (-2,2):
            a.p(x,4,-2,slab(wood))
            a.p(x,1,-2,wood+'_planks')
        a.box(-1,4,-2,1,4,-2,slab(trim))
        a.d(211,-1,2,-2)
        a.d(212,1,2,-2)
        for x in (-1,1):
            a.p(x,1,-2,'spruce_planks')
    else:  # Slatted potting tray and ivy over the existing succulents.
        a.box(-2,4,-2,2,4,-2,slab(wood,True))
        for x in (-2,2):
            a.p(x,3,-2,'spruce_leaves')
            a.p(x,1,-2,'chiseled_sandstone')
        a.d(225,0,4,-1)
    for x in (-1,0,1):
        a.p(x,0,3,colour+'_wool' if x else 'white_wool')


def _village():
    snow = L(CX,CZ,3)
    church = snow.sub(-2,-7,0,'雪村礼拜堂')
    # Echo the copper organ pipes in the chancel and repeat a tiny brass
    # star down the aisle. The dais still carries the original miniature choir.
    for x in span(-3,3):
        church.p(x,3,-3,'waxed_cut_copper' if abs(x)==3 else 'dark_oak_planks')
    for z in (-3,-1,1,3):
        for side in (-1,1):
            church.p(side,2,z,'white_wool')
            church.p(2*side,2,z,'dark_oak_planks')
        church.p(0,2,z,'orange_wool')
    for side in (-1,1):
        x=side*4
        church.col(x,-3,3,6,'dark_oak_log')
        church.stair(x,7,-3,'dark_oak',0,True)
        church.p(x,5,-3,'waxed_cut_copper')
        for z in (-1,1,3):
            church.p(x,3,z,'spruce_planks')
            church.p(x,4,z,slab('dark_oak'))
            church.p(x,8,z,slab('spruce',True))
        church.d(225,x,5,-2)
        church.stair(side*3,3,2,'dark_oak',2)
    # Two little homes share the same footprint, but their counters, wall
    # finishes, runners and roof trusses tell the trades apart.
    for inn,post in [(snow.sub(10,-3,1,'雪村邮局'),True),
                     (snow.sub(-10,5,3,'姜饼小屋'),False)]:
        trim='dark_oak' if post else 'spruce'
        for side in (-1,1):
            inn.beam(side,7,-2,side,2,trim)
            inn.stair(side,6,2,trim,2,True)
            inn.p(side*2,3,-2,'bookshelf' if post else 'brick_block')
            inn.p(side,3,-2,'stripped_'+trim+'_log')
            inn.p(side,2,-1,'white_wool')
            inn.p(side,2,2,'white_wool')
        inn.p(0,3,-2,'stripped_oak_log' if post else 'chiseled_sandstone')
        inn.p(0,2,0,'blue_wool' if post else 'orange_wool')
        inn.beam(-1,6,0,1,0,trim)
        inn.p(0,6,0,'ochre_froglight')
        inn.d(226 if post else 225,0,6,1)
        if post:
            inn.d(225,0,5,-1)
        else:
            inn.box(-1,6,-2,1,6,-2,slab(trim,True))
            inn.d(217,0,5,-2)


def furnish():
    for q,title in enumerate(('冬日书信','炉边热茶','北极邮局','冬青花舍')):
        _market(hall(0).sub(0,0,q,title).sub(-18,-18),q)
    _village()
