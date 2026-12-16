from rooms import *
def study():
 i=5;s=hall(i)
 hall_signs(i,[817,822,823,825])
 a=house(i,'星尘图书室',-15,-15,0,9,8,8,'long','dark_oak','dark_prismarine',CREME,'glass',ASH,MAPLE,2,822,(67,68))
 for f in (a.left,a.right):
  f.box(-6,1,0,6,5,0,'bookshelf')
  for u in (-6,-3,0,3,6):
   f.col(u,0,1,5,'dark_oak_log');f.p(u,4,1,LAMP)
  f.beam(-6,6,0,6,0,'dark_oak')
 a.back.row([115,116,117],-4,4,0,4)
 a.row([961,962,963,961,962,963,961,962,963],-4,1,-6)
 a.row([610,611,612,613,609,604,605,608,614],-4,2,-6)
 for u in (-1,1):
  a.d(144,6*u,2,-6);a.p(6*u,1,-6,WALNUT)
  desk(a,4*u-1,-2,[606,607,608]if u==-1 else [609,615,616],'spruce',style='open')
  desk(a,4*u-1,2,[617,618,619]if u==-1 else [625,626,627],'spruce',style='open')
  for z in [-1,3]:a.d(33,4*u,1,z)
 rug(a,0,0,1,6,'red')
 a.d(125,3,3,9);a.d(122,-1,5,-2)
 a.beam(-1,6,-2,1,-2,'spruce');a.beam(1,6,-2,1,0,'spruce')
 # Stationery counter and cartographer's desk.
 b=house(i,'航图与信笺',16,-15,1,8,8,8,'hip','spruce','dark_prismarine',ASH,'light_blue_stained_glass',LIME,'birch_planks',1,823,(71,72))
 b.back.row([644,641,640,642,643],-4,4,0,2)
 desk(b,-5,-6,[618,619,620,621,622,623,624,625,626,627,636],'dark_oak')
 b.left.row([645,116,695],-4,4,0,4)
 desk(b.left,-4,0,[630,631,632,633,634,635,636,637,639],'oak')
 b.right.row([42,807,808],-4,3,0,4)
 # Both sign frames need a solid wall behind them.
 for z in [-4,0,4]:b.right.p(z,3,-1,'oak_planks')
 desk(b,-4,-1,[638,0,626,628,630,629,631,0,639],'spruce',style='open')
 b.sign(-1,1,0,'点一下\n打字并回车')
 for t in [-1,1]:b.d(33,t*3,1,1)
 desk(b,2,4,[637,624,154],'spruce',style='open')
 b.d(151,2,3,9)
 b.d(316,-6,1,6)
 # Herbal workshop with an apothecary's scale, glassware and drying herbs.
 c=house(i,'月桂药房',-15,15,3,8,7,8,'gable','dark_oak','deepslate_tile','mud_bricks','purple_stained_glass',PLINTH,WALNUT,2,825,(53,54))
 desk(c,-6,-5,[590,591,592,593,594,595,596,597,598,599,600,601,602],'dark_oak',style='stone')
 c.back.row([110,112,500,499,109],-4,4,0,2)
 c.left.row([695,696,697,698],-3,4,0,2)
 c.right.row([660,657,658],-3,3,0,3)
 desk(c.left,-4,0,[541,543,549,494,510,283,601,603,154],'spruce')
 desk(c,-4,1,[593,494,600],'spruce',style='open')
 desk(c,2,1,[197,602,601],'dark_oak',style='open')
 c.d(155,3,3,8)
 c.d(214,-5,3,6,2);c.d(192,5,3,6,2)
 c.d(191,6,1,4)
 rug(c,0,1,1,4,'purple','light_gray')
 # Stargazers' pavilion: a brass armillary over the projection table.
 d=house(i,'星轨观象台',16,16,2,8,7,9,'glass','spruce','waxed_weathered_cut_copper',ASH,'blue_stained_glass',TRIM,'spruce_planks',2,817,(71,72))
 for x in (-6,-3,0,3,6):
  d.back.box(x,2,-1,x,6,-1,'blue_stained_glass')
 for q in range(4):
  u=d.sub(0,0,q)
  for x in [-2,2]:u.p(x,1,-2,'chiseled_sandstone')
  u.d(32,0,1,-3,2)
 for dx in [-1,0,1]:
  for dz in [-1,0,1]:
   d.p(dx,1,dz,'dark_prismarine')
 d.d(639,0,2,0)
 d.d(637,-1,2,0);d.d(618,1,2,0)
 for ang in range(0,360,5):
  x=round(3*math.cos(math.radians(ang)));z=round(3*math.sin(math.radians(ang)))
  d.p(x,6+round(x*.39),z,'waxed_exposed_cut_copper')
 d.col(0,0,7,8,'iron_chain');d.p(0,6,0,LAMP);d.p(0,5,0,GOLD)
 d.left.row([656,659,661],-3,3,0,3);d.right.row([662,658,660],-3,3,0,3)
 desk(d,-4,-5,[638,636,617,0,601,0,603,633,154],style='open')
 # A lantern pavilion for reading outdoors
 for q in range(4):
  u=s.sub(0,0,q)
  u.p(-2,1,-2,LIME);u.d(146,-2,2,-2)
  u.d(33,0,1,-2,2);u.beam(-1,0,-2,1,-2)
 s.p(0,1,0,'enchanting_table')
def lodging():
 i=6;s=hall(i)
 hall_signs(i,[821,829])
 titles=['晨橡','松影','小熊','铁艺','风铃','夜航']
 for side in (0,1):
  f=house(i,'西翼客舍'if not side else'东翼客舍',-16 if not side else 16,0,3 if not side else 1,21,9,8,'long','spruce'if not side else 'dark_oak','brick'if not side else 'dark_prismarine',CREME if not side else ASH,'glass',TRIM,MAPLE if not side else 'birch_planks',2,821+side*25)
  for x in [-7,7]:
   f.box(x,1,-8,x,7,8,CREME)
   f.col(x,8,1,7,HARD);f.beam(x,7,-8,x,8)
  for j,u in enumerate([-14,0,14]):
   idx=3*side+j
   w=['oak','spruce','birch','jungle','acacia','dark_oak'][idx]
   g=f.sub(u,0,0,titles[idx]+'房')
   front=g.sub(0,10)
   g.beam(-6,7,-7,6,-7,w)
   g.beam(-5,7,-7,-5,7,w);g.beam(5,7,-7,5,7,w)
   if u:
    g.box(-1,1,9,1,4,9,0)
    g.col(-2,9,1,6,HARD);g.col(2,9,1,6,HARD)
    g.beam(-5,5,9,5,9,w)
    g.sign(0,5,10,titles[idx]+'房',wood='darkoak',glow=True)
    gable(g.sub(0,8),5,2,8,'dark_prismarine'if not side else 'spruce',LIME,'glass',w)
   else:g.sign(0,6,10,titles[idx]+'房')
   front.d([125,127,129,131,139,143][idx],2 if u else 3,3,0)
   for v in [-5,5]:
    g.col(v,9,1,6,w+'_log')
    g.hang(v,4,6,4)
   # Every bed has space for a complete mattress on two adjacent cells.
   g.d(idx+1,0,1,-5)
   desk(g,-2,-6,[[124,126,128,130,132,134][idx]],w)
   desk(g,2,-6,[[46,47,48,49,46,47][idx]],w)
   b=g.sub(0,-8)
   b.box(-6,1,-1,6,6,-1,CREME)
   b.box(-1,2,-1,1,4,-1,'glass')
   b.col(-2,-1,1,6,w+'_log');b.col(2,-1,1,6,w+'_log')
   if side==0:
    b.d([10,15,20][j],0,3,0)
    b.d([9,14,19][j],-3,3,0)
    b.d([11,16,21][j],3,3,0)
   else:
    b.row([38,39,40]if j==0 else [41,37,31] if j==1 else [39,38,40],-1,3,0)
   b.row([88+idx,94+idx,100+idx],-6,1,0)
   b.p(-5,2,0,slab(w))
   b.d([82,83,84,85,86,87][idx],5,3,0)
   b.d([42,43,44,45,42,43][idx],0,5,0)
   # Original single-leg and trestle furniture displayed as a complete writing desk.
   a=g.sub(-6,0,3)
   a.d([7,12,17,22,24,26][idx],-1,1,0)
   a.d([8,13,18,23,25,27][idx],1,1,0)
   a.box(-1,2,0,1,2,0,slab(w))
   a.row([116,645],-1,4,0,2)
   g.d(33,-3,1,1,3)
   a=g.sub(6,0,1)
   desk(a,-2,0,[81,578,202,203,577],w)
   a.d([115,116,117,106,107,108][idx],0,4,0)
   g.d([297,294,295,296,299,315][idx],4,1,6)
   g.d([199,200,198,199,200,198][idx],-4,1,5)
   rug(g,0,-1,2,4,['lime','red','pink','cyan','light_blue','purple'][idx],'white')
   g.sign(-2 if u else -3,2,10,'手持床点床架\n潜行用剪刀取床')
   treasures(g,4,1,3,2,['bed','shears','clock','mzc:rotator'])
   g.spot(0,1,4,0,2,-6,titles[idx]+'房')
 # Salvaged furniture and lamp lane by the gates
 for n,d in enumerate([-1,1]):
  a=s.sub(15*d,25,2,'灯具橱窗')
  a.box(-7,1,-1,7,5,-1,CREME)
  a.beam(-7,5,-1,7,-1,'dark_oak')
  for k in [-7,7]:a.col(k,-1,1,5,'spruce_log')
  a.row([50]*13,-6,5,0)
  a.row(([125,127,129,131,133,135,137]if not n else[139,141,143,145,147,149,151]),-6,3,0,2)
  desk(a,-6,0,[123,124,126,128,130,132,134]if not n else[136,138,140,142,144,146,150],'spruce',step=2)
  a.d(148,7,1,1)
  a=s.sub(15*d,-25,0,'旅舍候客厅')
  desk(a,-5,0,[602,303,136,516,146,638],'spruce',step=2)
  a.row([32,33,32],-4,1,2,4)
  a.row([28,29,30],-1,1,-2)
  a.box(-1,2,-2,1,2,-2,slab('dark_oak'))
 for d in (-1,1):
  for z in [-20,-8,8,20]:
   s.p(d*4,1,z,LIME);s.d(142,d*4,2,z)
 s.spot(0,1,22,0,3,-14,'旅舍长街')
if __name__=='__main__':
 structure();study();lodging();check()

