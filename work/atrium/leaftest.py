"""Exercise leaf overlays on real blocks, then inspect the same save after a restart."""
import argparse
import io
import json
import struct
import time

from baker import BP, RP, D, ROOT, WORK, Session, js, nbt, read, save, stack, startworld


def test(phases=('direct', 'rotate', 'reload'), *, cit=False):
    # Only this disposable test world uses the GameTest module. Session runs
    # on a fresh local port, serializing server access with the other tests.
    pair = ROOT / 'dist/packs/CIT'
    bp, rp = (pair / 'BP', pair / 'RP') if cit else (BP, RP)
    deps = read(bp / 'manifest.json')['dependencies']
    server, = [d for d in deps if d.get('module_name') == '@minecraft/server']
    if cit:
        assert server['version'] == '2.12.0', server
    key = 'leafcit' if cit else 'leaftest'
    world = startworld(key, (D / 'leaftest.js').read_text('utf-8-sig'))
    stack(world, {'builder': None, 'mzc': bp}, {'mzc': rp})
    dat = world / 'level.dat'
    level = nbt(dat)
    level['experiments'] = nbt(D.parent / 'bed121/lab.dat')['experiments']
    raw = io.BytesIO()
    level.write(raw, byteorder='little')
    save(dat, struct.pack('<II', 10, len(raw.getvalue())) + raw.getvalue())
    path = world / 'behavior_packs/builder/manifest.json'
    m = read(path)
    m['dependencies'][0] = server
    m['dependencies'].append({'module_name': '@minecraft/server-gametest', 'version': '1.0.0-beta'})
    save(path, m)

    reports = []
    for phase in phases:
        def run(s):
            s.command('tickingarea add 0 0 0 15 100 15 leaftest true')
            time.sleep(2)
            s.command('scriptevent seasons:leaftest ' + phase)
            line = s.until('SEASONS SUCCESS ', 180)
            result = json.loads(line.split('SEASONS SUCCESS ', 1)[1])
            assert result['phase'] == phase and result['clicks'] > 0, result
            assert result['forms'] == 7 and result['actors'] == {'direct': 1, 'rotate': 3, 'reload': 0}[phase], result
            reports.append(result)
            s.command('tickingarea remove_all')
            time.sleep(.7)

        issues = Session(world, phase).run(run)
        assert not issues, issues[:3]
    save(WORK / (key + '.json'), reports)
    print('Leaf ornaments OK', js(reports))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cit', action='store_true', help='Test the built standalone CIT pair')
    parser.add_argument('--direct', action='store_true', help='Run only the initial wrapping and drops phase')
    args = parser.parse_args()
    test(('direct',) if args.direct else ('direct', 'rotate', 'reload'), cit=args.cit)
