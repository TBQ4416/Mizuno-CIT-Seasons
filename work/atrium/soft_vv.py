"""Shared Soft VV material compiler and the historical 1.1.8 build.

Only the manifest, the texture index and new rendering data are authored here.
No conversion or resampling of the original colour images is permitted.
"""
import base64
import hashlib
import io
import json
from pathlib import Path
import subprocess
import zipfile

from PIL import Image

# Keep the standalone compiler independent of the town's Windows-only baker,
# world database and catalogue. The original 1.1.8 build stays pinned.
D = Path(__file__).resolve().parent
SOURCE = D / 'inputs/original.mcpack'
WORK = D / 'build'
OUT = D.parents[1] / 'outputs/水野四季馆'
WORLD_ENGINE = [1, 26, 70]
VERSION = [1, 1, 8]
FILE = OUT / 'Mizuno_Craft_Soft_VV_1.1.8.mcpack'
INDEX = 'textures/textures_list.json'
SET = '.texture_set.json'
MERS = 'metalness_emissive_roughness_subsurface'
FOLDERS = {'blocks', 'items', 'entity', 'models', 'painting', 'trims', 'particle', 'particles'}
# These are the only two existing normal maps. E.g. sandstone_normal.png,
# rail_normal.png and book_normal.png are all ordinary colour textures.
LAVA = {'textures/blocks/lava_'+k: 'lava_'+k+'_normal' for k in ('still', 'flow')}
NORMALS = {'textures/blocks/'+k for k in LAVA.values()}
WATER = 'water/water.json'
LIGHT = 'local_lighting/local_lighting.json'
SOURCE_SHA = '51a55ae79093624772b94d8897d206a277d3f2977c105d2aa73863c34ea005b2'


def js(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def water():
    # 26.70 biomes reference this identifier. Use the animated normal map,
    # without adding a separate set of procedural waves on top of it.
    return {
        'format_version': '1.26.0',
        'minecraft:water_settings': {
            'description': {'identifier': 'minecraft:default_water'},
            'particle_concentrations': {'chlorophyll': .35, 'suspended_sediment': .2, 'cdom': .45},
            'waves': {'enabled': False},
            'caustics': {'enabled': True, 'frame_length': .13, 'power': 1, 'scale': .45},
            'biome_water_color_contribution': .28
        }
    }


def lighting():
    # Preserve block light levels, including their gameplay effects. Only
    # tune the hue of existing point lights. No global exposure adjustment.
    colors = dict(torch='#E6C894', lantern='#CE965D', candle='#E6C597',
                  soul_torch='#79C9C7', soul_lantern='#7AC4C3', end_rod='#DFD9DB',
                  copper_torch='#AECF8C', copper_lantern='#ABCA89')
    return {
        'format_version': '1.21.120',
        'minecraft:local_light_settings': {
            'minecraft:'+k: {'light_color': v, 'light_type': 'point_light'}
            for k, v in colors.items()
        }
    }


def manifest(raw):
    doc = json.loads(raw)
    header = doc['header']
    header.update(name='§bMizuno Craft§r · 柔光 VV', min_engine_version=WORLD_ENGINE)
    for part in [header, *doc['modules']]:
        part['version'] = VERSION
    doc['capabilities'] = ['pbr']
    return doc


def targets(source):
    # Bedrock resolves duplicate stems in TGA > PNG order, including the
    # different resolutions of the two ghast_shooting textures.
    by_path = {}
    for path in sorted(source.namelist() if isinstance(source, zipfile.ZipFile) else source):
        parts = path.split('/')
        if (len(parts) >= 3 and parts[0] == 'textures' and parts[1] in FOLDERS
                and path.endswith(('.png', '.tga')) and path[:-4] not in NORMALS):
            by_path[path[:-4]] = path
    return by_path


def layers(source):
    """Yield companion files for an open mcpack or an in-memory file map."""
    read = source.read if isinstance(source, zipfile.ZipFile) else source.__getitem__
    samples = {}
    for key, name in targets(source).items():
        with Image.open(io.BytesIO(read(name))) as im:
            pixels = base64.b64encode(im.convert('RGBA').tobytes()).decode('ascii')
            samples[key] = [*im.size, pixels, name.endswith('.tga')]
    proc = subprocess.run(['node', str(D/'vv_materials.cjs')], check=True,
                          input=js(samples).encode(), stdout=subprocess.PIPE)
    result = json.loads(proc.stdout)
    assert result.keys() == samples.keys()
    for key, (packed, normal) in result.items():
        name = key.rsplit('/', 1)[1]
        settings = {'color': name, MERS: name+'_soft_mers'}
        yield key+'_soft_mers.png', base64.b64decode(packed)
        if key in LAVA:
            settings['normal'] = LAVA[key]
        elif normal:
            settings['normal'] = name+'_soft_normal'
            yield key+'_soft_normal.png', base64.b64decode(normal)
        yield key+SET, js({'format_version': '1.21.30', 'minecraft:texture_set': settings}).encode()


def files():
    if sha(SOURCE) != SOURCE_SHA:
        raise ValueError('Unexpected Mizuno input. Check the original 1.21.110 mcpack.')
    with zipfile.ZipFile(SOURCE) as source:
        data = {k: source.read(k) for k in source.namelist() if not k.endswith('/')}
        # Creator Tools treats companion maps as dependencies, not loose
        # textures. Keep the original colour paths in their original order.
        data[INDEX] = js([k for k in json.loads(data[INDEX]) if k not in NORMALS]).encode()
        data['manifest.json'] = js(manifest(data['manifest.json'])).encode()
        for k, raw in [(WATER, js(water()).encode()), (LIGHT, js(lighting()).encode()), *layers(source)]:
            if k in data:
                raise ValueError('Material path already in use: '+k)
            data[k] = raw
        return data


def build():
    tmp = WORK/'vv'/FILE.name
    tmp.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(tmp, 'w') as z:
        for k, raw in sorted(files().items()):
            z.writestr(zipfile.ZipInfo(k, (2026, 12, 18, 0, 0, 0)), raw, zipfile.ZIP_DEFLATED)
    verify(tmp)
    FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp.replace(FILE)
    print(FILE, sha(FILE), flush=True)


def verify(path=FILE):
    """Audit the shipped archive against the source, not a staging directory."""
    from collections import Counter
    import numpy as np

    def pixels(z, k):
        with Image.open(io.BytesIO(z.read(k))) as im:
            return np.array(im, dtype=np.int16)

    def check_water(z, key, mers, normal):
        # Independently reconstruct the wet surface gradient by frame. A
        # filter wrapping over the whole strip would leak between frames.
        width = 32 if 'flow' in key else 16
        assert mers.shape == (512, width, 4)
        assert not mers[:, :, [0, 1, 3]].any()
        assert 64 <= mers[:, :, 2].min() < mers[:, :, 2].max() <= 101
        color = pixels(z, key+'.png').reshape(-1, width, width, 4)
        assert (color[:, :, :, 3] > 0).all()
        luma = np.dot(color[..., :3], [.25, .6, .15]).astype('f')
        vectors = normal.reshape(-1, width, width, 3)
        for axis, channel in [(2, 0), (1, 1)]:
            gradient = np.roll(luma, -1, axis=axis) - np.roll(luma, 1, axis=axis)
            expected = np.clip(-.34*gradient, -15, 15)
            assert np.max(np.abs(vectors[..., channel]-128-expected)) <= .501
        assert len({frame.tobytes() for frame in vectors}) == len(vectors)
        if key.endswith('flow_grey'):
            assert np.array_equal(vectors[:, :, :16], vectors[:, :, 16:])

    assert sha(SOURCE) == SOURCE_SHA
    with zipfile.ZipFile(SOURCE) as source, zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        assert len({k.lower() for k in names}) == len(z.namelist()) and z.testzip() is None
        original = {k for k in source.namelist() if not k.endswith('/')}
        for k in original - {'manifest.json', INDEX}:
            assert z.read(k) == source.read(k), k
        assert json.loads(z.read('manifest.json')) == manifest(source.read('manifest.json'))
        assert json.loads(z.read(INDEX)) == [k for k in json.loads(source.read(INDEX)) if k not in NORMALS]
        assert json.loads(z.read(LIGHT)) == lighting() and json.loads(z.read(WATER)) == water()
        expected = original | {LIGHT, WATER}
        counts = Counter()
        layers_by_path = targets(source)
        peaks = dict(lantern=37, torch_on=25, sea_lantern=23, glowstone=25, redstone_lamp_on=26)
        for key, color_path in layers_by_path.items():
            prefix, name = key.rsplit('/', 1)
            counts[key.split('/')[1]] += 1
            data = json.loads(z.read(key+SET))
            layer = data['minecraft:texture_set']
            assert data['format_version'] == '1.21.30'
            assert {MERS, 'color'} <= layer.keys() <= {MERS, 'color', 'normal'}
            assert layer['color'] == name and layer[MERS] == name+'_soft_mers'
            with Image.open(io.BytesIO(source.read(color_path))) as im:
                w, h = im.size
            packed = prefix+'/'+layer[MERS]+'.png'
            expected.update((packed, key+SET))
            mers = pixels(z, packed)
            assert mers.shape == (h, w, 4) and (mers.max((0, 1)) <= [138, 37, 255, 31]).all(), key
            assert mers[:, :, 2].min() >= 64
            normal = None
            if 'normal' in layer:
                assert layer['normal'] == LAVA.get(key, name+'_soft_normal')
                nkey = prefix+'/'+layer['normal']+('.tga' if key in LAVA else '.png')
                expected.add(nkey)
                normal = pixels(z, nkey)
                assert normal.shape == (h, w, 3) and normal[:, :, 2].min() >= 248, nkey
                # The two original lava TGAs are lightly smoothed. Their
                # exact bytes are also checked against the pinned source above.
                tolerance = 4 if key in LAVA else .51
                assert np.max(abs(np.linalg.norm(normal-128, axis=2)-127)) <= tolerance, nkey
                counts['normal'] += 1
            if prefix != 'textures/blocks':
                continue
            if name in ('water_still', 'water_flow', 'water_still_grey', 'water_flow_grey'):
                check_water(z, key, mers, normal)
                counts['animated_water'] += 1
            if name in peaks:
                frames = mers[:, :, 1].reshape(-1, w, w)
                assert all(0 < v <= peaks[name] for v in frames.max((1, 2)))
                if name == 'lantern':
                    assert not frames[:, 8:].any() and not frames[:, :, 6:].any()
                if name == 'torch_on':
                    assert not frames[:, 8:].any()
            if name in ('planks_oak', 'stone', 'snow', 'wool_colored_white'):
                assert not mers[:, :, :2].any() and mers[:, :, 2].min() >= 190
            if name in ('iron_block', 'gold_block'):
                assert mers[:, :, 0].mean() > 85 and mers[:, :, 2].min() >= 140
        assert counts['animated_water'] == 4 and counts['blocks'] == 1331
        assert set(z.namelist()) == expected
        print('Soft VV', len(layers_by_path), 'texture sets', dict(counts), flush=True)


if __name__ == '__main__':
    build()
