"""Package a real Bedrock save and test independent copies. Windows, BDS 1.26.70.3."""
import io
import json
import os
import shutil
import struct
import sys
import time
import zipfile
from copy import copy
from pathlib import Path
from tempfile import TemporaryDirectory

from common import BP, RP, D, BDS, OUT, sha, save, read, js
import nbtlib as nb
import soft_vv
from baker import Session, last, level, nbt, newdir, reference, stack, unzip
from noel import DIR, SCORE, TITLE, restore_town
from noel_guide import build_guide
from noel_climate import ICE_PLAINS, snow_preset, winterize, check_biomes
from noel_score import WORLD_ENGINE, SCORE_VERSION
from inspectdb import assess, openCopy, sub
from deliver import archiveTree, zipfiles, checkzip

BASE_TOWN = OUT/'Mizuno_Christmas_1.0.1.mcworld'
FILE = OUT/'Mizuno_Christmas_1.0.2.mcworld'
CANDIDATE = DIR/FILE.name
PACKS = {'behavior': {'guide':DIR/'guide', 'mzc':BP},
         'resource': {'score':SCORE, 'mzc':RP, 'mizuno':soft_vv.FILE}}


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


def header(folder, source):
    level(folder/'level.dat', source/'level.dat',surface='snow')
    n = nbt(folder/'level.dat')
    n['LevelName'] = nb.String(TITLE)
    n['SpawnZ'] = nb.Int(20)
    n['Time'] = nb.Long(11600)
    snow_preset(n)
    write_level(folder, n)
    save(folder/'levelname.txt', TITLE)
    for layer in PACKS:
        save(folder/('world_'+layer+'_packs.json'), pack_refs(layer))


def write_level(folder, n):
    out = io.BytesIO()
    n.write(out, byteorder='little')
    save(folder/'level.dat', struct.pack('<II',10,len(out.getvalue())) + out.getvalue())


def game_test():
    world = newdir('noelLab')
    source = last('noelTown')
    shutil.copytree(source/'db', world/'db')
    winterize(world)
    header(world, source)
    shutil.copytree(build_guide(), world/'behavior_packs/guide')
    install_resources(world)
    run_lab(world, 'test')


def weather_test():
    with TemporaryDirectory(prefix='SeasonsSnowLab', dir=BDS/'worlds') as tmp:
        world = Path(tmp)
        unzip(CANDIDATE, world)
        run_lab(world, 'weather')


def run_lab(world, task):
    n = nbt(world/'level.dat')
    n['experiments'] = nbt(D.parent/'bed121/lab.dat')['experiments']
    write_level(world, n)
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


def install_resources(world):
    # stack() normally hard-links packs. Write the world-specific manifests
    # into independent files so testing can never modify a source pack.
    for name, source in PACKS['resource'].items():
        target = world/'resource_packs'/name
        if name == 'mizuno':
            unzip(source, target)
            continue
        shutil.copytree(source, target, copy_function=os.link, ignore=lambda folder, names:
                        ['manifest.json'] if source.samefile(folder) else [])
        save(target/'manifest.json', resource_manifest(name, (source/'manifest.json').read_bytes()))
    stack(world, PACKS['behavior'], {k:world/'resource_packs'/k for k in PACKS['resource']})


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
    report = assess(world)
    assert not any(report[key] for key in ('issues','states','no_chunk','signs','missing_ids'))
    assert report['unique'] == 1065
    with openCopy(world) as db:
        check_no_snow_layers(db)
        assert not any(k.startswith((b'~local_player',b'player_',b'ServerPlayer')) for k in db.keys())


def archive():
    build_guide()
    pack_prepared()


def refresh_decor():
    """Keep the released town and its soundtrack intact, replacing only the guide and decor."""
    guide = build_guide()
    version = '.'.join(map(str, reference(BP)['version']))
    refs = {'world_'+layer+'_packs.json':pack_refs(layer) for layer in PACKS}
    prefixes = ('behavior_packs/guide/', 'behavior_packs/mzc/', 'resource_packs/mzc/')
    with zipfile.ZipFile(BASE_TOWN) as old, zipfile.ZipFile(OUT/f'Mizuno_CIT_{version}.mcaddon') as addon:
        for path, stack in refs.items():
            prior = json.loads(old.read(path))
            assert [p['pack_id'] for p in prior] == [p['pack_id'] for p in stack]
            assert all(a['version'] <= b['version'] for a,b in zip(prior, stack))
        keep = {k for k in old.namelist() if not k.startswith(prefixes) and k not in refs}
        assert {'level.dat','db/CURRENT','world_icon.jpeg'} <= keep
        files = [(old.read(k), k) for k in sorted(keep)]
        files.extend((js(stack).encode(), path) for path, stack in refs.items())
        files.extend((p, prefixes[0]+k) for p,k in archiveTree(guide))
        for prefix,short in zip(prefixes[1:], ('bp','rp')):
            with zipfile.ZipFile(io.BytesIO(addon.read(f'mizuno_cit_{short}.mcpack'))) as pack:
                files.extend((pack.read(k), prefix+k) for k in pack.namelist() if not k.endswith('/'))
        zipfiles(files, CANDIDATE)
        assert checkzip(CANDIDATE) == len(files)
        with zipfile.ZipFile(CANDIDATE) as new:
            assert all(old.read(k) == new.read(k) for k in keep)
            print('Updated decor to', version, 'and preserved', len(keep), 'town files', flush=True)


def pack_prepared():
    """Package the generated guide verbatim without rewriting a running lab's linked textures."""
    world = last('noelTown')
    actual(world)
    header(DIR, world)
    files = [(DIR/k, k) for k in ('level.dat','levelname.txt','world_icon.jpeg',
                                  'world_behavior_packs.json','world_resource_packs.json')]
    with TemporaryDirectory(dir=DIR) as tmp:
        shutil.copytree(world/'db', Path(tmp)/'db')
        files.extend(snow_database(Path(tmp)))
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


def snow_database(world):
    winterize(world)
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
        parts += snow_database(w)
        parts.extend([(w/'level.dat', 'level.dat'),
                      (js(pack_refs('behavior')).encode(), 'world_behavior_packs.json')])
        parts.extend((p, 'behavior_packs/guide/'+k) for p,k in archiveTree(guide))
        zipfiles(parts, CANDIDATE)
        assert checkzip(CANDIDATE) == len(parts)
        with zipfile.ZipFile(CANDIDATE) as new:
            assert all(old.read(k) == new.read(k) for k in untouched)
            print('Preserved', len(untouched), 'other files', flush=True)


def retexture():
    """Refresh the town's pack without rebaking its terrain or soundtrack."""
    prefix = 'resource_packs/mizuno/'
    refs = 'world_resource_packs.json'
    expected = pack_refs('resource')
    with zipfile.ZipFile(FILE) as old, zipfile.ZipFile(soft_vv.FILE) as pack:
        current = json.loads(old.read(refs))
        assert current[:-1] == expected[:-1] and current[-1]['pack_id'] == expected[-1]['pack_id']
        assert current[-1]['version'] <= expected[-1]['version']
        keep = {k for k in old.namelist() if not k.startswith(prefix) and k != refs}
        assert 'db/CURRENT' in keep and prefix+'manifest.json' in old.namelist()
        with zipfile.ZipFile(CANDIDATE, 'w', zipfile.ZIP_DEFLATED) as new:
            for k in sorted(keep):
                new.writestr(copy(old.getinfo(k)), old.read(k))
            new.writestr(copy(old.getinfo(refs)), js(expected))
            for k in pack.namelist():
                info = zipfile.ZipInfo(prefix+k, pack.getinfo(k).date_time)
                new.writestr(info, pack.read(k), zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(CANDIDATE) as new:
            assert {k for k in new.namelist() if not k.startswith(prefix)} == keep | {refs}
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
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        assert names == set(k for k in names if '/builder/' not in k and '/noel_test' not in k)
        assert 'db/'+z.read('db/CURRENT').decode().strip() in names
        assert z.read('levelname.txt').decode() == TITLE == doc_title(z)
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
        soft_vv.verify()
        counts = [same(soft_vv.FILE,'resource_packs/mizuno/')]
        ver = '.'.join(map(str,reference(BP)['version']))
        with zipfile.ZipFile(OUT/f'Mizuno_CIT_{ver}.mcaddon') as original:
            for layer, short in [('behavior','bp'),('resource','rp')]:
                counts.append(same(io.BytesIO(original.read('mizuno_cit_'+short+'.mcpack')), layer+'_packs/mzc/'))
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
            count = 58 if people else 3
            assert len(client['textures']) == count
            models = doc(root+f'models/entity/{stem}.geo.json')['minecraft:geometry']
            assert set(client['geometry'].values()) == {m['description']['identifier'] for m in models}
            for i,path in enumerate(client['textures'].values()):
                assert 'seasons:variant_'+str(i) in bp['events']
                skins.add(sha(z.read(root+path+'.png')))
        assert len(skins)==70, 'duplicate NPC or pet texture'
        print('Checked 58 outfits and 12 pet coats')
        defs = doc('resource_packs/score/sounds/sound_definitions.json')['sound_definitions']
        # Check titles and each event against its own render, not just track count.
        guide = z.read('behavior_packs/guide/scripts/data.js').decode()
        assert 'export const TRACKS='+js(playlist())+';' in guide and '水晶球观景台' in guide
        tracks = {}
        for tag, title, _ in [*playlist(), ('coda', None, None), ('recital', None, None)]:
            cfg = defs['seasons.music.'+tag]['sounds'][0]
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
                assert len(wave) == 240*rate and raw == (DIR/'recital.ogg').read_bytes()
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
    unzip(CANDIDATE, w)
    n = nbt(w/'level.dat')
    assert str(n['LevelName']) == TITLE and not any(n['experiments'].values())
    assert (n['SpawnX'],n['SpawnY'],n['SpawnZ']) == (0,64,20) and n['Time'] == 11600
    assert n['GameType'] == 1 and n['texturePacksRequired'] == 1
    assert json.loads(str(n['FlatWorldLayers']))['biome_id'] == ICE_PLAINS
    assert not n['doweathercycle'] and not n['rainLevel'] and not n['lightningLevel']
    with openCopy(w) as db:
        print('Verified existing snowy chunks', check_biomes(db), flush=True)
    actual(w)
    def check(s):
        s.command('weather query')
        s.until('Weather state is: clear', 5)
        for name, x, z in [('tree', 0, 16), ('globe', -158, 0), ('studio', 384, 61),
                           ('east', 384, -114), ('roof', -81, 15), ('theatre', 0, -161),
                           ('edge', 512, 0)]:
            s.command(f'tickingarea add circle {x} 64 {z} 1 {name} true')
        time.sleep(5)
        # The flat preset ends at Y=60. Town landscaping raises the plots to 63.
        for x, y, z, k in [(-158,107,0,'mzc:glass_cyan'), (0,64,20,'air'),
                            (384,63,61,'grass_block'), (384,63,-114,'snow'),
                            (384,64,-114,'air'), (-81,70,15,'mzc:glass_cyan'),
                            (512,60,0,'snow'), (512,61,0,'air'),
                            (0,71,-156,'air'), (3,71,-158,'darkoak_wall_sign')]:
            s.command(f'testforblock {x} {y} {z} {k}')
        time.sleep(2)
        s.command('weather query')
        s.until('Weather state is: clear', 5)
        s.command('tickingarea remove_all')
        time.sleep(.5)
    session = Session(w, 'reopen')
    issues = session.run(check)
    assert not issues, issues[:5]
    assert sum('Successfully found the block' in l for l in session.lines) == 10
    actual(w)
    print('Checked candidate', CANDIDATE, CANDIDATE.stat().st_size, sha(CANDIDATE))


if __name__ == '__main__':
    restore_town()
    for task in sys.argv[1:]:
        {'test':game_test, 'pack':archive, 'retexture':retexture, 'decor':refresh_decor,
         'winter':winter, 'weather':weather_test, 'check':reopen}[task]()
