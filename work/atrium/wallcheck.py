"""Verify wall controllers and native shelf rotations against the original block faces."""
from collections import Counter, defaultdict
from itertools import product
from copy import deepcopy
from PIL import Image
import json, math, re
from common import BP, RP, CAT, bp, read, js
from viewdata import rotate
from viewmesh import mol, readgeo, turn as turn_points

TURN, DIR, PART = 'mzc:turn', 'minecraft:cardinal_direction', 'minecraft:multi_block_part'
ROLL = 'mzc:wall_roll'
SHELVES = {'painting_decor_32','painting_decor_32a','painting_decor_32b'}
GEO = 'minecraft:geometry'
atlas = read(RP/'textures/terrain_texture.json')['texture_data']
actor = read(BP/'entities/wall_art.json')['minecraft:entity']['description']
client = read(RP/'entity/wall_art.entity.json')['minecraft:client_entity']['description']
controllers = read(RP/'render_controllers/wall_art.json')['render_controllers']
geos = read(RP/'models/entity/wall_art.geo.json')[GEO]
models = {g['description']['identifier']:g for g in geos}
views = json.loads((BP/'scripts/wall_data.js').read_text('utf8').split('views=')[1].strip().rstrip(';'))


def check_frames(tex, names, expr, array, spec):
    """Reconstruct every sampled UV rectangle from the shipped controller."""
    with Image.open(RP/(tex+'.png')) as image:
        w,h=image.size
    ticks=spec['ticks_per_frame']
    assert w==16 and h%w==0 and len(names)==h//w and 1<len(names)<=96, tex
    assert not spec.get('blend_frames') and 'frames' not in spec, tex
    assert expr==f'{array}[math.mod(math.floor(q.life_time * 20.0 / {ticks}), {len(names)})]', expr
    first=models[names[0]]
    for i,name in enumerate(names):
        model=models[name]
        assert model['description']==dict(first['description'],identifier=name,texture_width=w,texture_height=h)
        bones=deepcopy(model['bones'])
        for bone in bones:
            for cube in bone.get('cubes',[]):
                for uv in cube['uv'].values():
                    uv['uv'][1]-=w*i
                    for start,extent in zip(uv['uv'],uv['uv_size']):
                        assert 0<=start<=w and 0<=start+extent<=w,(name,uv)
        assert bones==first['bones'], (tex,i)
    # The ordinary face comparison below checks the first frame's UVs and
    # vertices against the actual block. All others must match after unwrapping.


def routes(animations=None):
    """Expand each controller's condition and both array selectors into actual passes."""
    passes = defaultdict(list)
    if animations is None:animations=[]
    sheets={x['flipbook_texture']:x for x in read(RP/'textures/flipbook_textures.json')}
    used=set()
    cutout=read(RP/'materials/entity.material')['materials']
    assert cutout['mzc_wall_cutout:entity_alphatest']=={'-states':['DisableCulling']}
    assert actor['identifier'] == client['identifier'] == 'mzc:wall_art'
    n = sum(len(v['frames']) for v in views.values())
    assert sorted(i for v in views.values() for i in v['frames']) == list(range(n))
    for k, end in dict(view=n-1, roll=15, pose=15, reverse=1, time=143).items():
        prop = actor['properties']['mzc:'+k]
        assert prop['range'] == [0,end] and prop['client_sync']
    assert len(geos) == len(models)
    assert sorted(k for rule in client['render_controllers'] for k in rule) == sorted(controllers)
    query = "q.property('mzc:view')"
    for rule in client['render_controllers']:
        (key, cond), = rule.items()
        c = controllers[key]
        lo, hi = map(int,re.fullmatch(r'view >= (\d+) && view < (\d+)',cond.replace(query,'view')).groups())
        assert 0 <= lo < hi <= n and hi-lo <= 96
        def resolve(field, expr, prefix, names):
            (name, entries), = c['arrays'][field].items()
            assert len(entries) == hi-lo and expr == f'{name}[{query} - {lo}]', key
            assert all(x.startswith(prefix+'.') for x in entries)
            return [client[names][x.split('.')[1]] for x in entries]
        tex = resolve('textures', c['textures'][0], 'Texture', 'textures')
        if any(t in sheets for t in tex):
            assert len(tex)==1
            (name,entries),=c['arrays']['geometries'].items()
            assert all(e.startswith('Geometry.') for e in entries)
            frames=[client['geometry'][e.split('.')[1]] for e in entries]
            check_frames(tex[0],frames,c['geometry'],name,sheets[tex[0]])
            used.update(frames)
            animations.append((lo,tex[0],len(frames)))
            geom=frames[:1]
        else:
            geom = resolve('geometries', c['geometry'], 'Geometry', 'geometry')
            used.update(geom)
        shader = client['materials'][c['materials'][0]['*'].removeprefix('Material.')]
        for i, (g,t) in enumerate(zip(geom,tex),lo):
            assert g in models and (RP/(t+'.png')).is_file(), (key,i,g,t)
            passes[i].append((g,t,shader))
    assert set(passes) == set(range(n))
    assert used == models.keys()
    return passes


def faces(g, layer=None, mats=None, offset=0):
    """Canonical face signatures ignore how a cube is split across texture passes."""
    for bone in g['bones']:
        name = bone['name']
        if layer and re.fullmatch(r'trim_[0-9]',name):name='root'
        if layer and name not in ('hang','paper'):
            assert bone['parent'] == 'paper'
        if not layer and name.startswith('hand_'):
            if not name.endswith('_0'):continue
            name = name[:-2]
        for cube in bone.get('cubes',[]):
            shape = {k:v for k,v in cube.items() if k!='uv'}
            for field in ('origin','pivot'):
                if field in shape:
                    x,y,z = shape[field]
                    shape[field] = [x,y+offset,z]
            for side, raw in cube['uv'].items():
                face = raw.copy()
                if layer:
                    material = layer
                else:
                    m = mats[face.pop('material_instance','*')]
                    if isinstance(m,str):m = mats[m]
                    tex, = atlas[m['texture']]['textures']
                    material = (tex,{'blend':'entity_alphablend',
                                    'alpha_test_single_sided':'mzc_wall_cutout'}[m['render_method']])
                yield (name,js(shape),side,js(face),material)


def components(b, states):
    out = b['components'].copy()
    for p in b['permutations']:
        if mol(p['condition'],states):out.update(p['components'])
    return out


def check_shelf(k,b):
    """Resolve every pose, including turn-only models, without using the generator."""
    assert b['description']['states'][ROLL] == list(range(16)), k
    still = dict(b,permutations=[p for p in b['permutations'] if ROLL not in p['condition']])
    assert len(b['permutations']) - len(still['permutations']) == 60, k
    source = readgeo(b['components'][GEO])
    cubes = source['bones'][0]['cubes']
    corners = []
    for cube in cubes:
        assert not cube.get('rotation') and not cube.get('inflate'), k
        x,y,z = cube['origin']
        w,h,d = cube['size']
        corners.extend(product((-x-w,-x),(y,y+h),(z,z+d)))
    count = 0
    for direction,wall in enumerate(('north','east','south','west')):
        for t,yaw in enumerate((0,22.5,45,-22.5)):
            state = {DIR:wall,TURN:t}
            base = components(still,state)
            facing = base.get('minecraft:transformation',{}).get('rotation',[0,0,0])
            assert facing[0]==facing[2]==0 and (facing[1]+90*direction)%360==0, (k,wall)
            assert 'mzc:wall_view' not in base and base['minecraft:collision_box'] is False, k
            assert base['minecraft:material_instances'] == b['components']['minecraft:material_instances'], k
            for roll in range(16):
                pose = k,wall,t,roll
                current = components(b,{**state,ROLL:roll})
                expected = base.copy()
                if roll:
                    expected[GEO] = f'geometry.mzc.wall_shelf_t{t}_r{roll}'
                    expected['minecraft:selection_box'] = {'origin':[-8,0,-8],'size':[16,16,10]}
                else:
                    assert base[GEO] == 'geometry.mzc.'+k+(f'_r{t}' if t else ''), pose
                assert current == expected, pose
                geo = readgeo(current[GEO])
                assert geo['description']['texture_width']==geo['description']['texture_height']==16, pose
                *parents,root = geo['bones']
                # Exact cube equality includes UVs, face orientation and every material slot.
                assert root['name']=='root' and root['cubes']==cubes, pose
                assert root['pivot']==[0,8 if roll else 0,0], pose
                assert root.get('rotation',[0,0,0])==[0,0,-22.5*roll], pose
                assert len(parents)==int(bool(t or roll)), pose
                points = turn_points(corners,root)
                if parents:
                    parent, = parents
                    assert root['parent']==parent['name'] and not parent.get('cubes'), pose
                    assert parent['pivot']==[0,0,0] and parent['rotation']==[0,yaw,0], pose
                    points = turn_points(points,parent)
                # The offline renderer applies the block transformation last.
                points = rotate(points,facing,(0,8,0))
                for lo,hi,origin in zip(points.min(axis=0),points.max(axis=0),(-8,0,-8)):
                    assert -30<=lo<hi<=30 and hi-lo<=30, pose
                    assert min(hi,origin+16)-max(lo,origin)>=1, pose
                count += 1
    return count


def verify():
    # Both tools must be independently obtainable, including in existing worlds.
    icons = read(RP/'textures/item_texture.json')['texture_data']
    for name, metal in [('rotator','copper_ingot'),('wall_rotator','gold_ingot')]:
        item = read(BP/'items'/(name+'.json'))['minecraft:item']
        recipe = read(BP/'recipes'/(name+'.json'))['minecraft:recipe_shapeless']
        identifier = 'mzc:'+name
        assert item['description']['identifier'] == recipe['description']['identifier'] == identifier
        assert recipe['result'] == {'item':identifier,'count':1}
        assert sorted(i['item'] for i in recipe['ingredients']) == [
            'minecraft:amethyst_shard','minecraft:'+metal,'minecraft:stick']
        fields = item['components']
        icon = fields['minecraft:icon']['textures']['default']
        path, = icons[icon]['textures']
        assert (RP/(path+'.png')).is_file() and path == 'textures/items/mzc_'+name
        for lang in ('en_US','zh_CN'):
            key = fields['minecraft:display_name']['value']+'='
            assert (RP/'texts'/(lang+'.lang')).read_text('utf8').count(key)==1
    animations=[]
    passes = routes(animations)
    expected=Counter()
    for k in ('painting_decor_41','torch_5_wall','torch_5a_wall','torch_8_wall','torch_9_wall'):
        i=views[k]['frames'][1]
        if k=='painting_decor_41':expected[i,'textures/blocks/mzc/cit_painting_decor_41',6]+=1
        if k=='torch_8_wall':expected[i,'textures/blocks/mzc/life_fire',32]+=1
        else:expected[i,'textures/blocks/mzc/cit_torch_flame',14]+=1
    assert Counter(animations)==expected,animations
    assert {k for k,v in views.items() if v.get('native')} == SHELVES
    assert set(views) == {k for k,r in CAT.items() if r['放置方式']=='壁挂' and
                          not ('向右' in r['占位'] or '两侧' in r['占位'])}
    anim = read(RP/'animations/wall_art.animation.json')['animations'][client['animations']['orient']]['bones']
    assert 'orient' in client['scripts']['animate']
    yaw = anim['hang']['rotation'][1]
    assert yaw == "180.0 - q.body_y_rotation + 180.0 * q.property('mzc:reverse') + 22.5 * q.property('mzc:pose')"
    steps = re.fullmatch(r"\(q.property\('mzc:reverse'\) == 1 \? ([-.\d]+) : ([-.\d]+)\) \* q.property\('mzc:roll'\)",anim['paper']['rotation'][2])
    total = checks = face_count = native_checks = 0
    for path in (BP/'blocks').glob('*.json'):
        k = path.stem
        b = bp(k)
        desc = b['description']
        props = desc.get('states',{})
        traits = desc.get('traits',{})
        multi = traits.get('minecraft:multi_block',{})
        count = multi.get('parts',1)
        total += math.prod(len(v) for v in props.values()) * count * math.prod(
            {'minecraft:cardinal_direction':4,'minecraft:block_face':6,'minecraft:cardinal_connections':16,
             PART:1}[s] for t in traits.values() for s in t['enabled_states'])
        assert (ROLL in props) == (k in SHELVES), k
        if k in SHELVES:
            native_checks += check_shelf(k,b)
        if k not in views:
            assert 4 not in props.get(TURN,[]), k
            continue
        v = views[k]
        flip = bool(v.get('reverse'))
        dy = -1 if multi.get('direction')=='down' else 1
        assert v.get('height',1) == count*dy and props[TURN] == [0,1,2,3,4], k
        axis = 8+8*(count-1)*dy
        assert len(v['frames']) == len(props.get(v.get('state'),[0])), k
        for val, i in enumerate(v['frames']):
            st = {a:values[0] for a,values in props.items()}
            if 'state' in v:st[v['state']] = val
            source, actual = Counter(), Counter()
            for part in range(count):
                st.update({DIR:'north',PART:part})
                block = components(b,st)
                name = block[GEO]
                g = readgeo(name if isinstance(name,str) else name['identifier'])
                source.update(faces(g,mats=block['minecraft:material_instances'],offset=16*part*dy))
                rotated = components(b,{**st,TURN:4})
                assert 'mzc:wall_view' in rotated and not rotated[GEO]['bone_visibility']['hidden'], k
                if 'mzc:piece' in props:
                    wide = components(b,{**st,TURN:4,'mzc:piece':1})
                    assert 'mzc:wall_view' not in wide, k
            for geometry, tex, shader in passes[i]:
                g = models[geometry]
                bones = {o['name']:o for o in g['bones']}
                assert bones['paper']['pivot']==[0,axis,0] and bones['paper']['parent']=='hang', k
                actual.update(faces(g,layer=(tex,shader)))
            assert source and source == actual, (k,i,next(iter((source-actual) or (actual-source)),None))
            face_count += sum(source.values())
            # Project the model's up vector onto the viewer's right and up axes.
            for j,wall in enumerate(('north','east','south','west')):
                c = components(b,{**st,DIR:wall})
                y = c.get('minecraft:transformation',{}).get('rotation',[0,0,0])[1]
                assert (y+90*j-180*flip)%360 == 0, (k,wall)
                for step in range(16):
                    z = math.radians(step*float(steps[1 if flip else 2]))
                    right = -math.sin(z)*math.cos(math.radians(y+90*j))
                    angle = math.atan2(right,math.cos(z))
                    assert abs(math.remainder(angle-step*math.pi/8,math.tau)) < 1e-7,(k,wall,step)
                    checks += 1
    assert native_checks == len(SHELVES)*4*4*16, native_checks
    assert total < 65536, total
    stats = dict(walls=len(views),tall=sum('height' in v for v in views.values()),
                 reversed=sum('reverse' in v for v in views.values()),views=len(passes),
                 controllers=len(controllers),models=len(models),faces=face_count,poses=checks,
                 nativePoses=native_checks,permutations=total,
                 animatedLayers=len(animations),frameChecks=sum(f for _,_,f in animations))
    print(js(stats))
    return stats


if __name__=='__main__':verify()
