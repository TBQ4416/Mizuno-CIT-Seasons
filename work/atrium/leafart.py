"""Compile the seven leaf wraps from the original block cubes. No new textures."""
from common import *
from copy import deepcopy

FORMS = ('spruce_leaves_0','spruce_leaves_1','spruce_leaves_1a','birch_leaves_2',
         'birch_leaves_2a','oak_leaves_2','oak_leaves_2a')
SIDES = ('west','east','down','up','north','south')
LAYER = 'minecraft:culling_layer.leaves'
GEO = 'minecraft:geometry'
HIDDEN = 'mzc:hidden'
SHAPES = ('gold','ball','ball','petal','petal','petal','petal')

def part(form, i, side):
    # A bauble is a single object. The three parallel blossom layers have pairs
    # of opposite UV faces on a single cube. Removing that cube would lose both.
    return i if form < 3 else SIDES.index(side)

def segments(form,cubes):
    out={}
    for i,c in enumerate(cubes):
        for side in c['uv']:
            index=part(form,i,side)
            piece=out.setdefault(index,{}).setdefault(i,dict(c,uv={}))
            piece['uv'][side]=c['uv'][side]
    return [dict(name='trim_'+str(i),parent='paper',pivot=[0,8,0],cubes=list(group.values()))
            for i,group in sorted(out.items())]

def visibility(count):
    return [{'trim_'+str(i):f"math.mod(math.floor(q.property('mzc:hidden') / {1<<i}.0), 2.0) == 0.0"}
            for i in range(count)]

def attach(b,k):
    form=FORMS.index(k)
    for c in [b['components']]+[p['components'] for p in b['permutations']]:
        if GEO not in c:continue
        raw=c[GEO]
        obj={'identifier':raw} if isinstance(raw,str) else raw
        obj['culling_layer']=LAYER
        if 'bone_visibility' not in obj:
            n=obj['identifier']
            sub=int(n[-1]) if n.endswith(('_r1','_r2','_r3')) else 0
            obj['culling']='mzc:leaf_'+SHAPES[form]+'_'+str(sub)
        c[GEO]=obj

def strip(b):
    for c in [b['components']]+[p['components'] for p in b['permutations']]:
        if GEO in c:
            obj=c[GEO]
            assert obj['culling_layer']==LAYER and obj['culling'].startswith('mzc:leaf_')
            c[GEO]=obj['identifier']

def facing(center,yaw,roll):
    # Centres in block-space. Bedrock model X is west; apply roll before yaw.
    x,y,z=center
    a,r=yaw*math.pi/8,roll*math.pi/8
    x,y=x*math.cos(r)+y*math.sin(r),y*math.cos(r)-x*math.sin(r)
    x,z=x*math.cos(a)-z*math.sin(a),z*math.cos(a)+x*math.sin(a)
    spans=[round(q,8) for q in (-x,x,-y,y,-z,z)]
    # At an exact diagonal, break ties in the horizontal rotation's local frame.
    candidates=[i for i,v in enumerate(spans) if v==max(spans)]
    if len(candidates)==1:return candidates[0]
    # Bias ties consistently around the ring, including the north/west seam.
    return facing(center,yaw-.0001,roll-.0001)

def centres(form,cubes):
    if form<3:
        for c in cubes:
            assert not c.get('rotation') and len(c['uv'])==6 and len(set(c['size']))==1
            x,y,z=[v+s/2 for v,s in zip(c['origin'],c['size'])]
            yield -x,y-8,z
    else:
        assert len(cubes)==9 and all(len(c['uv'])==2 for c in cubes)
        for i in range(6):
            yield [(-1 if i%2==0 else 1) if i//2==j else 0 for j in range(3)]

def crossings(cubes,points,yaw,roll):
    """Use separating axes to catch a rotated bauble entering a second neighbour.

    Each column of the rotation matrix is one local cube axis. Project both
    boxes onto their six axes and the nine cross products. Tangency is allowed.
    """
    from math import cos,sin
    a,r=yaw*math.pi/8,roll*math.pi/8
    axes=[(cos(a)*cos(r),-sin(r),sin(a)*cos(r)),
          (cos(a)*sin(r), cos(r),sin(a)*sin(r)),(-sin(a),0,cos(a))]
    centers=[[sum(p[i]*axes[i][j] for i in range(3)) for j in range(3)] for p in points]
    test=[(1,0,0),(0,1,0),(0,0,1),*axes]
    for v in axes:
        x,y,z=v
        test.extend([(0,z,-y),(-z,0,x),(y,-x,0)])
    row=[(1<<len(cubes))-1]*6
    for x,y,z in test:
        norm=abs(x)+abs(y)+abs(z)
        if norm<1e-8:continue
        support=sum(abs(x*i+y*j+z*k) for i,j,k in axes)
        for bit,(u,v,w) in enumerate(centers):
            radius=8*norm+cubes[bit]['size'][0]*.5*support
            offset=u*x+v*y+w*z
            for d,axis in enumerate((-x,x,-y,y,-z,z)):
                if abs(offset-16*axis)>=radius-1e-7:row[d]&=~(1<<bit)
    return row

def masks_for(form,cubes):
    points=list(centres(form,cubes))
    table=[]
    for roll in range(16):
        for yaw in range(16):
            row=[0]*6
            for bit,center in enumerate(points):
                # Each blossom face spans the entire cell. Rotate its normal
                # to the nearest cube orientation to preserve all opposite pairs.
                a,r=(yaw,roll) if form<3 else (4*((yaw+1)//4),4*((roll+1)//4))
                row[facing(center,a,r)] |= 1<<bit
            if form>=3:assert all(row)
            assert sum(row)==(1<<len(points))-1
            if form<3:
                overlap=crossings(cubes,points,yaw,roll)
                row=[a|b for a,b in zip(row,overlap)]
            table.append(row)
    return table

def generate(check=False):
    out={}
    def write(p,data):
        data=data if isinstance(data,str) else js(data)
        if p in out:assert out[p]==data,p
        out[p]=data
    entity=read(BP/'entities/leaf_trim.json')
    props=entity['minecraft:entity']['description']['properties']
    for k,v in (('mzc:roll',15),(HIDDEN,1023)):
        props[k]=dict(type='int',range=[0,v],default=0,client_sync=True)
    write(BP/'entities/leaf_trim.json',entity)
    client=read(RP/'entity/leaf_trim.entity.json')
    desc=client['minecraft:client_entity']['description']
    desc['materials']['default']='mzc_wall_cutout'
    controllers={}
    geos=[]
    tables=[]
    atlas=read(RP/"textures/terrain_texture.json")["texture_data"]
    for j,k in enumerate(FORMS):
        b=read(BP/'blocks'/(k+'.json'))['minecraft:block']
        model=read(RP/'models/blocks/mzc'/(k+'.geo.json'))[GEO][0]
        cubes=model['bones'][0]['cubes']
        tables.append(masks_for(j,cubes))
        # Native directions rotate with minecraft:transformation. A sub-angle
        # is baked into the model, so it needs its own cardinal lookup.
        points=list(centres(j,cubes))
        for sub,yaw in enumerate((0,1,2,15)):
            rules=[]
            for i,c in enumerate(cubes):
                for side in c['uv']:
                    bit=part(j,i,side)
                    # Terrain assigns one culling direction per face.
                    direct=facing(points[bit],yaw if j<3 else 4*((yaw+1)//4),0)
                    assert tables[j][yaw][direct]&(1<<bit)
                    rules.append(dict(condition='same_culling_layer',cull_against_full_and_opaque=True,
                        direction=SIDES[direct],geometry_part=dict(bone='root',cube=i,face=side)))
            short=f'leaf_{SHAPES[j]}_{sub}'
            write(RP/'block_culling'/(short+'.json'),{'format_version':'1.26.70',
                'minecraft:block_culling_rules':dict(description=dict(identifier='mzc:'+short),rules=rules)})
        mats=b['components']['minecraft:material_instances']
        for mat,m in mats.items():
            if mat=='*':continue
            alias='trim'+str(j)+'m'+mat.removeprefix('mat')
            path,=atlas[m['texture']]['textures']
            assert desc['textures'][alias]==path and (RP/(path+'.png')).is_file()
            model_desc=dict(model['description'],identifier=desc['geometry'][alias],
                visible_bounds_width=3,visible_bounds_height=3,visible_bounds_offset=[0,.5,0])
            layer=deepcopy(cubes)
            for cube in layer:
                cube['uv']={side:face for side,face in cube['uv'].items() if face.pop('material_instance')==mat}
            parts=segments(j,layer)
            assert len(parts)==(len(cubes) if j<3 else 6)
            bones=[dict(name='hang',pivot=[0,8,0]),dict(name='paper',parent='hang',pivot=[0,8,0])]+parts
            geos.append(dict(description=model_desc,bones=bones))
            controllers['controller.render.mzc.'+alias]=dict(geometry='Geometry.'+alias,
                materials=[{'*':'Material.default'}],textures=['Texture.'+alias],part_visibility=visibility(len(parts)))
    assert set(controllers)=={next(iter(r)) for r in desc['render_controllers']}
    write(RP/'entity/leaf_trim.entity.json',client)
    write(RP/'models/entity/mzc_leaf.geo.json',{'format_version':'1.21.0',GEO:geos})
    write(RP/'render_controllers/mzc_leaf.render_controllers.json',{'format_version':'1.10.0','render_controllers':controllers})
    anim=dict(loop=True,bones=dict(hang=dict(rotation=[0,"180.0 - q.body_y_rotation + q.property('mzc:step') * 22.5",0]),
        paper=dict(rotation=[0,0,"-22.5 * q.property('mzc:roll')"])))
    write(RP/'animations/mzc_leaf.animation.json',{'format_version':'1.8.0','animations':{'animation.mzc.leaf':anim}})
    write(BP/'scripts/leaf_data.js','// Generated by work/atrium/leafart.py. Index by form, roll * 16 + yaw, direction.\n'
          +'export const forms='+js(['mzc:'+k for k in FORMS])+';\nexport const masks='+js(tables)+';\n')
    for p,data in out.items():
        if p.exists() and p.read_text('utf8')==data:continue
        if check:raise AssertionError('Stale leaf data: '+str(p))
        save(p,data)
    print(len(tables),'leaf wraps,',len(geos),'material passes,',sum(map(len,tables)),'combined poses')

if __name__=='__main__':generate('--check' in sys.argv)
