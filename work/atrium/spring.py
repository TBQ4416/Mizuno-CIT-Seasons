from rooms import *
def bloom():
 i=1;s=hall(i)
 hall_signs(i,[818,827,833])
 # Conservatory. Three kinds of mounting on one potting bench.
 a=house(i,'晨露花房',-15,-16,0,9,7,8,'glass','oak','waxed_oxidized_cut_copper',LIME,'glass',ASH,'birch_planks',2,827,(59,60),(266,268))
 desk(a,-5,-5,[243,0,246,0,249,0,252,0,255,0,258],'birch')
 for t in range(6):
  x=t*2-5
  a.d(245+t*3,x,3,-6)
  a.d(244+t*3,x,6,-5)
 a.beam(-7,7,-5,7,-5)
 for side in (-1,1):
  f=a.left if side<0 else a.right
  desk(f,-3,0,[261,0,262,0,263,0,264] if side<0 else [281,0,282,0,283,0,290],'oak',style='open')
  boards(f,[106,107,108]if side<0 else [695,696,697],-3,4,0,3)
  desk(a,side*4-1,2,[287,289,288]if side<0 else [291,292,293],'spruce',style='crate')
 a.d(284,-6,1,4);a.d(285,5,1,4);a.d(286,3,1,5)
 a.d(135,3,3,8);a.d(809,-4,1,9)
 rug(a,0,0,2,4,'lime','white')
 # Colour-graded tulip shop. Low bench, wall planters and potting supplies.
 b=house(i,'郁金香苗圃',15,-16,1,8,7,7,'long','birch','brick',CREME,'pink_stained_glass',LIME,MAPLE,2,852,(61,62),(274,276))
 b.beam(-7,3,-7,7,-7,'birch')
 desk(b,-4,-5,[265,267,269,271,273,275,277,279],'birch')
 b.row(range(266,281,2),-4,3,-6)
 desk(b.left,-3,0,[563,564,565,566,567,568,569],style='open')
 b.right.row([305,308,311,314,328,332,333],-3,4,0)
 desk(b,-4,1,[570,290,321],'spruce',style='crate')
 desk(b,2,1,[317,318,319],'spruce',style='stone')
 b.d(571,-6,1,4);b.d(572,6,1,4)
 for t in range(-5,6):
  b.d([229,233,235][t%3],t,6,9)
 b.d(133,3,3,8)
 # Outdoor botany classroom under a vine pergola.
 t=s.sub(-15,15,3,'树荫盆景台')
 pavilion(t,9,7,7,'dark_prismarine')
 t.flat(-9,-7,9,7,0,'mud_bricks')
 for z in [-6,0,6]:t.beam(-9,6,z,9,z)
 for x in [-8,8]:t.beam(x,6,-6,x,6)
 for j,k in enumerate([304,307,310,313,327,331]):t.d(k,-7+3*j,5,-6)
 desk(t,-7,-6,[303,0,0,306,0,0,309,0,0,312,0,0,326,0,0,330],'oak',style='open')
 t.d(298,-5,1,-2);t.d(294,-8,1,1);t.d(295,-5,1,2);t.d(296,-8,1,4);t.d(297,-5,1,5)
 for j,k in enumerate([299,300,301,302]):t.d(k,7,1,-3+2*j,1)
 desk(t,2,0,[315,316,320],style='crate')
 desk(t,-2,4,[322,323,324,325],style='open')
 t.beam(-9,6,7,9,7)
 for j,k in enumerate([334,335,336,337,338,339]):t.d(k,-8+j*3,5,7)
 t.p(-9,4,8,'spruce_planks');t.sign(-9,4,9,'雨后苔球\n盆景与垂叶')
 # Botanical walk with an inset lily pond. Natural clearances around large fronds.
 u=s.sub(14,15,0,'睡莲与蕨径')
 pond(u,0,1,7,5)
 for j,k in enumerate([993,994,995]):u.d(k,(-3,0,3)[j],1,1+j%2,2)
 for j,k in enumerate([349,350,351,352]):u.d(k,-7+j*4,1,-7)
 for j,k in enumerate([344,345,346,347,348]):u.d(k,-7+j*3,1,8)
 for j,k in enumerate([974,975,976,977,978,979,980,981,982]):
  u.d(k,8+j%2,1,-7+j*2,1)
 for j,k in enumerate([991,992,1005,1006]):u.d(k,-8,1,-4+j*3,3)
 u.d(329,4,1,-3);u.row([983,984,985,986,967,973,988],-3,0,-4,allow=True)
 u.box(10,1,-8,10,4,8,ASH)
 v=u.sub(9,0,1)
 boards(v,[353,354,355,356,340,341,342,343],-7,4,0,2)
 u.beam(6,5,-8,6,8)
 for z in [-8,-4,4,8]:u.col(6,z,1,5,'spruce_fence')
 u.d(357,6,4,-6);u.d(358,6,4,6)
 u.spot(0,1,6,0,1,0,'睡莲池')
 # Courtyard centerpiece: low, fragrant tree ring. Branches leave four clear walks.
 for q in range(4):
  f=s.sub(0,0,q)
  f.flat(-2,-3,2,-2,0,'moss_block')
  for x in [-2,-1,0,1]:flower(f,x,-3)
  f.p(-3,0,-3,LIME);f.p(-3,1,-3,'lantern')
 tree(s,0,0,1,'cherry',7,4)
 for q in range(4):
  v=s.sub(0,0,q)
  for side in (-1,1):
   v.d(32,side*4,1,-1,1 if side==1 else -1)
def port():
 i=2;s=hall(i)
 hall_signs(i,[814,819,824])
 # Tidal channel, quay, covered drawbridge and light station
 s.box(-25,0,-24,-6,0,24,'water')
 for x in range(-25,-5):
  for z in range(-24,25):
   s.p(x,-1,z,('prismarine_bricks','prismarine','clay','prismarine','light_blue_terracotta')[rng(x,0,z)%5]if(x-z)%11 else LAMP)
 for x in (-26,-5):
  s.box(x,0,-24,x,0,24,'stripped_spruce_log')
  for z in range(-24,25,6):s.col(x,z,0,1,'spruce_log');s.p(x,2,z,'lantern')
 for x in (-21,-14,-8):
  s.box(x,0,-3,x,0,3,'spruce_log')
 for z in range(-2,3):
  s.beam(-26,0,z,-5,z,'oak')
  if abs(z)==2:
   for x in [-24,-20,-16,-12,-8]:
    s.p(x,1,z,HARD);s.p(x,2,z,'lantern')
   s.box(-24,1,z,-7,1,z,'spruce_fence')
 # Break the guardrails at the two gangway landings. The quay now connects
 # the lighthouse and the front of the observation window without swimming.
 s.box(-19,1,-2,-17,2,-2,0)
 s.flat(-15,2,-13,9,0,'oak_planks');s.box(-15,1,2,-13,2,2,0)
 s.flat(-15,21,-13,25,0,'spruce_planks')
 for x in (-16,-12):
  for z in (4,8,22,24):
   s.col(x,z,0,1,'spruce_log');s.p(x,2,z,'lantern')
  s.box(x,1,5,x,1,7,'spruce_fence')
 # Lighthouse on a raised stone pier.
 for x in span(-25,-8):
  for z in span(-23,-7):
   if math.hypot(x+17,z+15)<=8:
    s.p(x,0,z,'stone_bricks')
 s.flat(-20,-15,-16,-2,0,'spruce_planks')
 s.flat(-17,-17,-4,-13,0,'oak_planks')
 t=s.sub(-17,-15,0,'晴潮灯塔')
 for x in range(-5,6):
  for z in range(-5,6):
   r=math.hypot(x,z)
   if r>5:continue
   for y in span(1,17):
    if 3.6<=r<=5 and y<14:t.p(x,y,z,'red_terracotta' if y in [4,5,10,11] else ASH)
    if y in [13,14]:t.p(x,y,z,RIM if y==13 else 'spruce_planks')
    if y==14 and r>4:t.p(x,15,z,'spruce_fence')
    if 2.3<r<3.5 and y>14:t.p(x,y,z,'yellow_stained_glass')
 for q in range(4):
  f=t.sub(0,0,q)
  f.box(-1,1,4,1,3,5,0);f.p(0,4,5,LAMP)
  f.col(0,5,7,9,'glass');f.col(0,4,7,9,0)
 t.box(-1,15,-1,1,18,1,SUN);spire(t,0,0,18,4,'dark_prismarine')
 t.box(-1,1,-1,1,2,1,MAPLE)
 t.spot(0,1,6,0,4,1,'晴潮灯塔')
 for j,k in enumerate([204,205,194,193]):t.d(k,-1+(j%2)*2,3,-1+(j//2)*2)
 for q in range(4):
  f=t.sub(0,0,q)
  f.p(2,2,2,LAMP);f.d(32,0,1,2,2)
 # Shallow reef interpreted as a glass-fronted tide tank.
 v=s.sub(-11,15,1,'潮池观察窗')
 v.box(-7,0,-6,7,0,6,MAPLE)
 v.box(-6,1,-2,6,4,0,'cyan_terracotta')
 v.box(-6,1,0,6,1,0,'gravel')
 v.box(-6,2,0,6,4,0,0)
 for j,k in enumerate([989,990,1001,1002,1003,1007,1008]):v.d(k,-6+j*2,2,0)
 v.box(-7,1,0,-7,5,1,'stripped_spruce_log');v.box(7,1,0,7,5,1,'stripped_spruce_log')
 v.box(-7,5,0,7,5,1,'spruce_planks')
 for x in [-6,-3,0,3,6]:v.p(x,5,0,LAMP)
 v.box(-6,1,1,6,1,1,'stripped_oak_log')
 v.tile(-6,2,1,6,4,1,1032)
 v.sign(0,1,2,'潮池观察窗\n海草与海带')
 v.spot(0,1,5,0,3,0,'潮池观察窗')
 # Sailboat with a linen gaff sail and floats.
 for a,b in [(-22,14),(-11,-6)]:
  u=s.sub(a,b)
  for z in span(-4,4):
   w=1 if abs(z)<=3 else 0
   u.box(-w,1,z,w,1,z,WALNUT)
   for side in (-w,w):u.stair(side,2,z,'oak',1 if side>0 else 3)
  u.col(0,0,2,10,HARD)
  for z in [1,2,3]:
   u.col(0,z,4,11-z*2,'white_wool' if z!=2 else 'light_blue_wool')
   u.col(0,-z,4,8-z,'white_wool')
  u.box(0,10,1,0,10,2,'red_wool')
 # Fish and butcher counters
 a=house(i,'海风鲜铺',16,-15,1,9,8,8,'long','spruce','dark_prismarine',LIME,'light_blue_stained_glass',ASH,MAPLE,3,819,(55,56))
 a.beam(-8,6,-5,8,-5)
 for u,k in enumerate([418,419,428,430]):a.d(k,-7+u*2,5,-5)
 for u,k in enumerate([416,423,424]):a.d(k,2+u*2,5,-5)
 desk(a,-7,-5,[417,426,427,429,431,432,0,0,413,414,415,420,421,422,425],style='stone')
 a.back.row([112,495,502,503],-6,3,0,4)
 a.left.row([433,434,435,436,437],-4,1,0,2)

 a.right.row([794,819,651],-4,3,0,3)
 desk(a.right,-4,0,[363,0,368,0,795,0,365,0,362],style='crate')
 a.d(204,-6,1,4);a.d(205,6,1,4)
 desk(a,-4,2,[426,431,433],'birch',style='open');desk(a,2,2,[420,422,489],'birch',style='open')
 a.d(504,4,3,9)
 # Farm exchange and canopy barrows
 b=house(i,'果蔬商行',16,16,2,9,7,7,'barn','oak','spruce',CREME,'yellow_stained_glass',TRIM,MAPLE,2,818,(57,58))
 for j,k in enumerate([370,373,375,378,381,385,389,393,396,398]):
  x=-5+j;b.d(k,x,5,-5)
 b.beam(-7,6,-5,7,-5)
 desk(b,-7,-5,[369,372,374,377,379,380,383,384,387,388,391,392,394,395,397],style='crate')
 b.back.row([371,376,399],-4,3,0,4)
 b.left.row([359,360,361,362,364,365,366,367],-4,1,0)
 desk(b.right,-4,0,[405,406,407,408,409,410,411,412],style='open')
 b.right.row([499,500,110],-3,3,0,3)
 desk(b,-5,1,[400,401,402,403,404],'oak',style='crate')
 desk(b,2,1,[382,386,390],'spruce',style='bar')
 b.d(195,7,1,5);b.d(131,3,3,8)
 booth(s.sub(15,1,0,'桥边果车'),4,[372,391,392,387,401,369,377],(51,52),818,'oak',233,'orange')
if __name__=='__main__':
 structure();bloom();port();check()
 print('missing',[j for j in sorted(catalog()) if 243<=j<=437 or 974<=j<=995 or 1001<=j<=1008])

