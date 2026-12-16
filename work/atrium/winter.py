from rooms import *
def garland(s,x,y,z,low,high):
 s.beam(x,y+1,z,x+high-low,z)
 for m in range(low,high+1):s.d(m,x+m-low,y,z)
def snow():
 i=7;s=hall(i);hall_signs(i,[820,826,834])
 # Toy shop. Four little bands fit within the note-block relay radius.
 a=house(i,'羊毛合奏厅',-15,-15,0,9,8,8,'gable','spruce','dark_prismarine',ASH,'red_stained_glass',LIME,MAPLE,2,826,(77,78))
 for j in range(4):
  x=-6 if j%2==0 else 2;z=-5 if j<2 else 1
  ids=[list(range(165,173)),list(range(173,181)),list(range(181,188))+[196],[188,189,190,193,194,206]][j]
  u=a.sub(x,z,0,['暖色羊乐队','彩虹羊乐队','小兔乐队','雪人乐队'][j])
  desk(u,0,0,ids[:5],'spruce',style='open')
  desk(u,1 if len(ids)==8 else 2,1,ids[5:],'birch',style='open')
  u.p(2,0,2,LAMP);u.p(4,1,1,'noteblock')
 a.back.row(list(range(156,165)),-4,4,0)
 a.sign(-2,1,2,'点击玩偶\n拿音符盒合奏')
 a.sign(2,1,2,'喜欢的食物\n会让它连跳')
 treasures(a,6,1,5,1,['noteblock','carrot','wheat','wheat_seeds','snowball','gunpowder','beetroot'])
 a.beam(-6,6,5,6,5,'spruce')
 a.row([230,232,234,236,238,240,242],-6,5,5,2)
 a.left.row([229,231,233,235,237,239,241],-6,4,0,2)
 a.d(206,-5,1,6)
 # Santa's gift-wrapping cabin with books, textiles and rows of gift boxes.
 b=house(i,'冬青礼物屋',16,-15,1,8,7,7,'long','spruce','brick','red_terracotta','lime_stained_glass',ASH,MAPLE,2,834,(75,76))
 b.back.row([210,213,215,216,217,218],-5,3,0,2)
 b.left.row([221,222,223,224,225,226],-5,3,0,2)
 # Replace the shutter glass behind hollow ornaments with joinery.
 b.left.box(-5,3,-1,5,3,-1,MAPLE)
 desk(b,-5,-5,[211,212,187,219,220,227,228,211,212,446,211],'oak')
 b.right.row([162,163,164],-3,4,0,3)
 desk(b.right,-4,0,[173,189,179,211,181,203,219,212,188],'spruce')
 desk(b,-3,0,[636,626,635],'spruce',style='open')
 desk(b,1,0,[211,212,220],'spruce',style='open')
 b.d(209,-5,1,4);b.d(207,5,1,4)
 b.d(208,5,1,9);b.d(207,-5,1,9)
 b.d(987,5,0,9,allow=True)
 treasures(b,-6,1,2,3,['spruce_leaves','oak_leaves','birch_leaves','cherry_leaves','shears'])
 # A lantern pine on a snowbank. Separating the branches leaves room for the lights.
 a=s.sub(-15,15,0,'平安夜雪松')
 for u in range(-10,11):
  for v in range(-9,10):
   if u*u+v*v<79:a.p(u,0,v,'snow')
 a.col(0,0,1,16,'spruce_log')
 for y,r in [(4,6),(7,5),(10,4),(13,3),(15,2)]:
  for j in range(3):
   for x in span(-r,r):
    for z in span(-r,r):
     d=math.hypot(x,z)
     if d>r-j*.82+.3 or d<.5:continue
     b='spruce_leaves'
     if j==0 and d>=r-.75:
      rr=rng(x,y,z)%8
      b=([LAMP,'red_wool',GOLD,'pink_wool'][rr] if rr<4 else b)
     a.p(x,y+j,z,b)
 for q in range(4):
  f=a.sub(0,0,q)
  for u in (-3,3):
   f.p(u,0,-7,TRIM);f.d(208 if u<0 else 207,u,1,-7,2)
  f.row([211,212,211,0,219],-2,1,-4)
  f.d(223-(q%3),0,5,6)
  f.p(0,5,5,'spruce_leaves')
 a.col(0,0,17,19,GOLD)
 a.box(-1,18,0,1,18,0,SUN);a.box(0,18,-1,0,18,1,SUN)
 a.spot(0,1,10,0,6,0,'平安夜雪松')
 # A little steam train sitting at the platform.
 p=s.sub(15,15,2,'铃雪车站')
 p.flat(-10,-7,10,6,0,'spruce_planks')
 for z in [1,3]:
  for x in span(-9,9):p.p(x,1,z,'rail')
 for x in range(-9,10):
  if abs(x)%5 not in (0,):p.p(x,2,2,'red_terracotta')
 p.box(-9,2,1,-4,4,3,'green_terracotta')
 p.box(-8,3,1,-5,4,3,'glass')
 p.box(-9,5,1,-4,5,3,'spruce_planks')
 p.box(-3,2,1,2,2,3,MAPLE)
 p.row([171,165,189,211,206,212],-3,3,3)
 p.box(3,2,1,5,4,3,'red_wool');p.box(4,4,1,4,4,3,'glass');p.box(3,5,1,5,5,3,RIM)
 p.box(6,2,1,9,3,3,'deepslate_tiles')
 for x in [-8,-5,-3,1,4,7,9]:
  p.p(x,1,1,'polished_blackstone');p.p(x,1,3,'polished_blackstone')
 p.col(8,2,4,6,'polished_deepslate');p.p(8,7,2,'web');p.p(9,3,2,SUN)
 for x in (-9,0,9):p.col(x,-5,1,5,'spruce_log')
 p.flat(-10,-7,10,-3,6,'dark_prismarine')
 p.beam(-9,5,-3,9,-3)
 p.row([240]*15,-7,4,-3)
 for x in [-5,5]:p.p(x,4,-4,HANG);p.p(x,5,-4,p.timber('spruce_log','z'))
 p.sign(0,3,-4,'铃雪站\n候车室')
 desk(p,-4,-3,[211,206,212],'spruce',style='open')
 p.d(138,2,2,-5);p.p(2,1,-5,BAR)
 p.row([33,32,33],3,1,-3)
 for q in [0,1,2,3]:
  t=s.sub(0,0,q)
  t.p(-3,0,-3,'white_wool')
  t.d(220,-3,1,-3)
  t.p(-3,0,-2,LAMP)
def art():
 i=8;s=hall(i);hall_signs(i,[815,828])
 # Three walls of large pieces. High oak beams light their upper edges.
 a=house(i,'风色画室',-16,-15,0,8,9,8,'hip','oak','waxed_weathered_cut_copper',ASH,'glass',LIME,MAPLE,2,828,(53,54))
 a.back.box(-7,2,-1,7,4,-1,LIME)
 a.back.row([663,664,665,666],-6,2,0,3)
 a.left.box(-7,2,-1,7,4,-1,LIME)
 a.left.row([651,652,653,654,655],-7,3,0,3)
 a.right.box(-7,2,-1,7,4,-1,ASH)
 a.right.row([646,647,648,649,650,692],-5,2,0,2)
 for t in (-3,3):
  a.box(t,1,-4,t,4,3,'white_terracotta')
  a.beam(t,5,-4,t,3,'dark_oak')
  j=0 if t<0 else 8
  for q in [1,3]:
   f=a.sub(t+(-1 if q==1 else 1),0,q)
   start=667+j+(4 if q==3 else 0)
   f.row(list(range(start,start+4)),-3,3,0,2)
  a.p(t,4,4,LAMP)
 for u in (-3,3):a.d(32,u,1,6)
 a.spot(0,1,1,0,3,-7,'大画幅画廊')
 # The north-east kiln and wheel room.
 b=house(i,'陶匠之家',15,-16,1,9,7,7,'long','acacia','mud_brick',CREME,'orange_stained_glass',ASH,'oak_planks',2,828,(51,52))
 desk(b,-6,-5,[580,581,582,583,584,585,586,587,588,589,585,588,580],'spruce',style='open')
 b.back.row([683,684,685,686,687,688,689],-6,3,0,2)
 b.left.row([690,691],-4,3,0,5)
 b.right.row([693,694,699,700],-3,3,0,2)
 desk(b,-4,1,[714,713,715,716],'dark_oak',style='crate')
 desk(b,2,1,[580,586,589],style='stone')
 b.row([581,582,584],-7,1,4,2)
 b.row([585,586,588],3,1,4,2)
 # Ribbed stained-glass chapel with six pairs of full height leaded windows.
 c=house(i,'虹彩礼堂',-15,15,3,9,9,9,'glass','dark_oak','dark_prismarine',ASH,'glass',LIME,'birch_planks',2,815,(55,56))
 ids=[n for n in range(1030,1043) if n!=1032]
 for jj,f in enumerate((c.left,c.right)):
  for t in range(6):
   x=-5+2*t
   f.tile(x,1,-1,x,5,-1,ids[6*jj+t])
   f.col(x-1,-1,1,6,'quartz_pillar');f.p(x,6,-1,LAMP)
  f.col(6,-1,1,6,'quartz_pillar')
 c.back.tile(-3,2,-1,3,6,-1,1032)
 for u in [-5,5]:
  c.back.col(u,-1,1,7,'quartz_pillar')
  c.p(u,1,-7,'chiseled_quartz_block');c.d(146,u,2,-7)
 for z in [-3,0,3,6]:
  for ud in (-1,1):
   c.row([33,32,33],ud*4-1,1,z)
 c.box(-1,0,-7,1,0,8,'red_wool')
 c.d(699,-6,3,-8);c.d(699,6,3,-8)
 c.spot(0,1,5,0,4,-8,'花窗礼堂')
 # Ceramic patterns, built into a roofed walk. Each panel includes edges and corners.
 d=s.sub(15,15,2,'十七色陶瓦廊')
 from lanternroof import lanternroof
 lanternroof(d)
 d.flat(-10,-9,10,9,0,ASH)
 for n in range(17):
  j=n//5;col=n%5
  if j<3:
   u=d.sub(0,-8)if j==0 else d.sub(-9 if j==1 else 9,0,3 if j==1 else 1)
   x=(col-2)*3 if j!=0 else (col-2)*4
   u.tile(x-1,1,0,x+1,3,0,1043+n)
   u.beam(x-1,4,0,x+1,0,'spruce')
   u.p(x,5,0,'lantern')
  else:
   x=-5 if col==0 else 5
   d.tile(x-1,1,8,x+1,3,8,1043+n)
   d.beam(x-1,4,8,x+1,8)
   d.p(x,5,8,'lantern')
 d.flat(-4,-4,4,4,0,'stone_bricks')
 for x in [-2,2]:
  for z in [-2,2]:
   d.tile(x-1,0,z-1,x+1,0,z+1,1053+int(x>0)+2*int(z>0))
 d.p(0,0,0,LAMP)
 d.spot(0,1,5,0,2,-8,'陶瓦拼接')
 # Fence samples around two planted islands, leaving all gates operable.
 for j,v in enumerate([1009,1011,1013,1015,1017,1019,1021,1024,1026,1028]):
  a=s.sub((-18+j*8)if j<5 else(-18+(j-5)*8),-2 if j<5 else 2,0 if j<5 else 2,'栅栏花径')
  a.row([v,v,v+1,v,v],-2,1,0)
  a.flat(-2,-1,2,-1,0,'grass_block')
  for x in [-2,2]:a.p(x,1,-1,'azalea_leaves_flowered')
  a.p(0,0,0,'stone_bricks')
 s.row([1023,1023,1023],19,1,2)
if __name__=='__main__':
 structure();snow();art();check()

