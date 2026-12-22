"""A warm red and gold opera house recessed into the northern mountainside.

The orchestra faces north. All construction coordinates use the gallery's
local floor datum. The set designer owns x=-16..16 y=6..24 z=-186..-173.
"""
from rooms import *
from noel_forest import _fir


_RED = 'red_wool'
_WINE = 'red_terracotta'
_RUBY = 'brick_block'
_PEARL = 'quartz_pillar'
_GLASS = 'yellow_stained_glass'
_GREEN = 'dark_prismarine'
_TILES = 'deepslate_tiles'
PLAYBACK_SIGNS = ((-3,Y+8,-158),(3,Y+8,-158))
PLAYBACK_TEXT = '雪幕剧场\n点击播放\n2分28秒\n空手潜行点按停演'
OLD_PLAYBACK_TEXT = PLAYBACK_TEXT.replace('2分28秒','约四分钟')


def _terrace(s):
    # Cut a snow bowl without touching the ring road, the lamps at -136,
    # the quays or the protected outer ridge. Feather into existing rock.
    rock = np.array([k.split(':')[-1] in ('stone', 'smooth_basalt', 'dirt',
                     'andesite', 'packed_ice', 'snow') for k, st in pal])
    o = V.shape[1]//2
    for x in span(-31,31):
        for z in span(-197,-137):
            if abs(x)<=22 and -187<=z<=-151:
                continue
            col = V[x+o,z+o]
            # Skip tree crowns when measuring the underlying hillside.
            first = np.flatnonzero(~rock[col])
            h = int(first[0])-3 if len(first) else 30
            height = min(7, max(0,-137-z))
            if z < -150:
                height = min(14, 7 + (-150-z)//3)
            blend = max(0., (abs(x)-23)/8, (-189-z)/8)
            slope = abs(x) >= 21 or z < -188
            if slope:
                height += round(1.7*math.sin(.51*x-.37*z) + 1.3*math.cos(.53*z))
            y = max(0, round(height + (h-height)*blend))
            s.col(x,z,-2,y,'stone')
            s.p(x,y,z,'snow')
            s.col(x,z,y+1,69,'air')
    s.box(-22,-2,-187,22,2,-151,'stone')
    s.box(-22,3,-187,22,69,-151,'air')
    for side in (-1,1):
        for j,(u,z) in enumerate([(16,-142),(24,-146),(27,-153),(26,-163),
                                  (28,-171),(26,-180),(26,-189)]):
            x = u*side
            y = max(t for t in span(0,48) if s.get(x,t,z)=='snow')
            _fir(x,y,z,6 if j==5 else 8+(j*3)%7)


def _approach(s):
    # Seven low risers and landings in front of the three gilded doors.
    for z in span(-150,-137):
        y = min(7,-137-z)
        width = 8 if z>=-144 else 19
        for x in span(-width,width):
            edge = abs(x)==width
            if -144<=z<=-138 and not edge:
                s.stair(x,y,z,'spruce' if abs(x)<=3 else 'stone_brick',0)
            else:
                s.p(x,y,z,_RED if abs(x)<=3 else TRIM if abs(x)==4 else PLINTH)
            if edge:
                s.p(x,y+1,z,TRIM)
                if z in (-145,-148,-138,-141,-144):
                    s.p(x,y+2,z,SUN)
                    s.p(x,y+3,z,slab('stone_brick'))
    for side in (-1,1):
        for x in (10,15):
            lantern(s,x*side,-145,7,'dark_oak')
        s.beam(9*side,7,-147,18*side,-147)
        for x in (11,14,17):
            s.p(x*side,8,-147,BAR)
            s.p(x*side,9,-147,'spruce_leaves')
            s.p(x*side,10,-147,'snow')
    s.col(-5,-137,1,2,HARD)
    s.p(-5,3,-137,'lantern')
    s.sign(-5,2,-136,'雪幕剧场\n沿阶向上 ↑\n入场后点按播放',wood='darkoak',glow=True)


def _column(s,x,z,b,t):
    s.col(x,z,b,t,_PEARL)
    for y,k in [(b,PLINTH),(b+1,TRIM),(b+2,COP),(t-2,COP),(t-1,LIME),(t,GOLD)]:
        s.p(x,y,z,k)
    for side in (-1,1):
        s.stair(x+side,t-1,z,'stone_brick',3 if side==1 else 1,True)


def _walls(s):
    # The stage backcloth hangs against a solid dark backing.
    s.box(-22,3,-187,22,27,-187,RIM)
    s.box(-22,3,-151,22,27,-151,_RUBY)
    for side in (-1,1):
        x = 22*side
        s.box(x,3,-186,x,27,-152,_WINE)
        for z in range(-184,-151,5):
            s.col(x,z,4,26,HARD)
            s.col(x+side,z,8,26,LIME)
            for y in (9,18,25):
                s.p(x+side,y,z,COP)
            if z>=-171:
                for u in (1,2,3):
                    s.col(x,z+u,15,21,_GLASS)
                    s.p(x,22,z+u,TRIM)
        for y in (8,13,23,27):
            s.beam(x,y,-187,x,-151,'dark_oak')
        s.box(side*22,5,-186,side*21,20,-173,RIM)
    for y in (7,15,24,27):
        s.beam(-22,y,-151,22,-151,'dark_oak')
    for x in (-18,-13,-8,0,8,13,18):
        for u in span(-1,1):
            for b,t in [(9,13),(17,21)]:
                s.col(x+u,-151,b,t+int(u==0),_GLASS)
                s.p(x+u,t+1+int(u==0),-150,LIME)
                s.p(x+u,b-1,-150,TRIM)
            s.p(x+u,15,-150,GOLD if u==0 else RIM)
        s.hang(x,-152,23,19)
        s.p(x,24,-152,WALNUT)
    for x in (-8,0,8):
        r = 2 if not x else 1
        for u in span(-r,r):
            s.col(x+u,-151,8,14-abs(u),'air')
            s.p(x+u,8,-150,'air')
            s.p(x+u,15-abs(u),-151,SUN if not u else TRIM)
        for side in (-1,1):
            s.col(x+(r+1)*side,-151,8,13,HARD)
            s.p(x+(r+1)*side,11,-150,COP)
    # Parapet supporting the broad, shadowed entrance canopy.
    for x in (-20,-16,-11,-5,5,11,16,20):
        _column(s,x,-149,8,23)
        s.p(x,17,-148,SUN)
        s.p(x,16,-148,COP)
    s.flat(-21,-150,21,-148,24,LIME)
    s.beam(-21,25,-148,21,-148,'dark_oak')
    for x in span(-21,21):
        if x%3==0:
            s.p(x,24,-147,GOLD)
            s.p(x,23,-148,SUN)
        s.p(x,26,-148,'snow')
    s.flat(-6,-150,6,-146,16,RIM)
    for x in span(-6,6):
        s.p(x,17,-146,_RED if x%2 else _WINE)
        s.p(x,18,-146,'snow')
        if x%2==0:s.p(x,16,-146,GOLD if x else SUN)
    for x in (-5,5):
        _column(s,x,-146,8,15)
        s.hang(x,-147,15,12)
    s.sign(0,16,-145,'✦ 雪幕剧场 ✦\n由此入场',wood='darkoak',glow=True)
    for x in (-4,-2,2,4):s.p(x,15,-146,HANG)


def _lantern_dome(s,x):
    # Twin copper lanterns with a light behind each lancet.
    t=s.sub(x,-154)
    for q in range(4):
        a=t.sub(0,0,q)
        a.box(-3,26,3,3,32,3,LIME)
        a.col(-3,3,26,33,HARD)
        a.col(3,3,26,33,HARD)
        a.beam(-3,28,3,3,3,'dark_oak')
        for u in (-1,0,1):
            a.col(u,3,29,31+int(not u),_GLASS)
            a.col(u,2,29,31,SUN)
        a.beam(-4,33,4,4,4,'dark_oak')
        for u in (-2,2):a.p(u,32,3,GOLD)
    for j,r in enumerate([4,4,3,3,2,1]):
        for u in span(-r,r):
            for v in span(-r,r):
                if math.hypot(u,v)>r+.5:continue
                k=COP if (not u or not v) else PATINA if j%2 else _GREEN
                if j==4:k='snow'
                t.p(u,34+j,v,k)
    t.col(0,0,40,42,GOLD)
    t.p(0,41,0,SUN)


def _roof(s):
    for x in span(-23,23):
        for z in span(-188,-150):
            edge = min(23-abs(x),z+188,-150-z)
            y = 28+min(edge,6)
            s.p(x,y,z,_GREEN if not edge else TIN if x%6==0 else _TILES)
            if edge>=6 or edge<2 or (x//3+z//4)%5==0:
                s.p(x,y+1,z,'snow')
    for x in (-17,17):_lantern_dome(s,x)
    # A peaked pediment with a luminous eight-point snow crystal in relief.
    for x in span(-13,13):
        y=35-round(abs(x)*.63)
        s.box(x,26,-151,x,y,-148,_WINE)
        s.p(x,26,-147,TRIM)
        s.p(x,y,-147,COP)
        s.p(x,y+1,-147,'snow')
        if abs(x) in (6,9):s.col(x,-147,27,y-1,LIME)
    for i in span(-3,3):
        for x,y in [(i,30),(0,30+i),(i,30+i),(i,30-i)]:
            s.p(x,y,-147,SUN if i%2==0 else GOLD)
    s.p(0,36,-148,GOLD)
    s.p(0,37,-148,SUN)


def _tiers(s):
    # Raked stalls, separated by a central aisle and two narrow side aisles.
    for z in span(-172,-152):
        y=min(7,3+(z+172)//3)
        s.box(-21,3,z,21,y,z,WALNUT)
        for x in span(-15,15):
            u=abs(x)
            k=_RED if u<=2 or u in (9,10,15) else MAPLE if u in (3,8,11,14) else RIM
            if z>=-157:k=_RED if abs(x)<12 else WALNUT
            s.p(x,y,z,k)
            if z in (-169,-166,-163,-160) and (u<=2 or u in (9,10,15)):
                s.stair(x,y,z,'spruce',2)
        if z in (-171,-168,-165,-162):
            for side in (-1,1):
                for a,b in ((3,8),(11,14)):
                    for u in span(a,b):
                        x=u*side
                        s.stair(x,y+1,z,'dark_oak',2)
                        s.p(x,y+1,z+1,_RED if a<u<b else _WINE)
                    s.p(a*side,y+1,z+1,COP)
                    s.p(b*side,y+1,z+1,COP)
    for x,y,z in PLAYBACK_SIGNS:
        s.labelpoint(x,y-Y,z-1,PLAYBACK_TEXT,kind='theatre')
    s.spot(0,8,-156,0,13,-178,'雪幕剧场')

def _boxes(s):
    # The two real galleries have stair access at the rear of the stalls.
    for side in (-1,1):
        t=s.sub(19*side,0)
        for j in span(0,6):
            z=-155-j
            t.box(-1,3,z,1,7+j,z,RIM)
            t.box(-1,8+j,z,1,8+j,z,stairs('spruce',0))
            for u in (-2,2):
                t.col(u,z,7,8+j,_WINE)
                t.p(u,9+j,z,COP if j in (0,6) else 'spruce_fence')
        s.flat(15*side,-171,21*side,-162,14,WALNUT)
        s.flat(17*side,-170,20*side,-163,14,_RED)
        s.box(15*side,13,-171,16*side,13,-162,RIM)
        for z in span(-171,-162):
            s.p(15*side,14,z,GOLD if z%3==0 else COP)
            s.p(15*side,15,z,_WINE)
            s.p(15*side,16,z,slab('dark_oak'))
            if z%2:s.p(14*side,15,z,GOLD)
            if z%3==0:s.p(14*side,14,z,SUN)
        for z in (-171,-166,-162):
            x=16*side
            _column(s.sub(x,z,1),0,0,8,13)
            _column(s.sub(x,z,1),0,0,15,23)
            s.col(17*side,z,15,23,_RED)
            s.p(16*side,20,z,GOLD)
            s.p(15*side,20,z,SUN)
        for z in (-169,-167,-164):
            s.stair(19*side,15,z,'dark_oak',1 if side>0 else 3)
            s.p(20*side,15,z,_RED)
        for z in (-170,-165):
            for j in range(4):
                h=22-int(j in (0,3))
                s.col(16*side,z+j,h,24,_WINE)
                s.p(16*side,h,z+j,GOLD)
        for z in (-166,-170):
            s.hang(18*side,z,13,10)
        s.beam(15*side,24,-171,15*side,-153,'dark_oak')
        for z in (-159,-154):
            s.col(21*side,z,8,23,_PEARL)
            s.p(20*side,13,z,SUN)
            s.p(20*side,12,z,GOLD)


def _proscenium(s):
    s.box(-21,3,-186,21,5,-173,RIM)
    s.flat(-16,-186,16,-173,5,MAPLE)
    s.box(-16,4,-173,16,4,-173,_WINE)
    for x in span(-16,16):
        s.p(x,5,-173,WALNUT if x%4 else COP)
        if x%4==0:s.p(x,4,-173,SUN)
    for side in (-1,1):
        for u in (17,21):
            _column(s,side*u,-172,5,25)
            s.col(side*u,-173,6,24,HARD)
        s.box(18*side,5,-173,20*side,25,-172,_WINE)
        s.box(19*side,6,-186,19*side,24,-174,_WINE)
        for z in (-174,-177,-180,-183):
            s.col(18*side,z,6,21,_WINE)
        for u in (18,20):s.col(u*side,-171,6,23,_RED)
        for y in (7,12,18,22):
            s.p(19*side,y,-171,SUN)
            s.p(19*side,y-1,-171,GOLD)
            s.p(19*side,y+1,-171,COP)
        for u in (18,19,20):
            s.stair(u*side,4,-171,'spruce',0)
            s.stair(u*side,5,-172,'spruce',0)
    # The scalloped velvet valance stays above the set's full height.
    s.box(-21,25,-173,21,28,-172,_WINE)
    for x in span(-20,20):
        y=25+round(1+math.cos(x*math.pi/5))
        s.col(x,-171,y,28,_RED if x%3 else _WINE)
        s.p(x,y,-171,GOLD if x%2==0 else COP)
        s.p(x,28,-171,RIM)
        if x%5==0:s.p(x,27,-170,SUN)


def _ceiling(s):
    # Gilded coffers under an oval central medallion.
    for x in span(-21,21):
        for z in span(-186,-152):
            r=math.hypot(x,(z+162)*1.5)
            y=26 if z<=-172 else 25+max(0,5-int(r*.45))
            k=RIM if not x%6 or not (z+162)%5 else WALNUT
            if z>-172 and r<13:
                k=[GOLD,COP,_WINE,_RED,RIM,SUN,COP,_WINE,_WINE,WALNUT,COP,TRIM,RIM][int(r)]
            s.p(x,y,z,k)
            if r<13 and z>-172:s.p(x,y+1,z,RIM)
    for side in (-1,1):
        for z in (-167,-156):
            s.hang(side*11,z,24,20)
            s.p(side*11,21,z,GOLD)
            for x in (-1,1):
                s.p(side*11+x,21,z,COP)
                s.p(side*11+x,20,z,HANG)
    # Suspended cut-glass chandelier, safely above the audience sightline.
    s.col(0,-162,22,30,'iron_chain')
    s.p(0,22,-162,GOLD)
    s.p(0,21,-162,SUN)
    s.p(0,20,-162,'yellow_stained_glass')
    for q in range(4):
        a=s.sub(0,-162,q)
        a.box(1,22,0,4,22,0,COP)
        a.box(-2,22,4,2,22,4,GOLD)
        for x in (-2,0,2):
            a.p(x,23,4,SUN)
            a.p(x,21,4,'yellow_stained_glass')
            a.p(x,20,4,HANG)
        a.p(3,22,3,COP)
        a.p(3,22,2,COP)
        a.p(2,22,3,COP)
        a.p(3,23,3,SUN)


def build_theatre():
    s=L(room='雪幕剧场')
    _terrace(s)
    _approach(s)
    _walls(s)
    _roof(s)
    _tiers(s)
    _boxes(s)
    _proscenium(s)
    _ceiling(s)
    o=V.shape[1]//2
    assert not V[o-16:o+17,o-186:o-172,8:27].any(), 'The stage must stay clear'


# Absolute positions used by the conductor. Every moving light replaces a
# full cube. The oak floor and the supporting goldwork never have to move.
BALL_LIGHTS = {
    'floor': [(x, Y+7, z) for z in (-169, -165, -161)
              for x in (-10, -6, -2, 2, 6, 10)],
    'crown': [(x, Y+17, -164+dz) for x, dz in
              [(-2,-4),(2,-4),(4,-2),(4,2),(2,4),(-2,4),(-4,2),(-4,-2)]],
    'trees': [(x, Y+18, -168) for x in (-13, 13)],
}


def _parquet(s):
    # Remove the stalls, leave the entrance signs and the two balcony
    # stairs in place. Extend the foyer level all the way to the footlights.
    s.box(-16,3,-172,16,6,-152,WALNUT)
    for side in (-1,1):
        s.box(17*side,3,-170,21*side,6,-162,WALNUT)
        s.col(17*side,-171,3,7,RIM)
        s.col(21*side,-171,3,7,RIM)
        s.flat(17*side,-170,21*side,-162,7,_WINE)
        s.flat(18*side,-169,20*side,-163,7,_RED)
    for x in span(-16,16):
        u = abs(x)
        for z in span(-170,-152):
            v = abs(z+165)
            # Oak and walnut lozenges surround a two-tone eight-point star.
            k = (MAPLE,WALNUT,WALNUT,MAPLE)[(u+v)%4]
            if u > 11:
                k = RIM if u in (12,16) else WALNUT
            elif z >= -159:
                # Red velvet runners line up with the three entry arches.
                d = min(u, abs(u-8)+1)
                k = (_RED,_RED,_WINE,TRIM,RIM)[d]
                if d==2 and z%3==0:
                    k = GOLD
            elif u==11 or v==5:
                k = GOLD if (u+v)%4==0 else COP
            elif u+v<=6:
                k = RIM if u+v==6 else _GREEN
                if not u or not v:
                    k = GOLD if u+v in (0,4) else LIME
                elif u==v or (u+v==3 and max(u,v)==2):
                    k = TRIM if u==v else COP
                elif (u,v) in ((1,3),(3,1)):
                    k = _WINE
            elif abs(u-8)+v<=3:
                k = (GOLD,TRIM,_WINE,RIM)[abs(u-8)+v]
            s.p(x,7,z,k)
        # A shallow step down to a see-through guard at the stage apron.
        s.stair(x,7,-171,'spruce',2)
        s.p(x,7,-172,SUN if u%4==0 else RIM if u%2 else COP)
        s.p(x,8,-172,'iron_bars')
    for side in (-1,1):
        for z in (-156,-153):
            s.p(side*8,7,z,COP)
            s.p(side*4,7,z,GOLD)


def _gifts(s,x,z,colour,ribbon):
    # A flat ribbon across the front and a bow on the lid.
    for i in (-1,0,1):
        s.p(x+i,8,z,ribbon if not i else colour)
    s.p(x,9,z,slab('birch'))


def _yule_tree(s,side):
    # The bottom branches stop at the edge of the 23-block-wide dance floor.
    t=s.sub(13*side,-168)
    t.col(0,0,8,16,'spruce_log')
    for h,r in [(10,2),(11,2),(12,1),(13,2),(14,1),(15,1),(16,0)]:
        for x in span(-r,r):
            for z in span(-r,r):
                if x*side < -1 or abs(x)+abs(z)>r+int(h in (10,13)):
                    continue
                if not (x or z) and r:
                    continue
                colour = 'spruce_leaves'
                if abs(x)+abs(z)>=r and r:
                    bead=(x*side+2*z+3*h)%9
                    colour={0:SUN,2:GOLD,5:_RED,7:'white_wool'}.get(bead,colour)
                t.p(x,h,z,colour)
    # Back the star with a golden stem. The centre is one of the show lights.
    t.col(0,0,17,19,GOLD)
    for dx in (-1,1):
        t.p(dx,18,0,GOLD)
    _gifts(t,0,2,_RED,GOLD)
    _gifts(t,0,-2,_GREEN,TRIM)
    for z,k in [(-1,'white_wool'),(0,_RED),(1,'green_wool')]:
        t.p(-side,8,z,k)
    t.p(-side,9,0,slab('oak'))
    t.p(2*side,8,0,COP)
    t.p(2*side,9,0,'lantern')


def _salon(s,side):
    # Under each balcony, a pair of facing velvet settles and a tea table.
    # Keep the inner aisle at x=17 clear from the curtain to the staircase.
    for z,face in ((-169,0),(-163,2)):
        for u in (18,19,20):
            s.stair(side*u,8,z,'dark_oak',face)
            s.p(side*u,8,z+(-1 if face==0 else 1),_WINE if u!=19 else _RED)
        s.p(21*side,8,z,RIM)
        s.p(21*side,9,z,'lantern')
    for u in (18,19,20):
        s.p(u*side,8,-166,TRIM if u==19 else RIM)
    s.p(19*side,9,-166,'lantern')
    s.p(18*side,9,-166,slab('birch'))
    s.p(20*side,9,-166,slab('oak'))
    # Recessed, candlelit book cases behind the tea tables.
    for z in span(-168,-164):
        u=abs(z+166)
        x=side*21
        s.col(x,z,8,12,RIM)
        if u==2:
            s.p(x,11,z,COP)
        elif u==1:
            s.col(x,z,9,11,'bookshelf')
        else:
            s.p(x,9,z,_WINE)
            s.p(x,10,z,SUN)
            s.p(x,11,z,GOLD)
        s.p(x,12,z,slab('dark_oak',True))
    # Two buffets face the floor. The gold-edged linen, stacked plates,
    # matching lamps and small flowering centrepiece stand on solid blocks.
    for z in span(-165,-159):
        x=13*side
        k = _WINE if side==1 else _RED
        s.p(x,8,z,COP if z in (-165,-159) else k)
        if z in (-165,-159):
            s.p(x,9,z,'lantern')
        elif z==-162:
            s.p(x,9,z,'moss_block')
            s.p(x,10,z,'flowering_azalea')
        else:
            s.p(x,9,z,slab('birch' if z%2 else 'oak'))
    # Foyer gift vitrines with striped wrapping and pearly, lit balusters.
    for u,wrap in ((12,_RED),(15,'green_wool')):
        _gifts(s,u*side,-153,wrap,GOLD if u==12 else LIME)
    for u in (12,15):
        s.p(u*side,8,-154,RIM)
        s.p(u*side,9,-154,COP)
        s.p(u*side,10,-154,'lantern')
    for u in (13,14):
        s.p(u*side,8,-154,'moss_block')
        s.p(u*side,9,-154,'flowering_azalea')


def _evergreen(s,r,y,z):
    """A continuous bough draped from two end posts, with a central pendant."""
    for x in span(-r,r):
        h=y+round(2*(x/r)**2)
        s.p(x,h,z,'spruce_leaves')
        if x>-r and h!=prev:
            s.p(x,prev,z,'spruce_leaves')
        prev=h
        if x in (-r,0,r):
            s.p(x,h,z,GOLD)
            s.p(x,h-1,z,_RED)
            if not x:
                s.p(x,h-2,z,HANG)
        elif abs(x)%3==1:
            s.p(x,h-1,z,COP if x%2 else _RED)


def _garlands(s):
    # Swags flank the upper boxes. Their end posts are anchored in the
    # timber pelmets. A pair of light strings spans the open air above.
    for side in (-1,1):
        a=s.sub(14*side,-162,1)
        for z in (-170,-162,-154):
            s.col(14*side,z,18,24,'iron_chain')
            s.p(14*side,24,z,GOLD)
        for dz in (-4,4):
            _evergreen(a.sub(dz,0),4,16,0)
        for z in (-170,-162,-154):
            s.p(14*side,19,z,COP)
            for dz in (-1,1):
                s.p(14*side,19,z+dz,_RED)
                s.p(14*side,18,z+dz,_WINE)
        for z in (-167,-161):
            # Each string is independently hung from the ceiling, clear
            # of the original four bronze pendant lamps.
            for u in (5,13):
                s.col(u*side,z,20,24,'iron_chain')
                s.col(u*side,z,25,27,COP)
            _evergreen(s.sub(9*side,z),4,18,0)
    # Entrance wreath. A pair of red bows, a gold star and an inset halo
    # are visible from the dance floor when looking towards the doors.
    for x in (-14,-7,0,7,14):
        s.col(x,-153,20,24,'iron_chain')
    for side in (-1,1):
        _evergreen(s.sub(7*side,-153),7,18,0)
    for x in span(-4,4):
        for dy in span(-4,4):
            d=math.hypot(x,dy)
            if 2.5<=d<4.5:
                k = 'spruce_leaves' if d<4 else _GREEN
                if d<4 and (abs(x),abs(dy)) in ((0,3),(3,0),(2,2)):
                    k=GOLD if x*dy else SUN
                s.p(x,16+dy,-154,k)
    s.col(0,-154,16,19,'iron_chain')
    s.col(0,-154,15,17,GOLD)
    s.p(0,16,-154,SUN)
    for side in (-1,1):
        s.p(side,16,-154,GOLD)
        s.box(side,13,-155,2*side,14,-155,_RED)
        s.col(side,-155,11,12,_WINE)
    s.p(0,13,-155,COP)
    # The proscenium valance also carries a row of gilded swags. These
    # hang on the audience side, beyond the moving scenery and curtain.
    for x in (-15,-5,5,15):
        _evergreen(s.sub(x,-170),5,21,0)
        for a in (-5,5):
            s.col(x+a,-170,24,25,COP)
            s.p(x+a,25,-171,GOLD)


def _ball_crown(s):
    # The existing chandelier retains all its custom glass and lanterns.
    # Anchor a second octagonal crown to its original bronze spokes.
    c=s.sub(0,-164)
    for side in (-1,1):
        for z in (-165,-164):
            s.col(3*side,z,19,21,'iron_chain')
            s.p(3*side,18,z,COP)
    for q in range(4):
        t=c.sub(0,0,q)
        t.box(-2,18,4,2,18,4,GOLD)
        t.box(3,18,2,3,18,3,COP)
        t.p(2,18,3,COP)
        t.box(0,18,0,0,18,3,COP)
        for x in (-2,2):
            t.p(x,16,4,'calcite')
            t.p(x,15,4,'amethyst_block')
        t.p(0,17,4,HANG)
    c.p(0,18,0,GOLD)
    c.p(0,17,0,'packed_ice')
    c.p(0,16,0,LAMP)
    c.p(0,15,0,COP)
    c.p(0,14,0,HANG)


def ballroom():
    """Remodel only the public hall of a restored, fully finished town."""
    s=L(room='雪幕剧场')
    _parquet(s)
    # The old seats descended towards the stage. Lift both pairs of soloists
    # above the new level floor and brass rail without touching the drapes.
    for side in (-1,1):
        for x in range(7,13):
            s.box(side*x,7,-178,side*x,7,-176,_WINE)
            s.box(side*x,8,-178,side*x,8,-176,'spruce_planks')
            s.p(side*x,7,-176,SUN if x in (8,11) else GOLD if x in (7,12) else _RED)
    for side in (-1,1):
        _yule_tree(s,side)
        _salon(s,side)
    _garlands(s)
    _ball_crown(s)
    for lamps in BALL_LIGHTS.values():
        for x,y,z in lamps:
            s.p(x,y-Y,z,SUN)
