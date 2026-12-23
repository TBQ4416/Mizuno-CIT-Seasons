from viewdata import *
from inspectdb import openCopy,get,last
def extract(saved='walks'):
 from inspectdb import assess
 response=assess(last(saved))
 assert not any(response[k] for k in ['issues','states','no_chunk','signs','missing_ids'])
compares={'==':operator.eq,'!=':operator.ne,'<':operator.lt,'>':operator.gt,'>=':operator.ge,'<=':operator.le}
def mol(expr,st):
 if isinstance(expr,bool):return expr
 for part in expr.split(' && '):
  ok=False
  for term in part.split(' || '):
   m=re.search(r"(!?)q\.block_state\('([^']+)'\)(?: ([!=><]+) ('\w+'|\d+|true|false))?",term)
   if not m:raise ValueError(term)
   inv,k,op,v=m.groups();u=st[k]
   if op:
    arg=v[1:-1] if v.startswith("'")else (v=='true'if v in ('false','true')else int(v))
    u=compares[op](u,arg)
   if bool(u)!=bool(inv):ok=True;break
  if not ok:return False
 return True
@lru_cache(32)
def readgeo(k):
 stem=k.removeprefix('geometry.mzc.')
 for p in [models/(stem+'.geo.json'),models/'decor'/(stem+'.geo.json'),models/'decor'/(stem.removeprefix('decor.')+'.geo.json')]:
  if p.exists():
   for g in read(p)['minecraft:geometry']:
    if g['description']['identifier']==k:return g
 raise FileNotFoundError(k)
def turn(v,cube):
 if not any(cube.get('rotation',[])):return v
 x,y,z=cube.get('pivot',(0,0,0))
 a,b,c=cube['rotation']
 return rotate(v,(-a,-b,c),(-x,y,z))
def custom(k,st):
 base=bp(k);comps=base['components'].copy()
 # Before these states existed shelves were upright and flower vessels empty.
 for state in ('mzc:wall_roll','mzc:flowers','mzc:surface'):
  if state in base['description'].get('states',{}) and state not in st:
   st={**st,state:0}
 # Use the combined model for a still. In game the glass is a separate synchronised skin.
 if 'mzc:glazed'in st:st={**st,'mzc:glazed':0}
 if 'mzc:ctm_a'in st:
  offset=st['mzc:ctm_a']+st['mzc:ctm_b']*8+st['mzc:ctm_c']*64
  # 482 is the fully buried cell; all six faces are culled by its neighbours.
  if 0<offset<=len(base['permutations']):comps.update(base['permutations'][offset-1]['components'])
 else:
  for rec in base.get('permutations',[]):
   if mol(rec['condition'],st):comps.update(rec['components'])
 rot=comps.get('minecraft:transformation',{}).get('rotation',[0,0,0])
 geometry=comps['minecraft:geometry'];mats=comps['minecraft:material_instances']
 if type(geometry)is str:geometry={'identifier':geometry}
 if geometry['identifier']=='geometry.mzc.connected_glass':
  cube({side:mats.get('pane_'+side,mats['*'])['texture']for side in faces},rot=rot[1])
  return 4,0
 visible={f:mol(c,st)for f,c in geometry.get('bone_visibility',{}).items()}
 geo=readgeo(geometry['identifier'])
 bones={b['name']:b for b in geo['bones']}
 for bone in bones.values():
  if not visible.get(bone['name'],True):continue
  for c in bone.get('cubes',[]):
   x,y,z=c['origin'];a,b,h=c['size']
   p=np.array(list(itertools.product([-x-a,-x],[y,y+b],[z,z+h])),float)
   p=turn(p,c)
   u=bone
   while u:
    p=turn(p,u);u=bones.get(u.get('parent'))
   p=rotate(p,rot,(0,8,0)) if any(rot)else p
   p=p/16+[.5,0,.5]
   for side,f in c['uv'].items():
    apply=mats.get(f.get('material_instance','*'),mats['*'])
    if isinstance(apply,str):apply=mats[apply]
    texture=apply['texture'];idx=tex(texture)
    u,v=f['uv'];w,h=f['uv_size']
    coords=(u+w,v+h,u,v)if side in ('up','down')else(u,v,u+w,v+h)
    quad(p[faces[side]],idx,coords,f.get('uv_rotation',0)//90,apply.get('render_method')=='double_sided')
 light=comps.get('minecraft:light_emission',0)
 return 2,light
def records(archive):
 texinfo=[];raw=[];off=0
 for v in textures:
  h,w,_=v.shape
  texinfo.append([w,h,off]);off+=w*h;raw.append(v.reshape(-1,4))
 np.savez(archive,pal=np.array(units,'i4'),grid=V,quad=np.asarray(tri,'f4'),tex=np.asarray(texinfo,'i4'),pix=np.concatenate(raw))
def prepare():
 states=read(WORK/'live.json')
 lbl={(x,y,z):(txt,bool(g))for x,y,z,txt,g,_ in labels}
 mats={}
 errors={};kinds=collections.Counter()
 @lru_cache(None)
 def model(n,extra=()):
  nom,st=pal[n];first=len(tri)
  try:
   if nom.startswith('minecraft:'):kind,light=basic(nom[10:],st,extra)
   elif nom=='seasons:keyboard':
    from keyboard import keys, PARTS
    for mat,*box in keys():cube(PARTS[mat],*box)
    kind,light=2,0
   else:kind,light=custom(nom[4:],dict(extra))
  except Exception as exc:
   del tri[first:]
   errors[nom]=str(exc)
   kind,light=0,0
  if not len(tri)-first and kind!=0:errors[nom]='no geometry'
  if kind in (1,3,4,5):assert len(tri)-first==6,(nom,len(tri)-first)
  units.append([kind,light,first,len(tri)-first])
  kinds[kind]+=1
  return len(units)-1
 plain=[]
 for j,(k,_) in enumerate(pal):
  special=k.startswith('mzc:')or k.endswith(('sign','_fence','iron_bars'))
  plain.append(0 if special else model(j))
 assert not plain[0]
 tmp=np.array(plain,'u2')[V]
 for loc,reported in states.items():
  x,y,z=map(int,loc.split(','))
  n=peek(x,y,z)
  state=tuple(sorted(reported.items()))
  tmp[x+160,z+160,y+2]=model(n,state)
 for loc,extra in lbl.items():
  x,y,z=loc
  tmp[x+160,z+160,y+2]=model(peek(*loc),extra)
 railcodes=[j for j,(k,st)in enumerate(pal)if k.startswith('minecraft:')and k.endswith(('_fence','iron_bars'))]
 for a,b,c in np.argwhere(np.isin(V,railcodes)):
  extra=tuple(bool(V[a+dx,b+dz,c])for dx,dz in [(0,-1),(1,0),(0,1),(-1,0)])
  tmp[a,b,c]=model(int(V[a,b,c]),extra)
 lost=int(np.sum((tmp==0)&(V>0)))
 print('models',len(units),'quads',len(tri),'tex',len(textures),'lost',lost,kinds,'errors',len(errors),flush=True)
 save(VIZ/'errors.json',errors)
 if errors:print(collections.Counter(errors.values()).most_common(7),list(errors.items())[:5])
 V[:]=tmp;records(VIZ/'geometry.npz')
if __name__=='__main__':
 restore()
 if len(sys.argv)>1:extract(sys.argv[1])
 prepare()
