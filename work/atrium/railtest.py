"""Run Bedrock rail tests in a disposable world; GameTest is confined to this driver."""
import io
import json
import struct
import time

from baker import BP, RP, D, WORK, Session, nbt, read, save, stack, startworld
from railcheck import generate


def run_test(name, expected, files=None, *, bp=BP, rp=RP):
    # The current RP is complete. A second copy of the historical vanilla
    # textures could mask missing resources in the actual delivery.
    world = startworld(name, (D / (name+'.js')).read_text('utf-8-sig'), files=files)
    stack(world, {'builder': None, 'mzc': bp}, {'mzc': rp})
    dat = world / 'level.dat'
    level = nbt(dat)
    level['experiments'] = nbt(D.parent / 'bed121/lab.dat')['experiments']
    assert level['experiments']['gametest'], 'Test world requires the Beta APIs toggle'
    raw = io.BytesIO()
    level.write(raw, byteorder='little')
    save(dat, struct.pack('<II', 10, len(raw.getvalue())) + raw.getvalue())
    path = world / 'behavior_packs/builder/manifest.json'
    m = read(path)
    deps = read(bp/'manifest.json')['dependencies']
    assert not any(d.get('module_name') == '@minecraft/server-gametest' for d in deps)
    m['dependencies'] = [
        next(d for d in deps if d.get('module_name') == '@minecraft/server'),
        {'module_name': '@minecraft/server-gametest', 'version': '1.0.0-beta'},
    ]
    save(path, m)

    def run(s):
        s.command(f'tickingarea add 0 0 0 47 100 63 {name} true')
        time.sleep(2)
        s.command(f'scriptevent seasons:{name} run')
        line = s.until('SEASONS SUCCESS ', 150)
        result = json.loads(line.split('SEASONS SUCCESS ', 1)[1])
        assert result == expected, result
        save(WORK / (name+'.json'), result)
        s.command('tickingarea remove_all')
        time.sleep(.7)

    issues = Session(world).run(run)
    assert not issues, issues[:3]


def test():
    generate()
    run_test('railtest', {"woods": 11, "masks": 176, "items": 21, "smelted": 3})


if __name__ == '__main__':
    test()
