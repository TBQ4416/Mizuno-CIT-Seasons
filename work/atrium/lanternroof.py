"""Walkable glass terrace. The fifteen horizontal lights are also
a full set of thirteen in-world, two-sided 3 by 3 glass samples."""
from rooms import *
PANEL_COLOURS=[
 ['purple','blue','cyan','light_blue','gray'],
 ['magenta','pink','cyan','light_gray','lime'],
 ['red','orange','cyan','yellow','brown']]
def lanternroof(a):
 for x in (-10,10):
  for z in (-9,9):
   a.col(x,z,1,8,'spruce_log');a.p(x,1,z,PLINTH);a.p(x,6,z,TRIM)
   for dx in [1,-1]:
    a.p(x+dx,6,z,stairs('spruce',a.q+(1 if dx<0 else 3),True))
    a.p(x,6,z+dx,stairs('spruce',a.q+(2 if dx>0 else 0),True))
 # Framed openings. All panes have clear space immediately above and below.
 a.flat(-11,-10,11,10,7,'spruce_planks')
 for z in (-10,10,-9,9,-6,-2,2,6):a.beam(-11,7,z,11,z,'dark_oak')
 for x in range(-10,11,4):a.beam(x,7,-10,x,10,'dark_oak')
 for j,row in enumerate(PANEL_COLOURS):
  for i,name in enumerate(row):
   x,z=(i-2)*4,(j-1)*4
   a.flat(x-1,z-1,x+1,z+1,7,B('mzc:glass_'+name))
 for x in range(-10,11,4):
  for z in (-6,-2,2,6):
   a.p(x,7,z,SUN)
   if abs(z)==6 and abs(x)in(2,6):a.hang(x,z,6,5)
 # A balustrade around the perimeter, with benches and reading lights.
 for s in [-1,1]:
  for z in range(-9,10):a.p(11*s,8,z,'dark_oak_fence')
  for x in range(-11,12):a.p(x,8,10*s,'dark_oak_fence')
  for k in [-10,-6,0,6,10]:
   a.p(k,8,10*s,TRIM);a.p(k,9,10*s,LAMP);a.p(k,10,10*s,slab('spruce'))
  for z in [-8,0,8]:
   a.p(11*s,8,z,TRIM);a.p(11*s,9,z,'lantern')
  for x in [4,5,6,7]:
   a.stair(x*s,8,-9,'spruce',0)
  for x in [4,8]:
   a.p(x*s,8,9,'flowering_azalea')
   a.p(x*s,7,9,'moss_block')
  for x in [5,6,7]:a.stair(x*s,8,9,'spruce',2)
 # Clearly paired one-click landings, independent of the free-build bookmark.
 a.col(2,8,1,6,'spruce_log')
 a.p(2,1,8,PLINTH)
 a.labelpoint(2,2,8,'琉璃露台\n看玻璃顶面\n点击上楼',kind='roof')
 a.col(2,9,8,10,'spruce_log');a.p(2,11,9,'lantern')
 a.labelpoint(2,9,9,'陶瓦廊\n看玻璃底面\n点击下楼',2,'below')
 a.spot(0,8,7,0,6,1,'琉璃露台')
 a.spot(0,1,4,0,7,-1,'花窗仰望')

