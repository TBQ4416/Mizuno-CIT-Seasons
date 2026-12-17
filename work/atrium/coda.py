"""A hidden recital room in the wooded bank beyond the bakery.

The window looks into a miniature stage set. It stays moonlit at noon without
changing the time of day, the weather, or any other player's view of the map.
"""
from scene import *


def _bank(a):
 # Cut into the existing forest. A stepped, turf-covered shell conceals the
 # scenery from the main paths. Keep the other three corners of the map intact.
 for x in span(-19,19):
  for z in span(-19,15):
   d=max(abs(x)-10,z-10) if z>=-7 else max(abs(x)-13,-z-17)
   h=(12 if z>=-7 else 15)-max(0,d)*3
   if h<0:continue
   a.col(x,z,-2,22,'air')
   a.col(x,z,-2,h-1,'dirt')
   a.p(x,h,z,'grass_block')
   if rng(x,h,z)%6==0:a.p(x,h+1,z,'short_grass')
 # Staggered small pines soften the silhouette above the skylight.
 for x,z in [(-8,-4),(-6,4),(-5,8),(1,1),(5,7),(8,-3)]:
  a.col(x,z,13,16,'spruce_log')
  for y,r in [(14,2),(15,1),(16,1),(17,0)]:
   for u in span(-r,r):
    for v in span(-r,r):
     if u*u+v*v<=r*r+1 and (u or v or y==17):a.p(x+u,y,z+v,'spruce_leaves')
 a.box(-10,0,-8,10,11,10,'dark_oak_planks')
 a.box(-9,1,-7,9,10,9,'air')


def _tide(a):
 # A deep blue horizon, a distant headland and a falling trail of reflections.
 a.box(-13,0,-17,13,14,-8,'blue_terracotta')
 a.box(-12,1,-16,12,13,-9,'air')
 a.box(-12,1,-17,12,5,-17,'blue_wool')
 a.box(-12,1,-17,12,2,-17,'cyan_wool')
 for x,y in [(-11,6),(-9,10),(-7,8),(-6,12),(-4,9),(-2,6),(0,11),
             (2,7),(3,12),(8,11),(9,5),(11,8)]:
  a.p(x,y,-17,'sea_lantern' if (x+y)%3 else 'ochre_froglight')
 # Set the moon one block in front of the stars, warm along one rim.
 for dy,w in enumerate((1,2,2,2,1),-2):
  for dx in span(-w,w):
   a.p(5+dx,8+dy,-16,'sea_lantern' if dx+dy<2 else 'ochre_froglight')
 for x in span(-12,12):
  for z in span(-16,-9):
   n=rng(x,0,z)%13
   hue='cyan_wool' if n<=3 else 'blue_wool' if n<9 else 'dark_prismarine'
   if abs(x-4)<=1 and n<10:hue='light_blue_wool'
   if (x,z)in [(4,-15),(5,-15),(4,-13),(3,-11),(4,-11),(4,-9)]:hue='sea_lantern'
   a.p(x,0,z,hue)
 # Real animated water over the streaks of moonlit pebbles. The glass is a
 # continuous dam; there are no water neighbours in the adjoining recital room.
 a.box(-12,1,-16,12,1,-9,'water')
 for j,h in enumerate((3,4,3,2,2,1,1)):a.col(j-12,-14,1,h,'black_wool')
 a.box(-10,0,-8,10,10,-8,'dark_oak_planks')
 a.box(-8,1,-8,8,9,-8,'mzc:glass_cyan')


def _piano(a):
 # The soundboard tapers away from the bass end. Its open lid, brass edge,
 # tuning pins, keys and sheet music are legible from the centre aisle.
 rim='polished_blackstone'
 trim=slab(rim,True)
 for x,z in [(-5,-1),(2,-1),(-4,-6)]:
  a.p(x,1,z,'anvil')
 for z,end in [(-6,-3),(-5,-2),(-4,0),(-3,2),(-2,2)]:
  a.box(-5,2,z,end,2,z,rim)
  if z<-2:
   a.p(-5,3,z,rim)
   a.p(end,3,z,slab(rim))
 for x in (-5,2):
  a.p(x,2,-1,rim)
  a.p(x,3,-1,slab(rim))
 for x in span(-4,1):
  a.p(x,1,-1,trim)
  a.p(x,2,-1,'seasons:keyboard')
  if x not in [-2,1]:a.p(x,2,-2,stairs(rim,0))
 for x,end in [(-5,-6),(-4,-6),(-3,-6),(-2,-5),(-1,-4),(0,-4)]:
  h=3+(x+5)//2
  a.box(x,h,end,x,h,-3,slab(rim,x%2==0))
 a.col(0,-4,3,4,'gold_block')
 a.p(-2,2,-2,'dark_oak_planks')
 a.d(606,-2,3,-2)
 a.d(146,1,3,-2)
 a.d(33,-2,1,1,2)
 # Writing desk at stage right, with the second stand facing the keyboard.
 a.p(5,1,-3,'dark_oak_planks')
 a.d(627,5,2,-3,1)
 a.d(33,4,1,-2,1)
 a.p(4,1,-5,'dark_oak_planks')
 a.d(605,4,2,-5,1)
 a.p(6,1,-5,'dark_oak_planks')
 a.d(146,6,2,-5)


def _interior(a):
 # Inlaid floor with an indigo centre runner and a narrow brass border.
 for x in span(-9,9):
  for z in span(-7,9):
   m='spruce_planks' if (x-z)%7 else 'stripped_spruce_log'
   if m.endswith('_log'):m=log('stripped_spruce','z')
   if z<=0:m='dark_oak_planks'
   if z==0:m='oak_planks'
   if abs(x)<=2 and z>=2:
    m='blue_terracotta' if abs(x)<2 else 'cyan_terracotta'
    if abs(x)==2 and z in (2,5,8):m='yellow_terracotta'
    if abs(x)+abs(z-5)==1:m='light_blue_terracotta'
    if x==0 and z==5:m='ochre_froglight'
   a.p(x,0,z,m)
 for z in [-7,-1,5,9]:
  a.beam(-9,9,z,9,z,'dark_oak')
  for i in [-1,1]:
   a.col(i*9,z,1,8,'dark_oak_log')
   for j in range(3):
    a.stair(i*(8-j),8-j//2,z,'spruce',3 if i<0 else 1,True)
 for x in [-6,-3,0,3,6]:a.beam(x,10,-7,x,9,'spruce')
 for i in [-1,1]:
  # Concert curtains gathered at tiebacks. Stage lights live inside the folds.
  for x in range(9):
   drop=(2,2,1,1,2,2,3,4,8)[x]
   a.col(i*x,-7,10-drop,9,'red_wool' if x%2 else 'red_terracotta')
  a.col(i*8,-6,1,8,'red_wool')
  a.col(i*7,-6,1,3,'red_terracotta')
  a.p(i*8,4,-6,'gold_block')
  for z in [-4,2,7]:
   a.hang(i*6,z,9,6 if z!=7 else 5)
  for z in [-6,0,6]:
   a.box(i*10,2,z,i*10,6,z+3,'bookshelf')
  for z in [-1,5]:
   a.d(147,i*8,3,z,3 if i<0 else 1)
  for z in [2,5]:
   a.d(33,i*5,1,z,2)
   a.d(33,i*6,1,z,2)
  for z in [0,8]:a.d(294,i*8,1,z)
  # A low console to either side of the aisle, controls facing the entrance.
  a.col(i*3,5,1,2,'dark_oak_planks')
  a.d(146,i*3,3,5)
  a.sign(i*3,2,6,'返回\n羊毛合奏厅' if i<0 else '再听一次\n从头播放',wood='darkoak',glow=True)
  for z in (5,6):portals.append([*a.xyz(i*3,2,z),'exitCoda' if i<0 else 'reprise'])
  a.p(i*6,1,8,'spruce_planks')
  a.d(263,i*6,2,8)
 a.box(-5,1,9,5,2,9,'spruce_planks')
 a.row([146,610,608,0,626,0,634,0,606,263,146],-5,3,9,q=2)
 a.d(44,0,5,9,2)


def build_coda(gap=0):
 entry=L(-87-gap,53+gap)
 assert entry.get(0,1,0)==entry.get(0,2,0)=='air'
 entry.p(0,1,0,'jukebox')
 entry.sign(0,2,0,'散场之后\n还有一首\n轻点唱片机',3,'darkoak',True)
 for y in (1,2):portals.append([*entry.xyz(0,y,0),'coda'])
 a=L(136+gap,-136-gap,room='暮潮听音室')
 _bank(a)
 _tide(a)
 _interior(a)
 _piano(a)
 for x,z in [(136+gap,-129-gap),(-85-gap,53+gap)]:
  assert at(x,0,z)!='air' and at(x,1,z)==at(x,2,z)=='air'
