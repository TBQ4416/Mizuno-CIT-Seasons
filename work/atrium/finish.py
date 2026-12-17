"""Second-fix carpentry, roof glazing and small furnished scenes."""
from rooms import *
def skylights():
 # The vault ends face a shorter adjoining bay or the exterior. Make each
 # terminus a fanlight, leaving the stepped arc and its cap completely visible.
 for i in range(1,9):
  a=hall(i).sub(0,0,1 if i in (2,4,6,8) else 0)
  for sign in (-1,1):
   z=sign*32
   for x in span(-30,30):
    t=max(abs(x),20)
    top=20+round(12*math.sqrt(1-(t/32)**2))
    for y in range(21,top):
     k='glass'
     if x%8==0:k='spruce_log'
     elif y==21 or y+1==top:k=a.timber('dark_oak_log')
     elif abs(x)<5:
      d=abs(x)+abs(y-25)
      if d==3:k=TRIM
      if d<3:k=Z[i][6]+'_stained_glass'
     a.hollow(x,y,z,k)
   a.p(0,25,z,SUN)
   for x in [-16,16]:
    a.p(x,24,z,LAMP);a.p(x,25,z,TRIM)
 # Four floating end braces at the corners of the square mezzanine get real posts.
 for q in range(4):
  a=L(0,0,q)
  a.col(-24,-24,12,24,'spruce_log')
  for h in [12,16,18,23]:a.p(-24,h,-24,TRIM)
  for t in [-23,-22]:
   a.p(t,16,-24,stairs('spruce',3+q,True)if t==-23 else slab('spruce',True))
   a.p(-24,16,t,stairs('spruce',q,True)if t==-23 else slab('spruce',True))
  a.hang(-23,-23,24,15)
 # Ensure suspension points physically touch the roof. Add a brass detail on long runs.
 for u,v,w in np.argwhere(V==B('iron_chain')):
  x,z,y=map(int,(u-origin(),v-origin(),w-2))
  if peek(x,y+1,z):continue
  support=next((j for j in range(y+1,67) if peek(x,j,z)),None)
  assert support is not None,(x,y,z)
  for j in range(y+1,support):put(x,j,z,GOLD if j==support-1 and support-y>4 else 'iron_chain')
def windows(towers=True):
 # Shaded, recessed tower windows. The shafts have a real sill, backing and lamps.
 for x,z,h,r in [(x,z,28 if abs(x)==abs(z)else 25,4 if abs(x)==abs(z)else 3)for x in [-96,-32,32,96]for z in [-96,-32,32,96]if abs(x)!=32 or abs(z)!=32]+[(-15,99,32,4),(15,99,32,4)]:
  if not towers:break
  for q in range(4):
   a=L(x,z,q)
   for u in range(-r+1,r,2):
    for j in span(4,h-10):
     if a.get(u,j,-r)!='glass':continue
     if a.get(u,j,1-r)in (ASH,TRIM):a.p(u,j,1-r,0)
     if a.get(u,j,2-r)in (ASH,TRIM):a.p(u,j,2-r,WALNUT)
    for j in range(5,h-9,7):
     if a.get(u,j,-r)=='glass'and a.get(u,j,1-r)=='air':a.p(u,j,1-r,SUN)
    for j in [8,15,22]:
     if j<h-9 and a.get(u,j,-r)=='glass':a.p(u,j,-r,a.timber('spruce_log'))
   for v in range(-r+2,r-1):
    for j in span(h-4,h-2):
     if a.get(v,j,-r)=='yellow_stained_glass':a.p(v,j,1-r,SUN if v==0 and j==h-3 else 0)
 # Runners and the pointed ties beneath the pitched roofs.
 for i,n,x,z,q,r,d,h,style in footprints:
  s=L(x,z,q,n)
  if style not in ('glass','hip'):
   for t in (-1,1):
    a=s.sub(0,0,1 if style in ('long','barn')else 0)
    w=d if style in ('long','barn')else r
    l=r if style in ('long','barn')else d
    bz=(l-2)*t
    for u in range(-w+1,w):
     top=h+((w+1-abs(u))//(2 if style=='shop' else 1))
     a.hollow(u,top-1,bz,a.timber('spruce_log')if abs(u)>=2 else WALNUT)
    a.hollow(0,h+1,bz,LAMP)
    for v in span(h+2,h+(w+1)//(2 if style=='shop'else 1)):
     a.hollow(0,v,bz,'dark_oak_fence')
def bark():
 # A living branch has bark over its full surface. Use the all-bark variants
 # only in the tree crowns, preserving the exact axis of the underlying limb.
 types=[i for i,(k,s)in enumerate(pal)if k in ('minecraft:cherry_log','minecraft:spruce_log','minecraft:birch_log','minecraft:oak_log','minecraft:dark_oak_log')]
 for a,b,t in np.argwhere(np.isin(V,types)):
  x,z,y=map(int,(a-origin(),b-origin(),t-2));k,st=pal[int(V[a,b,t])]
  wood=k.split(':')[1][:-4]
  if y<2:continue
  lobby=abs(x)<=12 and abs(z)<=12 and y>=2 and wood in ('cherry','dark_oak')
  if not lobby and wood!='cherry':
   if abs(x)<105 and abs(z)<105:continue
   if wood!='oak' and wood!='birch':continue
   if x>260 and z<83 and abs(x-384)<70:continue
  put(x,y,z,B(wood+'_wood',pillar_axis=st['pillar_axis']))
def suites():
 # Each room gives a different imaginary guest a work surface, shelf and reading corner.
 types=[
 ('晨橡', [315,626,518],[613,610,608],284,645,135),
 ('松影', [517,606,287],[315,219,579],298,647,131),
 ('小熊', [171,184,165],[212,183,211],219,210,135),
 ('铁艺', [493,578,202],[575,576,574],296,643,139),
 ('风铃', [315,626,293],[587,588,589],294,645,137),
 ('夜航', [636,628,637],[609,639,613],301,640,143)]
 for idx,(title,left,right,plant,art,light) in enumerate(types):
  j=idx//3;u=(idx%3-1)*14
  a=L(16 if j else -16,Z[6][1],1 if j else 3,title+'房').sub(u,0)
  w=['oak','spruce','birch','jungle','acacia','dark_oak'][idx]
  # Freestanding storage wall to the right of the bed.
  b=a.sub(6,-5,1)
  for t in [-2,2]:
   b.col(t,0,1,5,w+'_log');b.p(t,1,0,PLINTH)
  b.beam(-2,5,0,2,0,w)
  b.box(-1,1,0,1,1,0,w+'_planks')
  b.box(-1,3,0,1,3,0,slab(w,True))
  b.row(left,-1,2,0);b.row(right,-1,4,0)
  b.d(light,2,3,1)
  a.d(light,5,3,-6)
  # Inset window seat and its hanging picture. Keep both sides of the bed accessible.
  a.d(plant,-5,1,-5)
  c=a.sub(-6,-5,3)
  c.d(art,0,4,0)
  for t in [-1,1]:c.d(314,t,4,0)
  for t in [-1,1]:c.d(33,t,1,0)
  a.beam(-6,5,-3,-6,-7,w)
  a.beam(-5,7,-5,5,-5,w)
  for t in [-4,4]:a.hang(t,-5,6,4)
  a.d(303,-3,1,-6)
  a.d(315,3,1,-6)
  a.col(-5,-7,1,5,w+'_log');a.col(5,-7,1,5,w+'_log')
  a.beam(-5,6,-7,5,-7,w)
  a.hang(0,-7,5,4)
  for t in [-4,4]:a.d(278 if j else 272,t,2,-8)
  a.p(-5,0,-3,LAMP);a.p(5,0,-3,LAMP)
def tint():
 # Keep wide picture windows open. Leaded glass marks the jambs, gables and
 # the whole lantern roof, so daylight still reaches the furnished scenes.
 theme={
  '晨露花房':'lime','郁金香苗圃':'pink','海风鲜铺':'light_blue','果蔬商行':'yellow',
  '麦穗烘焙坊':'yellow','榛果咖啡馆':'brown','暖锅食堂':'orange','葡萄气泡屋':'magenta',
  '木作间':'brown','赤炉锻造厂':'red','行囊皮具铺':'orange','矿石陈列室':'gray',
  '星尘图书室':'purple','航图与信笺':'light_blue','月桂药房':'lime','星轨观象台':'blue',
  '西翼客舍':['yellow','lime','pink'],'东翼客舍':['gray','light_gray','purple'],
  '羊毛合奏厅':'red','冬青礼物屋':'lime','风色画室':'light_gray','陶匠之家':'orange','虹彩礼堂':'purple'}
 counts={}
 for i,n,x,z,q,r,d,h,style in footprints:
  a=L(x,z,q,n);colors=theme[n];tally=collections.Counter()
  def ispane(x,y,z):
   k=a.get(x,y,z)
   return k=='glass'or k.endswith('_stained_glass') or k.startswith('glass_') and not k.startswith('glass_bottle_')
  def paint(x,y,z,c):
   if a.xyz(x,y,z)in reserved:return
   a.p(x,y,z,B('mzc:glass_'+c));tally[c]+=1
  for u in span(-r,r):
   for v in span(-d,d):
    # For pitched roofs, leave rooms below the ridge untouched.
    edge=abs(u)==r or abs(v)==d
    cap=style in ('hip','glass') and abs(u)<r and abs(v)<d
    if not (edge or cap):continue
    col=colors if type(colors)==str else colors[int(u>=-7)+int(u>7)]
    for y in span(2 if edge else h+1,h+min(r,d)+1):
     if not ispane(u,y,v):continue
     if y>=h:
      colour=col if style!='glass' or y==h+min(r,d)-1 or abs(u)%4==1 and abs(v)%4==1 else 'cyan'
     else:
      dx,dz=(1,0)if abs(v)==d else(0,1)
      # A one-column light or outer jamb gets stained glass. Wider lights
      # retain one continuous, colourless central window.
      frame=not all(ispane(u+b*dx,y,v+b*dz)for b in (-1,1))
      colour=col if frame else 'cyan'
     paint(u,y,v,colour)
  counts[n]=tally
 save(WORK/'tints.json',counts)
 assert all(all(tally[c] for c in (theme[n]if type(theme[n])is list else [theme[n]]))for n,tally in counts.items()),counts
def finish():
 skylights();windows();suites();bark();tint()
