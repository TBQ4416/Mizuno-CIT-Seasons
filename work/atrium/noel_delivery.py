"""Package a real Bedrock save and test independent copies. Windows, BDS 1.26.70.3."""
import io
import json
import shutil
import struct
import sys
import time
import zipfile
from copy import copy
from pathlib import Path
from tempfile import TemporaryDirectory

from common import ROOT, BP, RP, D, BDS, OUT, sha, save, read, js
import nbtlib as nb
import noel_materials
import noel_migrate
import noel_ballroom
import scene
from baker import Session, last, level, nbt, reference
from noel import BASE_TOWN, DIR, SCORE, TITLE, restore_town
import noel_furnish
from noel_guide import build_guide
from noel_climate import ICE_PLAINS, snow_preset, winterize, check_biomes
from noel_score import BOOK, WORLD_ENGINE, SCORE_VERSION
from noel_timing import SECONDS
from inspectdb import assess, get, openCopy, sub
from deliver import archiveTree, zipfiles, checkzip

ROOM_BASE = OUT/'Mizuno_Christmas_1.2.2.mcworld'
PREVIOUS = OUT/'Mizuno_Christmas_1.2.3.mcworld'
FILE = OUT/'Mizuno_Christmas_1.4.3.mcworld'
CANDIDATE = DIR/FILE.name
WORLD_TITLE = TITLE+' 1.4.3'
LIBRARY = 'sounds/music/seasons/orbit.ogg'
BETA_FLAGS = {'gametest', 'experiments_ever_used', 'saved_with_toggled_experiments'}
LIFE_VERSION = '.'.join(map(str, reference(BP)['version']))
LIFE = ROOT/'dist'/f'Mizuno_Life_{LIFE_VERSION}.mcaddon'
LIFE_PACKS = {'behavior_packs/mzc/':'mizuno_life_bp.mcpack',
              'resource_packs/mzc/':'mizuno_life_rp.mcpack'}
PACKS = {'behavior': {'guide':DIR/'guide', 'mzc':BP},
         'resource': {'score':SCORE, 'mizuno':noel_materials.FILE, 'mzc':RP}}


def resource_manifest(name, raw):
    """Enable Vibrant Visuals on world-local copies only. Keep pack identities."""
    doc = json.loads(raw.decode('utf-8-sig'))
    assert any(m['type'] == 'resources' for m in doc['modules'])
    caps = doc.setdefault('capabilities', [])
    minimum = doc['header']['min_engine_version']
    version = SCORE_VERSION if name == 'score' else None
    if version is None and 'pbr' in caps and minimum >= WORLD_ENGINE:
        return raw
    if version:
        for part in [doc['header'], *doc['modules']]:
            assert part['version'] <= version, (name, part['version'])
            part['version'] = version
    if 'pbr' not in caps:
        caps.append('pbr')
    doc['header']['min_engine_version'] = max(minimum, WORLD_ENGINE)
    return json.dumps(doc, ensure_ascii=False, indent=2).encode('utf8')


def pack_refs(layer):
    refs = []
    for name, source in PACKS[layer].items():
        if layer == 'resource':
            if name == 'mizuno':
                with zipfile.ZipFile(source) as pack:
                    raw = pack.read('manifest.json')
            else:
                raw = resource_manifest(name, (source/'manifest.json').read_bytes())
            h = json.loads(raw.decode('utf-8-sig'))['header']
            refs.append(dict(pack_id=h['uuid'], version=h['version']))
        else:
            refs.append(reference(source))
    return refs


def check_upgrade(prior, stack):
    # The town-specific light masks must outrank the generic Life MERs.
    versions = {p['pack_id']: p['version'] for p in prior}
    assert len(versions) == len(prior) == len(stack)
    assert versions.keys() == {p['pack_id'] for p in stack}
    assert all(versions[p['pack_id']] <= p['version'] for p in stack)


def configure_life(n):
    # Keep the original world settings. The packaged Life entry point uses
    # the Beta APIs switch, unlike the standalone CIT module.
    deps = read(BP/'manifest.json')['dependencies']
    assert any(d.get('module_name') == '@minecraft/server' and
               d['version'].endswith('-beta') for d in deps)
    flags = n.setdefault('experiments', nb.Compound())
    assert {k for k,v in flags.items() if v} <= BETA_FLAGS
    for key in BETA_FLAGS:
        flags[key] = nb.Byte(1)
    n['LevelName'] = nb.String(WORLD_TITLE)


def header(folder, source):
    level(folder/'level.dat', source/'level.dat',surface='snow')
    n = nbt(folder/'level.dat')
    configure_life(n)
    n['SpawnZ'] = nb.Int(20)
    n['Time'] = nb.Long(11600)
    snow_preset(n)
    write_level(folder, n)
    save(folder/'levelname.txt', WORLD_TITLE)
    for layer in PACKS:
        save(folder/('world_'+layer+'_packs.json'), pack_refs(layer))


def write_level(folder, n):
    out = io.BytesIO()
    n.write(out, byteorder='little')
    save(folder/'level.dat', struct.pack('<II',10,len(out.getvalue())) + out.getvalue())


def test_candidate(task):
    # Test the actual archive, in isolation from the game and the build tree.
    with TemporaryDirectory(prefix='SeasonsSnowLab', dir=BDS/'worlds') as tmp:
        world = Path(tmp)
        unpack_candidate(world)
        run_lab(world, task)


def unpack_candidate(folder):
    with zipfile.ZipFile(CANDIDATE) as z:
        assert all('..' not in Path(k).parts and not k.startswith('/') and
                   ':' not in k and chr(92) not in k for k in z.namelist())
        z.extractall(folder)


def run_lab(world, task):
    n = nbt(world/'level.dat')
    assert {k for k,v in n['experiments'].items() if v} == BETA_FLAGS
    guide = world/'behavior_packs/guide'
    meta = read(guide/'manifest.json')
    meta['dependencies'].append({'module_name':'@minecraft/server-gametest', 'version':'1.0.0-beta'})
    save(guide/'manifest.json', meta)
    scripts = guide/'scripts'
    choice = scripts/'menu.js'
    src = choice.read_text('utf8')
    assert 'const res=await f.show(p);' in src
    save(choice, src.replace('const res=await f.show(p);',
                             'const res=await globalThis.noelChoose(p,title,rows);', 1))
    visit = scripts/'visit.js'
    save(visit, visit.read_text('utf8')+'\nexport const testSong=p=>runtime(p).song;\n')
    show = scripts/'show.js'
    save(show, show.read_text('utf8')+'\nexport const testTrack=p=>audible.get(p.id);\n')
    main = scripts/'main.js'
    save(main, main.read_text('utf8')+'\nimport "./noel_test.js";\n')
    shutil.copyfile(D/'noel_test.js', scripts/'noel_test.js')

    def check(s):
        s.command('tickingarea add -10 0 -10 12 100 23 centre true')
        time.sleep(2)
        s.command('scriptevent seasons:noel '+task)
        for stage, state in [('INITIAL', 'clear'), ('RAIN', 'rain'), ('CLEAR', 'clear')]:
            s.until('SEASONS WEATHER '+stage, 40)
            s.command('weather query')
            print(s.until('Weather state is: '+state, 5), flush=True)
        s.until('SEASONS SUCCESS', 410)
        s.command('tickingarea remove_all')
    issues = Session(world, 'test').run(check)
    assert not issues, issues[:4]


def check_no_snow_layers(db):
    # assess() samples the built scene only. Also cover empty space above
    # roofs, secondary layers, and newly generated chunks beyond the town.
    for key, raw in db.items():
        if len(key) != 10 or key[8] != 47 or b'minecraft:snow_layer' not in raw:
            continue
        for voxels, palette in sub(raw):
            for index, block in enumerate(palette):
                if block['name'] == 'minecraft:snow_layer' and (voxels == index).any():
                    raise AssertionError(f'Unexpected snow layer in subchunk {struct.unpack("<iiBb", key)}')


def actual(world):
    # Compare against the authored scene after applying the reviewed migration
    # to expected slots only. Check every Life ID, including the new walls.
    original = scene.pal[:], scene.all_ids[:]
    o = scene.origin()
    fill = [(x+o, z+o, y-61) for x, y, z in noel_migrate.AQUARIUM
            if not scene.V[x+o, z+o, y-61]]
    assert len(fill) == 17
    try:
        scene.pal[:] = [noel_migrate.convert(k, states) for k, states in scene.pal]
        scene.pal.append(('minecraft:water', {'liquid_depth': 0}))
        for pos in fill:
            scene.V[pos] = len(scene.pal)-1
        scene.all_ids[:] = sorted(p.stem for p in (BP/'blocks').glob('*.json'))
        report = assess(world)
        assert report['unique'] == len(scene.all_ids)
    finally:
        for pos in fill:
            scene.V[pos] = 0
        scene.pal[:], scene.all_ids[:] = original
    assert not any(report[key] for key in ('issues','states','no_chunk','signs','missing_ids'))
    assert report['extra'] == 'Counter()', report['extra']
    with openCopy(world) as db:
        rows = read(DIR/'handbook.json')['CATALOG']
        assert len(rows) == 1065
        for number, row in enumerate(rows, 1):
            identifier = row[0] if ':' in row[0] else 'mzc:'+row[0]
            x, y, z = row[7:10]
            # Double shutters mark the window centre. Check both leaves.
            offsets = (-1, 1) if row[0] in ('oak_trapdoor_1', 'spruce_trapdoor_1',
                                            'birch_trapdoor_1') else (0,)
            for dz in offsets:
                name, _ = get(db, x, y, z+dz)
                assert name == identifier, (number, [x,y,z+dz], name, identifier)
        noel_migrate.verify_tank(db)
        check_no_snow_layers(db)
        assert not any(k.startswith((b'~local_player',b'player_',b'ServerPlayer')) for k in db.keys())


def life_files():
    with zipfile.ZipFile(LIFE) as addon:
        for prefix, name in LIFE_PACKS.items():
            with zipfile.ZipFile(io.BytesIO(addon.read(name))) as pack:
                for k in pack.namelist():
                    if not k.endswith('/'):
                        yield prefix+k, pack.read(k)


def refresh_guide():
    # Render after restoring archived audio, before building the menu and atlas.
    from noel_music import render
    song = BOOK[5]
    assert song.slug == 'orbit'
    render(song, 5, (SCORE/LIBRARY).parent, DIR, TITLE)
    return build_guide()


def archive(layout, interior):
    noel_materials.build()
    refresh_guide()
    pack_prepared(layout, interior)


def refresh_decor(layout, interior):
    """Migrate a private copy of the shipping template, never a player save."""
    assert sha(BASE_TOWN) == 'c8dc2e91637b8fdf5a633d8987e378830d50df79b04ef89bd0e8d367d100edf4'
    # Recover old recordings before replacing only the concert and the library.
    with zipfile.ZipFile(BASE_TOWN) as base:
        for key in base.namelist():
            if key.startswith('resource_packs/score/sounds/') and not key.endswith('/'):
                target = SCORE/key.removeprefix('resource_packs/score/')
                save(target, base.read(key))
        assert (DIR/'recital.ogg').is_file(), 'Run noel_concert.py to generate the ballroom track first'
        assert (DIR/'recital.ogg').read_bytes() != base.read('resource_packs/score/sounds/music/seasons/recital.ogg')
    noel_materials.build()
    guide = refresh_guide()
    refs = {'world_'+layer+'_packs.json':pack_refs(layer) for layer in PACKS}
    prefixes = ('behavior_packs/guide/', *LIFE_PACKS, 'resource_packs/mizuno/', 'db/')
    with zipfile.ZipFile(BASE_TOWN) as old, TemporaryDirectory(dir=DIR) as tmp:
        for path, stack in refs.items():
            prior = json.loads(old.read(path))
            check_upgrade(prior, stack)
        w = Path(tmp)
        for k in old.namelist():
            if k.startswith('db/') or k == 'level.dat':
                save(w/k, old.read(k))
        n = nbt(w/'level.dat')
        configure_life(n)
        write_level(w, n)
        noel_migrate.migrate(w)
        noel_ballroom.apply(w, layout)
        noel_ballroom.apply(w, interior)
        score = {f'resource_packs/score/{k}': p for p,k in archiveTree(SCORE)}
        for key in old.namelist():
            if key.startswith('resource_packs/score/sounds/music/') and not key.endswith(('recital.ogg', LIBRARY)):
                assert score[key].read_bytes() == old.read(key), key
        keep = {k for k in old.namelist() if not k.startswith(prefixes) and
                k not in refs and k not in score and k not in ('level.dat','levelname.txt')}
        assert 'world_icon.jpeg' in keep
        files = [(old.read(k), k) for k in sorted(keep)]
        files.extend([(w/'level.dat', 'level.dat'), (WORLD_TITLE.encode(), 'levelname.txt')])
        files.extend((p,k) for k,p in score.items())
        files.extend(database_files(w))
        files.extend((js(stack).encode(), path) for path, stack in refs.items())
        files.extend((p, prefixes[0]+k) for p,k in archiveTree(guide))
        files.extend((raw, key) for key, raw in life_files())
        with zipfile.ZipFile(noel_materials.FILE) as pack:
            files.extend((pack.read(k), 'resource_packs/mizuno/'+k) for k in pack.namelist())
        zipfiles(files, CANDIDATE)
        assert checkzip(CANDIDATE) == len(files)
        with zipfile.ZipFile(CANDIDATE) as new:
            assert all(old.read(k) == new.read(k) for k in keep)
            print('Updated town to Life', LIFE_VERSION, 'and preserved', len(keep), 'files', flush=True)


def pack_prepared(layout, interior):
    """Package the generated guide verbatim without rewriting a running lab's linked textures."""
    world = last('noelTown')
    header(DIR, world)
    files = [(DIR/k, k) for k in ('level.dat','levelname.txt','world_icon.jpeg',
                                  'world_behavior_packs.json','world_resource_packs.json')]
    with TemporaryDirectory(dir=DIR) as tmp:
        shutil.copytree(world/'db', Path(tmp)/'db')
        winterize(Path(tmp))
        noel_migrate.migrate(Path(tmp))
        noel_ballroom.apply(Path(tmp), layout)
        noel_ballroom.apply(Path(tmp), interior)
        files.extend(database_files(Path(tmp)))
    for layer, packs in PACKS.items():
        for name, root in packs.items():
            if name == 'mizuno':
                with zipfile.ZipFile(root) as pack:
                    files.extend((pack.read(k), 'resource_packs/mizuno/'+k) for k in pack.namelist())
                continue
            for p, k in archiveTree(root):
                if layer == 'resource' and k == 'manifest.json':
                    p = resource_manifest(name, p.read_bytes())
                files.append((p, layer+'_packs/'+name+'/'+k))
    assert not any(k.endswith(('.log.txt','.bak','.tmp','desktop.ini','noel_test.js')) for p,k in files)
    print('Packaging',len(files),'files',flush=True)
    zipfiles(files, CANDIDATE)
    assert checkzip(CANDIDATE) == len(files)


def database_files(world):
    return [(p.read_bytes(), 'db/'+k) for p, k in archiveTree(world/'db')
            if k not in {'LOG', 'LOCK', 'LOG.old'}]


def winter():
    """Upgrade the shipped town, without needing its original server world."""
    guide = build_guide()
    with zipfile.ZipFile(FILE) as old, TemporaryDirectory(dir=DIR) as tmp:
        w = Path(tmp)
        for k in old.namelist():
            if k.startswith('db/') or k == 'level.dat':
                save(w/k, old.read(k))
        n = nbt(w/'level.dat')
        snow_preset(n)
        write_level(w, n)
        untouched = {k for k in old.namelist() if not k.startswith(('db/', 'behavior_packs/guide/'))
                     and k not in ('level.dat', 'world_behavior_packs.json')}
        parts = [(old.read(k), k) for k in sorted(untouched)]
        winterize(w)
        parts += database_files(w)
        parts.extend([(w/'level.dat', 'level.dat'),
                      (js(pack_refs('behavior')).encode(), 'world_behavior_packs.json')])
        parts.extend((p, 'behavior_packs/guide/'+k) for p,k in archiveTree(guide))
        zipfiles(parts, CANDIDATE)
        assert checkzip(CANDIDATE) == len(parts)
        with zipfile.ZipFile(CANDIDATE) as new:
            assert all(old.read(k) == new.read(k) for k in untouched)
            print('Preserved', len(untouched), 'other files', flush=True)


def refresh_template(interior=None):
    """Keep the town database and other recordings intact on guide updates."""
    if interior is None:
        source = PREVIOUS
        assert sha(source) == '9ee4df0a65577e9495f8d8ccd4e04a9a5e674f73327e3e1fa0857fd7d27b619c'
    else:
        source = ROOM_BASE
        assert sha(source) == 'dc74685c236c4bef1909a94c385da14e03ab11ca904c85289bece8b5d5713c11'
    with zipfile.ZipFile(source) as old:
        # Use the recordings and bindings from this exact release, even on a clean build.
        for key in old.namelist():
            if key.startswith('resource_packs/score/sounds/') and not key.endswith('/'):
                save(SCORE/key.removeprefix('resource_packs/score/'), old.read(key))
        save(DIR/'recital.ogg', old.read('resource_packs/score/sounds/music/seasons/recital.ogg'))
        prefix = 'resource_packs/mizuno/'
        noel_materials.build(old)
        # A material-only update must not re-encode the shipped library track.
        with zipfile.ZipFile(OUT/'Mizuno_Christmas_1.4.2.mcworld') as previous:
            recording = previous.read('resource_packs/score/'+LIBRARY)
            assert sha(recording) == '7a7788c6d76a1164124f3544da76c0a903d32de0bf1f49ca9e9e2be540b1ee41'
            save(SCORE/LIBRARY, recording)
        guide = build_guide()
        refs = pack_refs('resource')
        check_upgrade(json.loads(old.read('world_resource_packs.json')), refs)
        patch = {'levelname.txt': WORLD_TITLE, 'world_resource_packs.json': js(refs)}
        patch.update(life_files())
        with zipfile.ZipFile(noel_materials.FILE) as pack:
            patch.update({prefix+k:pack.read(k) for k in pack.namelist()})
        refs = pack_refs('behavior')
        check_upgrade(json.loads(old.read('world_behavior_packs.json')), refs)
        patch['world_behavior_packs.json'] = js(refs)
        for name in ('manifest.json','scripts/atlas.js','scripts/main.js','scripts/menu.js'):
            patch['behavior_packs/guide/'+name] = (guide/name).read_bytes()
        for path, key in archiveTree(SCORE):
            if key in ('manifest.json', LIBRARY) or key.startswith(('ui/', 'textures/mzc_atlas/')):
                patch['resource_packs/score/'+key] = path.read_bytes()
        data = 'behavior_packs/guide/scripts/data.js'
        patch[data] = (guide/'scripts/data.js').read_bytes()
        changes = (b'export const TRACKS=',)
        if interior is not None:
            changes += (b'export const COLUMNS=', b'export const MEALS=')
        def route(raw):
            return [s for s in raw.splitlines() if not s.startswith(changes)]
        assert route(old.read(data)) == route(patch[data])
        with TemporaryDirectory(dir=DIR) as tmp:
            folder = Path(tmp)
            save(folder/'level.dat', old.read('level.dat'))
            n = nbt(folder/'level.dat')
            expected = '1.2.3' if interior is None else '1.2.2'
            assert n['LevelName'] == old.read('levelname.txt').decode() == TITLE+' '+expected
            n['LevelName'] = nb.String(WORLD_TITLE)
            write_level(folder, n)
            patch['level.dat'] = (folder/'level.dat').read_bytes()
            if interior is not None:
                for k in old.namelist():
                    if k.startswith('db/'):
                        save(folder/k, old.read(k))
                noel_ballroom.apply(folder, interior)
                patch.update({k: raw for raw,k in database_files(folder)})
                assert 'db/CURRENT' in patch
        exclude = (prefix, *LIFE_PACKS)
        if interior is not None:
            exclude += ('db/',)
        keep = {k for k in old.namelist() if k not in patch and not k.startswith(exclude)}
        if interior is None:
            assert 'db/CURRENT' in keep and 'resource_packs/score/'+LIBRARY in patch
        with zipfile.ZipFile(CANDIDATE, 'w', zipfile.ZIP_DEFLATED) as new:
            for k in sorted(keep):
                new.writestr(copy(old.getinfo(k)), old.read(k))
            for k, raw in patch.items():
                info = copy(old.getinfo(k)) if k in old.NameToInfo else zipfile.ZipInfo(k, (2026,12,22,0,0,0))
                new.writestr(info, raw, zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(CANDIDATE) as new:
            assert set(new.namelist()) == keep | patch.keys()
            assert all(old.read(k) == new.read(k) for k in keep)
            print('Preserved', len(keep), 'other files in town', flush=True)


def doc_title(z):
    # This description comes from the Christmas guide, independent of the
    # archive header. An imported legacy title must not pass a self-check.
    guide = json.loads(z.read('behavior_packs/guide/manifest.json').decode('utf-8-sig'))
    title = guide['header']['description']
    assert '星灯雪镇' in title
    return title


def quality(path):
    import soundfile as sf
    import numpy as np
    from noel_score import playlist
    from noel_program import EVENT
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        assert names == set(k for k in names if '/builder/' not in k and '/noel_test' not in k)
        assert 'db/'+z.read('db/CURRENT').decode().strip() in names
        assert z.read('levelname.txt').decode() == WORLD_TITLE and doc_title(z) == TITLE
        assert z.read('world_icon.jpeg').startswith(b'\xff\xd8')
        doc = lambda k: json.loads(z.read(k).decode('utf-8-sig'))
        biome = doc('behavior_packs/guide/biomes/ice_plains.biome.json')['minecraft:biome']
        assert biome['description']['identifier'] == 'minecraft:ice_plains'
        assert biome['components']['minecraft:climate'] == {
            'temperature': 0, 'downfall': 0.5, 'snow_accumulation': [0, 0]}
        bundle = {}
        for layer, packs in PACKS.items():
            refs = pack_refs(layer)
            assert doc('world_'+layer+'_packs.json') == refs
            for name, expected in zip(packs, refs):
                m = doc(f'{layer}_packs/{name}/manifest.json')
                if layer == 'resource':
                    assert m['capabilities'].count('pbr') == 1
                    assert m['header']['min_engine_version'] == WORLD_ENGINE
                    assert m['header']['uuid'] == expected['pack_id']
                    assert all(part['version'] == expected['version'] for part in [m['header'], *m['modules']])
                else:
                    assert 'pbr' not in m.get('capabilities', [])
                bundle[m['header']['uuid']] = m
        assert len(bundle) == 5
        for m in bundle.values():
            for dep in m.get('dependencies', []):
                if 'uuid' in dep:
                    assert dep['version'] == bundle[dep['uuid']]['header']['version']
                else:
                    assert dep['module_name'] in ('@minecraft/server','@minecraft/server-ui')

        def same(zip_input, prefix):
            with zipfile.ZipFile(zip_input) as orig:
                keys = {k for k in orig.namelist() if not k.endswith('/')}
                assert {k[len(prefix):] for k in names if k.startswith(prefix)} == keys
                for name in keys:
                    assert orig.read(name) == z.read(prefix+name), name
                return len(keys)
        noel_materials.verify(path)
        from noel_map import verify_map
        verify_map(z)
        for p, name in archiveTree(DIR/'guide'):
            assert z.read('behavior_packs/guide/'+name) == p.read_bytes(), name
        counts = [same(noel_materials.FILE,'resource_packs/mizuno/')]
        with zipfile.ZipFile(LIFE) as original:
            for prefix, name in LIFE_PACKS.items():
                counts.append(same(io.BytesIO(original.read(name)), prefix))
        # Check the client bindings on the actual archive. The server by
        # itself can validate variant numbers but does not draw the skins.
        root = 'resource_packs/score/'
        skins = set()
        for kind in ('resident', 'cat', 'rabbit', 'fox', 'wolf'):
            people = kind == 'resident'
            stem = kind if people else 'noel_pet_'+kind
            bp = doc(f'behavior_packs/guide/entities/{kind}.json')['minecraft:entity']
            client = doc(root+f'entity/{stem}.entity.json')['minecraft:client_entity']['description']
            assert client['identifier'] == bp['description']['identifier'] == 'seasons:'+kind
            assert 'minecraft:transient' in bp['components']
            count = 70 if people else 3
            assert len(client['textures']) == count
            models = doc(root+f'models/entity/{stem}.geo.json')['minecraft:geometry']
            assert set(client['geometry'].values()) == {m['description']['identifier'] for m in models}
            for i,path in enumerate(client['textures'].values()):
                assert 'seasons:variant_'+str(i) in bp['events']
                skins.add(sha(z.read(root+path+'.png')))
        assert len(skins)==82, 'duplicate NPC or pet texture'
        print('Checked 70 outfits and 12 pet coats')
        defs = doc('resource_packs/score/sounds/sound_definitions.json')['sound_definitions']
        # Check titles and each event against its own render, not just track count.
        guide = z.read('behavior_packs/guide/scripts/data.js').decode()
        assert 'export const TRACKS='+js(playlist())+';' in guide and '水晶球观景台' in guide
        tracks = {}
        for tag, title, _ in [*playlist(), ('coda', None, None), ('recital', None, None)]:
            event = EVENT if tag == 'recital' else 'seasons.music.'+tag
            cfg = defs[event]['sounds'][0]
            assert cfg['stream']
            raw = z.read('resource_packs/score/'+cfg['name']+'.ogg')
            wave, rate = sf.read(io.BytesIO(raw), dtype='float32')
            assert rate == 44100 and wave.shape[1] == 2
            assert np.isfinite(wave).all() and .1 < np.max(abs(wave)) < .95
            if title:
                assert cfg['name'] == 'sounds/music/seasons/'+tag
                assert raw == (SCORE/(cfg['name']+'.ogg')).read_bytes()
                with sf.SoundFile(io.BytesIO(raw)) as track:
                    assert track.title == title
            if tag == 'recital':
                assert defs[event]['category'] == 'record' and cfg['is3D'] is False
                assert cfg['name'] == 'sounds/music/seasons/recital'
                assert event in z.read('behavior_packs/guide/scripts/show.js').decode()
                meta = doc('behavior_packs/guide/sounds/sound_definitions.json')
                assert meta['minecraft:server_sound_definitions'] == [{
                    'sound_event_name': event, 'duration_info': {'mode': 'real_time', 'seconds': SECONDS}}]
                assert len(wave) == SECONDS*rate and raw == (DIR/'recital.ogg').read_bytes()
                assert '雪幕剧场' in z.read('behavior_packs/guide/scripts/data.js').decode()
            tracks[sha(raw)] = len(wave)/rate
        assert len(tracks) == 12 and sha(z.read('resource_packs/score/sounds/music/seasons/bloom.ogg')) != sha(D/'score/sounds/music/seasons/bloom.ogg')
        print('Matched source files:',counts,'audio',len(tracks),round(sum(tracks.values()),2),'seconds',flush=True)


def reopen():
    # Exercise exactly the bytes in the final archive, including its own manifests.
    quality(CANDIDATE)
    with TemporaryDirectory(prefix='SeasonsnoelCheck', dir=BDS/'worlds') as tmp:
        check_world(Path(tmp))


def check_world(w):
    unpack_candidate(w)
    n = nbt(w/'level.dat')
    assert str(n['LevelName']) == WORLD_TITLE
    assert {k for k,v in n['experiments'].items() if v} == BETA_FLAGS
    assert (n['SpawnX'],n['SpawnY'],n['SpawnZ']) == (0,64,20) and n['Time'] == 11600
    assert n['GameType'] == 1 and n['texturePacksRequired'] == 1
    assert json.loads(str(n['FlatWorldLayers']))['biome_id'] == ICE_PLAINS
    assert not n['doweathercycle'] and not n['rainLevel'] and not n['lightningLevel']
    with openCopy(w) as db:
        print('Verified existing snowy chunks', check_biomes(db), flush=True)
    actual(w)
    probes = [(-158,107,0,'mzc:glass_cyan'), (0,64,20,'air'),
              (384,63,61,'grass_block'), (384,63,-114,'snow'),
              (384,64,-114,'air'), (-81,70,15,'mzc:glass_cyan'),
              (512,60,0,'snow'), (512,61,0,'air'),
              (0,71,-156,'air'), (3,71,-158,'darkoak_wall_sign'),
              (-11,65,-77,'seagrass'), (-11,65,-87,'kelp'),
              (-90,64,-85,'large_fern'), (-85,64,-80,'waterlily'),
              (110,64,18,'mzc:je_mossy_stone_brick_wall')]
    def check(s):
        s.command('weather query')
        s.until('Weather state is: clear', 5)
        for name, x, z in [('tree', 0, 16), ('globe', -158, 0), ('studio', 384, 61),
                           ('east', 384, -114), ('roof', -81, 15), ('theatre', 0, -161),
                           ('edge', 512, 0), ('tank', -11, -80), ('pond', -85, -80),
                           ('samples', 110, 18)]:
            s.command(f'tickingarea add circle {x} 64 {z} 1 {name} true')
        time.sleep(5)
        # The flat preset ends at Y=60. Town landscaping raises the plots to 63.
        for x, y, z, k in probes:
            s.command(f'testforblock {x} {y} {z} {k}')
        time.sleep(2)
        s.command('weather query')
        s.until('Weather state is: clear', 5)
        s.command('tickingarea remove_all')
        time.sleep(.5)
    session = Session(w, 'reopen')
    issues = session.run(check)
    assert not issues, issues[:5]
    assert sum('Successfully found the block' in l for l in session.lines) == len(probes)
    actual(w)
    print('Checked candidate', CANDIDATE, CANDIDATE.stat().st_size, sha(CANDIDATE))


if __name__ == '__main__':
    restore_town()
    layout = noel_ballroom.arrange()
    interior = noel_furnish.arrange()
    for task in sys.argv[1:]:
        {'test':lambda: test_candidate('test'), 'pack':lambda: archive(layout, interior), 'rooms':lambda: refresh_template(interior),
         'retexture':refresh_template, 'decor':lambda: refresh_decor(layout, interior),
         'winter':winter, 'weather':lambda: test_candidate('weather'), 'check':reopen}[task]()
