"""Calculate valid viewpoints from the actual layout. No teleport destination relies on an empty, generated world."""
from scene import *
from scipy.ndimage import label
HINTS=read(WORK/'HINTS.json')
def walking():
 # Require two completely empty cells and a solid, flush, dry floor.
 valid=np.array([k not in ('minecraft:air','minecraft:water') and not k.endswith(('_stairs','_slab','_fence','_wall','_sign')) for k,st in pal])
 space=(V[:,:,3:5]==0).all(axis=2)&valid[V[:,:,2]]
 a,n=label(space)
 for z in range(9):
  x,y=Z[z][:2]
  print(z,'connected',np.count_nonzero(a[x+origin()-32:x+origin()+32,y+origin()-32:y+origin()+32]==a[origin(),origin()+18]),end='; ')
 print()
 return a==a[origin(),origin()+18]
def pos(x,y,z):return (x+.5,y,z+.5)
def surface(k,q,x,y,z):
 b=bp(k)['components'].get('minecraft:selection_box')
 if isinstance(b,dict):
  ox,oy,oz=b['origin'];sx,sy,sz=b['size']
  u,w=rot(-(ox+sx*.5)/16,(oz+sz*.5)/16,q)
  return x+.5+u,y+(oy+sy*(.20 if k in {dk(28),dk(29),dk(30)} else .5))/16,z+.5+w
 return pos(x,y+.5,z)
def line(eye,t,own,palette=pal):
 # Aim with a 1.62 block player eye height. Account for partly filled blocks.
 x,y,z=eye;a,b,c=t
 div=math.ceil(7*max(abs(a-x),abs(b-y),abs(c-z)))
 seen=set()
 for i in range(1,div):
  f=i/div;u=x+(a-x)*f;v=y+(b-y)*f;w=z+(c-z)*f
  g=math.floor(u),math.floor(v),math.floor(w)
  if g in own:continue
  k=peek(*g)
  if not k:continue
  n,st=palette[k]
  if n=='minecraft:water':continue
  if n.startswith('mzc:'):
   r=n[4:]
   if r.startswith('glass_')and r in all_ids[1029:1042]:seen.add((g,1));continue
   p=bp(r)['components'].get('minecraft:selection_box')
   if isinstance(p,dict):
    d=st.get('minecraft:cardinal_direction')
    face=C.get(r,{}).get('face','north')
    q=(DIRS.index(d)-DIRS.index(face))%4 if d else 0
    dx,dz=rot(u-g[0]-.5,w-g[2]-.5,(-q)%4)
    if any(e<l-.015 or e>l+h+.015 for e,l,h in zip((-dx*16,(v-g[1])*16,dz*16),p['origin'],p['size'])):continue
   seen.add((g,3))
  elif 'glass'in n or n.endswith('sign'):seen.add((g,1))
  elif n.endswith('_slab')and ((v%1)>=.5)==(st.get('minecraft:vertical_half')!='top'):continue
  elif n.endswith(('chain','_fence','_leaves','lantern','waterlily')):seen.add((g,3))
  else:return 90
 return sum(t[1]for t in seen)
def approaches(a,can):
 i,x,y,z,q,r,cells=a
 if x>200 or y>=9 or r=='暮潮听音室':return []
 k=dk(i);face=C.get(k,{}).get('mount','floor')
 l,m=normal(q)
 own={tuple(c[:3])for c in cells}
 out=[]
 u,v,w=next((a[:3]for a in cells if a[:3]==[x,y,z]),cells[0][:3])
 target=surface(k,q,u,v,w)
 # The shutter handle can be on either side of the centre pane.
 if C.get(k,{}).get('shutters'):target=(u+.5,v+.5,w+.5)
 radius=2.4 if y>=3 or len(cells)>1 else 2.0
 for dx in range(-5,6):
  for dz in range(-5,6):
   d=math.hypot(dx,dz)
   if d<.95 or d>5.2:continue
   sx,sz=u+dx,w+dz
   if not can[sx+origin(),sz+origin()]:continue
   eye=pos(sx,2.62,sz)
   forward=(dx*l+dz*m)/d
   if face=='wall'and forward<.06:continue
   if 810<=i<960:pref=abs(forward-.5)*3
   elif 1009<=i<=1059:pref=(1-abs(forward))*1.6
   else:pref=(1-forward)*(2.7 if face=='wall' else 1.5 if face=='floor' else .65)
   cost=abs(d-radius)+pref+(1.3 if d<1.4 else 0)
   if math.dist(eye,target)>5.4:cost+=2
   if zone(sx,sz)!=zone(x,z):cost+=1.8
   if abs(x)>93 or abs(z)>93:cost+=.6
   if r.startswith('商号')and i<810:cost+=.9
   if i>=1030 and y==0:cost+=3
   if i>=1030 and y>0:cost+=abs(y-(3 if i<=1042 else 2))*.8
   if r=='潮池观察窗'and i==1032:cost+=4
   out.append((cost,sx,sz,target,own))
 return out
def choose(id,options):
 result=None
 for v,pl in sorted(options,key=lambda a:a[0][0]):
  cost,sx,sz,target,own=v
  if result is not None and cost>result[0]+.1:break
  opacity=line(pos(sx,2.62,sz),target,own)
  score=cost+opacity*1.8
  candidate=(score,opacity,sx,sz,target,pl)
  if result is None or score<result[0]:result=candidate
 return result
def spawnfile():
 can=walking()
 for n,x,y,z,*_ in spots:
  ok=can[x+origin(),z+origin()] if y==1 and x<240 else peek(x,y-1,z)and not peek(x,y,z)and not peek(x,y+1,z)
  if not ok:print('bad spot',n,x,y,z)
 opt=collections.defaultdict(list)
 for a in placements:
  for p in approaches(a,can):opt[a[0]].append((p,a))
 data=[];miss=[];issues=[]
 for i,k in enumerate(all_ids,1):
  c=choose(i,opt[i])
  if not c:miss.append([i,k,next(a[1:6]for a in placements if a[0]==i)]);continue
  score,opaque,sx,sz,target,(idx,x,y,z,q,r,cells)=c
  if opaque>1 or score>8:issues.append([i,k,r,round(score,1),opaque,[sx,sz],[x,y,z]])
  data.append(dict(i=i,k=k,zone=zone(x,z),room=r,loc=[x,y+63,z],stand=[sx+.5,64,sz+.5],aim=[round(t,3)for t in (target[0],target[1]+63,target[2])],cost=round(score,2),occlusion=opaque))
 print('chosen',len(data),'occlusion',collections.Counter(d['occlusion']for d in data),'missing',len(miss),miss[:12],'\nissues',len(issues),str(issues[:15])[:1300])
 save(WORK/'nav.json',data);save(WORK/'vis.json',dict(missing=miss,issues=issues))
 print('room counts',collections.Counter(d['zone']for d in data))
if __name__=='__main__':
 restore();spawnfile()
