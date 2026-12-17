"""The last Christmas mail train. A snow belt outside the four town gates."""
from rooms import *
import math

_FIR='spruce_leaves'
_ROOF='dark_prismarine'
_WINE='red_terracotta'
_ENGINE='polished_blackstone'

def _owned(x,z):
 # Leave the western crystal globe and the entire hidden room footprint intact.
 return (129<=max(abs(x),abs(z))<=167 and not (x<=-129 and abs(z)<=28)
         and not (x>=149 and z<=-153))

def _height(x,z):
 r=max(abs(x),abs(z))
 # The platforms and the skating pond sit on a shared level terrace.
 land=min(1,max(0,(r-137)/10))
 if z>=129:land*=min(1,max(0,(abs(x)-47)/10,(z-161)/6))
 if x<=-129:land*=min(1,max(0,(abs(z)-32)/10))
 ridge=4+2.1*math.sin(x*.12+z*.04)+1.7*math.cos(z*.15-x*.06)+math.sin((x-z)*.33)
 return round(max(0,land*ridge))

def _fir(x,y,z,h):
 def branch(a,b,c,block):
  if not peek(a,b,c):put(a,b,c,block)
 # Vertical leader with drooping, snow-laden whorls. Keep some dark tips visible.
 put(x,y,z,'dirt')
 fill(x,y+1,z,x,y+h-1,z,'spruce_log')
 for j in range(h-2,1,-3):
  radius=min(4,1+(h-j)//4)
  for a in span(-radius,radius):
   for b in span(-radius,radius):
    d=abs(a)+abs(b)
    if d==0 or d>radius+int(radius>2):continue
    k=y+j-int(d>=radius)
    branch(x+a,k,z+b,_FIR)
    if d<radius:branch(x+a,k+1,z+b,_FIR)
    if rng(x+a,j,z+b)%5:branch(x+a,k+1+(d<radius),z+b,'snow')
 fill(x,y+h-2,z,x,y+h,z,_FIR)
 for a,b in ((0,1),(0,-1),(1,0),(-1,0)):
  branch(x+a,y+h-2,z+b,_FIR)
  branch(x+a,y+h-1,z+b,'snow' if rng(x+a,y,z+b)%3 else _FIR)
 put(x,y+h+1,z,'snow')

def _woods():
 for x in span(-167,167):
  for z in span(-167,167):
   if not _owned(x,z):continue
   h=_height(x,z)
   fill(x,-2,z,x,h-1,z,'dirt')
   put(x,h,z,'snow')
   r=max(abs(x),abs(z))
   if 132<=r<=135:
    put(x,0,z,PLINTH if r in (132,135) else ('andesite' if rng(x,0,z)%6==0 else 'stone'))
 # A lantern walk joins the gates. Leave the approach to each gate unobstructed.
 for q in range(4):
  s=L(q=q)
  for a in range(-120,121,12):
   if abs(a)<(48 if q==0 else 36 if q==1 else 8):continue
   lantern(s,a,136)
   if a%24==0:
    travel(s.sub(a+4,136,2),0,0)
    s.p(a,3,136,_WINE)
 from noel_alps import alps
 alps()

def _tower(s):
 # The road remains eleven blocks wide through the ground-level arch.
 for side in (-1,1):
  x=6*side
  s.box(x,1,100,x,21,108,'brick_block')
  for z in (100,108):
   s.col(x,z,1,21,HARD)
   s.col(x,z,1,2,PLINTH)
  for j in range(1,4):
   s.box(x-side*j,5+j,100,x-side*j,9,108,WALNUT)
  s.beam(x,6,99,x,109,'dark_oak')
  s.sign(x,3,109,'雪夜邮车\n西行站台' if side<0 else '月光冰场\n东行雪橇',wood='darkoak',glow=True)
  s.d(141,x,4,109)
  for z in (102,106):s.hang(4*side,z,6,4)
 for z in (100,108):
  s.box(-5,9,z,5,21,z,_WINE)
  for y in (9,21):s.beam(-6,y,z,6,z,'dark_oak')
  for a in (-5,5):
   for y in (11,19):s.p(a,y,z,SUN)
 s.flat(-5,101,5,107,9,WALNUT)
 for a in span(-5,5):
  y=7+int(abs(a)>=3)+int(abs(a)==5)
  s.col(a,109,y,9,_FIR)
  s.p(a,y,110,SUN if a%2==0 else 'red_wool')
  if a%2:s.d(223,a,y,111)
 dial(s,0,15,109)
 dial(s.sub(0,100,2),0,15,1)
 # Bell stage between stepped copper roofs, with a star above its ridge.
 s.flat(-7,99,7,110,22,_ROOF)
 for i in range(3):
  s.flat(-7+i,99+i,7-i,110-i,23+i,'snow')
  s.flat(-6+i,100+i,6-i,109-i,23+i,TIN)
 for a in (-3,3):
  for z in (102,107):
   s.col(a,z,26,29,HARD)
   s.p(a,28,z,SUN)
 s.box(-1,26,104,1,26,105,GOLD)
 s.box(0,27,104,0,28,105,SUN)
 s.col(0,104,29,29,'iron_chain')
 for i in range(5):
  s.flat(-4+i,100+i,4-i,109-i,30+i,_ROOF if i==0 else 'snow')
  if i<4:s.flat(-3+i,101+i,3-i,108-i,30+i,PATINA)
 s.col(0,104,35,39,GOLD)
 s.box(-2,37,104,2,37,104,GOLD)
 for i in (-1,1):
  for j in (-1,1):s.p(i,37+j,104,SUN)
 s.p(0,37,104,SUN)

def _wing(s,mail):
 s.box(-7,1,100,7,6,108,CREME)
 s.box(-6,1,101,6,6,107,'air')
 s.box(-1,1,108,1,4,108,'air')
 for a in (-7,-6,-2,2,6,7):
  for z in (100,108):
   s.col(a,z,1,6,HARD)
   s.p(a,1,z,PLINTH)
 for z in (100,108):
  s.beam(-7,6,z,7,z,'dark_oak')
  for a in (-4,4):
   s.box(a-1,2,z,a+1,4,z,'yellow_stained_glass')
   s.beam(a-1,5,z,a+1,z)
   s.p(a,5,z,SUN)
   if z==108:
    s.box(a-1,1,109,a+1,1,109,'spruce_planks')
    s.row([209,211 if mail else 212,219],a-1,2,109)
    s.d(224,a,5,109)
 s.flat(-7,100,7,108,7,WALNUT)
 # Timber gable and illuminated attic.
 for a in span(-7,7):
  y=15-abs(a)
  if y>=9:
   s.box(a,8,100,a,y-1,108,_WINE)
   for z in (100,108):
    if a in (-4,0,4):s.col(a,z,8,y-1,HARD)
    if abs(a) in (1,2):s.col(a,z,9,11,SUN if abs(a)==1 else 'yellow_stained_glass')
  s.beam(a,y,99,a,110,'dark_oak')
  s.box(a,y,100,a,y,109,_ROOF)
  s.box(a,y+1,99,a,y+1,110,'snow')
  if a%2==0:s.p(a,y-1,110,SUN)
 s.beam(-6,8,108,6,108)
 s.beam(-3,12,108,3,108)
 s.d(210,0,10,109)
 s.d(215,-2,3,109)
 s.d(216,2,3,109)
 s.sign(0,5,109,'雪夜邮局\n寄往北方' if mail else '候车茶室\n姜饼可可',wood='darkoak',glow=True)
 rug(s,0,105,3,2,'red' if mail else 'green')
 for a in (-3,3):s.hang(a,104,6,4)
 desk(s,-5,102,[140,635,627,633,0,634,638,608,142] if mail else [142,510,438,451,514,0,449,450,140])
 s.row([211,212,209],-4,1,101)
 s.row([213,215,217],-1,4,101)
 s.sign(0,3,101,'请把心愿\n写在信里' if mail else '多留一块\n给赶车的人')
 travel(s.sub(-6,105,3),0,0)
 s.d(208 if mail else 207,5,1,106)

def _station(s):
 s.flat(-28,99,28,114,0,WALNUT)
 for z in (99,109,114):s.beam(-28,0,z,28,z,'dark_oak')
 for x in range(-27,28,3):
  s.beam(x,0,110,x,113,'oak')
 for x in span(-5,5):
  for z in span(97,132):
   edge=abs(x)==5
   s.p(x,0,z,(SUN if z%5==0 else PLINTH) if edge else ('brick_block' if abs(x) in (3,4) else 'stone_bricks'))
 for side in (-1,1):
  _wing(s.sub(14*side,0,room='雪夜邮局' if side<0 else '候车茶室'),side<0)
  # Train platform shelter, with a stripe of fairy lights between the eaves.
  for a in range(7,28):
   x=a*side
   s.beam(x,6,109,x,113)
   s.box(x,7,109,x,7,113,'snow')
   if a in (7,11,17,21,27):
    s.col(x,112,1,6,HARD)
    s.p(x,1,112,PLINTH)
    s.p(x,4,113,'red_wool')
   elif a%2==0:s.hang(x,113,5,5)
   else:s.d(240,x,5,113)
  travel(s,24*side,111)
  lantern(s,28*side,114)
  s.d(207 if side<0 else 208,8*side,1,113)
  s.d(220,20*side,1,113)
  for z in (115,125):lantern(s,6*side,z,tall=4)
 _tower(s)
 s.spot(0,1,127,0,13,106,'南门钟楼')

def _wheels(s,x,X,axles):
 s.box(x,2,-1,X,2,1,_ENGINE)
 for side in (-1,1):
  s.beam(x,2,side*2,X,side*2,'dark_oak')
  for a in axles:
   s.box(a-1,2,side*2,a+1,2,side*2,_ENGINE)
   s.p(a,2,side*2,GOLD)
   s.p(a,1,side,'iron_block')
   s.p(a,1,side*2,'polished_deepslate')
   s.p(a,3,side*2,_ENGINE)

def _mail_train(s):
 # Eastbound. The level crossing beside the arch stays clear.
 for x in span(-46,6):
  s.box(x,0,-2,x,0,2,'gravel' if x%2 else log('spruce','z'))
  for z in (-1,1):s.p(x,0,z,'iron_block')
 # Last car, with warm lit windows and a snowy roof.
 _wheels(s,-43,-33,[-41,-35])
 s.box(-43,3,-2,-33,6,2,_ROOF)
 for i in (-42,-39,-36):
  s.box(i,4,-2,i+1,5,2,'yellow_stained_glass')
  s.box(i,4,0,i+1,5,0,SUN)
 for side in (-1,1):
  s.box(-43,3,2*side,-33,3,2*side,COP)
  s.box(-43,7,2*side,-33,7,2*side,slab('dark_oak'))
  s.box(-43,7,-1,-33,7,1,'snow')
  for a in (-43,-40,-37,-34):s.p(a,6,side*2,_WINE)
 # An open wagon carrying three parcels tied with ribbon.
 _wheels(s,-30,-21,[-28,-23])
 for x in (-32,-20):s.box(x,2,0,x+1,2,0,'iron_bars')
 s.flat(-30,-2,-21,2,3,WALNUT)
 for side in (-1,1):
  s.box(-30,4,side*2,-21,4,side*2,'spruce_fence')
 for a,k,ribbon,h in [(-29,_WINE,GOLD,6),(-26,'green_wool','white_wool',7),(-23,'yellow_wool',_WINE,5)]:
  s.box(a-1,4,-1,a+1,h,1,k)
  s.box(a,4,-1,a,h,1,ribbon)
  s.box(a-1,h,0,a+1,h,0,ribbon)
  s.p(a,h+1,0,SUN)
  for side in (-1,1):s.stair(a+side,h+1,0,'spruce',1 if side==1 else 3)
 # Scarlet steam engine, copper boiler rings, cowcatcher and smoke.
 _wheels(s,-18,-6,[-17,-13,-10,-7])
 s.box(-18,3,-2,-14,7,2,_WINE)
 for side in (-1,1):
  s.box(-17,5,2*side,-15,6,2*side,'yellow_stained_glass')
  s.p(-16,5,side,SUN)
  s.box(-18,4,2*side,-14,4,2*side,COP)
  s.sign(-16,4,3*side,'雪夜邮车\n１２ · ２４',q=0 if side==1 else 2,wood='darkoak',glow=True)
 s.flat(-19,-3,-13,3,8,_ENGINE)
 s.flat(-18,-2,-14,2,9,'snow')
 for a in span(-13,-6):
  k=_ENGINE if a==-6 else COP if a in (-12,-8) else _WINE
  s.box(a,3,-1,a,6,1,k)
  for side in (-1,1):
   s.box(a,4,side*2,a,5,side*2,k)
   s.p(a,3,side*2,_ENGINE)
 s.p(-6,5,0,SUN)
 s.p(-6,4,0,GOLD)
 s.box(-6,3,-1,-6,3,1,'red_wool')
 for side in (-1,1):
  for a in (-17,-13,-10,-7):
   s.p(a,3,side*2,_ENGINE)
   s.p(a,2,side*3,COP)
  s.box(-12,2,side*3,-11,2,side*3,slab('dark_oak'))
  s.box(-9,2,side*3,-8,2,side*3,slab('dark_oak'))
 s.p(-11,7,0,GOLD)
 s.p(-11,8,0,'lantern')
 s.col(-8,0,7,9,_ENGINE)
 s.p(-8,8,0,COP)
 s.box(-9,10,-1,-7,10,1,_ENGINE)
 for a,y,z in [(-8,11,0),(-9,12,0),(-10,13,0),(-12,14,-1),(-14,15,-1),(-17,16,-1),(-20,16,-2)]:
  s.p(a,y,z,'white_wool')
  s.p(a+1,y,z,'web')
  s.p(a,y+1,z,'web')
 s.spot(-6,1,10,-14,5,0,'雪夜邮车')

def _sleigh(s):
 # Curled skids, a high velvet seat, and the postman's delivery sack.
 for side in (-1,1):
  s.box(-4,1,side,4,1,side,slab('spruce'))
  for a in (-3,2):s.p(a,1,side,WALNUT)
  s.stair(5,1,side,'spruce',1)
  s.p(5,2,side,GOLD)
  s.box(-4,2,side,-1,3,side,_WINE)
  for a in (-4,0,3):s.p(a,3,side,GOLD)
  s.stair(4,2,side,'dark_oak',1)
 s.box(-4,2,-1,3,2,1,_WINE)
 s.box(-4,3,-1,-4,4,1,_WINE)
 s.box(-2,3,-1,-2,4,1,'red_wool')
 s.box(0,3,0,2,3,0,WALNUT)
 s.d(211,-3,3,0)
 s.d(212,-3,4,1)
 s.d(140,1,4,0)
 for z in (-1,1):
  s.box(4,3,z,7,3,z,B('iron_chain',pillar_axis='x'))
  s.box(11,3,z,13,3,z,B('iron_chain',pillar_axis='x'))
 for a in (9,15):
  for z in (-1,1):
   for x in (-1,1):s.col(a+x,z,1,2,'spruce_fence')
   s.box(a-1,3,z,a+1,3,z,'brown_wool')
   s.col(a+1,z,3,5,'brown_wool')
   s.p(a+1,4,z,_WINE)
   s.p(a,4,z,'brown_wool')
   s.p(a+2,5,z,'brown_wool')
   s.p(a+3,5,z,'red_wool' if a==15 else _ENGINE)
   s.col(a+1,z,6,7,'oak_fence')
   s.p(a,6,z,'oak_fence')
   s.p(a,7,z,'oak_fence')
   s.p(a+2,7,z,'oak_fence')
   s.p(a+1,8,z,'oak_fence')

def _rink(s):
 for a in span(-10,10):
  for b in span(-8,8):
   d=(a/10)**2+(b/8)**2
   if d<=1:
    s.p(a,-1,b,'light_blue_wool' if rng(a,1,b)%4 else 'cyan_wool')
    s.p(a,0,b,'ice')
   elif d<1.25 and abs(a)>3 and abs(b)>2:
    s.p(a,1,b,'snow')
 for a in (-9,9):
  for b in (-7,7):lantern(s,a,b)
 for a in (-6,0,6):travel(s,a,-9)
 s.d(207,2,1,-8)
 s.d(208,-2,1,-8)
 s.d(206,-1,1,-8)
 s.stand(0,1,-7,'月光冰场\n小心脚下')
 s.spot(0,1,7,-1,2,-7,'月光冰场')

def forest():
 _woods()
 _station(L(0,32,room='南门钟楼'))
 _mail_train(L(0,150,room='雪夜邮车'))
 _sleigh(L(9,150,room='驯鹿雪橇'))
 _rink(L(37,150,room='月光冰场'))
