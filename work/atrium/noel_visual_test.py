"""Regression checks on the shipped 1.2.3 world and its 1.4.3 atlas edition."""
from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np

from common import Image
from noel_delivery import PREVIOUS, CANDIDATE, LIFE_PACKS, life_files

SOFT = 'resource_packs/mizuno/'


def check_cycle(z):
    def read(path, kind):
        return json.loads(z.read(SOFT+path))['minecraft:'+kind]

    biome = read('biomes/ice_plains.client_biome.json', 'client_biome')
    assert biome['description']['identifier'] == 'minecraft:ice_plains'
    profiles = {}
    for kind, directory in [('lighting','lighting'), ('atmosphere','atmospherics'),
                            ('color_grading','color_grading'), ('fog','fogs'), ('water','water')]:
        key = kind+'_identifier'
        binding = 'fog_appearance' if kind == 'fog' else key
        name = biome['components']['minecraft:'+binding][key]
        path = 'water/water.json' if kind == 'water' else directory+'/mzc_town.json'
        profile = read(path, kind+'_settings')
        assert profile['description']['identifier'] == name
        profiles[kind] = profile

    def check_keys(node):
        if not isinstance(node, dict):
            return
        if '0.0' in node or '1.0' in node:
            keys = list(map(float, node))
            assert keys == sorted(set(keys)) and keys[0] == 0 and keys[-1] == 1
            assert node['0.0'] == node['1.0']
        for child in node.values():
            check_keys(child)

    check_keys(profiles)
    light = profiles['lighting']
    orbit = light['directional_lights']['orbital']
    sun, moon = (orbit[k]['illuminance'] for k in ('sun','moon'))
    assert sun['0.0'] > sun['0.22'] > sun['0.28'] > sun['0.292'] == 0 == sun['0.708']
    assert 0 == moon['0.0'] < moon['0.257'] < moon['0.5'] < 1
    assert 0 < profiles['atmosphere']['moon_mie_strength']['0.5'] < .25
    assert all(.1 <= v <= 1 for v in light['sky']['intensity'].values())
    assert all(0 <= v <= 5 for v in light['ambient']['illuminance'].values())
    density = profiles['fog']['volumetric']['density']
    assert 0 < density['air']['max_density'] <= .012
    assert density['weather']['max_density'] == .103
    sky = light['sky']['intensity']
    assert .75 <= sky['0.0'] <= .85 and sky['0.5'] == .88
    for fog in density.values():
        assert fog['max_density_height'] < fog['zero_density_height'] <= 128
    fall = profiles['fog']['distance']['weather']
    assert fall['render_distance_type'] == 'render' and 0 < fall['fog_start'] < fall['fog_end'] <= 1
    water = profiles['water']
    waves = water['waves']
    assert waves['enabled'] and 0 < waves['depth'] < .5 and 1 <= waves['octaves'] <= 8
    assert 0 < water['biome_water_color_contribution'] <= 1
    assert water['particle_concentrations']['suspended_sediment'] < .1
    assert biome['components']['minecraft:water_appearance']['surface_color'] == '#14559b'


def check_water(old, new):
    keys = set()
    for state in ('still', 'flow', 'still_grey', 'flow_grey'):
        width = 32 if 'flow' in state else 16
        stem = SOFT+'textures/blocks/water_'+state
        for kind, channels in [('normal',3), ('mers',4)]:
            key = stem+'_soft_'+kind+'.png'
            keys.add(key)

            def frames(z):
                with Image.open(BytesIO(z.read(key))) as im:
                    assert im.size == (width,512)
                    return np.asarray(im, dtype=np.int16).reshape(-1,width,width,channels)

            a, b = frames(old), frames(new)
            assert len({frame.tobytes() for frame in b}) == 512//width
            if kind == 'mers':
                assert not b[..., [0,1,3]].any()
                assert 50 <= b[..., 2].min() < b[..., 2].max() <= 70
                assert b[..., 2].mean() < a[..., 2].mean()
            else:
                assert np.abs(b[..., :2]-128).max() <= 8 and b[..., 2].min() >= 254
                # Verify a frame-local, wrapping kernel on both sides of every seam.
                xy = a[..., :2]-128
                kernel = (1,2,1)
                blurred = sum(wx*wy*np.roll(xy,(dx,dy),axis=(1,2))
                              for dx,wx in enumerate(kernel,-1) for dy,wy in enumerate(kernel,-1))
                assert np.abs(b[..., :2]-128 - .52*blurred/16 - .20*xy).max() <= .501
                if state == 'flow_grey':
                    assert np.array_equal(b[:, :, :16], b[:, :, 16:])
    return keys


def compare(old, new):
    # Check the actual output, without calling the generator's mask lookup.
    from noel_map import verify_map
    assert len(set(new.namelist())) == len(new.namelist())
    chart = verify_map(new)
    keys = set(new.namelist()) - chart
    assert keys == (set(old.namelist()) - {SOFT+'color_grading/cold_color_grading.json'}) | {
        SOFT+'biomes/ice_plains.client_biome.json',
        *(SOFT+d+'/mzc_town.json' for d in ['lighting','atmospherics','color_grading','fogs'])}
    for k in ('levelname.txt','level.dat'):
        assert old.read(k).replace(b'1.2.3', b'1.4.3') == new.read(k)
    skip = {'levelname.txt','level.dat','world_resource_packs.json',
            SOFT+'manifest.json', SOFT+'texts/zh_CN.lang', SOFT+'texts/en_US.lang',
            SOFT+'local_lighting/local_lighting.json', SOFT+'water/water.json'} | check_water(old,new)
    skip.update({'world_behavior_packs.json','behavior_packs/guide/manifest.json',
                 'behavior_packs/guide/scripts/main.js','behavior_packs/guide/scripts/menu.js',
                 'resource_packs/score/manifest.json'})
    # Check the newly embedded packs even when running this test without BDS.
    remaining = {k for k in keys if k.startswith(tuple(LIFE_PACKS))}
    for k, raw in life_files():
        remaining.remove(k)
        assert new.read(k) == raw, k
        skip.add(k)
    assert not remaining
    data = 'behavior_packs/guide/scripts/data.js'
    def tracks(world):
        line, = [s for s in world.read(data).decode().splitlines() if s.startswith('export const TRACKS=')]
        return json.loads(line.split('=',1)[1][:-1])
    before, after = tracks(old), tracks(new)
    assert before[5][:2] == ['orbit','致爱丽丝'] and after[5][:2] == ['orbit','月光']
    assert before[:5] + before[6:] == after[:5] + after[6:]
    track = 'resource_packs/score/sounds/music/seasons/orbit.ogg'
    assert old.read(track) != new.read(track)
    skip.update((track, data))
    for index in range(6):
        stem = SOFT+f'textures/blocks/mzc/cit_bed_{index}'
        layers = json.loads(new.read(stem+'.texture_set.json'))['minecraft:texture_set']
        assert layers == {'color': f'cit_bed_{index}',
                          'metalness_emissive_roughness_subsurface': f'cit_bed_{index}_soft_mers'}
        assert old.read(stem+'.png') == new.read(stem+'.png')
        mask = stem+'_soft_mers.png'
        with Image.open(BytesIO(new.read(mask))) as image:
            assert image.mode == 'RGBA' and image.getextrema() == ((0,0),(0,0),(255,255),(0,0))
        skip.add(mask)
    peaks = {}
    for k in keys.intersection(old.namelist()) - skip:
        a, b = old.read(k), new.read(k)
        if a == b:
            continue
        assert k.startswith(SOFT+'textures/blocks/') and k.endswith(('_soft_mer.png','_soft_mers.png')), k
        assert '_off' not in k, k
        with Image.open(BytesIO(a)) as src, Image.open(BytesIO(b)) as dst:
            assert src.mode == dst.mode and src.size == dst.size, k
            for i, (first, second) in enumerate(zip(src.split(), dst.split())):
                if i == 1:
                    assert all((p == q == 0) or (0 < p <= q) for p, q in zip(first.tobytes(), second.tobytes())), k
                    assert first.getextrema()[1] < second.getextrema()[1], k
                    peaks[k.split('/blocks/')[1]] = second.getextrema()[1]
                else:
                    assert first.tobytes() == second.tobytes(), k
    assert len(peaks) == 89 and sum(k.startswith('mzc/') for k in peaks) == 34
    assert (peaks['sea_lantern_soft_mers.png'] < peaks['lantern_soft_mers.png'] <
            peaks['mzc/cit_lantern_0_soft_mer.png'] < peaks['mzc/cit_torch_flame_soft_mer.png'] < 160)
    print('Life, library and unchanged other recordings OK. 89 light masks, water, weather and celestial cycle OK.')


if __name__ == '__main__':
    with ZipFile(PREVIOUS) as old, ZipFile(CANDIDATE) as new:
        check_cycle(new)
        compare(old, new)
