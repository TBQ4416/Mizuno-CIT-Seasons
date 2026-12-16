"""Verify the shipped wall controllers against the original block faces. No BDS needed."""
from collections import Counter, defaultdict
import json, math, re
from common import BP, RP, CAT, bp, read, js
from viewmesh import mol, readgeo

TURN, DIR, PART = 'mzc:turn', 'minecraft:cardinal_direction', 'minecraft:multi_block_part'
GEO = 'minecraft:geometry'
atlas = read(RP/'textures/terrain_texture.json')['texture_data']
actor = read(BP/'entities/wall_art.json')['minecraft:entity']['description']
client = read(RP/'entity/wall_art.entity.json')['minecraft:client_entity']['description']
controllers = read(RP/'render_controllers/wall_art.json')['render_controllers']
geos = read(RP/'models/entity/wall_art.geo.json')[GEO]
models = {g['description']['identifier']:g for g in geos}
views = json.loads((BP/'scripts/wall_data.js').read_text('utf8').split('views=')[1].strip().rstrip(';'))


def routes():
    """Expand each controller's condition and both array selectors into actual passes."""
    passes = defaultdict(list)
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
        geom = resolve('geometries', c['geometry'], 'Geometry', 'geometry')
        tex = resolve('textures', c['textures'][0], 'Texture', 'textures')
        shader = client['materials'][c['materials'][0]['*'].removeprefix('Material.')]
        for i, (g,t) in enumerate(zip(geom,tex),lo):
            assert g in models and (RP/(t+'.png')).is_file(), (key,i,g,t)
            passes[i].append((g,t,shader))
    assert set(passes) == set(range(n))
    assert {g for layers in passes.values() for g,_,_ in layers} == models.keys()
    return passes


def faces(g, layer=None, mats=None, offset=0):
    """Canonical face signatures ignore how a cube is split across texture passes."""
    for bone in g['bones']:
        name = bone['name']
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
                    material = (tex,'entity_alphablend' if m['render_method']=='blend' else 'entity_alphatest')
                yield (name,js(shape),side,js(face),material)


def components(b, states):
    out = b['components'].copy()
    for p in b['permutations']:
        if mol(p['condition'],states):out.update(p['components'])
    return out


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
    passes = routes()
    assert set(views) == {k for k,r in CAT.items() if r['放置方式']=='壁挂' and
                          not ('向右' in r['占位'] or '两侧' in r['占位'])}
    anim = read(RP/'animations/wall_art.animation.json')['animations'][client['animations']['orient']]['bones']
    assert 'orient' in client['scripts']['animate']
    yaw = anim['hang']['rotation'][1]
    assert yaw == "180.0 - q.body_y_rotation + 180.0 * q.property('mzc:reverse') + 22.5 * q.property('mzc:pose')"
    steps = re.fullmatch(r"\(q.property\('mzc:reverse'\) == 1 \? ([-.\d]+) : ([-.\d]+)\) \* q.property\('mzc:roll'\)",anim['paper']['rotation'][2])
    total = checks = face_count = 0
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
    assert total < 65536, total
    stats = dict(walls=len(views),tall=sum('height' in v for v in views.values()),
                 reversed=sum('reverse' in v for v in views.values()),views=len(passes),
                 controllers=len(controllers),models=len(models),faces=face_count,poses=checks,permutations=total)
    print(js(stats))
    return stats


if __name__=='__main__':verify()
