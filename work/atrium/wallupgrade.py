"""Upgrade disposable worlds from 1.2.9 and 1.2.10 to the current pack."""
import io
import json
import shutil
import sys
import time
import zipfile
from baker import D, WORK, BP, Session, save, stack, startworld, unzip
from common import previous_addon


def test(version):
    suffix, cases, actors = {'1.2.9': ('', 4, 3), '1.2.10': ('10', 5, 5)}[version]
    probe = (D / 'wallupgrade.js').read_text('utf8')
    old = startworld('legacywall' + suffix)
    scripts = old / 'behavior_packs/mzc/scripts'
    with zipfile.ZipFile(previous_addon(version)) as z:
        for kind, name in [('behavior', 'bp'), ('resource', 'rp')]:
            unzip(io.BytesIO(z.read(f'mizuno_cit_{name}.mcpack')), old / f'{kind}_packs/mzc')
    # Invoke the old code from its own pack so the world properties use
    # the same UUID on both runs. No edits to the original package.
    save(scripts / 'upgrade_fixture.js', probe + '\nimport {rotateWall} from "./wall.js";\n'
         + f'monitor(true,"{version}",rotateWall);\n')
    with (scripts / 'main.js').open('ab') as f:
        f.write(b'\nimport "./upgrade_fixture.js";\n')
    stack(old, {'mzc': None}, {'mzc': None})
    results = []
    for is_old in (True, False):
        if is_old:
            world = old
        else:
            world = startworld('upgradedwall' + suffix, probe + f'\nmonitor(false,"{version}");\n',
                               files={'scripts/wall_data.js': (BP / 'scripts/wall_data.js').read_bytes()},
                               packs=True)
            shutil.copytree(old / 'db', world / 'db', dirs_exist_ok=True)
            shutil.copy2(old / 'level.dat', world / 'level.dat')

        def run(s):
            s.command('tickingarea add 0 0 0 15 100 15 upgrade true')
            time.sleep(2)
            s.command('scriptevent seasons:upgrade verify')
            line = s.until('SEASONS SUCCESS ', 65)
            report = json.loads(line.split('SEASONS SUCCESS ', 1)[1])
            assert report == dict(old=is_old, cases=cases, actors=actors if is_old else 1), report
            results.append(report)
            s.command('tickingarea remove_all')
            time.sleep(.8)

        issues = Session(world, 'upgrade').run(run)
        assert not issues, issues[:3]
    save(WORK / f'wallupgrade{suffix}.json', results)
    print('Upgrade OK', version, results)


if __name__ == '__main__':
    for source in sys.argv[1:] or ('1.2.9', '1.2.10'):
        test(source)
