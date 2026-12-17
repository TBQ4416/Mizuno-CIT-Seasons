from rooms import *

def blossom(s):
 # Low octagonal basin with bands of glazed ceramic, brass, and submerged light.
 for x in span(-16,16):
  for z in span(-16,16):
   r=math.hypot(x,z);th=math.atan2(x,z)
   p=max(abs(x),abs(z),(abs(x)+abs(z))*.72)
   if r<16.5:
    b=MAPLE
    if r<14.5:b='birch_planks' if abs(x+z)%6 else s.timber('stripped_birch_log','x' if abs(x)>=abs(z) else 'z')
    if (r<12.1+1.8*math.cos(8*th)):b=CREME
    if abs(r-10.8-.95*math.cos(8*th))<.52:b='pink_terracotta'
    if abs(r-14.5)<.46 or abs(r-16.15)<.45:b=RIM
    if abs(r-15.3)<.74 and (x+z)%3==0:b=GOLD
    if r<15 and r>10 and abs(math.sin(4*th))<.125:b=LAMP if r>12 else TIN
    if abs(r-8)<.45:b='waxed_exposed_cut_copper'
    s.p(x,0,z,b)
   if p<=6.1:
    s.p(x,0,z,LAMP if (x-z)%5==0 else 'prismarine_bricks')
    s.p(x,1,z,'water'if p<5.3 else('chiseled_quartz_block' if abs(x)==abs(z) else slab('smooth_sandstone')))
    if p>=5.2:s.p(x,1,z,'smooth_sandstone')
    if p<2.7:s.p(x,1,z,'moss_block')
 for q in range(4):
  a=s.sub(0,0,q)
  a.p(-3,2,-2,'waterlily')
  a.p(-1,2,-5,'waterlily')
  a.d(994,-4,2,-1)
  a.row([32,33,32],-1,1,-7,1,2)
  a.p(-4,2,-4,TRIM);a.d([132,134,136,142][q],-4,3,-4)
  a.p(0,1,-5,'chiseled_quartz_block');a.p(0,2,-5,LAMP)
 # A bent, branching cherry with airy gaps over the promenade.
 r=random.Random(276)
 for dx,dz in [(0,0),(1,0),(0,1),(-1,0),(0,-1)]:
  branch(s,(dx,2,dz),(1+dx,8,dz),HARD)
  branch(s,(1+dx,8,dz),(-1+dx,13,dz-1),'cherry_log')
  if dx or dz:branch(s,(dx*2,2,dz*2),(dx,5,dz),HARD)
 tops=[]
 for i in range(14):
  alpha=i*math.tau/14+.15
  ht=11+i%4*2
  R=9 if i%2 else 5
  x=round(math.cos(alpha)*R);z=round(math.sin(alpha)*R)
  a=round(x*.62);c=round(z*.62)
  branch(s,(0,ht-5,0),(a,ht-2,c),'cherry_log')
  branch(s,(a,ht-2,c),(x,ht,z),'cherry_log')
  branch(s,(a,ht-2,c),(a+round(2*math.sin(alpha)),ht+1,c-round(2*math.cos(alpha))),'cherry_log')
  tops.append((x,ht,z))
  if i%2:
   s.hang(x,z,ht-1,ht-5,'iron_chain');s.p(x,ht-4,z,SUN)
   s.p(x,ht-3,z,'dark_oak_fence')
 for x,h,z in tops+[(-2,18,0),(0,17,2),(2,17,-2)]:
  cloud(s,x,h+1,z,4,2,('cherry_leaves',)*7+('azalea_leaves_flowered',),h+2)
  cloud(s,x+1,h+3,z,2,1,'cherry_leaves',h)
  for k in range(4):
   a=x+r.randint(-3,3);b=z+r.randint(-3,3)
   if s.get(a,h,b)!='cherry_leaves':continue
   for j in range(r.randrange(1,4)):s.hollow(a,h-1-j,b,'cherry_leaves')
 # Candle chandeliers hung from the cupola
 for j in range(16):
  a=j*math.tau/16;x=round(15*math.cos(a));z=round(15*math.sin(a))
  base=18 if j%2 else 22
  s.col(x,z,base+1,45,'iron_chain')
  s.p(x,base+2,z,GOLD);s.p(x,base+1,z,SUN);s.p(x,base,z,HANG)
  for dx,dz in [(1,0),(0,1),(-1,0),(0,-1)]:
   s.p(x+dx,base+1,z+dz,'dark_oak_fence')
   s.p(x+dx,base+2,z+dz,'lantern')
def balcony(s):
 # Raised continuous square promenade and two real stairways clear of street level.
 for q in range(4):
  a=s.sub(0,0,q)
  a.flat(-24,-24,24,-19,11,MAPLE)
  for t in (-24,-19):
   a.beam(-24,10,t,24,t,'dark_oak')
   a.beam(-24,11,t,24,t,'spruce')
   a.box(-19,12,t,19,12,t,'dark_oak_fence')
   for x in (-16,-11,-6,0,6,11,16):
    if t==-19 and q in (1,3) and x==0:continue
    a.p(x,12,t,'chiseled_sandstone');a.p(x,13,t,'lantern')
  a.box(-24,12,-24,-20,12,-24,'dark_oak_fence')
  a.box(20,12,-24,24,12,-24,'dark_oak_fence')
  for x in [-19,-11,11,19]:
   a.box(x-1,1,-22,x+1,2,-20,ASH)
   a.col(x,-21,1,10,'spruce_log');a.col(x,-22,3,10,'stripped_oak_log')
   a.p(x,3,-21,TRIM);a.p(x,9,-21,TRIM)
   for dx in [-1,1]:
    a.stair(x+dx,9,-21,'spruce',1 if dx<0 else 3,True)
    a.box(x+dx,10,-23,x+dx,10,-19,WALNUT)
  for x in [-15,-8,0,8,15]:
   a.p(x,11,-21,LAMP)
   a.hang(x,-21,10,7)
  for x in (-17,-14,14,17):
   a.d(315,x,12,-23)
  for d in (-1,1):
   a.beam(d*24,17,-24,d*24,-21)
 for t in (-1,1):
  a=s.sub(0,0,1 if t==1 else 3)
  a.box(-1,12,-19,1,12,-19,0)
  a.box(-1,11,-19,1,11,-19,0)
  for j in range(11):
   z=-9-j
   for x in [-1,0,1]:
    if j:a.col(x,z,1,j,'spruce_planks')
    a.stair(x,j+1,z,'oak',0)
   for x in [-2,2]:
    a.col(x,z,1,j+1,'dark_oak_planks')
    a.p(x,j+2,z,'spruce_fence')
    if j%5==0:a.p(x,j+3,z,'lantern')
  a.spot(0,12,-23,0,9,0,'穹顶观景台')
def centre():
 s=hall(0)
 balcony(s);blossom(s)
 # Check-in and four deliberately different small islands.
 for q in range(4):
  a=s.sub(-14,-14,q)
  if q==1:a=s.sub(14,-14,1)
  if q==2:a=s.sub(14,14,2)
  if q==3:a=s.sub(-14,14,3)
  a.room=['花时书报亭','小茶桌','礼宾处','绿植角'][q]
  for edge in (-3,3):
   a.beam(edge,0,-2,edge,2,'stripped_oak')
   a.beam(-3,0,edge,3,edge,'stripped_oak')
  rug(a,0,0,2,2,['red','green','pink','cyan'][q],'white')
  for side in [-3,3]:
   a.col(side,-3,1,5,'oak_log');a.col(side,3,1,5,'oak_log')
   a.hang(side,-2,4,3)
   a.beam(side,5,-3,side,3,'dark_oak')
  for z in [-3,0,3]:a.beam(-3,5,z,3,z)
  for xx in [-3,-1,1,3]:a.box(xx,6,-3,xx,6,3,'azalea_leaves_flowered')
  a.p(0,5,0,LAMP)
  if q==0:
   desk(a,-2,1,[614,628,626,638,615],'spruce',style='open')
   a.row([961,962,963],-1,1,-2)
   a.row([610,611,608],-1,2,-2)
  elif q==1:
   desk(a,-1,0,[518,516,519],'spruce',style='open')
   a.row([33,32,33],-1,1,2)
   a.row([33,32,33],-1,1,-2,1,2)
  elif q==2:
   desk(a,-2,1,[130,627,637,629,303],'dark_oak')
   a.row([33,33],-1,1,-1,2)
   a.labelpoint(0,2,-3,'花时漫游\n点击导览')
   a.p(0,1,-3,'bookshelf')
  else:
   a.d(298,0,1,0)
   desk(a,-2,-2,[315,317,287,292,326],'birch')
   a.row([258,282,246],-2,1,2,2)
 # Raised concierge lecterns next to the spawn path.
 for q,kind,name in [(0,'guide','展区导览'),(1,'music','音乐音量'),(2,'studio','自由建造'),(3,'search','展品查询')]:
  a=s.sub(-5,14,0) if q==0 else s.sub(5,14,0)if q==1 else s.sub(-9,6,0)if q==2 else s.sub(9,6,0)
  a.box(-1,1,0,1,1,0,'spruce_planks')
  a.labelpoint(0,2,0,'水野四季馆\n'+name+'\n点击使用',kind=kind)
  a.p(-1,2,0,LAMP);a.p(1,2,0,LAMP)
  a.p(-1,3,0,slab('spruce'));a.p(1,3,0,slab('spruce'))
  a.p(0,3,0,'spruce_planks');a.p(0,4,0,'lantern')
 s.spot(0,1,18,0,7,0,'花时中庭')
 s.spot(0,12,22,0,12,0,'樱树环廊')
def signage():
 # Compass roses at every hall crossing point to the actual neighbouring hall.
 for i in range(9):
  s=hall(i)
  for q in range(4):
   a=s.sub(0,0,q)
   x,z=a.xz(0,-Z[3][0])
   if max(abs(x),abs(z))>Z[3][0]:
    if i!=6 or q!=2:continue
    j=None;dest='南门花园'
   else:j=zone(x,z);dest=Z[j][2]
   side=-1
   a.col(-6,-28,1,4,HARD);a.p(-6,5,-28,LAMP);a.p(-6,6,-28,slab('spruce'))
   a.sign(-6,3,-27,'前方 ↑\n'+dest+'\n— '+Z[i][3]+' —',wood='darkoak',glow=True)
   a.p(-5,1,-28,TRIM);a.d(303,-5,2,-28)
   # Brass guide panels on the opposite side face back into this hall.
   a.col(6,-28,1,3,HARD);a.p(6,4,-28,TRIM);a.p(6,5,-28,'lantern')
   a.labelpoint(6,2,-28,Z[i][2]+'\n点击导览\n音乐 · 建造')
   a.sign(6,3,-29,Z[i][2]+'\n欢迎参观',2,wood='darkoak',glow=True)
  if i: s.spot(0,1,18,0,3,0,Z[i][2])

