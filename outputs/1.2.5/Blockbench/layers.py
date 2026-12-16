"""Rebuild the opaque block and translucent shell from one edited bottle.

The surfaces must be complementary in geometry, not complementary masks
on a shared quad. A pane includes its highlights and its complete edge.
"""
import copy
import json
import math


def _is_glass(face, spec):
    slot = face.get('material_instance', 'mat0')
    tex = spec['slots']['mat0' if slot == '*' else slot]
    if tex not in spec['textures']:
        return None
    (u, v), (w, h) = face['uv'], face['uv_size']
    u0, u1 = sorted((u, u + w))
    v0, v1 = sorted((v, v + h))
    rows = spec['masks'][tex]
    for y in range(max(0, math.floor(v0)), min(16, math.ceil(v1))):
        for x in range(max(0, math.floor(u0)), min(16, math.ceil(u1))):
            if rows[y] & (1 << x):
                return spec['textures'].index(tex)
    return None


def _layer(n, source, spec, shell):
    model = copy.deepcopy(source)
    g, = model['minecraft:geometry']
    desc = g['description']
    g.pop('item_display_transforms', None)
    if shell:
        desc.update(identifier='geometry.mzc.shell.' + n,
                    texture_width=spec['size'], texture_height=spec['size'],
                    visible_bounds_width=3, visible_bounds_height=3,
                    visible_bounds_offset=[0, .75, 0])
    else:
        desc['identifier'] = 'geometry.mzc.' + n + '_core'

    count = 0
    for bone in g['bones']:
        if shell:
            bone.setdefault('parent', 'shell')
        keep = []
        for cube in bone.pop('cubes', []):
            faces = {}
            for side, face in cube['uv'].items():
                tile = _is_glass(face, spec)
                if shell != (tile is not None):
                    continue
                if shell:
                    x, y = face['uv']
                    face['uv'] = [x + 16 * (tile % 2), y + 16 * (tile // 2)]
                    face.pop('material_instance', None)
                faces[side] = face
            if faces:
                cube['uv'] = faces
                keep.append(cube)
        if keep:
            bone['cubes'] = keep
            count += len(keep)
    if not count:
        raise ValueError('请保留透明玻璃和不透明内芯的原始贴图槽与 UV。')
    if shell:
        g['bones'].insert(0, dict(name='shell', pivot=[0, 0, 0]))
    elif count > 50:
        raise ValueError('请将容器的内芯限制在 50 个立方体以内。')
    return model


def overlay_model(n, source, spec):
    return _layer(n, source, spec, True)


def derived(n, source, spec, recipes):
    from diagonal108 import make_variant
    shell = overlay_model(n, source, spec)
    yield 'models/entity/mzc_glass/' + n + '.geo.json', shell
    base = 'models/blocks/mzc/'
    core = _layer(n, source, spec, False)
    yield base + n + '_core.geo.json', core
    for recipe in recipes:
        ident = n + '_core' + recipe['id'][len(n):]
        yield base + ident + '.geo.json', make_variant(core, dict(recipe, id=ident))


def on_export(rp, n, source, folder):
    specs = json.loads((folder / 'glass_shells.json').read_bytes())
    if n not in specs:
        return
    recipes = json.loads((folder / 'rotation.json').read_bytes())[n]
    for path, model in derived(n, source, specs[n], recipes):
        rp[path] = json.dumps(model, ensure_ascii=False, allow_nan=False,
                              separators=(',', ':')).encode()
