"""Check shipped wrap faces, native culling directions and all 64 neighbour patterns."""
from itertools import product
from collections import Counter
from functools import reduce
from operator import or_
import json
import numpy as np
from common import BP, RP, read, bp, js
from leafart import FORMS, SIDES, LAYER, GEO
from viewmesh import turn

def verify():
    raw=(BP/'scripts/leaf_data.js').read_text('utf8')
    masks=json.loads(raw.split('export const masks=')[1].split(';')[0])
    assert len(masks)==len(FORMS)==7
    ct=read(RP/'entity/leaf_trim.entity.json')['minecraft:client_entity']['description']
    controls=read(RP/'render_controllers/mzc_leaf.render_controllers.json')['render_controllers']
    models={g['description']['identifier']:g for g in read(RP/'models/entity/mzc_leaf.geo.json')[GEO]}
    config=read(BP/'entities/leaf_trim.json')['minecraft:entity']['description']['properties']
    for key,n in [('form',6),('step',15),('roll',15),('hidden',1023)]:
        spec=config['mzc:'+key]
        assert spec['range']==[0,n] and spec['default']==0 and spec['client_sync']
    # The small red and white baubles next to a large sphere have independent bits.
    # The main sphere touches south at 0°, west and south at 45°, west only at 90°.
    for j in (1,2):
        for yaw,hit in [(0,{5}),(2,{0,5}),(4,{0})]:
            assert {i for i,v in enumerate(masks[j][yaw]) if v&2}==hit
    tests=0
    for j,k in enumerate(FORMS):
        block=bp(k)
        geometry=[c[GEO] for c in [block['components']]+[p['components'] for p in block['permutations']] if GEO in c]
        assert len(geometry)==5 and all(g['culling_layer']==LAYER for g in geometry)
        assert geometry[-1]['bone_visibility']=={'hidden':False}
        for step,instance in zip((0,1,2,15),geometry[:4],strict=True):
            model=read(RP/'models/blocks/mzc'/(instance['identifier'].removeprefix('geometry.mzc.')+'.geo.json'))[GEO][0]
            cubes=model['bones'][-1]['cubes']
            rules=read(RP/'block_culling'/(instance['culling'].removeprefix('mzc:')+'.json'))['minecraft:block_culling_rules']
            assert rules['description']['identifier']==instance['culling']
            remaining={(i,side) for i,c in enumerate(cubes) for side in c['uv']}
            for rule in rules['rules']:
                part=rule['geometry_part']
                assert rule['condition']=='same_culling_layer' and rule['cull_against_full_and_opaque']
                assert part['bone']==model['bones'][-1]['name']
                i,side=part['cube'],part['face']
                remaining.remove((i,side))
                bit=i if j<3 else SIDES.index(side)
                assert masks[j][step][SIDES.index(rule['direction'])] & (1<<bit)
            assert not remaining
        cubes=read(RP/'models/blocks/mzc'/(k+'.geo.json'))[GEO][0]['bones'][0]['cubes']
        count=len(cubes) if j<3 else 6
        expected=Counter()
        actual=Counter()
        for i,c in enumerate(cubes):
            for face,uv in c['uv'].items():
                tex='trim'+str(j)+'m'+uv['material_instance'][3:]
                target={a:v for a,v in uv.items() if a!='material_instance'}
                expected[i if j<3 else SIDES.index(face),tex,js(c['origin']),js(c['size']),face,js(target)]+=1
        for alias,name in ct['geometry'].items():
            if not alias.startswith('trim'+str(j)+'m'):continue
            rc=controls['controller.render.mzc.'+alias]
            assert rc['textures']==['Texture.'+alias] and (RP/(ct['textures'][alias]+'.png')).is_file()
            bones=models[name]['bones']
            assert len(bones)==count+2 and bones[1]['parent']=='hang'
            visible={name:expr for entry in rc['part_visibility'] for name,expr in entry.items()}
            for bone in bones[2:]:
                bit=int(bone['name'].split('_')[1])
                assert bone['parent']=='paper' and f'/ {1<<bit}.0)' in visible[bone['name']]
                for c in bone['cubes']:
                    for face,uv in c['uv'].items():
                        actual[bit,alias,js(c['origin']),js(c['size']),face,js(uv)]+=1
        assert expected==actual,k
        if j<3:
            # Independent geometric check. Sample the interior and corners of
            # each rotated cube. Every point in a neighbouring cell must hide.
            unit=np.array(list(product((.001,.5,.999),repeat=3)))
            points=np.array([(unit*c['size']+c['origin'])*[-1,1,1] for c in cubes])
        assert len(masks[j])==256
        for pose,row in enumerate(masks[j]):
            assert len(row)==6 and reduce(or_,row)==(1<<count)-1
            assert masks[j][pose//16*16+(pose+4)%16]==[row[i] for i in (5,4,2,3,0,1)],(j,pose)
            if j<3:
                p=points.reshape(-1,3)
                for angles in ([0,0,-22.5*(pose//16)],[0,22.5*(pose%16),0]):
                    p=turn(p,dict(rotation=angles,pivot=[0,8,0]))
                cells=np.floor((p+[8,0,8])/16).astype(int).reshape(len(cubes),-1,3)
                for d in range(6):
                    delta=np.zeros(3,int)
                    delta[d//2]=1 if d%2 else -1
                    hit=np.any(np.all(cells==delta,axis=2),axis=1)
                    assert all(row[d]&(1<<bit) for bit in np.flatnonzero(hit)),(j,pose,d)
            else:
                assert sorted(row)==[1,2,4,8,16,32]
            seen=[0]
            for cover in row:seen+=[x|cover for x in seen]
            assert len(seen)==64 and seen[0]==0 and seen[-1]==(1<<count)-1
            assert all(not (v & ~seen[i|(1<<d)]) for i,v in enumerate(seen) for d in range(6))
            tests+=len(seen)
    print(tests,'pose and neighbour combinations OK')
    return tests

if __name__=='__main__':verify()
