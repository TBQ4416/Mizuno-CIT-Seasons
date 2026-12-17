"""Upper storeys of the twenty-three shops. Call between roofs() and lanes()."""
from rooms import *

INK='deepslate_tiles'
FIR='dark_prismarine'
RUSSET='brick_block'
BERRY='red_terracotta'
FROST='snow'
OCHRE='yellow_terracotta'
LEAF='spruce_leaves'
JADE='green_terracotta'
LILAC='purple_terracotta'
AMBER='yellow_stained_glass'
SKY='light_blue_stained_glass'
IVORY='white_wool'

# Small projecting guild emblems, modelled in relief above the wooden shop signs.
# Space leaves the gable visible. Each letter is a full, daylight-readable pixel.
MARKS={
 'tulip':('r r','rrr',' g ','ggg',' g '),
 'pear':('  g',' w ',' gy','ygy',' yy'),
 'cup':(' s s ','     ','iiiii','iii i',' iii '),
 'grape':('  gg ',' g g ','ppppp',' ppp ','  p  '),
 'anvil':('kkkkk',' kkk ','  k  ',' kkk '),
 'bag':(' ooo ','o   o','ooooo','ooyoo','ooooo'),
 'cross':(' gg ','gggg','gggg',' gg '),
 'note':('  kkk','  k  ','  k  ','kkk  ','kk   '),
 'gift':('r g r',' rrr ','ggrgg','rrrrr','ggrgg'),
 'jug':(' ooo ','  o  ',' ooo ','ooooo',' ttt ',' ooo '),
 'bread':(' yy y ','yiyyiy','yyyyyy',' oooo '),
 'star':('  y  ','  l  ','ylyly','  l  ','  y  '),
 'heart':(' r r ','rrrrr','rrrrr',' rrr ','  r  '),
}
COLORS={'r':'red_wool','g':'green_wool','i':IVORY,'p':'purple_wool','y':GOLD,
        't':TIN,'w':WALNUT,'o':COP,'l':SUN,'k':'polished_blackstone','s':'web'}

def _mark(a,key,y,z,x=0):
 rows=MARKS[key]
 for j,row in enumerate(reversed(rows)):
  for i,k in enumerate(row):
   if k!=' ':a.p(x+i-len(row)//2,y+j,z,COLORS[k])

def _flag(a,x,y,z,k,side=1):
 a.col(x,z,y,y+4,'dark_oak_fence')
 a.p(x,y+5,z,GOLD)
 for i in range(1,5):
  b=y+4-i//3
  a.p(x+i*side,b,z,k)
  if i!=4:a.p(x+i*side,b-1,z,IVORY if i==1 else k)

def _spindle(s,y,r,k):
 # Steep slate spire with copper flashing and a gilded pinnacle.
 for j in range(r+1):
  w=r-j
  s.flat(-w,-w,w,w,y,k if j else RIM)
  if j<r:
   for a in (-w,w):
    for b in (-w,w):s.p(a,y,b,COP if j%2 else FROST)
   if j:
    s.flat(-w,-w,w,w,y+1,k)
    for a in (-w,w):
     s.p(a,y+1,0,TIN);s.p(0,y+1,a,TIN)
    y+=1
  y+=1
 s.p(0,y,0,'dark_oak_fence')
 s.p(0,y+1,0,GOLD)

def _slope(a,x,z):
 return a.surface[x,z]

def _seat(a,x,z,top,k):
 # Build only from the existing skin outward, even on a steep diagonal hip.
 low=_slope(a,x,z)
 if low<=top:a.col(x,z,low,top,k)

def _flue(a,x,z,top,stone=RUSSET,smoke=True,wide=False):
 for u,v in ([(0,0),(1,0),(0,1),(1,1)] if wide else [(0,0)]):
  _seat(a,x+u,z+v,top,stone)
  for t in (top-3,top):a.p(x+u,t,z+v,PLINTH if stone==RUSSET else COP)
  a.p(x+u,top+1,z+v,slab('stone_brick'))
 if smoke:
  for dx,dy in [(0,2),(0,3),(1,4),(2,4),(3,5)]:
   a.p(x+dx,top+dy,z,'web')

def _dormer(a,x,z,y,roof,glass=AMBER,wall=CREME,w=2,deep=4):
 # A window box with recessed side returns and flashing let into the pitch.
 for u in span(-w,w):
  r=y+3+w-abs(u)
  for dz in range(deep+1):
   v=z-dz
   if _slope(a,x+u,v)>r:continue
   _seat(a,x+u,v,r-1,wall if dz==0 else WALNUT)
   a.p(x+u,r,v,roof)
  if abs(u)==w:a.col(x+u,z,y,y+2,HARD)
  elif u:
   a.col(x+u,z,y+1,y+2,glass)
   a.col(x+u,z-1,y+1,y+2,SUN)
  else:a.col(x,z,y,r-1,HARD)
  if u:a.stair(x+u,r,z+1,'dark_oak',1 if u<0 else 3)
  else:a.p(x,r,z+1,COP)
  if abs(u) in (w,0):a.p(x+u,r+1,z,FROST)
 a.beam(x-w,y,z+1,x+w,z+1,'spruce')
 a.p(x,y+3,z+1,SUN)

def _pavilion(a,x,z,y,r,roof,glass=AMBER,wall=CREME,bell=False):
 for u in span(-r,r):
  for v in span(-r,r):
   _seat(a,x+u,z+v,y,wall)
   a.p(x+u,y,z+v,RIM)
 b=a.sub(x,z)
 for q in range(4):
  f=b.sub(0,0,q)
  f.beam(-r,y+5,r,r,r,'dark_oak')
  for u in (-r,r):
   f.col(u,r,y+1,y+4,HARD)
   f.p(u,y+4,r,COP)
  if not bell:
   for u in span(1-r,r-1):
    f.col(u,r,y+1,y+4,glass if u%2 or r==1 else wall)
    if u%2:f.col(u,r-1,y+2,y+3,SUN)
 if bell:
  b.flat(-1,-1,1,1,y+2,GOLD)
  b.col(0,0,y+3,y+4,SUN)
  b.p(0,y+1,0,COP)
 _spindle(b,y+6,r+1,roof)

def _screen(a,w,k,high=0):
 # A Dutch stepped façade. The flanking piers and coping return into the roof.
 for u in span(-w,w):
  y=a.h+5+w-abs(u)+high
  for z in span(a.d-2,a.d+1):
   _seat(a,u,z,y-1,k if z>=a.d else WALNUT)
  a.p(u,y,a.d+1,RIM)
  a.p(u,y,a.d+2,slab('spruce',True))
  if abs(u)==w or u==0:a.p(u,y+1,a.d+1,SUN)
  if abs(u)==w:
   a.col(u,a.d+1,a.h+1,y-1,HARD)
   a.p(u,y-2,a.d+2,COP)
 a.beam(-w,a.h+1,a.d+1,w,a.d+1,'spruce')

def _rosette(a,x,y,z,r,colors):
 # Octagonal tracery and coloured lobes backed by warm lamps.
 for u in span(-r,r):
  for v in span(-r,r):
   t=math.hypot(u,v)
   if t>r+.4:continue
   if t>r-.6:k=RIM
   elif not t:k=SUN
   elif not u or not v:k=GOLD
   elif abs(u)==abs(v):k=COP if r>=4 else colors[-1]
   else:k=colors[int((math.atan2(v,u)+math.pi)*4/math.pi)%len(colors)]
   a.p(x+u,y+v,z,k)
   if k in colors:a.p(x+u,y+v,z-1,SUN)

def _roof(a,j):
 # Expose strips of tiles on the lee side. Leave snow patches in contiguous
 # drifts and metalwork on the ridge rather than a solid white roof.
 a.surface={}
 for u in span(-a.r-1,a.r+1):
  for v in span(-a.d-1,a.d+1):
   x,z=a.xz(u,v)
   offset=V.shape[1]//2
   h=int(np.flatnonzero(V[x+offset,z+offset])[-1])-2
   if a.get(u,h,v)==FROST:
    drift=math.sin(.56*u+j)+math.cos(.61*v+.65*j)+.4*math.sin(.7*(u+v))
    if drift<.53 or (u if a.long else v)%7==0:a.p(u,h,v,'air')
    h-=1
   a.surface[u,v]=max(h,a.h)
 if a.long or a.gable:
  f=a.sub(0,0,1 if a.long else 0)
  r,d=(a.d,a.r) if a.long else (a.r,a.d)
  ridge=a.h+(r+1)//(2 if a.style=='shop'else 1)
  f.beam(0,ridge+1,-d-1,0,d+1,'dark_oak')
  for t in span(-d,d):
   if t%6==0:f.p(0,ridge+1,t,COP)
   elif (t+j)%7<3:f.p(0,ridge+2,t,FROST)
  for side in (-1,1):
   # Diagonal timber braces, lanterns and turned finials at the gable ends.
   v=side*(d+1)
   f.p(0,ridge+1,v,GOLD)
   f.p(0,ridge+2,v,'dark_oak_fence')
   f.p(0,ridge+3,v,SUN)
   f.beam(-r+1,a.h+1,v,r-1,v,'spruce')
   for p in (-1,1):
    for t in span(1,3):
     if a.style!='shop':f.p((r-t-1)*p,a.h+t,v,WALNUT)
    if a.style!='shop':
     f.col(3*p,v,a.h+1,a.h+4,HARD)
     f.p(3*p,a.h+3,v,COP)
     f.stair(4*p,a.h+2,v,'spruce',1 if p<0 else 3,True)
   if side<0 or a.long:
    f.p(0,a.h+2,v,SUN)
    if a.style!='shop':f.beam(-3,a.h+5,v,3,v,'dark_oak')
 # Soffits and brass brackets on each exposed corner.
 for u in (-a.r,a.r):
  for v in (-a.d,a.d):
   a.p(u,a.h,v,HARD)
   a.p(u,a.h+1,v,COP)
   a.p(u,a.h+1,v+(1 if v>0 else -1),RIM)
 for u in (-a.r+1,a.r-1):
  a.p(u,a.h,a.d+1,GOLD)
  a.p(u,a.h+1,a.d+1,slab('spruce'))

def _greenhouse(a):
 # A second, glazed barrel vault over the conservatory. Copper hoops carry
 # a raised vent and a little quatrefoil over the doors.
 y=a.h+6
 for x in span(-6,6):
  for z in span(-3,3):
   h=y+[5,5,4,2][abs(z)]
   rib=x%3==0
   if rib or abs(z)==3:
    _seat(a,x,z,h-1,TIN if rib else SKY)
   a.p(x,h,z,PATINA if rib else SKY)
   if rib and abs(z)==3:a.p(x,h+1,z,FROST)
 a.beam(-6,y+6,0,6,0)
 for side in (-1,1):
  for x in (-6,-3,0,3,6):
   for v in span(4,a.d+1):
    low=_slope(a,x,v*side)
    a.col(x,v*side,low,max(low,_slope(a,x,(v-1)*side)),PATINA)
 for x in (-6,6):
  a.p(x,y+7,0,GOLD)
  a.p(x,y+8,0,SUN)
 _rosette(a,0,a.h+3,a.d+1,2,['lime_stained_glass'])
 for side in (-1,1):
  for j in span(2,6):
   a.col(side*j,a.d+1,a.h+1,a.h+2+int(j==4),LEAF)
   if j==4:a.p(side*j,a.h+4,a.d+1,'pink_wool')

def _tulips(a):
 _screen(a,3,LIME)
 _mark(a,'tulip',a.h+2,a.d+2)
 for s in (-1,1):
  _dormer(a,6*s,5,10,RUSSET,'pink_stained_glass',LIME)
  for z in (-4,4):a.p(s*7,12,z,COP)
 _flag(a,0,17,0,'pink_wool')

def _fish(a):
 # Wind vane over the fishmonger's loft, plus a striped harbour light.
 _pavilion(a,-5,-1,17,2,FIR,SKY,IVORY)
 for h in (18,21):
  for j in range(4):a.sub(-5,-1,j).box(-2,h,2,2,h,2,BERRY)
 _dormer(a,6,5,12,FIR,SKY)
 a.col(2,0,18,21,'dark_oak_fence')
 for i in span(-4,4):
  w=2 if i==-4 else 1 if -1<=i<=2 or i==-3 else 0
  a.col(i+2,0,22-w,22+w,TIN if i<2 else PATINA)
 a.p(5,22,0,GOLD)
 a.p(2,24,0,COP)
 _rosette(a,0,a.h+3,a.d+1,2,['blue_stained_glass'])

def _barn(a):
 # A timber loading door with a working-height beam, pulley and hanging crate.
 _screen(a,4,BERRY)
 y=a.h+2
 for x in range(-2,3):
  a.col(x,a.d+1,y,y+4,WALNUT)
  a.p(x,y+2+x,a.d+2,RIM)
  a.p(x,y+2-x,a.d+2,RIM)
 a.beam(-3,y+5,a.d+2,3,a.d+2)
 a.beam(0,y+6,a.d,0,a.d+4,'dark_oak')
 a.p(0,y+5,a.d+4,GOLD)
 a.col(0,a.d+4,y+2,y+4,'iron_chain')
 a.p(0,y+1,a.d+4,BAR)
 _pavilion(a,5,0,16,1,RUSSET,AMBER)
 _mark(a,'pear',y+1,a.d+2,-6)
 for x in (-7,-6,-5):_seat(a,x,a.d+1,y+5,CREME)

def _bakery(a):
 _flue(a,-5,-3,19,wide=True)
 _flue(a,5,2,16)
 _mark(a,'bread',a.h+3,a.d+2)
 a.beam(-4,a.h+2,a.d+2,4,a.d+2,'spruce')
 for side in (-1,1):
  a.col(3*side,a.d+1,a.h+2,a.h+5,HARD)
  a.p(3*side,a.h+5,a.d+2,SUN)
  for z in (-4,3):
   b=a.sub(0,0,1 if side<0 else 3)
   for u in span(-1,1):
    for v in span(4,7):
     b.p(z+u,a.h+10-v,v,AMBER if not u else COP)

def _coffee(a):
 _screen(a,4,RUSSET)
 _mark(a,'cup',a.h+2,a.d+2)
 for side in (-1,1):
  _dormer(a,side*6,5,12,FIR,AMBER,CREME,1)
 _flue(a,4,-4,19,PLINTH)
 a.beam(-4,a.h+1,a.d+2,4,a.d+2,'dark_oak')
 for x in (-3,3):a.p(x,a.h+3,a.d+2,SUN)

def _hearth(a):
 # Louvered lantern roof with flared corners and a tall kitchen chimney.
 for x in span(-4,4):
  for z in span(-3,3):
   _seat(a,x,z,14,RIM)
   if abs(x)==4 or abs(z)==3:
    a.col(x,z,15,16,HARD if x%2==0 and z%3==0 else AMBER)
    a.p(x,17,z,COP)
   if abs(x)==3 and abs(z)==2:a.p(x,15,z,SUN)
 for j in range(4):
  r,d=6-j,5-j
  a.flat(-r,-d,r,d,18+j,RUSSET if j else RIM)
  for x in (-r,r):
   for z in (-d,d):
    a.p(x,19+j,z,COP)
    if not j:a.p(x,20+j,z,SUN)
 a.flat(-2,-1,2,1,22,FROST)
 for x in (-5,5):
  a.p(x,16,5,HANG);a.p(x,17,5,'iron_chain')
 _flue(a,0,-7,19)

def _vine(a):
 _screen(a,4,CREME)
 _mark(a,'grape',a.h+2,a.d+2)
 for x in span(-7,7):
  if abs(x)<4:continue
  h=10+(8-abs(x))//2
  a.p(x,h,a.d+1,LEAF)
  a.p(x,h-1,a.d+1,LEAF if x%2 else LILAC)
  if x%2:a.p(x,h-2,a.d+1,'purple_wool')
 _pavilion(a,-4,-2,14,2,PATINA,'magenta_stained_glass',LILAC)
 _flue(a,5,-1,17,PLINTH,False)

def _joiner(a):
 # A timber lifting frame and a sling of uncut logs.
 for x in (-5,5):
  for z in (-2,2):
   _seat(a,x,z,20,HARD)
   a.p(x,19,z,COP)
  a.beam(x,21,-2,x,6,'oak')
  for t in range(3):a.col(x,5-t,20-t,21-t,WALNUT)
  a.col(x,6,15,20,'iron_chain')
 a.beam(-6,21,0,6,0,'dark_oak')
 for z in (5,6):a.beam(-6,14,z,6,z,'spruce')
 a.beam(-6,15,5,6,5,'oak')
 for x in (-5,5):
  a.p(x,14,6,INK);a.p(x,21,6,GOLD)
  a.p(x,22,0,'lantern')
 _rosette(a,0,10,a.d+1,2,[AMBER])

def _forge(a):
 # Brick and basalt stacks of different heights. A sawtooth vent faces the lane.
 for x,y in ((-6,21),(-3,25),(4,20)):
  _flue(a,x,-3,y,INK if x==4 else RUSSET,True,True)
 for x in (-6,6):_dormer(a,x,5,12,INK,'orange_stained_glass',PLINTH)
 _screen(a,3,PLINTH)
 _mark(a,'anvil',a.h+2,a.d+2)
 for x in (-3,3):a.col(x,a.d+2,a.h+2,a.h+4,COP)

def _leather(a):
 _screen(a,4,'mud_bricks')
 _mark(a,'bag',a.h+2,a.d+2)
 for x in (-5,5):
  _dormer(a,x,5,10,RUSSET,AMBER,LIME,1,3)
  _flue(a,x,-3,16,PLINTH,False)
 for x in span(-5,5):
  for z in (-2,2):a.p(x,14,z,WALNUT if x%3 else COP)

def _mineral(a):
 # A cluster of bevelled turquoise crystals rising from the slate.
 for x,z,w,y in [(-4,1,1,19),(0,-2,2,24),(4,1,1,18)]:
  for i in span(-w,w):
   for j in span(-w,w):
    if abs(i)+abs(j)>w:continue
    _seat(a,x+i,z+j,y-1,SKY if i<0 else TIN)
    a.p(x+i,y,z+j,PATINA if j>0 else SKY)
    if i==j==0:
     a.p(x,y+1,z,SUN)
     a.p(x,y+2,z,SKY)
     a.col(x,z,y-4,y-1,SUN)
 _rosette(a,0,a.h+4,a.d+2,3,[SKY,'blue_stained_glass'])

def _library(a):
 _screen(a,5,RUSSET,2)
 dial(a,0,a.h+6,a.d+2,4)
 for x in (-7,7):
  _dormer(a,x,4,13,FIR,AMBER,CREME,1,3)
  _flue(a,x,-4,19,PLINTH,False)
 _pavilion(a,0,0,18,2,FIR,bell=True)

def _navigator(a):
 # A red pennant and a pair of billowing signal sails.
 a.col(0,0,15,25,HARD)
 for y in (17,23):a.beam(-5,y,0,5,0,'oak')
 for x in span(-4,4):
  if not x:continue
  for y in span(18,22):
   if y<18+abs(x)//3:continue
   z=1 if y in (18,22) or abs(x)==4 else 2
   cloth=BERRY if x==-2 or (x<0 and y==20) else IVORY
   a.p(x,y,z,cloth)
   if y in (19,21):a.p(x,y,1,cloth)
   if y in (18,22):a.p(x,y,0,cloth)
 _flag(a,0,25,0,BERRY)
 _rosette(a,0,11,a.d+1,3,[SKY,'blue_stained_glass'])
 for s in (-1,1):
  for x in range(2,6):
   a.p(s*x,17-((x*5)//3)+2,0,'dark_oak_fence')

def _apothecary(a):
 # An apothecary's enamel green cross in a carved arch, with a copper lantern.
 for x in span(-3,3):
  a.col(x,a.d+1,10,15-abs(x)//2,LIME)
  a.p(x,16-abs(x)//2,a.d+1,COP)
 _mark(a,'cross',11,a.d+2)
 _pavilion(a,0,-2,18,2,PATINA,'lime_stained_glass',LIME)
 for x in (-4,4):
  a.col(x,a.d+1,9,13,LEAF)
  a.p(x,12,a.d+2,'purple_wool')

def _observatory(a):
 # Hemispherical copper dome. A brass telescope emerges through its slit.
 for j,r in enumerate([6,6,6,6,5,5,4,3,2]):
  for x in span(-r,r):
   for z in span(-r,r):
    d=math.hypot(x,z)
    if d>r+.38:continue
    if j==0:_seat(a,x,z,15,ASH)
    if j and d<r-1.15:continue
    k=RIM if j==0 else COP if not x or not z else PATINA if j%3 else TIN
    if j in (1,2) and (abs(x)==3 or abs(z)==3):k=SUN
    if abs(x)<=1 and z>0 and j>=3:k=INK
    a.p(x,16+j,z,k)
 a.flat(-1,-1,1,1,25,COP)
 for z in span(3,10):
  y=18+z//2
  k=GOLD if z in (5,9) else COP
  a.box(-1,y-1,z,1,y+1,z,k)
  if z==10:a.p(0,y,z,SKY)
 for x in span(-2,2):
  _seat(a,x,a.d,15-abs(x),RIM)
 _mark(a,'star',11,a.d+1)

def _inn(a):
 west=a.room=='西翼客舍'
 roof=FIR if west else RUSSET
 pane=AMBER if west else SKY
 # A lantern turret on opposite corners, steep chalet porches and paired
 # dormers. The other end of each wing is warmed by a pair of fireplaces.
 pole=-15 if west else 15
 _pavilion(a,pole,0,19,3,roof,pane,LIME,not west)
 for x in (-pole,-pole+(-4 if west else 4)):
  _flue(a,x,-3,22,RUSSET if west else PLINTH,smoke=x==-pole)
 for x in (-18,-12,-6,6,12,18):
  _dormer(a,x,-4,14,roof,pane,w=2)
 for x in (-14,0,14):
  b=a.sub(x,0)
  b.beam(-4,10,11,4,11)
  for t in span(-3,3):
   y=16-abs(t)
   b.col(t,11,11,y,LIME if west else FIR)
   b.p(t,y+1,11,RIM)
   if t:b.stair(t,y+1,12,'spruce',1 if t<0 else 3)
  for side in (-1,1):
   b.col(4*side,11,10,12,HARD)
   b.p(side*4,11,12,SUN)
   b.p(side*3,11,11,LEAF)
  _mark(b,'heart' if west else 'star',11,12)
  if x:
   b.p(0,13,12,'pink_wool' if west else SKY)
 for x in (-7,7):
  _dormer(a,x,7,11,roof,pane)
  a.beam(x-3,10,9,x+3,9,'dark_oak')
  for u in range(-2,3):a.p(x+u,11,9,'spruce_fence')

def _music(a):
 # Graduated organ pipes, each set in a dark socket with a gilded lip.
 for x in span(-6,6):
  if not x:continue
  top=18+abs(x)-(x%2)
  _seat(a,x,2,top-1,COP if x%2 else 'iron_block')
  a.p(x,top,2,GOLD)
  a.p(x,top+1,2,INK)
  a.p(x,top-2,3,RIM)
 for x in (-5,5):
  for z in (-4,-1):_flue(a,x,z,16,INK,False)
 _rosette(a,0,13,a.d+1,4,['red_stained_glass',AMBER])
 _mark(a,'note',11,a.d+2)

def _gift(a):
 # A fabric bow ties the whole roof, its tails following the slope.
 for z in span(-a.d,a.d):
  for x in (-1,0,1):
   y=_slope(a,x,z)
   a.p(x,y,z,GOLD if not x else BERRY)
   if a.get(x,y+1,z)==FROST:a.p(x,y+1,z,'air')
 for side in (-1,1):
  for x,y in [(1,17),(2,18),(3,18),(3,19),(4,19),(5,19),(5,18),(5,17),(5,16),(4,16),(3,16),(2,16)]:
   a.box(side*x,y,-1,side*x,y,1,'red_wool')
  _dormer(a,side*6,5,10,FIR,AMBER,BERRY,1)
 a.box(-1,17,-1,1,18,1,GOLD)
 _screen(a,3,CREME)
 _mark(a,'gift',9,a.d+2)

def _artist(a):
 # North-light sawtooth skylights with individually coloured fanlights.
 for x in (-4,0,4):
  for u in span(-1,2):
   for z in span(-4,4):
    y=17-u
    _seat(a,x+u,z,y-1,SKY if z%4 else WALNUT)
    a.p(x+u,y,z,TIN if z%4 else HARD)
 for i,k in enumerate(['red','orange','yellow','lime','light_blue','blue','purple']):
  x=i-3
  h=13-abs(x)
  _seat(a,x,a.d+1,h,LIME)
  a.col(x,a.d+1,10,h,k+'_stained_glass')
  a.col(x,a.d,10,h,SUN)
  a.p(x,h+1,a.d+1,COP)

def _potter(a):
 # Two bottle kilns in contrasting glazed bands.
 for x,y in ((-5,23),(4,20)):
  for j in span(0,7):
   r=2 if j<=3 else 1
   for u in span(-r,r):
    for v in span(-r,r):
     if abs(u)+abs(v)>r+1:continue
     k=[RUSSET,BERRY,COP,TIN,OCHRE,RUSSET,RUSSET,PLINTH][j]
     if not j:_seat(a,x+u,v,y-7,k)
     else:a.p(x+u,y+j-7,v,k)
  a.p(x,y,0,INK)
  for t in range(3):a.p(x+t//2,y+t+1,0,'web')
 _screen(a,3,LIME)
 _mark(a,'jug',9,a.d+2)

def _chapel(a):
 _screen(a,5,ASH,4)
 colors=['red_stained_glass',AMBER,'lime_stained_glass',SKY,'blue_stained_glass','purple_stained_glass']
 _rosette(a,0,16,a.d+2,5,colors)
 for side in (-1,1):
  x=side*7
  _pavilion(a,x,5,15,2,FIR,colors[3+side],LIME,True)
  for z in (-7,-4,-1):
   _dormer(a,side*5,z,13,FIR,colors[z%6],ASH,1,1)
 _pavilion(a,0,-4,18,2,PATINA,SKY,ASH)
 _mark(a,'star',21,a.d+2)

_SHOPS={
 '晨露花房':_greenhouse,'郁金香苗圃':_tulips,
 '海风鲜铺':_fish,'果蔬商行':_barn,
 '麦穗烘焙坊':_bakery,'榛果咖啡馆':_coffee,'暖锅食堂':_hearth,'葡萄气泡屋':_vine,
 '木作间':_joiner,'赤炉锻造厂':_forge,'行囊皮具铺':_leather,'矿石陈列室':_mineral,
 '星尘图书室':_library,'航图与信笺':_navigator,'月桂药房':_apothecary,'星轨观象台':_observatory,
 '西翼客舍':_inn,'东翼客舍':_inn,'羊毛合奏厅':_music,'冬青礼物屋':_gift,
 '风色画室':_artist,'陶匠之家':_potter,'虹彩礼堂':_chapel,
}

def facades():
 for j,(i,n,x,z,q,r,d,h,style) in enumerate(footprints):
  a=L(x,z,q,n)
  a.r,a.d,a.h,a.style=r,d,h,style
  a.long=style in ('long','barn')
  a.gable=style in ('gable','cottage','shop','loft')
  _roof(a,j)
  _SHOPS[n](a)
