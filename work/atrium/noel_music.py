"""Render the ten classic snow-town arrangements into circular stereo loops."""
import math
import random
import subprocess
from contextlib import contextmanager

import imageio_ffmpeg
import numpy as np
import soundfile as sf

from common import save
from instrument import R, finish, metals, winds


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


# GM bank, program, volume (CC7), stage position (CC10). Keep individual
# sections at their own desks when the melody changes hands.
DESKS = {
    "piano": (0, 0, 103, 58), "keys": (0, 0, 110, 69), "electric": (0, 4, 126, 74),
    "celesta": (0, 8, 90, 60), "bells": (0, 9, 81, 78), "musicbox": (0, 10, 74, 70),
    "vibes": (0, 11, 74, 57), "marimba": (0, 12, 104, 60), "organ": (0, 19, 90, 68),
    "accordion": (8, 21, 127, 60), "guitar": (0, 24, 94, 47), "mandolin": (16, 25, 92, 73),
    "bass": (0, 32, 76, 66), "cello": (0, 42, 80, 75), "pizz": (0, 45, 92, 48),
    "pizz2": (0, 45, 90, 80), "harp": (0, 46, 81, 81), "strings": (0, 48, 96, 53),
    "violas": (0, 49, 98, 77), "horn": (0, 60, 112, 57), "bassoon": (0, 70, 77, 74),
    "clarinet": (0, 71, 98, 69), "flute": (0, 73, 70, 58), "chimes": (8, 14, 65, 86),
    "sleigh": (12, 10, 67, 78), "brush": (120, 40, 85, 48),
}


# Balance the same instrument differently in a solo, a chord or a duet.
LEVELS = {
    "bloom": dict(piano=74, guitar=74, pizz=79, celesta=110, sleigh=78),
    "moss": dict(flute=74, clarinet=88, cello=73, harp=78),
    "tide": dict(accordion=127, clarinet=77, flute=63, mandolin=94,
                 guitar=80, bass=72, strings=89, harp=72),
    "crumb": dict(vibes=77, electric=92, bass=71, brush=72),
    "amber": dict(marimba=112, bassoon=92, pizz=78, guitar=71),
    "orbit": dict(lead=106, piano=76, harp=88, cello=64),
    "linen": dict(guitar=81, cello=87, clarinet=89, harp=72),
    "wool": dict(lead=106, pizz=76, pizz2=81),
    "azure": dict(organ=76, horn=120, harp=69, flute=72, strings=83),
    "draft": dict(keys=96, harp=84, cello=61, strings=106, violas=103, piano=73),
}


def soundbank(root):
    # Local build dependency only. The world ships compressed music, not samples.
    import hashlib
    import sys
    from pathlib import Path
    samples = Path(root) / "samples"
    bank = samples / "GeneralUser-GS.sf2"
    if not bank.exists() or hashlib.sha256(bank.read_bytes()).hexdigest() != (
            "9575028c7a1f589f5770fccc8cff2734566af40cd26ed836944e9a5152688cfe"):
        raise RuntimeError("Install GeneralUser GS as described in CONTRIBUTING.md")
    sys.path.insert(0, str(samples / "py"))
    import tinysoundfont
    synth = tinysoundfont.Synth(samplerate=R)
    return synth, synth.sfload(str(bank))


def performance(song, index, audio):
    """Breathe with the bar, so the solo and accompaniment stay in time."""
    bpm, length, notes = song.score()
    n = round(length * R * 60 / bpm)
    beat = n / length
    rng = random.Random(1701 + index)
    synth, font = soundbank(audio)
    roles = sorted({role for _, _, _, role, _ in notes})
    channels = {name: i for i, name in enumerate(roles)}
    assert len(channels) <= 16
    for role, channel in channels.items():
        bank, program, volume, pan = DESKS[song.voice if role == "lead" else role]
        synth.program_select(channel, font, bank, program)
        synth.control_change(channel, 7, LEVELS.get(song.slug, {}).get(role, volume))
        synth.control_change(channel, 10, pan)

    def frame(t):
        # Continuous, periodic timing drift with an exact beat zero at both ends.
        cycles = t / length * math.tau
        phrase = round(length / (4 * song.meter))
        drift = .022 * math.sin(phrase * cycles) - .044 * math.sin(3 * cycles)
        return round((t + drift) * beat)

    events = []
    next_attack = {}
    for t, duration, key, role, vel in sorted(notes, reverse=True):
        assert 0 <= t < length and 0 < duration <= length and 0 < key < 128 and 0 < vel <= 127, (
            song.slug, t, duration, key, role, vel)
        chan = channels[role]
        start = max(0, frame(t) + round(R * rng.uniform(-.006, .009)))
        # Re-articulate a repeated piano or harp key without the first note's
        # delayed release muting the second attack.
        end = min(frame(t + duration), next_attack.get((chan, key), 2*n) - 32)
        if end <= start:
            continue
        next_attack[chan, key] = start
        touch = min(127, max(1, vel + rng.randint(-2, 2)))
        events.extend([(start, touch, chan, key), (end, 0, chan, key)])

    events.sort()
    mix = np.zeros((n, 2), np.float32)
    pos = 0
    for step, velocity, chan, key in events + [(max(events[-1][0], n) + 5*R, None, 0, 0)]:
        if step > pos:
            samples = np.frombuffer(synth.generate(step-pos), dtype="<f4").reshape(-1, 2)
            # Fold the last chord's release into the head before adding the room.
            front = max(0, min(step, n) - pos)
            if front:
                mix[pos:pos+front] = samples[:front]
            if step > n:
                mix[max(0, pos-n):step-n] += samples[front:]
            pos = step
        if velocity is None:
            break
        if velocity:
            if not synth.noteon(chan, key, velocity):
                raise ValueError((song.slug, roles[chan], key))
        else:
            synth.noteoff(chan, key)
    return finish(mix, song.wet, index), notes


def render(song, index, target, audio, album):
    mix, events = performance(song, index, audio)
    slug = song.slug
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
