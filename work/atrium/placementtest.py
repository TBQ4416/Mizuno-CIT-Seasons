"""Derive the expected placement results from the shipped blocks, independently of the script."""
import re
from collections import defaultdict

from common import BP, js, read
from railtest import run_test


def test():
    aliases = dict(oak_fence_gate='fence_gate', grass='short_grass', dirt_path='grass_path',
                   lily_pad='waterlily', kelp_plant='kelp', tall_seagrass='seagrass')
    cases = defaultdict(list)
    for path in sorted((BP/'blocks').glob('*.json')):
        block = read(path)['minecraft:block']
        target = block['description']['identifier']
        if target.startswith('mzc:je_'):
            family = re.sub(r'_\d+$', '', target.removeprefix('mzc:je_'))
            source = aliases.get(family, family)
        elif 'mzc:ctm' in block['components']:
            name = target.removeprefix('mzc:')
            if name.startswith('glass_'):
                source = name.removeprefix('glass_') + '_stained_glass'
            else:
                source = 'hardened_clay' if name == 'terracotta' else name.removeprefix('terracotta_') + '_terracotta'
        else:
            continue
        cases[source].append(target)
    assert len(cases) == 72 and sum(map(len, cases.values())) == 105
    run_test('placementtest', {'placed': 72, 'models': 105},
             {'scripts/cases.js': 'export const cases = ' + js(cases) + ';\n'})


if __name__ == '__main__':
    test()
