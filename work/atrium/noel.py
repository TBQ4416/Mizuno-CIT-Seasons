"""Build the Christmas edition without altering the reference hall or the small gallery."""
import json
import zipfile
from functools import lru_cache
from layout import *
from common import OUT
import scene, finish, lumber, coating, inspectdb, cast, nav
from noel_forest import forest
from noel_plaza import plaza
from noel_globe import snow_globe, verify_shell
from noel_streets import ground, lanes, roofs, clock_tower, mill, balloon, lantern_kiosk
from noel_score import DIR, SCORE, TITLE

DIR.mkdir(exist_ok=True)
BASE_TOWN = OUT/'Mizuno_Christmas_1.0.2.mcworld'
# The reference scene stores generated data alongside shared, immutable inputs.
# Scope only the writers in this build process to the holiday staging area.
for module in (scene, finish, lumber, coating, inspectdb, nav, cast):
    module.WORK = DIR
shutil.copyfile(WORK/'vanilla.json', DIR/'vanilla.json')
# Retired 1.2.5 assemblies are now ordinary single blocks, including the four canvases.
SP.clear()
# Freeze the authored slot numbers even when Life adds or retires blocks.
# The final map converts this legacy layout in noel_migrate.
scene.all_ids[:] = list(CAT) + [
    'je_infested_'+stone+suffix for stone in ('cracked_stone_bricks', 'mossy_stone_bricks')
    for suffix in ('', '_1', '_2')]
scene.index.clear()
scene.index.update({k: i for i,k in enumerate(scene.all_ids, 1)})


def restore_town():
    scene.resize(224)
    scene.restore()
    Z[:] = read(DIR/'districts.json')


def plan():
    scene.resize(224)
    ground()
    studio()
    from noel_yard import yard_rim, east_field
    yard_rim()
    east_field()
    bloom()
    port()
    feast()
    forge()
    study()
    lodging()
    snow()
    art()
    plaza()
    signage()
    avenues()
    workshop_finish()
    finish.windows(False)
    finish.suites()
    from noel_interiors import interiors
    interiors()
    finish.tint()
    roofs()
    from noel_facades import facades
    facades()
    lanes()
    from noel_crossings import crossings
    crossings()
    clock_tower()
    mill()
    balloon()
    lantern_kiosk()
    forest()
    build_coda(32)
    # Cover the theatre roof without touching the interior stage set.
    for x in span(149,187):
        for z in span(-187,-153):
            for y in span(0,17):
                k = at(x,y,z)
                if k in ('grass_block','short_grass'):
                    put(x,y,z,'snow' if k=='grass_block' else 0)
    snow_globe()
    from noel_theatre import build_theatre
    from noel_stage import stage
    build_theatre()
    stage()
    for a in spots:
        if a[0] == '风色画室':
            a[3] = -4
    for a in labels:
        a[3] = a[3].replace('四季馆手册','雪镇手册').replace('南门花园','雪夜车站')
    assert scene.check() and not catalog()
    lumber.match_grain()
    coating.refresh()
    coating.assert_surface()
    cast.vanilla_check()
    verify_shell()
    assert not V[544:672, 160:288, 3:].any()
    assert np.all(V[544:672, 160:288, 2] == B('grass_block'))
    assert not V[544:672, 16:112, 3:].any()
    assert np.all(V[544:672, 16:112, 2] == B('snow'))
    from noel_sight import verify_rim
    verify_rim()
    assert scene.check()
    for x, y, z, txt, g, f in labels:
        u, w = normal([3,4,2,5].index(f)) if f >= 0 else (0, 0)
        assert at(x-u, y-int(f<0), z-w) not in passthru, (x, y, z, txt)
    scene.dump()
    save(DIR/'districts.json', Z)


def routes():
    for n, x, y, z, *_ in spots:
        assert peek(x, y-1, z) and not peek(x,y,z) and not peek(x,y+1,z), (n,x,y,z)
    # These sight lines belong to the pre-migration layout. Its retired
    # selection boxes are still available in the original world.
    current = nav.bp
    with zipfile.ZipFile(BASE_TOWN) as base:
        @lru_cache(None)
        def selection(key):
            return json.loads(base.read(f'behavior_packs/mzc/blocks/{key}.json'))['minecraft:block']
        try:
            nav.bp = selection
            nav.spawnfile()
        finally:
            nav.bp = current
    paths = read(DIR/'nav.json')
    assert len(paths) == len(all_ids) == 1065 and len(CAT) == 1059
    assert not [p for p in paths if p['occlusion'] > 1]


if __name__ == '__main__':
    if 'plan' in sys.argv:
        plan()
    else:
        restore_town()
    if 'nav' in sys.argv:
        routes()
    if 'cast' in sys.argv:
        w = cast.cast('noelTown', surface='snow')
        inspectdb.assess(w)
    if 'guide' in sys.argv:
        from noel_guide import build_guide
        build_guide()
