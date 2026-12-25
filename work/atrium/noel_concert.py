"""All I Want for Christmas Is You (Mariah Carey / Walter Afanasieff, 1994).

The town's existing melody and harmony, re-scored as a live dance band.
The short edition keeps the original tempo, with two choruses and a live ending.
"""
from collections import defaultdict
import random
import subprocess

from common import WORK, sha
import imageio_ffmpeg
import numpy as np
from scipy import signal
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
import soundfile as sf

from instrument import R, room
from noel_music import soundbank
from noel_timing import BPM, BAR, CUES, SECONDS, TOTAL_BARS


TARGET = WORK / 'noel/recital.ogg'
TITLE = 'All I Want for Christmas Is You'
CHORD = {
    # Double bass, piano voicing, string section (low to high).
    'G':  (43, (55, 59, 62), (50, 55, 59, 67)),
    'GB': (35, (55, 59, 62), (50, 55, 62, 67)),
    'GD': (38, (55, 59, 62), (50, 55, 59, 67)),
    'Em': (40, (55, 59, 64), (52, 55, 59, 67)),
    'C':  (36, (55, 60, 64), (48, 55, 60, 64)),
    'Cm': (39, (57, 60, 63), (51, 55, 60, 69)),
    'B7': (35, (54, 57, 63), (51, 57, 59, 66)),
    'E7': (40, (56, 59, 62), (52, 56, 62, 68)),
    'Am': (33, (55, 60, 64), (52, 57, 60, 67)),
    'D':  (38, (54, 57, 62), (50, 54, 57, 66)),
    'D7': (38, (54, 57, 60), (50, 57, 60, 66)),
    'D9': (38, (55, 60, 63), (50, 57, 60, 67)),
}
REFRAIN = 'G B7 Em Cm GD E7 Am D9 G Em Am D7'
STROPHE = 'G G GB GB C C Cm Cm'
CHART = ' '.join((
    'G G Em C C D',                                       # 0:00 bell pickup
    STROPHE,                                              # 0:09.6 invitation
    'G Em Am D7', STROPHE, REFRAIN,                        # 0:22.4 clock
    'B7 B7 Em Em B7 B7 Em Em C Cm GD E7 Am Am D9 D7',    # 1:00.8 bridge
    STROPHE,                                              # 1:26.4 sax reply
    REFRAIN,                                              # 1:39.2 tree
    'G Em C D7 G B7 Em Cm GD E7 Am D7',                  # 1:58.4 coda
    'G',                                                   # 2:17.6 release
)).split()

# Pitches referenced to concert G3. Twelve subdivisions per grid measure.
# Each pair of rows shares a breath. The winds answer the strings on the repeat.
NOTES = dict(zip('gbDEfxGABCHJ', (55, 59, 62, 64, 65, 66, 67, 69, 71, 72, 74, 76)))
NOTES.update(c=60, e=63, h=68, a=57, d=61, j=78, k=79)
VERSE = (
    'g--b-D--x--- G--x--E-D--.',
    'A--G-G--x--- G--x--E-D--.',
    'c--E-G--A--- B--A--G-E--.',
    'B--H-A--G--- A-G--f-e---.',
)
VARIATION = (
    'g--b-D--x--- G--x--E-D--b',
    'A--G-G--x--- G--x-E--D--.',
    'c--E-G--A--- B--A--G-E--G',
    'B--H-A--G--- A-G--e---.D-',
)
HOOK = (
    'G--A-x--G--E -x--e------.',
    'B--A-A--G--E -x--e------.',
    'D----E--G--- H-----C-----',
    'B--A-G--E--- e-----A--B-A',
    'G----------- ------..E-G-',
    'B---A-G--E-- A--G--x---..',
)
INTERLUDE = (
    'B--B--B--A-x B--A-x--e-x-',
    'G--A-B--A-G- E-------.G-A',
    'B--B--B--A-x B--A-x--e-x-',
    'G--A-B--H--B G---A-G-E--.',
    'E--G--A--B-H C---B-A--G-e',
    'B--H--B--G-A B--H--J--H-B',
    'C--B-A--C--B A--G--E---E-',
    'C--B--A--G-E x--A--H--C-A',
)
FINAL = (*HOOK[:3], 'B--A-G--E--- e-----A--B-H', 'G-------A-B- H--J--H--B-G',
         'B--A-G--E--G A---B-A-G-x-')
LAST_VERSE = (*VERSE[:2], 'c--E-G--A--G B--A-G--E--G', 'B--H--A--G-- A--G--e--.D-')
CODA = (
    'B--A-G--E--- G--E--D--b-D', 'E--G--A--B-H J---H-C-B--A',
    'G--A-x--G--E -x--e----.x-', 'B--A-A--G--E -x--e---.e-E',
    'D----E--G--- H-----C-----', 'B--A-G--E--- A-----x--A-B',
)

SECTIONS = (
    (6, VERSE, 'tenor'), (18, VARIATION, 'alto'), (26, HOOK, 'trumpet'),
    (38, INTERLUDE, 'alto'), (54, LAST_VERSE, 'tenor'),
    (62, FINAL, 'trumpet'), (74, CODA, 'alto'),
)


def melody(bar, phrases):
    for j, row in enumerate(phrases):
        assert all(len(part) == 12 for part in row.split()), row
        line = row.replace(' ', '')
        for pos, sym in enumerate(line):
            if sym in '.-':
                continue
            end = pos + 1
            while end < len(line) and line[end] == '-':
                end += 1
            yield bar + j*2 + pos/12, NOTES[sym], (end-pos)*BAR/12, j


# GeneralUser GS bank and program, accented-beat RMS in dB, pan,
# passband (Hz) and send to the ballroom. Drum colours have independent faders.
DESKS = {
    'kick':     (120, 8, -22,   0,  37,  7200, .03),
    'snare':    (120, 8, -24,   0, 110, 11900, .26),
    'clap':     (120, 8, -34, -.17, 590, 10200, .38),
    'fills':    (120, 8, -25,   0,  66, 10200, .22),
    'hats':     (120, 8, -38, -.06, 910, 13200, .12),
    'crash':    (120, 8, -34,   0, 520, 13900, .26),
    'sleigh':   (120, 8, -37, -.55, 820, 12500, .25),
    'tamb':     (120, 8, -39,  .26, 670, 13500, .27),
    'bass':       (0,33, -21,   0,  39,  4650, .03),
    'piano':      (0, 1, -26, -.25, 128, 10700, .15),
    'guitar':     (8,25, -30,  .45, 215, 10300, .18),
    'hammond':    (8,17, -32,  .31, 175,  5900, .20),
    'pad':        (0,49, -30, -.25, 148,  9050, .27),
    'violins':    (0,48, -28,  .23, 255,  9300, .26),
    'keys':       (0, 0, -28, -.19, 196, 10800, .19),
    'celesta':   (12,10, -30,  .13, 230, 10100, .32),
    'chime':      (0,14, -31, -.17, 160,  8800, .34),
    'tenor':      (0,66, -22, -.07, 145,  6900, .21),
    'alto':       (0,65, -22,  .06, 180,  7100, .21),
    'trumpet':    (0,56, -22, -.06, 160,  7300, .21),
    'trombone':   (0,57, -31, -.30, 104,  7300, .18),
    'brass':      (0,61, -28,  .31, 175,  8050, .23),
}


def arrange():
    """Score in twelfths of a bar. Displace only the individual players."""
    parts = defaultdict(list)
    rng = random.Random(19941225)

    def play(role, bar, sub, pitch, length, velocity, delay=0):
        # Groove follows the grid, with a slight push into the swung offbeat.
        lead = -.011 if sub % 3 == 2 else 0
        start = (bar + sub/12)*BAR
        jitter = .002 if role in ('kick', 'bass', 'hats') else .006
        t = start + delay + rng.uniform(-jitter, jitter) + lead
        onset = round(R*max(0, t if start else delay))
        stop = onset + round(R*length)
        touch = max(1, min(127, round(velocity)+rng.randint(-3, 3)))
        parts[role].append((onset, stop, pitch, touch))

    def chord(role, bar, sub, keys, length, velocity, spread=.004):
        for j, pitch in enumerate(keys):
            play(role, bar, sub, pitch, length, velocity, spread*j)

    def horns(bar, sub, duration, velocity):
        bass, keys, pad = CHORD[CHART[bar]]
        play('trombone', bar, sub, bass+12, duration*1.1, velocity-6, -.009)
        chord('brass', bar, sub, (keys[1], keys[2], pad[3]+(12 if pad[3]<=64 else 0)),
              duration, velocity)

    # Six-bar pickup: the familiar four bell figures cross the downbeats
    # in groups of six quarters. Leave space for the curtain to open.
    opening = ((79,83,86,90,91,90,86,83), (76,79,83,86,88,86,83,79),
               (72,76,79,83,84,83,79,76), (74,78,81,84,86,84,81,78))
    for group, notes in enumerate(opening):
        for j, key in enumerate(notes):
            b = group*1.5 + j*1.5/8
            play('celesta', b, 0, key-12, .67, 91 if j%4 == 0 else 78)
            if j%2 == 0:
                play('keys', b, 0, key-24, .78, 88 if j==0 else 74, .025)
        if group>=2:
            chord('pad', group*1.5, 0, tuple(k-24 for k in notes[:3]), 2.28, 74, .035)

    def lead(bar, key, duration, voice, accent, big=False):
        velocity = (105 if big else 96) + (5 if accent else -4)
        play(voice, bar, 0, key, duration*.92, velocity, -.009)
        if bar<10:
            return
        play('keys', bar, 0, key+12, min(.48, duration), velocity-13, .008)
        if big or duration > .59:
            play('violins', bar, 0, key+12, duration*.96, velocity-14, -.037)
        if big and (accent or duration > .38):
            play('celesta', bar, 0, key+12, .32, velocity-20, .017)

    # Four bars for the dancers to open out on the clock-tower entrance.
    for b, key, dur in ((14,67,1.26),(15,64,.94),(15.75,67,.36),
                        (16,69,1.04),(17,74,.56),(17.5,72,.39),(17.75,69,.33)):
        lead(b, key, dur, 'trumpet', dur>.5, True)
    for first, lines, voice in SECTIONS:
        for b, key, dur, j in melody(first, lines):
            if first == 74:
                voice = ('tenor','alto','trumpet')[j//2]
            if first == 38 and j>=4:
                voice = 'trumpet'
            lead(b, key, dur, voice, dur>.3, first in (26,62) or b>=78 or 46<=b<54)

    entrances = {14, 18, 26, 34, 38, 46, 54, 62, 70, 74, 78, 82, 86}
    for b, name in enumerate(CHART[:-1]):
        bass, keys, pad = CHORD[name]
        if b<6:
            continue
        if b<10:
            # The tenor gets a whole phrase over soft keys and a walking bass.
            for q in (0,6):
                play('bass', b, q, bass if q==0 else bass+7, .66, 88)
                chord('piano', b, q, keys, .49, 80, .015)
                if b>=8:
                    play('kick', b, q, 36, .24, 78)
                    play('hats', b, q+3, 42, .12, 66)
            continue
        tutti = 14<=b<18 or 26<=b<38 or 62<=b<74 or b>=78
        sparse = 10<=b<12 or 54<=b<58 or 74<=b<78
        bridge = 38<=b<54
        fill = b+1 in entrances
        large_fill = b+1 in (*CUES, 26, 86)
        level = 1.04 if b>=62 else 1 if tutti else .80 if sparse else .92
        if b in entrances:
            play('crash', b, 0, 57 if b%4 else 49, 1.23, 100 if tutti or b in CUES else 82)
            if tutti or b in (14, 38):
                play('chime', b, 0, pad[2], 1.3, 90)
        # Keep two and four clear for the snare. The extra swung kicks pull
        # into chord changes. Cross-stick and half-time contrast with the choruses.
        kicks = (0, 6) if sparse else ((0, 3, 5, 6, 9) if tutti else (0, 5, 6, 11) if b%2 else (0, 6, 8))
        for q in kicks:
            if not large_fill or q<6:
                play('kick', b, q, 36, .26, (117 if q in (0,6) else 80 if q%3 else 91)*level)
        for q in (3, 9):
            if large_fill and q==9:
                continue
            play('snare', b, q, 38, .31, (102 if q==3 else 109)*level, .008)
            if not sparse:
                play('clap', b, q, 39, .28, (106 if tutti else 85), .020)
            if tutti or bridge:
                play('tamb', b, q, 54, .29, 102, .012)
        if not fill and not sparse:
            play('snare', b, 8 if b%2 else 2, 38, .11, 43, -.004)
        for q in (0,2,3,5,6,8,9,11):
            if large_fill and q>=6:
                continue
            hat = 46 if q==11 and b%2 else 51 if bridge else 42
            play('hats', b, q, hat, .14 if hat==42 else .22, (101 if q%3==0 else 73)*level)
            if not sparse or q%3==0:
                play('sleigh', b, q, 83, .21, (90 if q%3==0 else 64)*level, .009)
        if fill:
            drumline = (38,38,50,47,45,41) if large_fill else (47,45,43)
            for j, drum in enumerate(drumline):
                play('fills', b, 12-len(drumline)+j, drum, .34, 82+5*j)

        # Alternating root, third, fifth and chromatic approach. Keep the low
        # end attached to the kick. Add a short octave pickup under the big hits.
        nxt = CHORD[CHART[b+1]][0]
        third = {'G':47, 'GB':38, 'GD':43, 'Em':43, 'C':40, 'Cm':43,
                 'B7':39, 'E7':44, 'Am':36, 'D':42, 'D7':42, 'D9':42}[name]
        fifth = {'GB':43, 'GD':47, 'Cm':48}.get(name, bass+7)
        walking = (bass, third, fifth, nxt+(1 if fifth>nxt else -1))
        for j, pitch in enumerate(walking):
            if sparse and j%2:
                continue
            play('bass', b, 3*j, pitch, .55 if sparse else .31, 107 if j%2==0 else 95)
        if tutti and b%2==0:
            play('bass', b, 5, bass+12, .099, 83)
        # Rock-and-roll piano in triplets. The guitar strums on the other side
        # of the stage, including an occasional upstroke just ahead of the snare.
        high = (*keys[1:], keys[0]+12)
        for q in range(12):
            if (large_fill and q>=6) or (sparse and q%3==1):
                continue
            if q%3==0:
                chord('piano', b, q, keys, .18, (97 if q%6==0 else 86)*level)
            elif not sparse or q in (5,11):
                chord('piano', b, q, high[:2] if q%3==1 else high[1:],
                      .111, (65 if q%3==1 else 79)*level)
        for q in ((3,9) if sparse else (0,3,5,6,9,11)):
            if large_fill and q>=6:
                continue
            chord('guitar', b, q, high[::-1] if q%3 else high,
                  .102 if q%3 else .19, 91 if q%6==3 else 71, .009)
        if tutti or bridge:
            chord('hammond', b, 0, keys, .71, 82)
            chord('hammond', b, 6, high, .54, 74)
        if not sparse:
            chord('pad', b, 0, pad, 1.52, 89 if tutti or bridge else 75)
        if b in CUES or tutti and b%2==0:
            horns(b, 0, .28, 106)
        # A short brass answer on the end of the phrase, followed by the
        # saxophone or a piano run. Let the last two beats breathe before cues.
        if b in (15, 19, 23, 29, 35, 41, 45, 49, 55, 59, 65, 71, 75, 79, 83):
            for q, v in ((6, 88), (8, 78), (9, 100)):
                horns(b, q, .132 if q!=9 else .23, v)
        elif tutti and b%2 and not fill:
            horns(b, 5, .17, 83)
            horns(b, 9, .24, 93)
        elif b in (12, 20, 24, 44, 48, 56, 60, 76, 80):
            for j, k in enumerate((keys[0], keys[1], keys[2], keys[0]+12)):
                play('celesta', b, 8+j, k+12, .31, 74+4*j)
        if large_fill:
            for j, k in enumerate((keys[0], keys[1], keys[2], keys[0]+12, keys[1]+12, keys[2]+12)):
                play('keys', b, 6+j, k+12, .19, 77+4*j)
        if b in (33, 69, 81):
            for j, k in enumerate((62,64,67,69,71,74)):
                play('tenor', b, 6+j, k, .115, 80+3*j)

    # A final G6/9 at 2:17.6, then let the bells and room decay naturally.
    for role, keys, length in [('piano',(43,50,55,59,62,69),2.4), ('pad',(55,59,62,69,76),2.6),
                               ('brass',(55,62,67,71),1.46), ('violins',(71,74,79),2.35),
                               ('celesta',(67,71,74,79,83,86,91),2.8)]:
        chord(role, TOTAL_BARS-4, 0, keys, length, 99, .065 if role=='celesta' else .008)
    for role, key, length in [('bass',43,2.15), ('trumpet',67,1.7), ('chime',67,3.25),
                              ('kick',36,.3), ('crash',49,2.26)]:
        play(role, TOTAL_BARS-4, 0, key, length, 111)
    return parts


def perform(parts):
    """Render each desk independently to balance the soundfont's articulations."""
    synth, font = soundbank(TARGET.parent)
    n = SECONDS * R
    mix = np.zeros((n, 2), dtype='f')
    send = np.zeros(n, dtype='f')
    assert set(parts) == set(DESKS)
    for name, (bank, preset, db, pan, low, high, wet) in DESKS.items():
        synth.program_select(0, font, bank, preset)
        # Releasing one piano key must never choke a later strike.
        events, next_note = [], {}
        for start, end, pitch, touch in sorted(parts[name], reverse=True):
            end = min(end, next_note.get(pitch, n)-32)
            if end <= start:
                continue
            next_note[pitch] = start
            events.extend([(start, touch, pitch), (end, 0, pitch)])
        events.sort()
        track = np.zeros_like(mix)
        frame = 0
        for tick, velocity, key in events+[(n,None,0)]:
            if tick > frame:
                track[frame:tick] = np.frombuffer(synth.generate(tick-frame), '<f4').reshape(-1,2)
                frame = tick
            if velocity is None:
                break
            if velocity:
                if not synth.noteon(0, key, velocity):
                    raise ValueError((name, key))
            else:
                synth.noteoff(0, key)
        # Remove stray tails before changing the instrument on this channel.
        synth.control_change(0, 120, 0)
        eq = signal.butter(2, [low,high], btype='bandpass', fs=R, output='sos').astype('f')
        track[:] = signal.sosfilt(eq, track, axis=0)
        power = np.mean(track.reshape(-1, R*2//5)**2, axis=1)
        reference = np.percentile(power[power>power.max()*.04], 86)
        track *= (10**(db/10)/reference)**.5
        track *= np.sqrt([1-pan,1+pan])
        mix += track
        send += wet*(track[:,0]+track[:,1])*.5
        del track
    rng = np.random.default_rng(1225)
    for ch, ms in enumerate((87,121)):
        tail = signal.oaconvolve(send,room(rng,1.47))[:n]
        tap = round(ms*R/1000)
        mix[:,ch] += tail
        mix[tap:,ch] += .41*send[:-tap]
    return mix


def master(mix):
    # Slow level riding followed by linked peak control. Same gain on both
    # channels to keep the stereo image stable through brass and drum accents.
    hop = R//100
    frames = mix.reshape(-1, hop*2)
    energy = np.sqrt(np.mean(frames**2, axis=1))
    gain = np.maximum(.55, gaussian_filter1d(energy,42)/energy.mean())**(-.28)
    # The rhythm section eases off under the sax verses. Lift each refrain
    # into the downbeat, then let the bridge build to the final chorus.
    bars = np.arange(len(energy)) * hop / (R*BAR)
    swells = [(0,1.), (3,1.), (5,.2), (6,-2.), (8,-1.8), (10,-2.6), (13,-1.2),
              (14,.4), (17,.8), (18,-1.2),
              (25,-.4), (26,.8), (37,.6), (38,-.1), (45,-.8), (53,.2),
              (54,-1.7), (61,-.7), (62,1.2), (73,.9), (74,-1.3), (77,-.3),
              (78,.8), (85,1.1), (86,.6)]
    gain *= 10**(np.interp(bars, *zip(*swells))/20)
    mix *= np.repeat(gain, hop)[:,None]
    mix *= .130 / np.sqrt(np.mean(mix**2))
    peaks = np.max(np.abs(frames), axis=1)
    ceiling = np.minimum(1, .77/np.maximum(.01, maximum_filter1d(peaks,13)))
    curve = gaussian_filter1d(ceiling, 2)
    mix *= np.interp(np.arange(len(mix), dtype='f')/hop-.5, np.arange(len(curve)), curve).astype('f')[:,None]
    mix[:44] *= np.linspace(0,1,44)[:,None]
    mix[-2*R:] *= np.linspace(1,0,2*R)[:,None]**2
    return mix


def render():
    assert len(CHART) == TOTAL_BARS-3
    for (bar,phrase,_), end in zip(SECTIONS, (14,26,38,54,62,74,86)):
        assert bar+len(phrase)*2 == end
    parts = arrange()
    print('Attacks', sum(map(len, parts.values())), 'desks', len(parts), flush=True)
    mix = master(perform(parts))
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-loglevel','error','-y','-f','f32le',
                    '-ar',str(R),'-ac','2','-i','pipe:0','-metadata','title='+TITLE,
                    '-metadata','composer=Mariah Carey / Walter Afanasieff',
                    '-metadata','album=星灯雪镇 · 圣诞舞会', '-metadata','BPM='+str(BPM),
                    '-metadata','version=Christmas Ballroom · Big Band Instrumental (Short Edition)',
                    '-fflags','+bitexact','-flags:a','+bitexact',
                    '-codec:a','libvorbis','-q:a','6',str(TARGET)],
                   input=mix.astype('<f4',copy=False).tobytes(),check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW)
    wav, rate = sf.read(TARGET,dtype='float32',always_2d=True)
    assert rate==R and wav.shape==(SECONDS*R,2) and np.isfinite(wav).all()
    rms = np.sqrt((wav**2).mean())
    print('Concert', len(wav)/rate, 'seconds, peak',float(abs(wav).max()),
          'RMS',float(rms),'bytes',TARGET.stat().st_size,'sha256',sha(TARGET),flush=True)
    assert abs(wav).max()<.95 and .11<rms<.15
    assert abs(wav[:R//100]).max()>.008 and abs(wav[-R//10:]).max()<.001


if __name__=='__main__':
    render()
