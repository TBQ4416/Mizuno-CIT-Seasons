"""Exercise the wall tool in a fresh flat test world, then reopen the same save."""
import io
import json
import struct
import time
from baker import BP, D, WORK, Session, js, nbt, read, save, startworld


def fixture():
    # Only the disposable test driver gets GameTest. Don't edit the hard-linked
    # release packs or use a live player save to test persistence.
    world = startworld('walltest', (D / 'walltest.js').read_text('utf-8-sig'),
                       files={'scripts/wall_data.js': (BP / 'scripts/wall_data.js').read_bytes()},
                       packs=True)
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
    return world


def test():
    world = fixture()
    reports = []
    for phase in ('rotate', 'reload'):
        def run(s):
            s.command('tickingarea add 0 0 0 15 100 15 walltest true')
            time.sleep(2)
            s.command('scriptevent seasons:walltest ' + phase)
            line = s.until('SEASONS SUCCESS ', 145)
            result = json.loads(line.split('SEASONS SUCCESS ', 1)[1])
            assert result['phase'] == phase and result['clicks'] > 0, result
            reports.append(result)
            s.command('tickingarea remove_all')
            time.sleep(.7)

        issues = Session(world, phase).run(run)
        assert not issues, issues[:3]
    save(WORK / 'walltest.json', reports)
    print('Wall tool OK', js(reports))


if __name__ == '__main__':
    test()
