from garden import *
def desk(s,x,z,seq,wood='spruce',y=1,step=1,style='bar'):
 # Worktops. Keep wall space behind and a clear approach in front.
 n=(len(seq)-1)*step+1
 for j in range(n):
  k=wood+'_planks'
  if style=='bar' and j%4==0:k='stripped_'+wood+'_log'
  if style=='stone':k='smooth_sandstone'if j%3 else 'cut_sandstone'
  if style=='open':
   k=stairs(wood,((3 if not j else 1)+s.q)%4,True)if j in [0,n-1]else slab(wood,True)
  if style=='crate':k=BAR if j%3 else 'stripped_'+wood+'_log'
  s.p(x+j,y,z,k)
  if y>1:s.col(x+j,z,1,y-1,wood+'_planks')
 s.row(seq,x,y+1,z,step)
def shelf(s,x,z,seq,h=3,wood='spruce',step=1):
 s.box(x,h,z,x+(len(seq)-1)*step,h,z,slab(wood,True))
 s.row(seq,x,h+1,z,step)
def rug(s,x,z,r,t,color,border='brown'):
 for a in span(-r,r):
  for b in span(-t,t):
   k=color if abs(a)<r and abs(b)<t else border
   if abs(a)==r and abs(b)==t:k='white'
   if a==b==0 and r>1 and t>1:k=border
   s.p(x+a,0,z+b,k+'_wool')
def cabinet(s,x,z,items,wood='spruce'):
 for j,k in enumerate(items):
  s.p(x+j,1,z,wood+'_planks')
  s.p(x+j,2,z,slab(wood))
  s.d(k,x+j,1,z+1)
def boards(s,items,x=-5,y=3,z=0,step=2):
 s.row(items,x,y,z,step)
def setwindow(s,x,w,c=0,lo=2,h=3):
 if c>=1030:
  s.tile(x,lo,-1,x+w-1,lo+h-1,-1,c)
 else:s.box(x,lo,-1,x+w-1,lo+h-1,-1,c or 'glass')
def gable(s,r,d,h,roof,wall,glass,trim='spruce',slope=1,loft=True):
 # Triangular timber faces and deep eaves. The ridge has raised ends and flashing.
 for u in span(-r-1,r+1):
  step=(r+1-abs(u))//slope
  y=h+step
  for b in [-d,d]:
   if step>0:
    s.col(u,b,h,y-1,wall)
    if u==0 or step==1:s.col(u,b,h,y-1,trim+'_log')
    if loft and 0<abs(u)<=2 and step>2:s.col(u,b,h+1,min(h+3,y-1),glass)
   if u%4==0:s.p(u,h-1,b,s.timber('stripped_'+trim+'_log'))
  if u==0:
   s.box(u,y,-d-1,u,y,d+1,trim+'_planks')
   s.box(u,y+1,-d,u,y+1,d,slab(trim))
   for k in (-d-1,d+1):s.p(0,y+1,k,slab('dark_oak',True))
  else:
   for z in span(-d-1,d+1):
    edge=abs(z)==d+1
    k=trim if edge else roof
    if (r+1-abs(u))%slope==0:s.stair(u,y,z,k,1 if u<0 else 3)
    else:s.p(u,y,z,{'dark_prismarine':'dark_prismarine','stone_brick':'stone_bricks','deepslate_tile':'deepslate_tiles','brick':'brick_block','mud_brick':'mud_bricks'}.get(k,k if 'copper'in k else k+'_planks'))
    if step and edge:s.p(u,y-1,z,trim+'_planks')
   if abs(u)==r+1:
    s.box(u,h-1,-d-1,u,h-1,d+1,slab(trim,True))
 if loft:
  s.beam(-r,h-1,0,r,0,trim);s.beam(0,h-1,-d,0,d,trim)
def hip(s,r,d,h,roof,trim='spruce',glass=False):
 # A truncated roof with a raised ridge skylight.
 steps=min(r,d)-2
 for t in range(steps+1):
  a,b=r+1-t,d+1-t
  for sign in [-1,1]:
   for x in span(-a,a):
    k=trim if abs(x)==a else roof
    s.p(x,h+t,sign*b,'glass'if glass and abs(x)%4 and t else stairs(k,s.q+(0 if sign>0 else 2)))
   for z in span(-b+1,b-1):
    s.p(sign*a,h+t,z,'glass'if glass and abs(z)%4 and t else stairs(roof,s.q+(3 if sign>0 else 1)))
 y=h+steps+1
 s.flat(-a+1,-b+1,a-1,b-1,y,'glass')
 for x in [-a+1,a-1]:s.beam(x,y,-b+1,x,b-1,trim)
 for z in [-b+1,b-1]:s.beam(-a+1,y,z,a-1,z,trim)
 s.beam(-r,h-1,0,r,0,trim);s.beam(0,h-1,-d,0,d,trim)
def chimney(s,x,z,h,side='brick_block'):
 s.box(x-1,1,z,x+1,5,z,side)
 s.col(x,z,2,h,side)
 for y in [4,h-2]:s.p(x,y,z,'chiseled_stone_bricks')
 for k in [-1,1]:s.stair(x+k,5,z,'stone_brick',1 if k<0 else 3)
 s.p(x,h+1,z,slab('stone_brick'))
def house(i,n,x,z,q,r=8,d=6,h=7,style='gable',wood='spruce',roof='dark_prismarine',wall=CREME,glass='glass',base=ASH,floor=MAPLE,opening=1,shop=None,cloth=None,box=None):
 s=hall(i).sub(x,z,q,n)
 s.r=r;s.depth=d;s.h=h;s.wood=wood;s.wall=wall
 footprints.append([i,n,s.x,s.z,q,r,d,h,style])
 s.back=s.sub(0,-d+1);s.right=s.sub(r-1,0,1);s.left=s.sub(-r+1,0,3);s.front=s.sub(0,d-1,2);s.door=s.sub(0,d+1)
 s.flat(-r,-d,r,d,0,floor)
 for j in (1,-1):
  s.flat(-r+1,j*(d-1),r-1,j*(d-1),0,wood+'_planks')
  s.flat(j*(r-1),-d,j*(r-1),d,0,wood+'_planks')
 for t,(a,b)in enumerate([(r,d),(d,r),(r,d),(d,r)]):
  f=s.sub(0,0,t)
  f.box(-a,1,-b,a,h-1,-b,wall)
  f.box(-a,1,-b,a,1,-b,base)
  f.beam(-a,h-1,-b,a,-b,wood)
  for u in [-a,a]:
   f.col(u,-b,1,h,wood+'_log');f.p(u,1,-b,PLINTH)
  if t==2:
   f.box(-opening,1,-b,opening,4,-b,0)
   for u in [opening+1,-opening-1]:f.col(u,-b,1,h-1,wood+'_log')
   f.beam(-a,5,-b,a,-b,wood)
   for u in [-1,1]:
    f.stair(u*opening,4,-b,wood,1 if u>0 else 3,True)
    if opening+3<a:
     f.box(u*(opening+2),2,-b,u*(a-1),4,-b,glass)
     f.beam(u*(opening+2),1,-b,u*(a-1),-b,wood)
   continue
  if t==0:
   f.col(0,-b,2,h-1,wood+'_log')
   for u in (-a+3,a-3):f.box(u-1,2,-b,u+1,h-3,-b,glass)
  else:
   for j in [-a+2,a-2]:f.col(j,-b,2,h-3,glass)
   f.beam(-a,h-2,-b,a,-b,wood)
 if style in ('gable','cottage','shop','loft'):
  gable(s,r,d,h,roof,wall,glass,wood,2 if style=='shop' else 1)
 elif style in ('long','barn'):
  gable(s.sub(0,0,1),d,r,h,roof,wall,glass,wood,1)
  gable(s.sub(0,d-1),3,1,h,roof,wall,glass,wood,1,False)
 elif style in ('hip','glass','station'):hip(s,r,d,h,roof,wood,style=='glass')
 else:raise ValueError(style)
 # Ceiling tie beams and light pools; leave the centre navigable.
 for t in (-r+3,r-3):
  s.beam(t,h-1,-d,t,d,wood);s.hang(t,1,h-2,h-3)
  s.p(t,0,1,LAMP)
 for j in (-1,1):
  s.p(j*r,h-1,d+1,'dark_oak_planks')
  s.hang(j*r,d+1,h-2,4)
  s.p(j*(opening+1),1,d+1,slab('stone_brick'))
 s.beam(-r,h-1,d+1,r,d+1,wood)
 s.box(-opening,0,d,opening,0,d+2,wood+'_planks')
 s.sign(0,5,d+1,'✦ '+n+' ✦',wood='darkoak',glow=True)
 s.spot(0,1,d+4,0,2,0,n)
 if shop:s.d(shop,-opening-1,3,d+1)
 if cloth:
  colors=list(cloth)if isinstance(cloth,(tuple,list))else [cloth]
  for side in (-1,1):
   for j in range(opening+2,r):
    s.d(colors[(j-opening-2+(side==1))%len(colors)],j*side,4,d+1)
 if box:
  for side in (-1,1):
   for j in range(opening+2,r):
    s.d(box[side==1]if type(box)==tuple else box,j*side,2,d+1)
 return s
def piece(s,x,y,z,kind='spruce'):
 # Decorative woodworking rail in a bench façade
 s.p(x,y,z,'stripped_'+kind+'_log')
 s.p(x,y+1,z,slab(kind))
def booth(s,w,row,cloth,shop,wood='oak',flag=0,shade='red'):
 # Colour-striped market kiosk, back rail at z=-1, 2-block-deep canopy.
 for side in (-w,w):
  s.col(side,0,1,4,wood+'_fence')
  s.col(side,-2,1,4,wood+'_log')
 s.box(-w,4,-2,w,4,0,wood+'_planks')
 for t in span(-w,w):
  s.box(t,5,-2,t,5,0,('white' if t%2 else shade)+'_wool')
  if abs(t)<w:s.d(cloth[t%len(cloth)],t,4,1)
  if flag and abs(t)<w:s.d(flag,t,4,-3,2)
 s.p(0,4,-1,LAMP)
 desk(s,-w+1,0,row,wood,style='crate')
 s.d(shop,w,3,1) if shop else None
 for t in (-w,w):s.p(t,4,1,wood+'_planks')
def hall_signs(i,brands):
 # The pictorial trade signs project perpendicular to the column for viewing from both sides.
 s=hall(i)
 coords=[]
 for q in range(4):
  for u in (-24,-16,-8,8,16,24):coords.append((q,u))
 for j,(q,x)in enumerate(coords):
  if j>=len(brands)*6:break
  idx=810+(brands[j//6]-810)+25*(j%6)
  s.sub(0,0,q,'商号回廊 · '+Z[i][3]).d(idx,x,3,-29)
def arbor(s,w,z,h=5):
 for a in (-w,w):
  s.col(a,z,1,h,'spruce_fence');s.p(a,1,z,PLINTH)
 s.beam(-w-1,h,z,w+1,z)
 s.box(-w,h+1,z,w,h+1,z,'azalea_leaves')
 for a in (-w+1,w-1):s.p(a,h-1,z,HANG)
def treasures(s,x,y,z,q,items):
 s.p(x,y,z,B('chest',**{'minecraft:cardinal_direction':DIRS[(2+q+s.q)%4]}))
 fixtures.append([*s.xyz(x,y,z),items])
def repeat_wall(s,x,y,z,pattern,n):
 s.row([pattern[i%len(pattern)] for i in range(n)],x,y,z)

