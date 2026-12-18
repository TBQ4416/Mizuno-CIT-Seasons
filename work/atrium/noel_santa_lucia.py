"""Silver Bay · Santa Lucia, a Neapolitan barcarola by Teodoro Cottrau.

Tune transcribed from the voice part, Naples, T. Cottrau, plate 16182
(ca. 1872), IMSLP #318686, https://imslp.org/wiki/Santa_Lucia_(Cottrau,_Teodoro)
The score's 3/8 is augmented to 3/4 here. One unit is one quarter note.
"""

BPM = 100
LENGTH = 64 * 3
NOTES = []

# Each measure pairs the sung notes in B flat with their lengths. The second
# statement leaps to high D, and the two calls at the end have different turns.
_verse = (
    ((65, 65, 70), (1, 1.5, .5)),
    ((70, 69, 69), (.75, .25, 2)),
    ((63, 63, 67), (1, 1.5, .5)),
    ((67, 65, 65), (.75, .25, 2)),
    ((62, 67, 65), (1, 1.5, .5)),
    ((65, 64, 63), (.5, .5, 2)),
    ((63, 62, 60), (1, 1, 1)),
    ((67, 65), (1, 2)),
)
_refrain = (
    ((74, 72, 70), (1, 1, 1)),
    ((69, 67, 72), (.5, .5, 2)),
    ((72, 70, 67), (1, 1, 1)),
    ((64, 65, 70), (.5, .5, 2)),
    ((74, 70, 70, 65, 65, 62), (.5,) * 6),
    ((63, 72, 72), (.5, .5, 2)),
    ((72, 67, 69), (1, 1.5, .5)),
    ((72, 70), (1, 2)),
)
_tune = (
    _verse
    + (((65, 74, 70), (1, 1.5, .5)),) + _verse[1:]
    + _refrain
    + _refrain[:6] + (((72, 74, 72), (1, 1.5, .5)), ((72, 70), (1, 1)))
)

# Bass and close nylon-string voicings, low to high. Keep the inner E-flat
# on the dominant and let the bass walk down to A under the chromatic sigh.
_harmony = {
    "Bb":  (46, (53, 58, 62, 65)),
    "F/C": (48, (53, 57, 63, 65)),
    "F7":  (41, (53, 57, 60, 63)),
    "F/A": (45, (53, 57, 60, 65)),
    "Cm":  (39, (55, 60, 63, 67)),
    "Bb/F": (41, (53, 58, 62, 65)),
    "F9":  (41, (53, 57, 63, 67)),
}
_chords = (
    "Bb F/C F7 Bb Bb F/A F7 Bb".split() * 2
    + "Bb Cm Cm Bb/F Bb/F F7 F9 Bb".split()
    + "Bb Cm Cm Bb/F Bb/F F7 F7 Bb".split()
)


def _sing(start, bar, role, strength):
    pitches, beats = _tune[bar]
    offset = 0
    for i, (pitch, length) in enumerate(zip(pitches, beats)):
        # Separate repeated syllables. Leave a breath before the next call.
        release = .035 if length <= .5 else .065
        if i + 1 < len(pitches) and pitch == pitches[i + 1]:
            release = .09
        if i == len(pitches) - 1 and bar % 4 == 3:
            release = .22
        velocity = strength + (3 if i == 0 else -4 if length <= .5 else 0)
        if role == "mandolin" and length >= 1.5:
            # A short, tapering tremolo on the long vowels.
            for j in range(int(length * 3)):
                NOTES.append((start + offset + j / 3, .26, pitch, role,
                              velocity - (0, 12, 8, 7, 13, 18)[j]))
        else:
            NOTES.append((start + offset, length - release, pitch, role, velocity))
        offset += length


def _accompany(start, bar, phrase):
    bass, chord = _harmony[_chords[bar]]
    # Rock from a thumb stroke into a lightly rolled chord. In the second
    # verse the guitar takes the arpeggio under the picked melody.
    if phrase != 4:
        NOTES.append((start, 1.78 if bar % 2 == 0 else 1.38, bass, "bass", 37))
    NOTES.append((start + .018, 1.55, bass, "guitar", 50))
    if bar == 31:
        for n, pitch in enumerate(chord[1:]):
            NOTES.append((start + 1 + .033 * n, 1.08, pitch, "guitar", 40 - n * 3))
        return
    if phrase in (1, 4, 6):
        for i, string in enumerate((0, 1, 2, 3, 1)):
            NOTES.append((start + .5 * (i + 1) + .015, .86, chord[string],
                          "guitar", (31, 43, 35, 39, 30)[i]))
    else:
        for beat, strings in ((1, (0, 1, 2)), (2, (3, 2))):
            for n, string in enumerate(strings):
                NOTES.append((start + beat + .026 * n, .72, chord[string],
                              "guitar", 42 - 4 * beat - 2 * n))
    if phrase in (2, 5, 6, 7):
        pitch = chord[1] if bar % 2 else chord[2]
        NOTES.append((start + .04, 2.86, pitch, "strings", 32))
    if bar % 4 == 3 and phrase != 4:
        # A small glint between vocal lines, built from the current chord.
        for delay, string in ((1.53, 1), (2.03, 2), (2.53, 3)):
            NOTES.append((start + delay, .84, chord[string] + 12, "harp", 23))


_soloists = (
    ("accordion", 85), ("clarinet", 71), ("flute", 67), ("accordion", 87),
    ("mandolin", 85), ("accordion", 88), ("clarinet", 73), ("flute", 67),
)
for _phrase, (_role, _strength) in enumerate(_soloists):
    for _measure in range(8):
        _start = (_phrase * 8 + _measure) * 3
        _bar = (_phrase % 4) * 8 + _measure
        _swell = (1, 4, 0, -5, 4, 0, 5, -7)[_measure]
        _sing(_start, _bar, _role, _strength + _swell)
        _accompany(_start, _bar, _phrase)
        if _phrase in (3, 7):
            # Lower response drawn from the piano harmony in the old edition.
            _lower = (65, 63, 63, 62, 65, 63, 63, 62)[_measure]
            NOTES.append((_start + .055, 1.93 if _measure == 7 else 2.73,
                          _lower, "clarinet" if _phrase == 3 else "accordion", 40))

NOTES.sort()
