"""Render the nine instrumental snow-town arrangements into circular stereo loops."""
import math
import random
import subprocess
from contextlib import contextmanager

import imageio_ffmpeg
import numpy as np
import soundfile as sf

from common import save
from instrument import R, finish, metals, sound, winds


# Timber and air for the two reed/brass solos and a flute stop for the chapel.
# Keep the palette local so rebuilding older scores in the same process is safe.
@contextmanager
def palette():
    additions = {
        "cor":     (.097, .0015, [1, .35, .54, .28, .22, .13, .09, .056, .02], .023),
        "horn":    (.148, .0011, [1, .72, .44, .23, .13, .073, .03, .012], .014),
        "organ":   (.113, .0001, [1, .39, .067, .13, .012, .032, .009, .01], .003),
        "piccolo": (.049, .0012, [1, .154, .038, .015, .007], .046),
    }
    # A soft tine and a faint beating pair under the upper partials.
    electric = ([(1, 1), (1.0019, .21), (2, .32), (3.002, .106), (4.93, .054), (8.1, .028)], 1.17, .009)
    assert additions.keys().isdisjoint(winds) and "electric" not in metals
    winds.update(additions)
    metals["electric"] = electric
    try:
        yield
    finally:
        for tone in additions:
            del winds[tone]
        del metals["electric"]


def pitches(line):
    """Decode the score's relative pitch and held-note symbols."""
    t = 0
    while t < len(line):
        token = line[t]
        end = t + 1
        while end < len(line) and line[end] == "-":
            end += 1
        if token != ".":
            yield t, "efg123456789AB".index(token)-2, end-t
        t = end


def bars(song):
    head, tail = song.chords.split()
    verse = [bar.split(":") for bar in song.themes.split()]
    n = song.meter
    assert len(head) == len(tail) == 4 and len(verse) == 24
    assert all(len(line) == n for chord, line in verse)
    silent = "." * n
    return ([(int(k), silent) for k in head]
            + [(int(k), line) for k, line in verse + verse[:8]]
            + [(int(k), silent) for k in tail])


def render(song, index, target, audio, album):
    slug, _, _, root, bpm, m, voices, _, _ = song
    lead, reply, bridge, return_voice = voices.split()
    rng = random.Random(62603 + index * 109)
    chart = bars(song)
    # Swing is in the clock, not a fixed delay applied to individual tracks.
    sway = {"crumb": .245, "amber": .044, "wool": .036, "draft": .073}.get(slug, .007)
    durations = []
    for i in range(len(chart)):
        phrase = (i - 4) % 8
        breath = 1 + (.044 if phrase == 7 else .017 if phrase == 3 else -.008)
        breath *= rng.uniform(.993, 1.007)
        durations.extend(breath * (1 + (-1)**j * sway) * 30/bpm for j in range(m))
    times = np.cumsum([0] + durations)
    samples = round(R * times[-1])
    mix = np.zeros((samples, 2), dtype="float32")
    events = []

    def degree(k):
        octave, i = divmod(k-1, 7)
        return root + octave*12 + (0, 2, 4, 5, 7, 9, 11)[i]

    with palette():
        for b, (chord, line) in enumerate(chart):
            section, j = divmod(b-4, 8)
            active = 0 <= section <= 3
            level = [.69, .91, 1, .84, .98, .76][section+1]
            if section == -1:
                level *= .83 + .054*b
            if section == 4:
                level *= 1 - .052*j
            if j == 7:
                level *= .90
            triad = [degree(chord + i) for i in (0, 2, 4)]
            bass = (triad[0]-38) % 12 + 38
            fifth = (triad[2]-40) % 12 + 40
            tri = sorted((v-52) % 12 + 52 for v in triad)
            high = sorted((v-61) % 12 + 61 for v in triad)
            # Third, sixth or seventh in the upper register leaves the bass clear.
            color = degree(chord + (5 if chord in (1, 4) else 6))
            jazz = sorted(set([*tri, (color-59) % 12 + 59]))

            def play(at, tone, key, beats, gain, pan=0, delay=0):
                step = b*m + at
                on = times[step] + delay + rng.uniform(-.009, .009)
                seconds = beats * 30 / bpm
                vel = level * gain * rng.uniform(.94, 1.05)
                if key > 78:
                    vel *= .87
                buf = sound(tone, key, round(seconds*24)/24, rng.randrange(3))
                offset = round(on*R) % samples
                length = min(len(buf), samples-offset)
                for ch, side in enumerate((1-pan, 1+pan)):
                    scale = math.sqrt(side / 2) * vel
                    mix[offset:offset+length, ch] += scale * buf[:length]
                    if length < len(buf):
                        mix[:len(buf)-length, ch] += scale * buf[length:]
                events.append((round(float(on), 4), tone, key, round(seconds, 3), round(vel, 3)))

            def spread(at, tone, keys, beats, gain, pan=0, delay=.028):
                for i, key in enumerate(keys):
                    play(at, tone, key, beats, gain, pan, delay*i)

            def anchor(tone="bass", gain=.28):
                bowed = tone == "cello"
                key = bass+12 if bowed and bass < 42 else bass
                play(0, tone, key, m*.91 if bowed else m*.48, gain, -.04)

            if slug == "moss":                 # frosted greenhouse, flowing 6/8
                anchor("cello", .125)
                notes = (tri[0], tri[2], high[1], high[2], high[1], tri[2])
                for i, note in enumerate(notes):
                    if (i == 5 and j % 2) or (i in (1, 4) and section in (-1, 1, 4)):
                        continue
                    play(i, "harp", note, 2.37, .201 if i % 3 == 0 else .124, -.34)
                if active and j not in (3, 7):
                    spread(3, "pluck", tri[1:], 1.28, .103, .29)
                if b % 2 == 0:
                    play(4, "celesta", high[1]+12, 1.76, .111, .46)

            elif slug == "tide":               # harbour waltz, alternating shoulders
                anchor(gain=.319)
                play(0, "nylon", tri[0], 2.2, .235, -.30)
                for i in (2, 4):
                    if i == 4 and (not active or j == 7):
                        continue
                    spread(i, "nylon", tri[1:]+[tri[0]+12], 1.59, .126 if i == 4 else .173, -.23, .021)
                if section in (1, 2):
                    spread(0, "reed", tri[:2], 5.3, .06, .35, .093)
                if active and b % 2:
                    play(4, "bass", fifth, 1.65, .177)
                if b % 4 == 1:
                    play(4, "jingle", 61, 1, .028, .49)
                if active:
                    play(2, "brush", 60, .8, .027, .22)
                    play(4, "grain", 60, .6, .033, -.16)

            elif slug == "crumb":              # a small swing combo in the bakery
                anchor(gain=.321)
                if active:
                    play(4, "bass", fifth, 1.65, .252)
                    if j % 2:
                        nxt = (degree(chart[b+1][0])-39) % 12 + 39
                        play(6, "bass", nxt+(-1 if nxt > fifth else 1), 1.55, .195)
                for i in ((0, 3, 6), (1, 4), (0, 3, 5), (2, 6))[j % 4]:
                    if i >= 5 and (not active or j == 7):
                        continue
                    spread(i, "electric" if section != 2 else "felt", jazz[1:], 1.6, .139, -.29, .018)
                if active:
                    for i in (2, 6):
                        play(i, "brush", 59, .65, .049, .2)
                        play(i-1, "shuffle", 60, 1.1, .014, .27)
                    for i in (0, 4):
                        play(i, "kick", 60, .9, .107)
                    if section == 3:
                        play(5, "vibes", high[1], 1.65, .148, .37)

            elif slug == "amber":              # 3+3+2, answering wood and metal
                anchor(gain=.262)
                for i, key in ((0, tri[0]), (3, tri[2]), (6, tri[1])):
                    play(i, "pluck", key, 1.63, .235 if i == 0 else .182, -.34)
                    if active:
                        play(i, "tick", 64 if i == 3 else 56, .49, .098, .24)
                if j % 2 == 0 and section != 2:
                    play(2, "koto", high[0], 1.27, .121, .39)
                    play(5, "koto", high[1], 1.27, .144, .39)
                if active:
                    play(0, "kick", 60, .9, .092)
                    play(4, "bass", fifth, 2.2, .216)
                    play(6, "brush", 60, .77, .027, .29)
                if section in (1, 3):
                    spread(0, "violin", tri[1:], 6.9, .055, .24, .108)

            elif slug == "orbit":              # 5/4, a six-eighth phrase plus four
                anchor("cello", .13)
                spread(0, "felt", [bass+12, high[1]], 5.7, .188, -.31, .098)
                if active or b % 2:
                    play(4, "harp", high[0], 2.13, .127, .36)
                spread(6, "felt", tri[1:], 3.66, .142, -.23, .057)
                if section in (0, 3):
                    play(0, "violin", high[0], 8.1, .077, .29)
                if j % 2 == 1:
                    play(8, "celesta", high[1]+12, 2.4, .103, .48)

            elif slug == "linen":              # slow rocking thirds and warm strings
                anchor("cello", .133)
                for i, key in enumerate([tri[0], tri[2], high[1], tri[1], tri[2], high[0]]):
                    if i == 2 and j % 2 == 1 or i == 5 and j != 2:
                        continue
                    play(i, "nylon" if section in (1, 2) else "felt", key, 2.82, .19 if not i else .113, -.3)
                if active and j % 4 != 3:
                    play(1, "violin", tri[2], 4.68, .074, .27)
                if j in (1, 5):
                    spread(4, "harp", high[1:], 1.73, .094, .44, .076)

            elif slug == "wool":               # two miniature marching steps per bar
                for i, key in ((0, bass+12), (4, fifth+12)):
                    play(i, "pluck", key, 1.58, .291, -.18)
                    if i == 0 or active:
                        spread(i+2, "pluck", high[:2], 1.24, .166, -.27)
                    if active:
                        play(i, "tick", 66 if i else 59, .5, .089, .26)
                if b % 2 == 0:
                    play(2, "jingle", 66, 1, .041, -.33)
                    play(6, "jingle", 70, 1, .028, .38)
                if section != 1:
                    play(0, "bassoon", tri[0], 2.56, .148, .28)
                elif j % 2:
                    play(5, "toy", high[0]+12, 1.36, .105, .34)

            elif slug == "azure":              # chapel chorale in three broad half notes
                anchor("cello", .135)
                spread(0, "organ", tri, 11.62, .079 if section != 1 else .051, -.32, .078)
                if section != 2:
                    for i in range(3):
                        play(4*i, "harp", high[i if j % 2 else 2-i], 3.42, .181, .29)
                if section in (1, 3):
                    play(4, "violin", high[1], 7.4, .077, .19)
                if j in (0, 3, 6):
                    play(8, "vibes", high[2]+12, 4, .109, .54)

            elif slug == "draft":              # easy bossa, understated backbeat
                anchor(gain=.289)
                if active:
                    play(4, "bass", fifth, 2.53, .209)
                    for i in range(8):
                        if i in (1, 5) and not j % 2:
                            continue
                        play(i, "grain", 60, .4, .046 if i % 2 else .029, .32)
                    play(3 if j % 2 else 6, "brush", 60, .8, .029, .24)
                for i in ((0, 3, 6) if j % 2 == 0 else (1, 4, 7)):
                    if i >= 6 and (not active or j == 7):
                        continue
                    spread(i, "electric" if section == 1 else "nylon", jazz[1:], 1.56, .122, -.26, .019)
                if j % 2 and section != 2:
                    play(5, "vibes", high[0], 1.94, .129, .37)

            else:
                raise ValueError(slug)

            if active:
                tone = (lead, reply, bridge, return_voice)[section]
                shift = {"toy": 12, "piccolo": 12, "whistle": 12, "bassoon": -12, "cello": -12}.get(tone, 0)
                gain = {"horn": .241, "organ": .259, "piccolo": .214, "whistle": .255, "violin": .243,
                        "bassoon": .266, "cor": .246, "reed": .269, "clarinet": .275, "flute": .291,
                        "cello": .284, "toy": .338, "marimba": .477, "electric": .349}.get(tone, .422)
                for at, deg, dur in pitches(line):
                    length = dur * (.89 if tone in winds else .965)
                    vel = gain * (.77 if dur == 1 else 1.04 if at == 0 else .948)
                    play(at, tone, degree(deg)+shift, length, vel, -.07 if section == 2 else .132, .019)
                if section == 3 and j in (0, 2, 5):
                    # Answer the return with its own instrument on the far side.
                    play(m-2, reply, high[1]+({"piccolo": 12, "bassoon": -12}.get(reply, 0)), 1.72, .101, -.47)
            elif b in (1, 3, 36, 37, 38):
                key = high[(2, 1, 2, 0, 1)[(1, 3, 36, 37, 38).index(b)]]
                play(m//2 if b < 4 else 1, lead, key+(12 if lead == "toy" else 0), m*.46, .172, .14)
            elif b == 39:
                spread(0, "harp" if slug in ("moss", "orbit", "azure") else "felt",
                       [bass+12, high[1], high[2]], m*.77, .152, .19, .093)

    wet = [.29, .26, .201, .15, .196, .31, .234, .188, .393, .19][index]
    mix = finish(mix, wet, index)
    file = target/(slug+".ogg")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y", "-f", "f32le",
                    "-ar", str(R), "-ac", "2", "-i", "pipe:0", "-metadata", "title="+song.title,
                    "-metadata", "album="+album, "-codec:a", "libvorbis", "-q:a", "4.5", str(file)],
                   input=mix.astype("<f4", copy=False).tobytes(), check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW)
    decoded, rate = sf.read(file, dtype="float32", always_2d=True)
    assert rate == R and decoded.shape == mix.shape and np.isfinite(decoded).all()
    result = dict(slug=slug, name=song.title, seconds=round(len(decoded)/rate, 3), count=len(events),
                  mib=round(file.stat().st_size/1048576, 3), peak=round(float(abs(decoded).max()), 3),
                  rms=round(float(np.mean(decoded**2)**.5), 4),
                  seam=round(float(abs(decoded[0]-decoded[-1]).max()), 4),
                  error=round(float(np.sqrt(np.mean((decoded-mix)**2))), 4))
    save(audio/(slug+".json"), events)
    save(audio/(slug+".result.json"), result)
    print(index, result, flush=True)
    assert 90 <= result["seconds"] <= 140 and result["peak"] < .95 and result["seam"] < .05
    assert .10 <= result["rms"] <= .12 and result["error"] < .012
