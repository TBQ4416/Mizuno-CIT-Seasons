"""Offline cameras for the Christmas map. All generated files stay in build/noel/viz.

    import noel_views as nv
    nv.prepare()  # after the saved map has been checked and live.json extracted
    nv.init()
    nv.render('south', (6,15,184), (-3,14,137), 74, width=1440, aa=2, quality=1)
"""
from functools import lru_cache
import numpy as np

import scene
from common import WORK, read, save
from scene import V, pal, peek, labels

# noel redirects output directories in scene. The legacy texture index
# and renderer are shared read-only inputs, whichever module loads first.
_target = scene.WORK
try:
    scene.WORK = WORK
    import viewmesh as mesh
finally:
    scene.WORK = _target

NOEL = WORK / 'noel'
VIZ = NOEL / 'viz'
ARCHIVE = VIZ / 'geometry.npz'


def _vanilla(key, states, extra):
    if key == 'pearlescent_froglight':
        mesh.cube('pearlescent_froglight_top')
        return 1,15
    if key.endswith('_concrete'):
        mesh.cube('concrete_'+key[:-9].replace('light_gray','silver'))
        return 1,0
    if key == 'cake':
        bite = states.get('bite_counter',0)
        mesh.cube({'*':'cake_side','down':'cake_bottom','up':'cake_top',
                   'west':'cake_inner' if bite else 'cake_side'}, 1+2*bite,0,1,15,8,15)
        return 2,0
    if key == 'cauldron':
        mesh.cube({'*':'cauldron_side','down':'cauldron_bottom','up':'cauldron_inner'}, 0,0,0,16,4,16)
        for a in (0,90,180,270):
            mesh.cube({'*':'cauldron_side','up':'cauldron_top'},0,4,0,16,16,2,rot=a)
        level=states.get('fill_level',0)
        if level:
            mesh.cube('water_still',2,4,2,14,4+level*1.8,14)
        return 2,0
    if key in ('quartz_block','quartz_stairs'):
        k={'*':'quartz_block_side','up':'quartz_block_top','down':'quartz_block_bottom'}
        if key=='quartz_block':
            mesh.cube(k)
            return 1,0
        upper=states['upside_down_bit']
        mesh.cube(k,0,8 if upper else 0,0,16,16 if upper else 8,16)
        mesh.cube(k,0,0 if upper else 8,0,16,8 if upper else 16,8,rot=[-90,90,180,0][states['weirdo_direction']])
        return 2,0
    if key in ('cartography_table','loom','crafting_table'):
        k={'*':key+'_side','up':key+'_top','south':key+'_front','down':'planks_oak'}
        if key=='cartography_table':
            k.update({'*':key+'_side1','south':key+'_side2','north':key+'_side3'})
        mesh.cube(k)
        return 1,0
    if key == 'packed_ice':
        mesh.cube('ice_packed')
        return 1, 0
    if key == 'ice':
        mesh.cube('ice')
        return 4, 0
    if key == 'snow_layer':
        mesh.cube('snow', Y=2 * (1 + states.get('height', 0)))
        return 2, 0
    if key == 'iron_chain' and states.get('pillar_axis') in ('x', 'z'):
        if states['pillar_axis'] == 'x':
            mesh.cube('polished_blackstone', 0, 7, 7, 16, 9, 9)
        else:
            mesh.cube('polished_blackstone', 7, 7, 0, 9, 9, 16)
        return 2, 0
    kind, light = mesh.basic(key, states, extra)
    return kind, 15 if key == 'glowstone' else light


def geometry(live, stage=None):
    """Convert the loaded scene and saved block states without replacing scene.V."""
    mesh.tri.clear()
    mesh.textures.clear()
    mesh.tex.cache_clear()
    units = []

    @lru_cache(None)
    def model(n, extra=()):
        block, states = pal[n]
        first = len(mesh.tri)
        try:
            if block.startswith('minecraft:'):
                kind, light = _vanilla(block[10:], states, extra)
            elif block == 'seasons:keyboard':
                from keyboard import keys, PARTS
                for material, *box in keys():
                    mesh.cube(PARTS[material], *box)
                kind, light = 2, 0
            elif block.startswith('mzc:'):
                # Keep server-derived connection_north/east/south/west on 1.2.29
                # fences. These traits cannot be recovered from placement alone.
                actual = dict(extra)
                # At rest a wall ornament can be drawn by its synchronized
                # entity. The saved block uses a hidden anchor in that case.
                # Use the corresponding visible geometry for the still image.
                if actual.get('mzc:turn') == 4:
                    actual['mzc:turn'] = 0
                kind, light = mesh.custom(block[4:], actual)
            else:
                raise ValueError('unknown namespace')
            size = len(mesh.tri) - first
            if (kind and not size) or (kind in (1, 3, 4, 5) and size != 6):
                raise ValueError(f'unexpected {size} quads for material type {kind}')
        except Exception as exc:
            raise ValueError(f'{block}, states={states}, extra={extra}: {exc}') from exc
        units.append([kind, light, first, size])
        return len(units) - 1

    # Keep state-sensitive cells unresolved until the corresponding source
    # (sign, native rail neighbours, or actual custom states) is available.
    assert pal[0][0] == 'minecraft:air' and model(0) == 0
    remap = np.zeros(len(pal), dtype=np.uint16)
    rails = []
    for i in np.unique(V):
        k = pal[i][0]
        if k.startswith('mzc:') or k.endswith('_sign'):
            continue
        if k.endswith(('_fence', 'iron_bars')):
            rails.append(i)
        else:
            remap[i] = model(int(i))
    grid = remap[V]
    offset = V.shape[1] // 2
    for coords, states in live.items():
        x, y, z = map(int, coords.split(','))
        n = peek(x, y, z)
        if not pal[n][0].startswith('mzc:'):
            raise ValueError(f'Unexpected live state at {coords} for {pal[n][0]}')
        grid[x+offset, z+offset, y+2] = model(n, tuple(sorted(states.items())))
    for x, y, z, text, glow, _ in labels:
        grid[x+offset, z+offset, y+2] = model(peek(x, y, z), (text, bool(glow)))
    if rails:
        for a, b, c in np.argwhere(np.isin(V, rails)):
            sides = tuple(bool(V[a+dx, b+dz, c]) for dx, dz in
                          [(0,-1), (1,0), (0,1), (-1,0)])
            grid[a, b, c] = model(int(V[a, b, c]), sides)
    lost = np.count_nonzero(V) - np.count_nonzero(grid)
    if lost:
        a, b, c = np.argwhere((V != 0) & (grid == 0))[0]
        raise ValueError(f'{lost} unresolved cells, first {pal[V[a,b,c]][0]} at '
                         f'{a-offset},{c-2},{b-offset}. Check build/noel/live.json')
    if stage is not None:
        for k in stage:
            stage[k] = model(scene.B(k.split(':')[1]))
    offsets, pixels, start = [], [], 0
    for image in mesh.textures:
        h, w, _ = image.shape
        offsets.append([w, h, start])
        pixels.append(image.reshape(-1, 4))
        start += w*h
    print('Christmas models', len(units), 'quads', len(mesh.tri),
          'textures', len(pixels), 'missing', lost, flush=True)
    return dict(grid=grid, pal=np.asarray(units, 'i4'), tex=np.asarray(offsets, 'i4'),
                pix=np.concatenate(pixels), quad=np.asarray(mesh.tri, 'f4'))


def prepare():
    from noel import restore_town
    restore_town()
    VIZ.mkdir(parents=True, exist_ok=True)
    try:
        data = geometry(read(NOEL / 'live.json'))
    except Exception as exc:
        save(VIZ / 'errors.json', {'error': str(exc)})
        raise
    np.savez(ARCHIVE, **data)
    save(VIZ / 'errors.json', {})


def _bake(data, height=70, cut=None):
    import views
    # Keep these arrays alive while the native renderer holds pointers to them.
    global _loaded, _origin
    _loaded = [np.ascontiguousarray(data[k]) for k in ('grid','pal','tex','pix','quad')]
    if cut:
        cut(_loaded[0])
    assert 0 <= height <= 70
    # Keep distant trees in frame even from the north and south gates.
    width, depth, levels = _loaded[0].shape
    assert width == depth//2+480 and levels == 72
    if not hasattr(views.native,"grid_size"):
        raise RuntimeError("Run compile.cmd to rebuild museum.dll for the wider landscape")
    views.native.grid_size(width, depth)
    _origin = (depth//2-160, depth//2-160)
    assert _loaded[-1].shape[1] == 17
    assert [a.dtype for a in _loaded] == ['uint16', 'int32', 'int32', 'uint8', 'float32']
    views.native.bake(*[a.ctypes.data for a in _loaded], len(_loaded[-1]), height+2)


_loaded = None
_origin = (0, 0)


def init(height=70, cut=None):
    with np.load(ARCHIVE) as data:
        _bake(data, height, cut)


def frame(eye, aim, fov=65, *, glow=.13, **kw):
    import views
    if _loaded is None:
        init()
    def local(p):
        return p[0]+_origin[0], p[1], p[2]+_origin[1]
    return views.develop(views.shoot(local(eye), local(aim), fov, **kw), glow=glow)


def render(tag, eye, aim, fov=65, **kw):
    image = frame(eye, aim, fov, **kw)
    VIZ.mkdir(parents=True, exist_ok=True)
    image.save(VIZ / f'{tag}.png')
    return image


def postcards():
    from common import OUT
    from PIL import Image
    init()
    for name, eye, target, fov in [
        ('square', (-2,14,33), (.5,12,.5), 60),
        ('globe', (-103,24,-8), (-157.5,19,.5), 62),
        ('chapel', (-144,5,2), (-165,12,5), 80),
        ('theatre', (.5,16,-116), (.5,18,-152), 73),
        ('stage', (.5,9.62,-155.5), (.5,13,-177.5), 91),
        ('south', (7,16,169), (-7,14,137), 81),
        ('east', (358,8,-124), (331,5,-153), 80),
        ('shed', (332,5,-155), (312,6,-160), 65),
        ('yard', (384,14,63), (374,6,-12), 82),
        ('ridge', (0,32,53), (9,10,-35), 78),
        ('inn', (.5,11,62), (.5,10,102), 63),
        ('rose', (-78,13,21), (-111,13.5,15), 66),
        ('bridge', (7,6,-35), (.2,4,-50), 76),
        ('town', (32,49,-19), (-48,9,-64), 72),
        ('cafe', (107.6,3.4,-106.7), (112,3,-112), 91),
        ('library', (85,3,86), (79,3,80), 86),
        ('bakery', (82,3,-107), (81,3,-114), 89),
        ('gifts', (-81.3,3,77), (-79.7,2.4,83), 92),
    ]:
        img = frame(eye, target, fov, width=1600, aa=3, quality=1,
                    daylight=.047, exp=1.04, fog=.00055)
        img.save(OUT / f'Christmas_{name}.jpg', quality=92, subsampling=0)
        if name == 'square':
            img.resize((800,450), Image.Resampling.LANCZOS).save(NOEL/'world_icon.jpeg', quality=93)
        print('Saved', name, flush=True)


if __name__ == '__main__':
    prepare()
    postcards()
