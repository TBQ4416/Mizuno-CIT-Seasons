"""Pack and verify the theatre timeline against the actual resting scene."""
import numpy as np

from common import js, save, read
from noel_score import DIR, SCORE
import scene

SECONDS = 240
CURTAIN = 100
ENCORE = 120


def music():
    import soundfile as sf
    source = DIR / 'recital.ogg'
    info = sf.info(source)
    assert info.format == 'OGG' and info.subtype == 'VORBIS' and info.channels == 2
    assert abs(info.duration - SECONDS) < .05, info.duration
    audio, rate = sf.read(source, dtype='float32')
    assert np.isfinite(audio).all() and .1 < abs(audio).max() < 1 and rate == 44100
    save(SCORE/'sounds/music/seasons/recital.ogg', source.read_bytes())
    path = SCORE/'sounds/sound_definitions.json'
    doc = read(path)
    doc['sound_definitions']['seasons.music.recital'] = dict(
        category='music', sounds=[dict(name='sounds/music/seasons/recital',
                                       stream=True, load_on_low_memory=True, volume=1.0)])
    save(path, doc)


def program():
    import noel_stage as stage
    # Store only the cells whose blocks can actually change. A reset is safe
    # after a world reload even when the show stopped during a transition.
    initial = {}
    for x,y,z,k in stage.reset():
        assert -16<=x<=16 and 69<=y<=87 and -186<=z<=-173, (x,y,z)
        assert (x,y,z) not in initial
        initial[x,y,z] = k
        actual = scene.pal[scene.peek(x,y-scene.Y,z)]
        assert actual[0] == k and not actual[1], (x,y,z,k,actual)
    assert initial
    cells = list(initial)
    ids = {p:i for i,p in enumerate(cells)}
    palette = {}
    def code(k):
        assert k.startswith('minecraft:')
        return palette.setdefault(k, len(palette))
    base = [code(k) for k in initial.values()]
    current = base.copy()
    timeline = []
    def part(frames, length):
        rows = []
        for t, changes in frames:
            tick = round(t*length)
            assert 0 <= t <= 1 and (not rows or tick>=rows[-1][0]), t
            diff = []
            for x,y,z,k in changes:
                cell = ids[x,y,z]
                value = code(k)
                if current[cell] != value:
                    diff += [cell,value]
                    current[cell] = value
            if diff:
                rows.append([tick,diff])
        assert rows
        timeline.append(rows)

    part(stage.opening(), CURTAIN)
    part(stage.frames(), SECONDS*20)
    part(stage.closing(), ENCORE)
    assert current == base, 'curtain call did not restore stage'
    print('Snow theatre', len(base), 'cells, frames', [len(r) for r in timeline],
          'peak batch', max(len(d)//2 for r in timeline for _,d in r))
    return dict(cells=cells,base=base,blocks=list(palette),runs=timeline,
                durations=[CURTAIN,SECONDS*20,ENCORE])


def install(folder):
    music()
    show = program()
    save(folder/'scripts/scoreboard.js', 'export const SCORE='+js(show)+';\n')
