"""Check the block catalogue independently, then drive the isolated GameTest world."""
import argparse
import json
import re
from collections import defaultdict

from common import BP, js, read


def placement_cases():
    aliases = dict(oak_fence_gate='fence_gate', grass='short_grass')
    cases = defaultdict(list)
    for path in sorted((BP/'blocks').glob('*.json')):
        block = read(path)['minecraft:block']
        target = block['description']['identifier']
        if target.startswith('mzc:je_'):
            family = re.sub(r'_\d+$', '', target.removeprefix('mzc:je_'))
            source = aliases.get(family, family)
        elif target.startswith('mzc:ctm_'):
            source = target.removeprefix('mzc:ctm_')
            assert 'minecraft:item_visual' in block['components'], target
        elif 'mzc:ctm' in block['components']:
            name = target.removeprefix('mzc:')
            if name.startswith('glass_'):
                source = name.removeprefix('glass_') + '_stained_glass'
            else:
                source = 'hardened_clay' if name == 'terracotta' else name.removeprefix('terracotta_') + '_terracotta'
        else:
            continue
        cases[source].append(target)
    assert len(cases) == 75 and sum(map(len, cases.values())) == 84
    assert {k: len(v) for k, v in cases.items() if len(v) > 1} == {
        'bookshelf': 3, 'fern': 5, 'short_grass': 4,
    }
    # Detect drift between placed models, their primary inventory items and
    # the shared material registry without executing the behavior pack.
    script = (BP/'scripts/model_materials.js').read_text('utf-8-sig')
    rows, _ = json.JSONDecoder().raw_decode(script.split('export const materialPairs = ', 1)[1])
    registered = {}
    for vanilla, primary, *sizes in rows:
        name = vanilla.removeprefix('minecraft:')
        assert name not in registered and vanilla.startswith('minecraft:'), vanilla
        registered[name] = [primary] + [f'{primary}_{i}' for i in range(1, sizes[0] if sizes else 1)]
        item = read(BP / 'items' / (primary.removeprefix('mzc:') + '.json'))['minecraft:item']
        placer = item['components']['minecraft:block_placer']
        assert placer['block'] == item['description']['identifier'] == primary
        assert placer['replace_block_item'] and placer['aligned_placement'] == (name not in ('fern', 'short_grass'))
    assert registered == cases, 'Material registry differs from the independently derived block catalogue'
    for family in ('stone', 'dirt_path', 'sculk', 'deepslate', 'lily_pad'):
        assert not list((BP/'blocks').glob(f'je_{family}.json')), family
        assert not list((BP/'blocks').glob(f'je_{family}_[0-9]*.json')), family
        assert not (BP/'items'/f'je_{family}.json').exists(), family
    return cases


def test(check_only=False):
    cases = placement_cases()
    if check_only:
        print('75 native placers, 84 models, 5 retired item families')
        return
    from railtest import run_test
    run_test('placementtest', {'placed': 75, 'models': 84, 'vanilla': 20, 'planted': 36},
             {'scripts/cases.js': 'export const cases = ' + js(cases) + ';\n'})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Check definitions only, without running Bedrock.')
    test(parser.parse_args().check)
