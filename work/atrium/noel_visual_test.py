"""Regression checks on the shipped 1.2.3 world and its relit 1.2.4 copy."""
from io import BytesIO
import json
from zipfile import ZipFile

from common import Image
from noel_delivery import PREVIOUS, CANDIDATE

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
    fog = profiles['fog']['volumetric']['density']['air']
    assert 0 < fog['max_density'] < .1 and fog['max_density_height'] < fog['zero_density_height'] <= 128


def compare(old, new):
    # Check the actual output, without calling the generator's mask lookup.
    keys = set(new.namelist())
    assert len(keys) == len(new.namelist())
    assert keys == (set(old.namelist()) - {SOFT+'color_grading/cold_color_grading.json'}) | {
        SOFT+'biomes/ice_plains.client_biome.json',
        *(SOFT+d+'/mzc_town.json' for d in ['lighting','atmospherics','color_grading','fogs'])}
    for k in ('levelname.txt','level.dat'):
        assert old.read(k).replace(b'1.2.3', b'1.2.4') == new.read(k)
    skip = {'levelname.txt','level.dat','world_resource_packs.json',
            SOFT+'manifest.json', SOFT+'texts/zh_CN.lang', SOFT+'texts/en_US.lang',
            SOFT+'local_lighting/local_lighting.json'}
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
    print('World unchanged outside visual update. 55 vanilla + 34 custom masks, celestial cycle and biome bindings OK.')


if __name__ == '__main__':
    with ZipFile(PREVIOUS) as old, ZipFile(CANDIDATE) as new:
        check_cycle(new)
        compare(old, new)
