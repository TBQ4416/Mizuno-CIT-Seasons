"""Upgrade a disposable world containing 1.2.9 wall rotations to the current pack."""
import io
import json
import shutil
import time
import zipfile
from baker import D, WORK, OUT, BP, RP, Session, save, stack, startworld, unzip


def test():
    probe = (D / 'wallupgrade.js').read_text('utf8')
    old = startworld('legacywall')
    scripts = old / 'behavior_packs/mzc/scripts'
    with zipfile.ZipFile(OUT / 'Mizuno_CIT_1.2.9.mcaddon') as z:
        for kind, name in [('behavior', 'bp'), ('resource', 'rp')]:
            unzip(io.BytesIO(z.read(f'mizuno_cit_{name}.mcpack')), old / f'{kind}_packs/mzc')
    # Invoke the old code from its own pack so the world properties use
    # the same UUID on both runs. No edits to the original package.
    save(scripts / 'upgrade_fixture.js', probe + '\nimport {rotateWall} from "./wall.js";\nmonitor(true,rotateWall);\n')
    with (scripts / 'main.js').open('ab') as f:
        f.write(b'\nimport "./upgrade_fixture.js";\n')
    stack(old, {'mzc': None}, {'mzc': None})
    results = []
    for is_old in (True, False):
        if is_old:
            world = old
        else:
            world = startworld('upgradedwall', probe + '\nmonitor(false);\n', packs=True)
            shutil.copytree(old / 'db', world / 'db', dirs_exist_ok=True)
            shutil.copy2(old / 'level.dat', world / 'level.dat')

        def run(s):
            s.command('tickingarea add 0 0 0 15 100 15 upgrade true')
            time.sleep(2)
            s.command('scriptevent seasons:upgrade verify')
            line = s.until('SEASONS SUCCESS ', 65)
            report = json.loads(line.split('SEASONS SUCCESS ', 1)[1])
            assert report == dict(old=is_old, cases=4, actors=3 if is_old else 1), report
            results.append(report)
            s.command('tickingarea remove_all')
            time.sleep(.8)

        issues = Session(world, 'upgrade').run(run)
        assert not issues, issues[:3]
    save(WORK / 'wallupgrade.json', results)
    print('Upgrade OK', results)


if __name__ == '__main__':
    test()
