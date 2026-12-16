"""Rebuild the six fitted surrounds from the two edited empty-frame halves.
The native bed owns both blocks, collision, color, occupancy and use.
The entity contains only the original frame. No mattress planes are added.
"""
import copy,json,re

BED_PATH='models/entity/mzc_bed_trim.geo.json'
G='minecraft:geometry'
NAMES=tuple('bed_'+str(i) for i in range(6))

def _fit(c,idx,part):
    """Keep the mattress, wooden base and corner posts on separate depth planes."""
    lo=list(c['origin'])
    hi=[round(a+b,6) for a,b in zip(lo,c['size'])]
    for f in c['uv'].values():
        mat=f.pop('material_instance', 'mat0')
        if mat!='mat0':
            raise ValueError('床架外饰仅能使用原有材质槽 mat0')
    # Leave tilted decorations intact, and put the bear's contact faces just
    # beneath y=9. The footboard and the bear keep their original positions.
    if any(c.get('rotation',[])):
        if idx==2 and lo[1]>=9:
            lo[1]-=.0625; hi[1]-=.0625
            if 'pivot' in c:c['pivot'][1]-=.0625
    else:
        rail=hi[0]-lo[0]>14 and hi[1]<=6.01 and hi[2]-lo[2]>=5
        for p in (lo,hi):
            # In the original item-frame art the base was narrower than
            # the vanilla bed. Reveal only its two rails and underside.
            if abs(abs(p[0])-8)<.13:
                p[0]=(1 if p[0]>0 else -1)*(8.078125 if rail else 8.1875)
            if abs(abs(p[0])-5)<.03 and not rail:
                p[0]=(1 if p[0]>0 else -1)*4.90625
            if p[1]==3:p[1]=2.90625
            if p[1]==9:p[1]=9.09375
            # Bed runs from z=8 to z=-24 around the foot origin. At those
            # exact boundaries face normals would compete with head/foot.
            if (p[2]==8 and part==0) or (p[2]==-8 and part==1):
                p[2]+=(1 if part==0 else -1)*(.09375 if rail else .1875)
    lo[2]-=16*part;hi[2]-=16*part
    if 'pivot' in c:c['pivot'][2]-=16*part
    c['origin']=[round(v,6)for v in lo]
    c['size']=[round(b-a,6)for a,b in zip(lo,hi)]

def _leg_caps(bones):
    """Wrap just the four native three-pixel feet in a matching wood or iron finish."""
    for sign,prefix in [(1,'foot_'),(-1,'head_')]:
        posts=[c for b in bones if b['name'].startswith(prefix)for c in b.get('cubes',[]) if abs(c['origin'][1])<.02 and 'north'in c['uv']]
        if not posts:continue
        for x in (-8.125,4.84375):
            source=min(posts,key=lambda c:abs(c['origin'][0]+c['size'][0]*.5-x-1.64))
            face=copy.deepcopy(source['uv']['north'])
            u,v=face['uv'];w,h=face['uv_size']
            if not face.get('uv_rotation') and w>0 and h>0:
                a,b=min(1.5,w),min(1.5,h)
                face={'uv':[u,v+h-b],'uv_size':[a,b]}
            z=4.875 if sign==1 else -24.0625
            yield {'origin':[x,-.0625,z],'size':[3.28125,3.0625,3.1875],
                   'uv':{f:copy.deepcopy(face)for f in ('north','south','west','east','down')}}
def bed_geometry(rp,n):
    idx=NAMES.index(n)
    bones=[dict(name='surround',pivot=[0,0,0])]
    for part,suffix in enumerate(('','_part2')):
        path='models/blocks/mzc/'+n+suffix+'.geo.json'
        source=json.loads(rp[path])[G][0]
        prefix='head_' if part else 'foot_'
        for old in source['bones']:
            bone=copy.deepcopy(old)
            bone['name']=prefix+bone['name']
            bone['parent']=prefix+bone['parent'] if 'parent'in bone else 'surround'
            bone.setdefault('pivot',[0,0,0])[2]-=16*part
            for c in bone.get('cubes',[]):_fit(c,idx,part)
            bones.append(bone)
    bones.append(dict(name='footings',parent='surround',pivot=[0,0,0],cubes=list(_leg_caps(bones))))
    desc=dict(identifier='geometry.mzc.bed_trim_'+str(idx),texture_width=16,texture_height=16,visible_bounds_width=4,visible_bounds_height=3,visible_bounds_offset=[0,.625,0])
    return dict(description=desc,bones=bones)

def refresh_bed(rp,n):
    if n not in NAMES:return
    obj=json.loads(rp[BED_PATH])
    obj[G][NAMES.index(n)]=bed_geometry(rp,n)
    rp[BED_PATH]=json.dumps(obj,separators=(',',':'),ensure_ascii=False).encode()

