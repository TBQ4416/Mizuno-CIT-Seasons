"""World-local Soft VV companion for Life. Never write to either source pack."""
import base64
import io
import subprocess
import json
import re
from contextlib import nullcontext
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from noel_grading import profiles, OLD_GRADE
from noel_glow import limits, emission, relight
from common import D, Image, RP, WORK, js, read, sha
import soft_vv as vv
import noel_water

FILE = WORK/'noel/Mizuno_Town_Soft.mcpack'
VERSION = [1, 2, 4]
MER = 'metalness_emissive_roughness'
CUSTOM = 'textures/blocks/mzc/'
BASE_SHA = 'ca1cb50005b386ebab68c7216b3fe54b3c9723e96c8a430850ec0694a224a739'
ATLAS = 'textures/terrain_texture.json'
FLIPS = 'textures/flipbook_textures.json'
TABLES = {ATLAS, FLIPS, 'blocks.json'}


def _paths(node):
    if isinstance(node, str):
        if node.startswith('textures/blocks/'):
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


def _life_tables(names):
    # The soft layer sits above Life to supply lower-emission light masks.
    # Leave all model, rendering and UI definitions to Life, as before.
    return TABLES | {k for k in names if k.endswith('.json') and
                     k.startswith(('models/', 'entity/', 'render_controllers/', 'ui/', 'textures/ui/'))
                     and (RP/k).is_file()}


def _soft_lamps(data, lamps):
    if not lamps:
        return
    process = subprocess.run(['node', str(D/'vv_materials.cjs'), '--soft-lamps'],
                             input=js(lamps).encode(), stdout=subprocess.PIPE, check=True)
    result = json.loads(process.stdout)
    assert result.keys() == lamps.keys()
    for stem, image in result.items():
        leaf = stem.rsplit('/', 1)[-1]
        data[stem+'_soft_mer.png'] = base64.b64decode(image, validate=True)
        data[stem+vv.SET] = js({'format_version': '1.21.30', 'minecraft:texture_set': {
            'color': leaf, MER: leaf+'_soft_mer'}}).encode()


def _build_data():
    assert sha(vv.FILE) == BASE_SHA, 'Expected unmodified Soft VV 1.1.8'
    with ZipFile(vv.FILE) as base:
        delegated = _life_tables(base.namelist())
        data = {k: base.read(k) for k in base.namelist() if k not in delegated}
        life = {k: read(RP/k) for k in TABLES}
        _check_tables({k: json.loads(base.read(k)) for k in TABLES}, life)

    # Each set must resolve its own colour and surface maps in this pack.
    # Existing hand-painted light masks are never inferred from brightness.
    index = json.loads(data[vv.INDEX])
    lamps = {}
    buf = io.BytesIO()
    with ZipFile(buf, 'w') as colors:
        for stem in sorted(set(_paths(life[ATLAS]['texture_data']))):
            if stem+vv.SET in data:
                continue
            key = next((stem+ext for ext in ('.tga', '.png') if (RP/(stem+ext)).is_file()), None)
            if key is None:
                assert not stem.startswith(CUSTOM), stem
                continue
            data[key] = (RP/key).read_bytes()
            index.append(stem)
            if (RP/(stem+vv.SET)).is_file():
                layer = read(RP/(stem+vv.SET))['minecraft:texture_set']
                leaf = stem.rsplit('/', 1)[-1]
                assert layer == {'color': leaf, MER: leaf+'_mer'}, stem
                lamps[stem] = base64.b64encode((RP/(stem+'_mer.png')).read_bytes()).decode('ascii')
            else:
                colors.writestr(key, data[key])
    _soft_lamps(data, lamps)
    with ZipFile(buf) as colors:
        for key, raw in vv.layers(colors):
            assert key not in data, key
            data[key] = raw
    data[vv.INDEX] = js(index).encode()
    return data


def build(previous=None):
    if previous is None:
        data = _build_data()
    else:
        # Reuse the exact shipped surfaces, including the off-state variants.
        prefix = 'resource_packs/mizuno/'
        data = {k[len(prefix):]:previous.read(k) for k in previous.namelist() if k.startswith(prefix)}
        assert json.loads(data['manifest.json'])['header']['version'] == [1,2,1]
        del data[OLD_GRADE]
    data.update({k:js(v).encode() for k,v in profiles().items()})
    relight(data)
    # The six bed frames keep their original colour maps. Flatten only the
    # town's optional MERS layer, without giving the frames any emission.
    for i in range(6):
        stem = CUSTOM + f'cit_bed_{i}'
        with Image.open(io.BytesIO(data[stem+'.png'])) as color:
            mask = Image.new('RGBA', color.size, (0, 0, 255, 0))
        buf = io.BytesIO()
        mask.save(buf, format='PNG')
        data[stem+'_soft_mers.png'] = buf.getvalue()
    for key in noel_water.SURFACES:
        data[key] = noel_water.surface(key, data[key])
    manifest = json.loads(data['manifest.json'])
    for part in [manifest['header'], *manifest['modules']]:
        part['version'] = VERSION
    manifest['header'].update(name='pack.name', pack_scope='world')
    data['manifest.json'] = js(manifest).encode()
    for lang, title in [('zh_CN', '雪镇柔光'), ('en_US', 'Snow Town Soft')]:
        key = f'texts/{lang}.lang'
        name = f'pack.name=§bMizuno Craft§r · {title} VV ' + '.'.join(map(str, VERSION))
        data[key] = re.sub(r'pack\.name=[^\r\n]*', name, data[key].decode()).encode()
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
        stack = [doc('resource_packs/'+p+'/manifest.json')['header'] for p in ('score', 'mizuno', 'mzc')]
        assert refs == [{'pack_id': h['uuid'], 'version': h['version']} for h in stack]
        assert stack[1]['version'] == VERSION
        assert stack[1]['uuid'] == json.loads(base.read('manifest.json'))['header']['uuid']
        delegated = _life_tables(base.namelist())
        assert not any(soft+k in names for k in delegated)
        assert all(life+k in names for k in delegated)
        assert soft+OLD_GRADE not in names
        settings = profiles()
        for key, profile in settings.items():
            assert doc(soft+key) == profile, key
        tables = {k: doc(life+k) for k in TABLES}
        _check_tables({k: json.loads(base.read(k)) for k in TABLES}, tables)
        # Only green in a selected lamp MER(S) may differ. Compare the other
        # channels individually, including alpha (subsurface scattering).
        changed = delegated | settings.keys() | {'manifest.json', vv.INDEX, 'texts/en_US.lang', 'texts/zh_CN.lang'}
        for key in set(base.namelist()) - changed:
            raw = z.read(soft+key)
            if key in noel_water.SURFACES:
                assert raw == noel_water.surface(key,base.read(key)), key
            elif limits(key):
                with Image.open(io.BytesIO(base.read(key))) as src, Image.open(io.BytesIO(raw)) as dst:
                    assert src.mode == dst.mode == 'RGBA' and src.size == dst.size, key
                    for i,(a,b) in enumerate(zip(src.split(),dst.split())):
                        expected_channel = emission(a,limits(key)) if i==1 else a
                        assert expected_channel.tobytes() == b.tobytes(), key
            else:
                assert raw == base.read(key), key

        index = set(doc(soft+vv.INDEX))
        added = index - set(json.loads(base.read(vv.INDEX)))
        expected = set()
        lamps = 0
        terrain = set(_paths(tables[ATLAS]['texture_data']))
        custom = {k for k in terrain if k.startswith(CUSTOM)}
        assert custom and all(soft+k+vv.SET in names for k in custom)
        # textures_list also includes non-PBR resources such as biome colour maps.
        sets = {k[len(soft):-len(vv.SET)] for k in names if k.startswith(soft) and k.endswith(vv.SET)}
        assert sets <= index, sets - index
        # Keep the globe flat and transparent. Terracotta gets very subtle relief.
        for tile, relief in [('ctm/cyan_0', False), ('tiles/terracotta_cyan_0', True)]:
            sample = doc(soft+CUSTOM+tile+vv.SET)['minecraft:texture_set']
            assert ('normal' in sample) == relief, tile
        for stem in terrain:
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
            if life+stem+vv.SET in names:
                from PIL import ImageChops
                lamps += 1
                assert layers == {'color': leaf, MER: leaf+'_soft_mer'}
                assert doc(life+stem+vv.SET)['minecraft:texture_set'] == {'color': leaf, MER: leaf+'_mer'}
                with Image.open(io.BytesIO(z.read(life+stem+'_mer.png'))) as src, \
                     Image.open(io.BytesIO(z.read(soft+stem+'_soft_mer.png'))) as dest:
                    assert src.mode == dest.mode == 'RGB' and src.size == dest.size == size
                    r, g, b = src.split()
                    dim = g.point([0]+[max(1,round(i*37/255)) for i in range(1,256)])
                    glow = emission(dim,limits(stem+'_soft_mer.png'))
                    assert not ImageChops.difference(dest,Image.merge('RGB',(r,glow,b))).getbbox(), stem
                continue
            assert layers[vv.MERS] == leaf+'_soft_mers'
            for field, mode in [(vv.MERS, 'RGBA'), ('normal', 'RGB')]:
                if field == 'normal' and field not in layers:
                    assert stem.startswith(CUSTOM) or stem.endswith('/waterlily_empty'), stem
                    continue
                companion = soft+folder+'/'+layers[field]+'.png'
                with Image.open(io.BytesIO(z.read(companion))) as image:
                    assert image.size == size and image.mode == mode, companion
                    if field == vv.MERS:
                        metal, glow, rough, _ = image.getextrema()
                        assert glow[1] == 0 and rough[0] >= 133 and metal[1] <= 138, companion
                        if not stem.startswith(CUSTOM):
                            assert metal[1] == 0, companion
                    elif stem.startswith(CUSTOM):
                        u, v, blue = image.getextrema()
                        assert min(u[0], v[0]) >= 121 and max(u[1], v[1]) <= 135, companion
                        assert blue[0] >= 254, companion
        assert added == expected and added, added ^ expected
        assert lamps == sum(k.startswith(life+CUSTOM) and k.endswith(vv.SET) for k in names)
        print('Verified Soft VV:', len(custom), 'custom paths including', lamps, 'light masks,',
              len(added-custom), 'terrain extensions', flush=True)
