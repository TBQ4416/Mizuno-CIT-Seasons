"""Bake the plush poses in block space. All colours share the same movement until edited."""
import json,copy
G='minecraft:geometry'
def species(n):
 if '_wool_0' in n:return 'lamb' if n.endswith('a') else 'sheep'
 if n.startswith('rabbit_hide_1'):return 'rabbit'
 if n.startswith('creeper_head_'):return 'creeper'
 return {'egg_1':'duck','egg_2':'duck','snow_block_0':'snow','raw_porkchop_4':'pig'}.get(n)
# (vertical strain, foot clearance, anticipation/follow through, head turn).
# Squash, takeoff, hang, compression, a lower second hop, then a damped wobble.
curve=[(-.125,0,.45,0),(-.31,0,.95,-.12),(-.19,0,1,-.23),(.165,.12,.46,-.28),
       (.12,.59,-.34,-.1),(.045,.90,-.87,.35),(-.03,1,-.72,.78),(.02,.87,-.14,1),
       (.12,.48,.47,.89),(.05,.03,.72,.46),(-.216,0,.81,.04),(-.048,0,-.2,-.31),
       (.081,.175,-.52,-.36),(-.052,0,.22,-.09),(.021,0,-.08,.07)]
pace={'lamb':(1.02,3),'sheep':(.91,2.3),'rabbit':(.94,4.1),'creeper':(1,2.6),
      'duck':(1.07,1.95),'snow':(.53,1.1),'pig':(1.05,2.1)}
def geom(key,turn,i):return 'geometry.mzc.jump_'+key+'_'+str(turn)+'_'+str(i)
def posed(source,n,key,turn,i):
 a=copy.deepcopy(source)
 kind=species(n)
 gain,high=pace[kind]
 if n=='creeper_head_2':gain,high=.46,1.27
 if n=='creeper_head_1':gain,high=.78,1.95
 
 strain,air,lag,look=curve[i-1]
 sy=1+strain*gain
 sx=sy**(-.43 if kind!='snow' else -.12)
 lift=high*air
 vec=lambda p:[round(p[0]*sx,5),round(p[1]*sy,5),round(p[2]*sx,5)]
 point=lambda p:vec([p[0],p[1]+lift/sy,p[2]])
 a['description']['identifier']=geom(key,turn,i)
 a.pop('item_display_transforms',None)
 bones=a['bones']
 for bone in bones:
  bone['pivot']=point(bone.get('pivot',[0,0,0]))
  for cube in bone.get('cubes',[]):
   cube['origin']=point(cube['origin'])
   cube['size']=vec(cube['size'])
   if 'pivot'in cube:cube['pivot']=point(cube['pivot'])
 # Keep user-defined rigs intact. The standard single-root rigs also move their ears and wings.
 # The editor serializes an extra identity group above the original root.
 if len(bones)>1 and all(not b.get('rotation') for b in bones):
  cubes=[c for b in bones for c in b.get('cubes',[])]
  bones[:]=[dict(name='root',pivot=[0,0,0],cubes=cubes)]
 if len(bones)!=1 or bones[0].get('rotation') or bones[0].get('name')!='root':return a
 body=bones[0];c=body['cubes']
 attached=set()
 def add(name,indices,pivot,angles,parent='root'):
  bones.append({'name':name,'parent':parent,'pivot':point(pivot),'rotation':[round(q,4)for q in angles],'cubes':[c[j]for j in indices]})
  attached.update(indices)
 if kind=='rabbit' and len(c)==12:
  # Re-anchor the rotated tummy and paws to the floor at maximum squash.
  # Each local Y bound is exact for its single-axis source rotation.
  import math
  for j in [4,7,8,9,10]:
   cube=c[j]
   rx,_,rz=map(math.radians,cube.get("rotation",[0,0,0]))
   if not (rx or rz) or "pivot" not in cube:continue
   base=cube['pivot']
   row=[math.sin(rz),math.cos(rx)*math.cos(rz),math.sin(rx)]
   low=base[1]+sum(v*(o-u+(s if v<0 else 0)) for v,s,o,u in zip(row,cube['size'],cube['origin'],base))
   if low<lift:
    for k in ('origin','pivot'):cube[k][1]=round(cube[k][1]+lift-low+.00002,5)
  add('cheeks',[0,1],[0,5,-.5],[3*lag,12*look,0])
  for sign,j in [(1,2),(-1,3)]:
   add('ear'+str(j),[j],[sign*1.25,9,-2.5],[lag*14,0,sign*lag*14+look*6],'cheeks')
  add('tail',[11],[0,2,-5],[18*lag,0,0])
 elif kind in ('sheep','lamb') and len(c)==(9 if kind=='sheep' else 7):
  add('face',[0,1],[0,6,2.5],[9*lag,16*look,look*4])
  if kind=='sheep':
   for sign,j in [(-1,2),(1,3)]:add('ear'+str(j),[j],[sign*2.8,10.5,3],[0,0,sign*(lag*19+air*7)],'face')
 elif kind=='creeper' and len(c)in (6,10,12):
  add('face',[1,*range(6,len(c))],[0,7,0],[0,21*look-7*lag,0])
 elif kind=='duck' and len(c)==5:
  add('face',[3,4],[0,3,2],[12*lag,13*look,0])
  for sign,j in [(1,1),(-1,2)]:add('wing'+str(j),[j],[sign*2.45,3.6,-1],[0,0,-sign*(52*air+19*abs(lag))])
 elif kind=='pig' and len(c)==6:
  for sign,j in [(-1,2),(1,4)]:add('ear'+str(j),[j,j+1],[sign*3.4,6.4,.5],[0,0,sign*lag*31])
  add('snout',[1],[0,2.5,4],[0,0,look*9])
 elif kind=='snow' and len(c)==8:
  add('face',[1,4,5],[0,8,0],[0,19*look,0])
  for sign,j in [(1,6),(-1,7)]:add('wave'+str(j),[j],[sign*3.7,4.2,1],[0,0,-sign*(14*lag+air*39)])
 if attached:body['cubes']=[v for j,v in enumerate(c) if j not in attached]
 return a
def build(source,n,key):
 doc={'format_version':source['format_version'],G:[]}
 for turn in range(4):
  for i in range(1,16):
   g=posed(source[G][0],n,key,turn,i)
   if turn:
    for b in g['bones']:
     if 'parent' not in b:b['parent']='jump_yaw'
    g['bones'].insert(0,{'name':'jump_yaw','pivot':[0,0,0],'rotation':[0,[0,22.5,45,-22.5][turn],0]})
   doc[G].append(g)
 return doc
def refresh_plush(bp,rp,n):
 f='blocks/'+n+'.json'
 if f not in bp or b'mzc:bounce' not in bp[f]:return
 b=json.loads(bp[f])
 encode=lambda data:json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()
 for p in b['minecraft:block']['permutations']:
  v=p['components'].get(G)
  if isinstance(v,str) and v.startswith('geometry.mzc.jump_'):
   t,i=v.rsplit('_',2)[1:]
   p['components'][G]=geom(n,t,i)
 rp['models/blocks/mzc/jump_'+n+'.geo.json']=encode(build(json.loads(rp['models/blocks/mzc/'+n+'.geo.json']),n,n))
 bp[f]=encode(b)


