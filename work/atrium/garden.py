from fabric import *
def branch(s,start,end,b):
 count=max(abs(a-c)for a,c in zip(start,end))
 p=start
 for i in range(count+1):
  xyz=tuple(round(a+(c-a)*i/max(1,count))for a,c in zip(start,end))
  for j in [1,0,2]:
   if xyz[j]!=p[j]or i==0:
    p=tuple(xyz[k] if j==k else p[k]for k in range(3))
    # Follow each step of the limb. Preserve the vertical heart of a trunk at the fork.
    if not i and s.get(*p).endswith('_log'):continue
    s.p(*p,s.timber(b,'xyz'[j]) if i and b.endswith('_log')else b)
def cloud(s,x,y,z,r,h,leaf,noise=0):
 for a in span(-r,r):
  for b in span(-r,r):
   for j in span(-h,h):
    d=(a*a+b*b)/(r+.3)**2+j*j/(h+.18)**2;roll=rng(x+a,y+j,z+b,noise)
    if d<.78+roll/19200:
     s.hollow(x+a,y+j,z+b,leaf if not isinstance(leaf,tuple)else leaf[roll%len(leaf)])
def tree(s,x,z,y=1,kind='birch',H=6,r=3):
 leaves='azalea_leaves_flowered' if kind=='bloom' else kind+'_leaves'
 tr=kind+'_log'if kind not in ('bloom','azalea')else'oak_log'
 if kind=='spruce':
  s.col(x,z,y,y+H-1,tr)
  for j in range(2,H+1):
   a=0 if j==H else min(r,max(1,int((H-j)*r/(H-1))+(j%2)))
   for u in span(-a,a):
    for v in span(-a,a):
     if u*u+v*v<=(a+.17)**2 and (abs(u)+abs(v)<=a or rng(x+u,y+j,z+v)%5):
      s.hollow(x+u,y+j,z+v,leaves)
  return
 s.col(x,z,y,y+H-1,tr)
 for d in range(3):
  q=6.28318*d/3+(rng(x,y,z)%8)/5
  dx=round(math.cos(q)*r*.65);dz=round(math.sin(q)*r*.65)
  yy=y+H-2+(d%2)
  branch(s,(x,y+H-3,z),(x+dx,yy,z+dz),tr)
  cloud(s,x+dx,yy+1,z+dz,max(1,r-1),max(1,r//2),leaves,d*3)
 cloud(s,x,y+H+1,z,r-1,max(1,r//2),leaves)
def pot(s,x,z,idx=303,y=0):
 s.p(x,y+1,z,'chiseled_sandstone');s.d(idx,x,y+2,z)
def flower(s,x,z,y=1,style=0):
 blossoms=['poppy','dandelion','oxeye_daisy','azure_bluet','pink_tulip','white_tulip','blue_orchid','cornflower','lily_of_the_valley','orange_tulip']
 s.hollow(x,y,z,blossoms[rng(x,y,z,style)%len(blossoms)])
def trough(s,x,z,wide=5,y=0):
 s.box(x,y+1,z,x+wide-1,y+1,z,CREME)
 for a in span(x,x+wide-1):
  s.p(a,y+2,z,'azalea_leaves_flowered'if a%3 else'azalea_leaves')
  if a in (x,x+wide-1):s.stair(a,y+1,z,'spruce',1 if a==x else 3,True)
def pond(s,x,z,rx,rz):
 for u in span(-rx,rx):
  for v in span(-rz,rz):
   d=(u/rx)**2+(v/rz)**2
   if d>1.03:continue
   a,b=x+u,z+v
   if d>.76:
    s.p(a,0,b,('mossy_cobblestone','moss_block','mossy_stone_bricks')[rng(a,1,b)%3]);continue
   s.p(a,-1,b,'prismarine_bricks' if (u*7+v)%5 else LAMP);s.p(a,0,b,'water')
def orchard():
 # The chunk base ends at height 60. Low wildflower hills disappear into the tree line.
 rnd=random.Random(14062)
 for x in span(-154,154):
  for z in span(-154,154):
   rad=max(abs(x),abs(z))
   if rad<99:continue
   edge=min(1,(155-rad)/14)
   d=rad-99
   sw=max(0,min(1,d/24))*edge
   ht=math.sin(.071*x-.045*z)*3.5+math.sin(.14*z)*2.4+math.cos(.235*x+.129*z)*1.1+math.sin(.07*z+.11*x)*2.2
   y=round(max(-3,min(13,sw*(4.5+ht)-3*(1-edge))))
   if z>=99 and abs(x)<=max(31,28+(z-110)*.5):y=round(-(1-edge)*3)
   if y>-3:
    if y>-2:fill(x,-2,z,x,y-1,z,'dirt')
    put(x,y,z,'grass_block')
    if rng(x,y,z)<1350 and d>=3:
     if (x+z)%4:put(x,y+1,z,'short_grass')
     else:flower(L(),x,z,y+1)
 for x in range(-149,148,6):
  for z in range(-149,148,6):
   a=x+rnd.randrange(4);b=z+rnd.randrange(4);r=max(abs(a),abs(b))
   if r<107 or (b>=98 and abs(a)<34)or rnd.random()<.21:continue
   y=0
   while y>=-2 and at(a,y,b)!='grass_block':y-=1
   if y==-3 and peek(a,-2,b):
    y=1
    while y<15 and at(a,y,b)!='grass_block':y+=1
   if y>13:continue
   tree(L(),a,b,y+1,rnd.choice(['spruce','spruce','oak','birch','bloom','cherry']),rnd.randrange(6,12),rnd.randrange(3,5))
 for q in range(4):
  s=L(0,0,q)
  s.flat(-100,-103,100,-99,0,'stone_bricks')
  for a in range(-92,93,8):
   if q==2 and abs(a)<28:continue
   s.p(a,0,-101,LAMP);lantern(s,a,-103,0,'spruce',2)
   s.flat(a+2,-103,a+5,-103,0,'grass_block')
   for u in span(2,5):flower(s,a+u,-103)
def front():
 s=L(room='南门花园')
 s.flat(-26,98,26,134,0,ASH)
 for x in span(-25,25):
  for z in span(103,133):
   t=abs(x)
   if t<=6:
    b=TRIM if t==6 else (WALNUT if t==5 else (MAPLE if t in [0,4] else 'birch_planks'))
    if z%6==0 and t==5:b=LAMP
   elif 10<=t<=21 and 107<=z<=129:
    b='water'
    s.p(x,-1,z,'prismarine' if z%5 or t%3 else LAMP)
   else:b='grass_block' if t>22 else PLINTH
   s.p(x,0,z,b)
 for d in [-1,1]:
  for z in [106,113,120,127,132]:
   lantern(s,d*7,z)
   tree(s,d*24,z,1,'cherry'if z%2 else 'bloom',6,3)
  for z in range(107,131,3):
   s.p(d*(12+(z%7)),1,z,'waterlily')
   for u in [8,22]:s.p(d*u,1,z,'azalea_leaves_flowered' if z%2 else 'azalea_leaves')
  s.box(7*d,2,107,7*d,2,131,'spruce_fence')
  s.col(7*d,120,1,3,'spruce_fence')
  tower(s,15*d,99,0,32,4,PATINA,TRIM)
  for a in [6,9]:
   s.box(d*a,1,97,d*a,20,102,'spruce_log')
   s.box(d*a-1,1,101,d*a+1,3,103,'chiseled_sandstone')
   for y in [4,11,18,20]:s.box(d*a-1,y,101,d*a+1,y,103,TRIM)
  for x in [7,8]:
   s.col(d*x,102,5,16,'cyan_wool')
   s.p(d*x,6+x%2,103,'yellow_wool')
  s.hang(d*6,103,17,12)
  s.col(d*6,103,11,11,GOLD)
  s.box(d*4,1,100,d*5,4,100,HARD)
  s.p(d*4,4,101,LAMP)
  s.sign(d*4,2,101,'水野四季馆\n花时漫游\n前往中庭 ↑\n指南针开启导览')
 for u in span(-12,12):
  top=29-abs(u)
  bottom=15-abs(u)**2//11
  s.box(u,bottom,96,u,top,102,CREME)
  s.col(u,102,top-1,top,'spruce_log')
  s.box(u,top+1,94,u,top+1,104,'dark_prismarine')
  s.box(u,top+2,94,u,top+2,104,stairs('waxed_oxidized_cut_copper',1 if u<0 else 3))
  if u%4==0:s.col(u,102,bottom,top,HARD)
  s.p(u,bottom,103,'chiseled_sandstone')
 for y in [15,16,19]:s.beam(-9,y,102,9,102,'dark_oak')
 dial(s,0,21,103,5)
 for u in [-10,10]:s.hang(u,104,19,13)
 for z in range(106,128,8):
  for u in [-20,20]:s.p(u,1,z,'waterlily'if z>106 else'lantern')
 s.spot(0,1,127,0,12,99,'南门钟楼')
def pavilion(s,r,d,h,k='spruce'):
 for x in (-r,r):
  for z in (-d,d):
   s.col(x,z,1,h,'spruce_log')
   s.p(x,1,z,PLINTH);s.p(x,h-1,z,TRIM)
 for t in (-d,d):s.beam(-r-1,h,t,r+1,t,'dark_oak')
 for x in (-r,r):s.beam(x,h,-d-1,x,d+1)
 for j in range(d+2):
  for sign in (-1,1):
   u=(d+1-j)*sign
   s.box(-r-1,h+1+j,u,r+1,h+1+j,u,stairs(k,0 if sign==1 else 2)if u else RIM)
 s.beam(-r,h+2,0,r,0,'spruce')
 for x in (-r+2,r-2):s.hang(x,0,h+1,h-2)
def studio():
 s=hall(9)
 s.box(-76,-2,-76,75,0,86,'dirt')
 s.flat(-76,-76,75,86,0,'grass_block')
 # Border marks every 16 blocks. The working rectangle is entirely free above its flat surface.
 for q in range(4):
  a=s.sub(0 if q in (0,3) else -1,0 if q<2 else -1,q)
  a.flat(-67,-69,66,-65,0,'smooth_sandstone')
  a.box(-65,0,-65,65,0,-65,RIM)
  for u in range(-64,65,16):
   a.p(u,0,-65,LAMP);a.p(u,0,-66,GOLD)
   if q==2 and abs(u)<32:continue
   lantern(a,u,-70,0,'spruce',2)
   for t in range(2,15):
    if u+t<65 and (q!=2 or abs(u+t)>31):a.p(u+t,1,-70,'azalea_leaves' if t%3 else 'azalea_leaves_flowered')
   if u!=64 and (q!=2 or abs(u+6)>34):tree(a,u+6,-74,1,'birch' if u%32 else 'cherry',6,3)
  for u in range(-62,61,4):
   if q!=2 or abs(u)>31:a.p(u,1,-69,slab('spruce'))
 s.flat(-29,65,29,82,0,'oak_planks')
 for x in [-29,-10,10,29]:s.flat(x,65,x,82,0,WALNUT)
 for x in range(-28,29,4):s.p(x,0,66,LAMP)
 for x in (-20,0,20):
  a=s.sub(x,75,2)
  pavilion(a,8,4,6,'dark_prismarine'if not x else 'spruce')
  a.flat(-7,-4,7,4,0,'birch_planks')
  a.beam(-7,5,-3,7,-3)
  if x==0:
   a.box(-4,1,-3,4,4,-3,WALNUT)
   a.labelpoint(0,2,-3,'筑梦庭院\n点击这里\n返回参观处',kind='back')
   a.labelpoint(3,2,-3,'建筑材料\n与互动用品\n点击领取',kind='kit')
   a.labelpoint(-3,2,-3,'四季馆手册\n音乐与导航\n点击打开')
   a.sign(0,4,-2,'北侧留白\n128 × 128\n边灯间距 16 格')
   a.hang(0,0,6,4)
   for t in [-5,5]:
    a.d(294,t,1,-2)
    a.d(33,t,1,1)

   for u,items in [(-3,['compass','mzc:rotator','stick','shears','clock','noteblock','oak_leaves','carrot','oak_sign','bed']), (3,['mzc:book_and_quill_3','mzc:bread_6','mzc:milk_bucket_4a','mzc:honey_bottle_0','mzc:item_frame_0','mzc:bed_2','mzc:oak_sign_1','mzc:rabbit_hide_1','mzc:torch_1','mzc:poppy_0'])]:
    a.p(u,1,1,B('chest',**{'minecraft:cardinal_direction':'north'}))
    fixtures.append([*a.xyz(u,1,1),items])
  elif x<0:
   a.box(-7,1,-3,7,4,-3,CREME)
   a.box(-6,1,-2,-3,1,-2,MAPLE)
   a.box(3,1,-2,6,1,-2,MAPLE)
   for t in (-6,-4,4,6):a.p(t,1,-2,'stripped_oak_log')
   a.sign(0,5,-2,'试装墙\n挂画 · 窗帘\n点墙面放置')
   for t in (-7,7):a.col(t,-3,1,5,'spruce_log')
  else:
   a.flat(-7,-3,7,3,5,'oak_planks')
   for t in [-2,0,2]:
    a.beam(-7,4,t,7,t)
   a.sign(0,4,3,'吊挂试装架\n点横梁底面')
   a.box(-4,1,-4,4,1,-4,'spruce_planks')
 s.spot(0,1,67,0,2,49,'筑梦庭院')
if __name__=='__main__':
 from cast import vanilla_check
 structure();orchard();front();studio();check()
 print(set(n.split(':')[1]for n,t in pal if n.startswith('minecraft:'))-read(WORK/'vanilla.json').keys());vanilla_check()

