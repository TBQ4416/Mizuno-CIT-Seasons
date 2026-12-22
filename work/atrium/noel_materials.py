"""World-local Soft VV companion for Life. Never write to either source pack."""
import io
import json
import re
from contextlib import nullcontext
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from common import Image, RP, WORK, js, read, sha
import soft_vv as vv

FILE = WORK/'noel/Mizuno_Town_Soft.mcpack'
VERSION = [1, 2, 0]
BASE_SHA = 'ca1cb50005b386ebab68c7216b3fe54b3c9723e96c8a430850ec0694a224a739'
ATLAS = 'textures/terrain_texture.json'
FLIPS = 'textures/flipbook_textures.json'
TABLES = {ATLAS, FLIPS, 'blocks.json'}


def _paths(node):
    if isinstance(node, str):
        if node.startswith('textures/blocks/') and not node.startswith('textures/blocks/mzc/'):
            yield node
    elif isinstance(node, (list, dict)):
        for child in node.values() if isinstance(node, dict) else node:
            yield from _paths(child)


def _check_tables(base, life):
    # Life supplies both the original artwork bindings and the variants.
    # Ensure nothing is lost when retiring the lower pack's duplicate tables.
    assert base[ATLAS]['texture_data'].keys() <= life[ATLAS]['texture_data'].keys()
    assert all(life['blocks.json'].get(k) == v for k, v in base['blocks.json'].items())
    def animations(rows):
        return {(r['atlas_tile'], r['flipbook_texture']) for r in rows}
    assert animations(base[FLIPS]) <= animations(life[FLIPS])


def _build_data():
    assert sha(vv.FILE) == BASE_SHA, 'Expected unmodified Soft VV 1.1.8'
    with ZipFile(vv.FILE) as base:
        data = {k: base.read(k) for k in base.namelist() if k not in TABLES}
        life = {k: read(RP/k) for k in TABLES}
        _check_tables({k: json.loads(base.read(k)) for k in TABLES}, life)

    # A texture set must find its own colour image inside the same pack.
    # Do not copy model textures or shadow Life's authored emissive layers.
    index = json.loads(data[vv.INDEX])
    buf = io.BytesIO()
    with ZipFile(buf, 'w') as colors:
        for stem in sorted(set(_paths(life[ATLAS]['texture_data']))):
            if stem+vv.SET in data or (RP/(stem+vv.SET)).exists():
                continue
            for suffix in ('.tga', '.png'):
                key = stem+suffix
                if (RP/key).is_file():
                    data[key] = (RP/key).read_bytes()
                    colors.writestr(key, data[key])
                    index.append(stem)
                    break
    with ZipFile(buf) as colors:
        for key, raw in vv.layers(colors):
            assert key not in data, key
            data[key] = raw
    data[vv.INDEX] = js(index).encode()
    manifest = json.loads(data['manifest.json'])
    for part in [manifest['header'], *manifest['modules']]:
        part['version'] = VERSION
    manifest['header'].update(name='pack.name', pack_scope='world')
    data['manifest.json'] = js(manifest).encode()
    for lang, title in [('zh_CN', '雪镇柔光'), ('en_US', 'Snow Town Soft')]:
        key = f'texts/{lang}.lang'
        name = f'pack.name=§bMizuno Craft§r · {title} VV ' + '.'.join(map(str, VERSION))
        data[key] = re.sub(r'pack\.name=[^\r\n]*', name, data[key].decode()).encode()
    return data


def build():
    data = _build_data()
    FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_suffix('.writing')
    with ZipFile(tmp, 'w') as z:
        for name, raw in sorted(data.items()):
            z.writestr(ZipInfo(name, (2026, 12, 21, 0, 0, 0)), raw, ZIP_DEFLATED)
    with ZipFile(tmp) as z:
        assert z.testzip() is None
    tmp.replace(FILE)
    print('Town Soft VV', VERSION, sum(k.endswith(vv.SET) for k in data), 'texture sets', flush=True)
    return FILE


def verify(path):
    """Check the effective resource stack in the assembled world, including animated variants."""
    life, soft = 'resource_packs/mzc/', 'resource_packs/mizuno/'
    src = nullcontext(path) if isinstance(path, ZipFile) else ZipFile(path)
    with src as z, ZipFile(vv.FILE) as base:
        names = set(z.namelist())
        def doc(key):
            return json.loads(z.read(key))
        refs = doc('world_resource_packs.json')
        stack = [doc('resource_packs/'+p+'/manifest.json')['header'] for p in ('score', 'mzc', 'mizuno')]
        assert refs == [{'pack_id': h['uuid'], 'version': h['version']} for h in stack]
        assert stack[-1]['version'] == VERSION
        assert stack[-1]['uuid'] == json.loads(base.read('manifest.json'))['header']['uuid']
        assert not any(soft+k in names for k in TABLES)
        tables = {k: doc(life+k) for k in TABLES}
        _check_tables({k: json.loads(base.read(k)) for k in TABLES}, tables)
        # Preserve the original lighting, animated water, base images and surface maps.
        changed = TABLES | {'manifest.json', vv.INDEX, 'texts/en_US.lang', 'texts/zh_CN.lang'}
        for key in set(base.namelist()) - changed:
            assert z.read(soft+key) == base.read(key), key

        index = set(doc(soft+vv.INDEX))
        added = index - set(json.loads(base.read(vv.INDEX)))
        expected = set()
        for stem in set(_paths(tables[ATLAS]['texture_data'])):
            if life+stem+vv.SET in names:
                continue
            color = next((stem+ext for ext in ('.tga', '.png') if life+stem+ext in names), None)
            if not color:  # Some vanilla bindings intentionally use the game's built-in images.
                continue
            assert z.read(life+color) == z.read(soft+color), stem
            if stem+vv.SET in base.NameToInfo:
                continue
            expected.add(stem)
            layers = doc(soft+stem+vv.SET)['minecraft:texture_set']
            folder, leaf = stem.rsplit('/', 1)
            assert layers['color'] == leaf
            with Image.open(io.BytesIO(z.read(soft+color))) as image:
                size = image.size
            for field, mode in [(vv.MERS, 'RGBA'), ('normal', 'RGB')]:
                if field == 'normal' and stem.endswith('/waterlily_empty'):
                    continue  # Transparent placeholder for the unflowered lily pad.
                companion = soft+folder+'/'+layers[field]+'.png'
                with Image.open(io.BytesIO(z.read(companion))) as image:
                    assert image.size == size and image.mode == mode, companion
                    if field == vv.MERS:
                        metal, glow, rough, _ = image.getextrema()
                        assert metal[1] == glow[1] == 0 and rough[0] >= 133, companion
        assert added == expected and added, added ^ expected
        print('Verified Soft VV terrain extensions:', len(added), flush=True)
