from scene import *
# Pale sandstone, end brick and limewash. Oak joinery, slate and green copper.
LIME='smooth_sandstone'; CREME='white_terracotta';ASH='end_bricks'; TRIM='cut_sandstone'
GOLD='gold_block';BRASS='honeycomb_block';TIN='waxed_weathered_cut_copper'; PATINA='waxed_oxidized_cut_copper'
SUN='ochre_froglight';LAMP='sea_lantern';PLINTH='stone_bricks';HARD='dark_oak_log'
MAPLE='oak_planks';CORK='stripped_oak_log';WALNUT='spruce_planks';RIM='dark_oak_planks';COP='waxed_cut_copper';ICE='light_blue_stained_glass'
def beamring(s,x,z,r,h,k):
 for t in (-r,r):
  s.beam(x-r,h,z+t,x+r,z+t,k);s.beam(x+t,h,z-r,x+t,z+r,k)
def lantern(s,x,z,base=0,k='spruce',tall=3):
 s.p(x,base+1,z,'chiseled_stone_bricks')
 s.col(x,z,base+2,base+tall,k+'_fence')
 s.p(x,base+tall+1,z,LAMP)
 s.p(x,base+tall+2,z,slab(k))
def travel(s,x,z,y=0,wood='spruce'):
 for i in (-1,1):
  s.stair(x+2*i,y+1,z,wood,1 if i<0 else 3)
 for t in (-1,0,1):
  s.stair(x+t,y+1,z,wood,0)
def dial(s,x,y,z,r=5):
 # Façade clock. Dark cast frame, gold hour studs and hands set at 10:10.
 for a in span(-r,r):
  for b in span(-r,r):
   d=(a*a+b*b)**.5
   if d>r+.34:continue
   m=RIM if d>r-.5 else COP if d>r-1.3 else LIME
   if (a==0 or b==0) and r-2.2<d<=r-1:m=SUN
   if d<r-1.4 and d>r-2.4 and abs(abs(a)-abs(b))<=1:m=WALNUT
   s.p(x+a,y+b,z,m)
 for dx,dy in [(0,0),(-1,1),(-2,1),(1,1),(2,1),(3,2)]:
  if abs(dx)<=r-2:s.p(x+dx,y+dy,z+1,GOLD if not dx else 'polished_deepslate')
def spire(s,x,z,y,r,k=PATINA):
 for b in range(r+1,0,-1):
  s.flat(x-b,z-b,x+b,z+b,y,'dark_prismarine'if b==r+1 else k)
  if b>=2:
   for i in [-b,b]:
    for j in [-b,b]:s.p(x+i,y,z+j,'waxed_exposed_cut_copper')
   s.flat(x-b+1,z-b+1,x+b-1,z+b-1,y,0)
  if b<=r and b<4:
   y+=1;s.flat(x-b,z-b,x+b,z+b,y,k)
  y+=1
 s.col(x,z,y,y+2,'dark_oak_fence');s.p(x,y+1,z,GOLD);s.p(x,y+3,z,'lightning_rod')
def tower(s,x,z,y,h,r=3,k=PATINA,base=ASH):
 s.box(x-r+1,y,z-r+1,x+r-1,h-1,z+r-1,base)
 for q in range(4):
  a=s.sub(x,z,q)
  a.box(-r,y,-r,r,h-5,-r,base)
  a.col(-r,-r,y,h,'spruce_log')
  for j in (y+1,h-8,h-5,h-1):a.beam(-r,j,-r,r,-r,'dark_oak')
  for u in (-r+1,r-1):a.col(u,-r,h-5,h,TRIM)
  a.box(-r+2,h-4,-r,r-2,h-2,-r,'yellow_stained_glass')
  a.p(0,h-3,-r+1,SUN)
  for u in range(-r+1,r,2):
   if h-y>12:a.col(u,-r,y+4,h-10,'glass')
  a.p(0,h-6,-r-1,LAMP)
 spire(s,x,z,h,r,k)
def field(i):
 s=hall(i);tone=Z[i][6]
 floors=[MAPLE,'moss_block','polished_andesite',MAPLE,'stone_bricks','birch_planks','spruce_planks','snow',CREME]
 panels=[CORK,'grass_block','stone_bricks','stripped_oak_log','polished_andesite','stripped_birch_log','stripped_spruce_log','white_concrete','smooth_sandstone']
 axis=[TRIM,'mud_bricks',MAPLE,'smooth_sandstone','polished_andesite',WALNUT,'oak_planks','spruce_planks',ASH][i]
 s.flat(-31,-31,31,31,0,floors[i])
 for x in span(-31,31):
  for z in span(-31,31):
   a,b=sorted([abs(x),abs(z)])
   f=None; v=rng(x,0,z)
   # Inlaid streets with an arrow of warm light at every threshold.
   if a<=4 or b>=27:
    j=abs(b-30) if b>=27 and a>4 else a
    if j==4 or b==27 and a>4:f=RIM if i!=4 else 'deepslate_tiles'
    elif j==3:f=tone+'_terracotta' if (b%7==0 or b>=27) else ('spruce_planks' if i!=6 else LIME)
    elif j==2:f=TRIM if i not in [1,4,7] else 'stone_bricks'
    elif j==0 and 24<=b<=28:f=tone+'_wool'
    else:f=axis if (x+z)%4 else (panels[i] if i not in [1,2,4,7] else axis)
    if (a==3 and b%8==0) or (b==28 and a%8==4):f=LAMP
   elif a>5 and b<26:
    if i==1 and v<6100:f='grass_block'
    elif i in (2,4) and v<1800:f='andesite' if v<1000 else 'cobblestone'
    elif i not in (1,2,4) and x%5==0 and z%5==0:f=panels[i]
    if a==6 or b==25:f=panels[i]
   if isinstance(f,str) and f.endswith('_log'):f=s.timber(f,'x' if (abs(x)>abs(z))^(b==25 and a>5) else 'z')
   if f:s.p(x,0,z,f)
 for q in range(4):
  a=s.sub(0,0,q)
  for d in [-1,1]:
   for h in [1,2]:a.p(d*h,0,-29+h,tone+'_wool')
def walls():
 # One structural skin per shared bay. Open sight lines through ribbed arches.
 for x in (-96,-32,32,96):
  for z in (-64,0,64):
   wall(L(x,z,3 if x<0 else 1),abs(x)==96,False)
 for z in (-96,-32,32,96):
  for x in (-64,0,64):
   wall(L(x,z,0 if z<0 else 2),abs(z)==96,z==96 and x==0)
def wall(s,outer,entry):
 s.box(-32,0,0,32,20,0,CREME)
 for a in [-32,-24,-16,-8,8,16,24,32]:
  s.col(a,0,0,20,HARD)
  for y in (1,5,11,18):s.p(a,y,0,TRIM)
 for y in [0,4,11,18,20]:s.beam(-32,y,0,32,0,'spruce')
 for a in [-28,-20,-12,12,20,28]:
  for h in [5,12]:
   for t in range(-3,4):
    top=h+5-max(abs(t)-1,0)
    s.col(a+t,0,h,top,'glass' if h==12 or outer else 'light_gray_stained_glass')
    if abs(t)in [2,3]:s.p(a+t,h,0,TRIM)
    if h==12 and t==0:s.p(a,h+4,0,'yellow_stained_glass')
    if abs(t)==3:s.col(a+t,0,h,top,LIME)
  for d in (-1,1):s.col(a+3*d,0,1,3,TRIM)
 if not outer or entry:
  r=7 if entry else 6
  for t in span(-r,r):
   top=14-int((abs(t)/r)**2*5)
   s.col(t,0,1,top,0)
   s.p(t,0,top+1,TRIM)
   s.p(t,0,0,LIME if abs(t)>2 else (WALNUT if abs(t)==2 else MAPLE))
  s.box(-5,16,0,5,17,0,'yellow_stained_glass')
 else:
  s.box(-6,5,0,6,17,0,'glass')
  for x in [-6,-3,0,3,6]:s.col(x,0,4,17,'spruce_log')
  s.beam(-6,11,0,6,0,'spruce')
 if outer:
  s.beam(-32,18,-1,32,-1,'spruce')
  for t in range(-32,33,8):
   if t==0 and entry:continue
   s.box(t-1,0,-2,t+1,2,-1,PLINTH)
   s.col(t,-1,2,19,TRIM)
   s.col(t,-2,3,13,'spruce_log')
   s.p(t,14,-2,LAMP);s.p(t,15,-2,slab('spruce'))
  for u in [-1,1]:
   for t in [12,20,28]:
    s.box(t*u-2,4,-1,t*u+2,4,-1,'spruce_planks')
    for a in range(-2,3):s.p(t*u+a,5,-1,'azalea_leaves_flowered'if a%3==0 else 'azalea_leaves')
def inner(i):
 s=hall(i)
 for q in range(4):
  a=s.sub(0,0,q)
  for u in [-24,-16,-8,8,16,24]:
   a.box(u-1,1,-31,u+1,2,-30,ASH)
   a.col(u,-31,2,19,'spruce_log')
   a.col(u,-30,2,17,'stripped_spruce_log')
   for y in [1,5,10,17]:a.p(u,y,-30,TRIM)
   a.p(u,6,-29,LAMP);a.p(u,7,-29,slab('dark_oak'))
   for t in (-1,1):
    for d in (1,2,3):a.col(u+t*d,-30,18-max(4-d,0),18,WALNUT)
  a.beam(-30,18,-30,30,-30,'dark_oak')
  for t in [-28,-20,-12,12,20,28]:
   a.hang(t,-30,17,10);a.p(t,9,-30,GOLD)
   a.box(t-1,3,-31,t+1,3,-31,slab('spruce',True))
   a.p(t,4,-31,'lantern')
  if abs(a.xz(0,-32)[0])!=96 and abs(a.xz(0,-32)[1])!=96 or (i==6 and q==2):
   for x in span(-7,7):
    top=14-int((abs(x)/7)**2*6)
    a.col(x,-31,top,top+1,TRIM)
    a.p(x,top+2,-31,Z[i][6]+'_terracotta')
    if x%3==0:a.p(x,top,-31,LAMP)
   for u in [-7,7]:a.col(u,-31,1,8,'spruce_log')
  a.box(-30,19,-31,30,20,-31,'spruce_planks')
 # Newel piers with layered capitals at the meeting of four vaults.
 for dx in [-30,30]:
  for dz in [-30,30]:
   for y,r,b in [(1,2,PLINTH),(2,2,ASH),(3,1,TRIM),(4,1,HARD),(16,1,TRIM),(17,2,WALNUT),(18,2,RIM)]:s.flat(dx-r,dz-r,dx+r,dz+r,y,b)
   s.box(dx-1,4,dz-1,dx+1,16,dz+1,'spruce_log')
   s.col(dx,dz,1,22,HARD)
def vault(i):
 # Hipped winter-garden canopy. Glazed northlights are separated by copper ribs.
 s=hall(i).sub(0,0,1 if i in (2,4,6,8) else 0)
 col=Z[i][6]+'_stained_glass'
 k=[TIN,PATINA,'dark_prismarine','waxed_exposed_cut_copper','deepslate_tiles','dark_prismarine',TIN,'deepslate_tiles','waxed_weathered_cut_copper'][i]
 for x in span(-32,32):
  for z in span(-32,32):
   u,v=abs(x),abs(z)
   t=max(u,v-12)
   y=20+round(12*math.sqrt(max(0,1-(t/32)**2)))
   prev=20+round(12*math.sqrt(max(0,1-(min(32,t+1)/32)**2)))
   rib=(v%8==0 and u>=v-12)or (u%8==0 and v-12>=u)or u==v-12 or (u<2 and v<21)
   b=('dark_prismarine' if t in [32,31] else k) if rib or t in (29,12,11,3) else (col if t in (28,13) or (abs(z)%8==1 and u>15)else 'glass')
   s.col(x,z,max(prev+1 if t<32 else 20,y-3),y,b)
   if rib and (u+v)%4==0 and t>2:s.p(x,y+1,z,k)
   if rib and (v%8==0 or u%8==0) and t<29 and (u==v-12 or (u%8==0 and v%8==0)):
    s.p(x,prev-1,z,WALNUT);s.p(x,prev-2,z,LAMP)
 # Timber trusses and hanging lanterns, clear of the little roofs.
 for z in (-24,-16,-8,0,8,16,24):
  for x in span(-30,30):
   y=19+round(6*math.cos(abs(x)/31*1.57))
   s.p(x,y,z,s.timber('spruce_log'))
   if x%8==0:
    upper=20+round(12*math.sqrt(1-(max(abs(x),abs(z)-12)/32)**2))
    s.col(x,z,y,upper-2,'dark_oak_fence')
   if x%16==0:
    s.p(x,y-1,z,'chiseled_sandstone');s.hang(x,z,y-2,y-4)
 for z in (-17,17):
  s.box(-3,32,z-3,3,35,z+3,'glass')
  for d in (-3,3):
   for b in (-3,3):s.col(d,z+b,32,35,HARD)
  s.p(0,34,z,LAMP)
  spire(s,0,z,35,3,k)
def cupola():
 s=hall(0)
 # Stepped drum, clerestory band and a double lantern above the blossom canopy.
 for x in span(-32,32):
  for z in span(-32,32):
   r=math.hypot(x,z);u=abs(x);v=abs(z);p=max(u,v)
   if r>=29:
    h=21+min(5,(32-p)*2)
    s.col(x,z,max(20,h-1),h,PATINA if h>21 else 'dark_prismarine')
    if 29<=r<30.45:
     s.col(x,z,h,33,'glass' if (min(u,v)%7 not in (0,1) and abs(u-v)>1) else TRIM)
     for y in (h+1,28,32):s.p(x,y,z,s.timber(HARD,'x' if v>=u else 'z') if y!=28 else COP)
     if min(u,v)%7==0:s.p(x,30,z,LAMP)
    continue
   angle=math.atan2(z,x)
   def ht(d):return 33+round(16*math.sqrt(max(0,1-(d/29)**2)))
   y=ht(r)
   prev=ht(r+1)
   rib=abs(math.sin(angle*8))*r<4.1 or abs(r-24)<.65 or abs(r-14)<.7
   rose=r<9+3*math.cos(8*angle) or 17<r<18+4*math.sin(4*angle)**2
   b=PATINA if rib else ('yellow_stained_glass' if rose else 'glass')
   if (r<7 and r>5.5):b=GOLD
   s.col(x,z,min(y,prev+1),y,b)
   if rib and r>20 and abs(math.sin(angle*8))*r<3:s.p(x,min(y,prev+1)-1,z,s.timber(HARD,'x' if u>=v else 'z'))
   if r<5.6:
    s.col(x,z,y,54,'yellow_stained_glass'if u%4 and v%4 else 'dark_prismarine')
 for q in range(4):
  a=s.sub(0,0,q)
  for side in (-1,1):
   a.col(11*side,-26,12,34,'spruce_log')
   a.box(11*side-1,23,-27,11*side+1,24,-25,TRIM)
   a.col(20*side,-20,12,34,'spruce_log')
  for t in range(-12,13):
   a.col(t,-26,24-math.floor((abs(t)/12)**3*7),24,LIME)
   a.p(t,25,-26,a.timber(HARD))
  a.box(-4,18,-26,4,26,-26,'spruce_planks')
  dial(a,0,22,-25,5)
  for x in [-8,8]:a.hang(x,-26,22,16)
 spire(s,0,0,54,4,TIN)
def structure():
 fill(-99,-2,-99,99,-1,99,'stone')
 fill(-98,-1,-98,98,0,98,PLINTH)
 for i in range(9):field(i)
 walls()
 for i in range(9):inner(i)
 for i in range(1,9):vault(i)
 cupola()
 for x in (-96,-32,32,96):
  for z in (-96,-32,32,96):
   if abs(x)==abs(z)==32:continue
   tower(L(),x,z,0,28 if abs(x)==abs(z)else 25,4 if abs(x)==abs(z)else 3)
if __name__=='__main__':
 structure();check();dump()
 print('?',set(k.split(':')[1]for k,t in pal)-read(WORK/'vanilla.json').keys())

