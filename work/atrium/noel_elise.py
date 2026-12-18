"""Snowy library • Beethoven, Für Elise, WoO 59, opening rondo refrain.

Pitches checked against the public-domain Breitkopf & Härtel 1888 score
typeset by Stelios Samelis, Mutopia 931:
https://www.mutopiaproject.org/ftp/BeethovenLv/WoO59/fur_Elise_WoO59/

The two repeats lead to a quiet, lower-register echo in place of the
F-major episode. Both hands use the same piano. Units are quarter notes.
"""

BPM = 48
BAR = 1.5  # 3/8


def _score():
    notes = []
    bar = 0

    def line(slot, pitches, velocities, *, hand="lead", lengths=None):
        # Each slot is a sixteenth. Longer holds imitate a shallow pedal
        # under the broken chords without blurring the chromatic turns.
        if lengths is None:
            lengths = (0.97,) * len(pitches)
        assert len(pitches) == len(velocities) == len(lengths)
        for i, (pitch, velocity, hold) in enumerate(zip(pitches, velocities, lengths)):
            notes.append((bar * BAR + (slot + i) / 4, hold / 4, pitch, hand, velocity))

    def arpeggio(pitches, velocity):
        line(0, pitches, (velocity, velocity - 6, velocity - 3),
             hand="piano", lengths=(4.6, 3.15, 2.35))

    def theme(level, ending, echo=False):
        nonlocal bar
        # The E–D# pickup belongs to the preceding bar.
        for index, (opening, turn, rise) in enumerate((
            (None, (76, 75, 76, 71, 74, 72), 0),
            (69, (60, 64, 69), -4),
            (71, (64, 68, 71), 0),
            (72, (64, 76, 75), 4),
            (None, (76, 75, 76, 71, 74, 72), 2),
            (69, (60, 64, 69), -2),
            (71, (64, 72, 71), -1),
            (69, (), -7),
        )):
            v = level + rise
            down = 12 if echo else 0
            pitches = tuple(n - down for n in turn)
            if opening is None:
                line(0, pitches, (v, v-4, v+2, v-6, v-1, v-4))
            else:
                dominant = opening == 71
                if echo:
                    # Leave room for the right hand in the tenor register.
                    line(0, (40, 47) if dominant else (45, 52), (v-13, v-17),
                         hand="piano", lengths=(4.9, 1.7))
                else:
                    arpeggio((40, 52, 56) if dominant else (45, 52, 57), v-16)
                if index == 7:
                    hold = {"repeat": 3.65, "bridge": 2.15, "rest": 5.8}[ending]
                    line(0, (opening-down,), (v,), lengths=(hold,))
                    if ending == "repeat":
                        line(4, (76-down, 75-down), (v-2, v-5))
                    elif ending == "bridge":
                        line(3, (71, 72, 74), (v+1, v+4, v+8))
                else:
                    line(0, (opening-down,), (v,), lengths=(2.36,))
                    accent = (-9, -1, -5) if index in (3, 6) else (-9, -6, -2)
                    line(3, pitches, tuple(v+a for a in accent))
            bar += 1

    def bridge(level):
        nonlocal bar
        # C major. Let the descending treble line recede into the octave
        # exchange between the hands, then pick up the chromatic refrain.
        for bass, high, reply, drop in (
            ((48, 55, 60), 76, (67, 77, 76), 0),
            ((43, 55, 59), 74, (65, 76, 74), 3),
            ((45, 52, 57), 72, (64, 74, 72), 6),
        ):
            v = level - drop
            arpeggio(bass, v-18)
            line(0, (high,), (v,), lengths=(2.87,))
            line(3, reply, (v-11, v-1, v-5))
            bar += 1
        v = level - 9
        line(0, (40, 52, 64), (v-13, v-18, v-12),
             hand="piano", lengths=(4.5, 2.85, 0.8))
        line(0, (71,), (v,), lengths=(2.1,))
        line(3, (64, 76), (v-7, v-3))
        line(5, (64,), (v-9,), hand="piano")
        bar += 1
        line(0, (76,), (v-6,), hand="piano")
        line(1, (76, 88), (v-4, v-9))
        line(3, (75, 76), (v-8, v-5), hand="piano")
        line(5, (75,), (v-6,))
        bar += 1
        line(0, (76,), (v-3,))
        line(1, (75, 76), (v-9, v-6), hand="piano")
        line(3, (75, 76, 75), (v-5, v, v-3))
        bar += 1

    # A full bar at the loop boundary leaves space for the final A to ring.
    line(4, (76, 75), (58, 54))
    bar += 1
    theme(61, "repeat")
    theme(56, "bridge")
    bridge(66)
    theme(58, "bridge")
    bridge(70)
    theme(62, "rest")
    # A short breath before answering the opening figure an octave lower.
    line(4, (64, 63), (50, 47))
    bar += 1
    theme(52, "rest", echo=True)
    return bar * BAR, sorted(notes)


LENGTH, NOTES = _score()
