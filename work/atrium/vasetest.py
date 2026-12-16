"""Use the shipped scripts in an isolated flat world, including a real save/reload."""
import io
import json
import struct
import time
from baker import BP, D, WORK, Session, js, nbt, read, save, startworld


def test():
    # Only the disposable driver imports GameTest. The flowers and vessels are
    # read from the same generated catalogue as the installed decoration pack.
    world = startworld('vasetest', (D / 'vasetest.js').read_text('utf-8-sig'),
                       files={'scripts/vase_data.js': (BP / 'scripts/vase_data.js').read_bytes()},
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

    reports = []
    for phase in ('arrange', 'reload'):
        def run(s):
            s.command('tickingarea add 0 0 0 15 100 15 vasetest true')
            time.sleep(2)
            s.command('scriptevent seasons:vasetest ' + phase)
            line = s.until('SEASONS SUCCESS ', 120)
            result = json.loads(line.split('SEASONS SUCCESS ', 1)[1])
            assert result['phase'] == phase and result['clicks'] > 0, result
            assert result['actors'] == int(phase == 'arrange'), result
            reports.append(result)
            s.command('tickingarea remove_all')
            time.sleep(.7)

        issues = Session(world, phase).run(run)
        assert not issues, issues[:3]
    save(WORK / 'vasetest.json', reports)
    print('Vase interactions OK', js(reports))


if __name__ == '__main__':
    test()
