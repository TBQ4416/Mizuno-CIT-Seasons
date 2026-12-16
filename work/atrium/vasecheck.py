"""Check actual block permutations and flower render passes without a client."""
import json
import re
from common import BP, RP, read
from viewmesh import mol, readgeo

def verify():
    raw=(BP/'scripts/vase_data.js').read_text('utf8')
    vases,flowers=[json.loads(row.split('=',1)[1].rstrip(';')) for row in raw.splitlines()]
    client=read(RP/'entity/vase_flower.entity.json')['minecraft:client_entity']['description']
    server=read(BP/'entities/vase_flower.json')['minecraft:entity']
    assert server['description']['identifier']==client['identifier']=='mzc:vase_flower'
    vault=server['components']['minecraft:inventory']
    assert vault['inventory_size']==1 and not vault['can_be_siphoned_from']
    properties=server['description']['properties']
    assert all(p['client_sync'] for p in properties.values())
    assert properties['mzc:bloom']['range']==[0,len(flowers)]
    meshes={g['description']['identifier']:g for g in read(RP/'models/entity/vase_flower.geo.json')['minecraft:geometry']}
    controllers=read(RP/'render_controllers/vase_flower.json')['render_controllers']
    cases=0
    for key,spec in vases.items():
        block=read(BP/'blocks'/f'{key}.json')['minecraft:block']
        for facing in ('north','east','south','west'):
            for turn in range(4):
                def resolve(mask):
                    st={'mzc:turn':turn,'minecraft:cardinal_direction':facing,'mzc:flowers':mask}
                    out=block['components'].copy()
                    for p in block['permutations']:
                        if mol(p['condition'],st):out.update(p['components'])
                    return st,out
                _,empty=resolve(0)
                assert 'mzc:pick_flower' not in empty
                for mask in block['description']['states']['mzc:flowers'][1:]:
                    states,c=resolve(mask)
                    assert 'mzc:pick_flower' in c and c['minecraft:movable']['movement_type']=='immovable'
                    for part in ('minecraft:collision_box','minecraft:transformation'):
                        assert c.get(part)==empty.get(part)
                    geo=c['minecraft:geometry']
                    binding=geo if isinstance(geo,dict) else {'identifier':geo}
                    model=readgeo(binding['identifier'])
                    names={b['name'] for b in model['bones']}
                    for bone,expr in binding.get('bone_visibility',{}).items():
                        assert bone in names and mol(expr,states)==(not mask&(1<<int(bone[-1])))
                    if mask==3:continue  # both individual mouth paths are checked below
                    shape=spec['shape']+mask-1
                    for flower,i in flowers.items():
                        planes=[]
                        for item in client['render_controllers']:
                            controller,expr=next(iter(item.items()))
                            low,high=map(int,re.findall(r'\d+',expr))
                            if not low<=i<high:continue
                            rc=controllers[controller]
                            a=rc['arrays']
                            tex=next(iter(a['textures'].values()))[i-low].split('.')[1]
                            name=next(iter(a['geometries'].values()))[shape].split('.')[1]
                            assert (RP/(client['textures'][tex]+'.png')).is_file()
                            cubes=meshes[client['geometry'][name]]['bones'][0]['cubes']
                            assert len(cubes)==2
                            for q in cubes:
                                assert set(q['uv'])=={'north','south'}
                                for face in q['uv'].values():
                                    assert all(0<=v+size<=16 for v,size in zip(face['uv'],face['uv_size']))
                                x,y,z=q['pivot']
                                assert (x,z)==({1:(3.5,-1.5),2:(-3.5,1.5)}[mask] if key=='flower_pot_1' else (0,0))
                                planes.append((q['rotation'][1],y+8,y+8+q['size'][1]))
                        assert len(planes)==(4 if flower in ('sunflower','peony','rose_bush','lilac','pitcher_plant') else 2)
                        assert (max(z for _,_,z in planes)>16)==spec['high']
                        for j,(angle,y,top) in enumerate(planes):
                            for a,y2,t2 in planes[:j]:
                                assert (angle-a)%180 or min(top,t2)-max(y,y2)<.0001,(key,flower,'coplanar petals')
                        cases+=1
    assert cases==(len(vases)+1)*len(flowers)*16
    print(cases,'flower, mouth and orientation combinations OK')
    return cases

if __name__=='__main__':verify()
