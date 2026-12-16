"""Run Bedrock rail tests in a disposable world; GameTest is confined to this driver."""
import io
import json
import struct
import time

from baker import D, WORK, Session, nbt, read, save, startworld
from railcheck import generate


def test():
    generate()
    world = startworld('railtest', (D / 'railtest.js').read_text('utf-8-sig'), packs=True)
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

    def run(s):
        s.command('tickingarea add 0 0 0 47 100 63 railtest true')
        time.sleep(2)
        s.command('scriptevent seasons:railtest run')
        line = s.until('SEASONS SUCCESS ', 80)
        result = json.loads(line.split('SEASONS SUCCESS ', 1)[1])
        assert result == {"woods": 11, "masks": 176, "items": 21, "smelted": 3}, result
        save(WORK / 'railtest.json', result)
        s.command('tickingarea remove_all')
        time.sleep(.7)

    issues = Session(world).run(run)
    assert not issues, issues[:3]


if __name__ == '__main__':
    test()
