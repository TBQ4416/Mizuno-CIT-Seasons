"""Pack and verify the theatre timeline against the actual resting scene."""
import numpy as np

from common import js, save, read
from noel_score import DIR, SCORE
from noel_timing import BOW, CHAPEL, CLOCK, SECONDS, TREE, TICKS
import scene

CURTAIN = 64  # first two bars, concurrent with the music
ENCORE = 80


EVENT = 'seasons:ballroom'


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
    events = doc['sound_definitions']
    events.pop('seasons.music.recital', None)
    for event in events.values():
        for sound in event['sounds']:
            if isinstance(sound, dict):
                sound.pop('load_on_low_memory', None)
    doc['format_version'] = '1.26.50'
    events[EVENT] = dict(category='record', sounds=[
        dict(name='sounds/music/seasons/recital', stream=True, is3D=False, volume=1.0)])
    save(path, doc)


def illumination(groups):
    """Moving pools of warm light, never air below a dancer's feet."""
    amber, blue, pearl, brass = 'ochre_froglight','sea_lantern','pearlescent_froglight','gold_block'
    # Each palette travels for one or two bars, not on every drum hit.
    for start, end, stride, cycle in [
            (0,CLOCK,64,[amber,brass,amber,pearl]),
            (CLOCK,CHAPEL,32,[amber,brass,pearl,amber,brass,blue]),
            (CHAPEL,TREE,64,[blue,pearl,brass,pearl]),
            (TREE,BOW,32,[amber,pearl,amber,brass])]:
        for step,tick in enumerate(range(start,end,stride)):
            frame = []
            for name, points in groups.items():
                for x,y,z in points:
                    offset = (abs(x)//4 + (z+169)//4 if name=='floor'
                              else (int(x<0)+int(z<-164)) if name=='crown' else 0)
                    lamp = cycle[(step + offset) % len(cycle)]
                    if name!='floor' and lamp==brass:
                        lamp = amber
                    frame.append([x,y,z,'minecraft:'+lamp])
            yield tick,frame
    yield BOW, [[*p,'minecraft:'+amber] for pts in groups.values() for p in pts]


def program():
    import noel_stage as stage
    from noel_theatre import BALL_LIGHTS
    # Store only the cells whose blocks can actually change. A reset is safe
    # after a world reload even when the show stopped during a transition.
    initial = {}
    for x,y,z,k in stage.reset():
        assert -16<=x<=16 and 69<=y<=87 and -186<=z<=-173, (x,y,z)
        assert (x,y,z) not in initial
        initial[x,y,z] = k
        actual = scene.pal[scene.peek(x,y-scene.Y,z)]
        assert actual[0] == k and not actual[1], (x,y,z,k,actual)
    for pts in BALL_LIGHTS.values():
        for x,y,z in pts:
            assert (x,y,z) not in initial and scene.at(x,y-scene.Y,z)=='ochre_froglight'
            initial[x,y,z] = 'minecraft:ochre_froglight'
    assert len(BALL_LIGHTS['floor']) >= 16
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

    # Fixed stage batches precede their first cue. Lamps have a separate
    # set of coordinates, so a bar change can coincide with a curtain fold.
    ticks = TICKS
    cues = [(t*CURTAIN/ticks,c) for t,c in stage.opening()] + list(stage.frames())
    cues.extend((t/ticks,c) for t,c in illumination(BALL_LIGHTS))
    timeline.append([])
    part(sorted(cues,key=lambda pair:pair[0]), ticks)
    part(stage.closing(), ENCORE)
    assert current == base, 'curtain call did not restore stage'
    print('Snow theatre', len(base), 'cells, frames', [len(r) for r in timeline],
          'peak batch', max(len(d)//2 for r in timeline for _,d in r))
    return dict(cells=cells,base=base,blocks=list(palette),runs=timeline,
                durations=[0,ticks,ENCORE])


def install(folder):
    music()
    # Track the real-time stream in the server API, including seeks and cancellation.
    save(folder/'sounds/sound_definitions.json', {
        'format_version': '1.26.70',
        'minecraft:server_sound_definitions': [
            {'sound_event_name': EVENT, 'duration_info': {'mode': 'real_time', 'seconds': SECONDS}}
        ]})
    show = program()
    save(folder/'scripts/scoreboard.js', 'export const SCORE='+js(show)+';\n')
