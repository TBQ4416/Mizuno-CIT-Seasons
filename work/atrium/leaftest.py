"""Exercise leaf overlays on real blocks, then inspect the same save after a restart."""
import io
import json
import struct
import time

from baker import D, WORK, Session, js, nbt, read, save, startworld


def test():
    # Only this disposable test world uses the GameTest module. Session runs
    # on a fresh local port, serializing server access with the other tests.
    world = startworld('leaftest', (D / 'leaftest.js').read_text('utf-8-sig'), packs=True)
    dat = world / 'level.dat'
    level = nbt(dat)
    level['experiments'] = nbt(D.parent / 'bed121/lab.dat')['experiments']
    raw = io.BytesIO()
    level.write(raw, byteorder='little')
    save(dat, struct.pack('<II', 10, len(raw.getvalue())) + raw.getvalue())
    path = world / 'behavior_packs/builder/manifest.json'
    m = read(path)
    m['dependencies'].append({'module_name': '@minecraft/server-gametest', 'version': '1.0.0-beta'})
    save(path, m)

    reports = []
    for phase in ('rotate', 'reload'):
        def run(s):
            s.command('tickingarea add 0 0 0 15 100 15 leaftest true')
            time.sleep(2)
            s.command('scriptevent seasons:leaftest ' + phase)
            line = s.until('SEASONS SUCCESS ', 180)
            result = json.loads(line.split('SEASONS SUCCESS ', 1)[1])
            assert result['phase'] == phase and result['clicks'] > 0, result
            assert result['forms'] == 7 and result['actors'] == (3 if phase == 'rotate' else 0), result
            reports.append(result)
            s.command('tickingarea remove_all')
            time.sleep(.7)

        issues = Session(world, phase).run(run)
        assert not issues, issues[:3]
    save(WORK / 'leaftest.json', reports)
    print('Leaf ornaments OK', js(reports))


if __name__ == '__main__':
    test()
