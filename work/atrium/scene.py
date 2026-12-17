"""Architectural coordinates are in blocks. Local wall faces +z, relative up is +y, floor y=0."""
from common import *
import numpy as np
C=read(WORK/'CAT.json')
SP=read(WORK/'SPECIAL.json')
all_ids=list(CAT)+sorted(set(p.stem for p in (BP/'blocks').glob('*.json'))-CAT.keys())
index={k:i for i,k in enumerate(all_ids,1)}
Y=63
DIRS=['north','east','south','west']
DX=[1,0,-1,0]
DZ=[0,1,0,-1]
def rot(x,z,q):
 return (x*DX[q]-z*DZ[q],x*DZ[q]+z*DX[q])
def normal(q):return (-DZ[q%4],DX[q%4])
def rng(x,y,z,a=0):
 return ((x*73856093^y*19349663^z*83492791^a*982451653)*25472413 & 0x7fffffff)%10007
def span(a,b):return range(a,b+1)
# Zone centre, name, short name, accent, heading, floor, highlights.
Z=[
 (0,0,'花时中庭','中庭','§6','琥珀钟楼','yellow','樱树喷泉 · 导览台 · 环廊观景'),
 (-64,-64,'春芽温室','温室','§a','春芽花房','lime','花匠铺 · 多肉花室 · 睡莲池'),
 (0,-64,'晴潮鱼市','鱼市','§b','晴潮港湾','light_blue','灯塔 · 码头鱼铺 · 果蔬市集'),
 (64,-64,'麦香食街','食街','§e','炉边面包房','orange','烘焙坊 · 咖啡馆 · 河畔餐吧'),
 (64,0,'琥珀工坊','工坊','§c','琥珀工坊','red','木工铺 · 锻造厂 · 皮具铺'),
 (64,64,'暮色书院','书院','§d','星图书院','purple','阅览室 · 制图室 · 观星药房'),
 (0,64,'织光旅舍','旅舍','§f','织光旅舍','pink','六间客房 · 灯饰店 · 南门'),
 (-64,64,'初雪玩具街','玩具','§3','初雪剧场','cyan','玩偶舞台 · 雪松小屋 · 礼物铺'),
 (-64,0,'彩陶花窗馆','花窗','§9','风色画廊','blue','陶艺作坊 · 花窗长厅 · 画室'),
 (384,0,'筑梦庭院','创作','§2','自由建造场','green','128 × 128 空地 · 试装墙 · 返回展馆')]
def zone(x,z):
 if x>=240:return 9
 edge=Z[3][0]//2
 u=1 if x>edge else -1 if x<-edge else 0
 v=1 if z>edge else -1 if z<-edge else 0
 return {(0,0):0,(-1,-1):1,(0,-1):2,(1,-1):3,(1,0):4,(1,1):5,(0,1):6,(-1,1):7,(-1,0):8}[u,v]
# Underlying y is -2 through +69. Flat terrain has grass at y=-3.
V=np.zeros((640,320,72),np.uint16)
def origin():return V.shape[1]//2
def resize(radius):
 # Resize in place so imported scene references stay valid.
 assert not placements and radius>=160 and radius%16==0
 V.resize((480+radius,2*radius,72),refcheck=False)
 V.fill(0)
pal=[]
blocks={}
@lru_cache(None)
def B(name,**states):
 n=name if ':'in name else 'minecraft:'+name
 if n.endswith('_log'):states.setdefault('pillar_axis','y')
 if n.endswith('_leaves') or n.endswith('leaves_flowered'):states.setdefault('persistent_bit',True)
 k=n,tuple(sorted(states.items()))
 if k not in blocks:
  blocks[k]=len(pal);pal.append((n,dict(states)))
 return blocks[k]
B('air')
@lru_cache(None)
def code(x):return B(x) if type(x)==str else int(x)
def peek(x,y,z):return int(V[x+origin(),z+origin(),y+2])
def at(x,y,z):return pal[peek(x,y,z)][0].split(':',1)[1]
def put(x,y,z,b):
 assert -origin()<=x<=479 and -origin()<=z<origin() and -2<=y<70,(x,y,z)
 V[x+origin(),z+origin(),y+2]=code(b)
def fill(x,y,z,u,v,w,b):
 if x>u:x,u=u,x
 if y>v:y,v=v,y
 if z>w:z,w=w,z
 assert -origin()<=x<=u<480 and -origin()<=z<=w<origin() and -2<=y<=v<70,(x,y,z,u,v,w,b)
 V[x+origin():u+origin()+1,z+origin():w+origin()+1,y+2:v+3]=code(b)
def name(p):return pal[p][0].split(':',1)[1]
def slab(k,top=False):return B(k+'_slab',**{'minecraft:vertical_half':'top' if top else 'bottom'})
def stairs(k,up,inv=False):return B(k+'_stairs',weirdo_direction=[3,0,2,1][up%4],upside_down_bit=bool(inv))
def log(k,axis='y'):return B(k+'_log',pillar_axis=axis)
HANG=B('lantern',hanging=True)
BAR=B('barrel',facing_direction=1)
placements=[];reserved={};overlap=[];labels=[];spots=[];info=[];furniture=[];fixtures=[];food=[];portals=[];footprints=[]
passthru={'air','water','moss_carpet'}
def dk(i):return all_ids[i-1] if isinstance(i,int)else i
def decorate(i,x,y,z,q=0,room='',allow=False,aux=None):
 k=dk(i);i=index[k]
 m=C[k] if k in C else dict(facing=False,count=1,shutters=False,direction='up',face='north',mount='floor')
 st={}
 if m['facing']:st['minecraft:cardinal_direction']=DIRS[(q+DIRS.index(m['face']))%4]
 if aux:st.update(aux)
 if i in [991,992,1007,1008]:assert m['count']==2
 cells=[]
 if k in SP:
  for j,(a,b,c)in enumerate(SP[k]):cells.append((a,b,c,{'mzc:piece':j}))
 elif m['shutters']:
  cells=[(-1,0,0,{'mzc:panel':1}),(1,0,0,{'mzc:panel':2})]
 elif m['count']>1:
  a,b,c={'north':(0,0,-1),'east':(1,0,0),'up':(0,1,0),'down':(0,-1,0)}[m['direction']]
  for j in range(m['count']):cells.append((a*j,b*j,c*j,{'minecraft:multi_block_part':j}))
 else:cells=[(0,0,0,{})]
 rec=[i,x,y,z,q%4,room,[]]
 for a,b,c,s in cells:
  u,w=rot(a,c,q%4)
  loc=(x+u,y+b,z+w)
  v=B('mzc:'+k,**{**st,**s})
  before=at(*loc)
  if loc in reserved or (before not in passthru and not allow):overlap.append((loc,i,room,before,reserved.get(loc,(-1,''))[:2]))
  reserved[loc]=(i,room,v)
  put(*loc,v)
  rec[-1].append([*loc,v])
 placements.append(rec)
 return rec
class L:
 def __init__(self,x=0,z=0,q=0,room=''):
  self.x=x;self.z=z;self.q=q%4;self.room=room
 def xz(self,x,z):
  a,b=rot(x,z,self.q);return self.x+a,self.z+b
 def xyz(self,x,y,z):
  a,b=self.xz(x,z);return a,y,b
 def sub(self,x,z,q=0,room=None):
  return L(*self.xz(x,z),self.q+q,self.room if room is None else room)
 def p(self,x,y,z,b):put(*self.xyz(x,y,z),b)
 def hollow(self,x,y,z,b):
  if not peek(*self.xyz(x,y,z)): self.p(x,y,z,b)
 def get(self,x,y,z):return at(*self.xyz(x,y,z))
 def timber(self,k,axis='x'):
  assert k.endswith('_log')
  return B(k,pillar_axis={'x':'z','z':'x','y':'y'}[axis] if self.q%2 else axis)
 def box(self,x,y,z,u,v,w,b):
  if isinstance(b,str) and b.endswith('_log') and y==v and (x!=u or w!=z):
   b=self.timber(b,'x' if abs(x-u)>=abs(z-w) else 'z')
  fill(*self.xyz(x,y,z),*self.xyz(u,v,w),b)
 def flat(self,x,z,u,w,y,b):self.box(x,y,z,u,y,w,b)
 def col(self,x,z,y,v,b):self.box(x,y,z,x,v,z,b)
 def stair(self,x,y,z,k,d,inv=False):self.p(x,y,z,stairs(k,d+self.q,inv))
 def beam(self,x,y,z,u,w,k='spruce'):
  assert x==u or z==w
  self.box(x,y,z,u,y,w,self.timber(k+'_log','x'if x!=u else 'z'))
 def d(self,i,x,y,z,q=0,allow=False,aux=None,room=None):
  return decorate(i,*self.xyz(x,y,z),(q+self.q)%4,self.room if room is None else room,allow,aux)
 def row(self,seq,x,y,z,step=1,q=0,allow=False):
  for j,i in enumerate(seq):
   if i:self.d(i,x+j*step,y,z,q,allow)
 def hang(self,x,z,top,base,chain='iron_chain'):
  if top>base:self.col(x,z,base+1,top,chain)
  self.p(x,base,z,HANG)
 def sign(self,x,y,z,text,q=0,wood='birch',glow=False):
  f=[3,4,2,5][(self.q+q)%4]
  self.p(x,y,z,B(wood+'_wall_sign' if wood!='oak' else 'wall_sign',facing_direction=f))
  labels.append([*self.xyz(x,y,z),text,int(glow),f])
 def stand(self,x,y,z,text,q=0,wood='birch',glow=False):
  self.p(x,y,z,B(wood+'_standing_sign'if wood!='oak'else 'standing_sign',ground_sign_direction=((self.q+q)*4)%16))
  labels.append([*self.xyz(x,y,z),text,int(glow),-1])
 def spot(self,x,y,z,tx,ty,tz,title):
  spots.append([title,*self.xyz(x,y,z),*self.xyz(tx,ty,tz)])
 def ring(self,r,y,z,b):
  for a in (-r,r):
   self.box(a,y,-z,a,y,z,b);self.box(-r,y,a,r,y,a,b)
 def tile(self,x,y,z,u,v,w,i):
  for a in span(min(x,u),max(x,u)):
   for b in span(min(y,v),max(y,v)):
    for c in span(min(z,w),max(z,w)):
     self.d(i,a,b,c,allow=True)
 def labelpoint(self,x,y,z,text,q=0,kind='guide'):
  s=self.sub(x,z,q)
  s.p(0,y,0,'chiseled_quartz_block')
  s.sign(0,y,1,text,wood='darkoak',glow=True)
  for k in [0,1]:portals.append([*s.xyz(0,y,k),kind])
def hall(i):return L(Z[i][0],Z[i][1],0,Z[i][2])
def catalog():
 return set(range(1,len(all_ids)+1))-set(r[0]for r in placements)
def registry():
 return dict(blocks=pal,placed=placements,signs=labels,spots=spots,rooms=footprints,portals=portals,items=fixtures)
def check():
 bad=[(pos,mid,room,name(v),at(*pos))for pos,(mid,room,v)in reserved.items() if peek(*pos)!=v]
 bust=[(x,y,z,txt,at(x,y,z))for x,y,z,txt,g,f in labels if not at(x,y,z).endswith('sign')]
 print('Total',np.count_nonzero(V),'decor',len(placements),'unique',len(set(p[0] for p in placements)),'states',len(pal),'overlap',len(overlap),'lost',len(bad),'signs',len(labels),'sign lost',len(bust))
 save(WORK/'clashes.json',dict(overlap=overlap,lost=bad,signs=bust))
 for l in (overlap,bad,bust):
  if l:print(l[:8])
 return not any((overlap,bad,bust))
def dump():
 save(WORK/'world.json',registry())
 np.save(WORK/'world.npy',V)
def restore():
 data=read(WORK/'world.json')
 pal[:]=data['blocks'];V[:]=np.load(WORK/'world.npy')
 blocks.clear()
 for j,(k,v) in enumerate(pal):blocks[k,tuple(sorted(v.items()))]=j
 for a,k in [(labels,'signs'),(placements,'placed'),(spots,'spots'),(footprints,'rooms'),(portals,'portals'),(fixtures,'items')]:a[:]=data[k]
 for i,x,y,z,q,r,cells in placements:
  for a,b,c,v in cells:reserved[a,b,c]=i,r,v


