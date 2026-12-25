"""Snowy library · Claude Debussy, Clair de lune, Suite bergamasque.

Chamber arrangement after bars 1–26 of the Fromont (1905) piano score.
Reference: Keith O'Hara's public-domain edition, Mutopia 1778
https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=1778

Keep the opening thirds, then share the rubato section between the piano
and cello an octave below the printed top line. Two new bars return the
dominant to D flat. The renderer wraps the reverb around the resting eighth.
"""

BPM = 64
BAR = 4.5
LENGTH = 28 * BAR


def _arrange():
    notes = []

    # Eighth-note positions within each 9/8 bar. The longer piano holds
    # stand in for a half pedal. Release the cello just before each bow change.
    def play(bar, start, span, keys, level, voice="piano", spread=.028):
        chord = (keys,) if isinstance(keys, int) else keys
        for i, key in enumerate(chord):
            t = (bar-1)*BAR + start/2 + i*spread
            notes.append((t, span/2 - i*spread, key, voice, level + 3*(i == len(chord)-1)))

    def phrase(bar, events, level, voice="lead"):
        for pos, (start, keys, accent) in enumerate(events):
            end = events[pos+1][0] if pos+1 < len(events) else 9
            play(bar, start, end-start+.14, keys, level+accent, voice, .012)

    # The first four bars stay weightless, without a bass or a pulse.
    play(1, 1, 7.95, (65, 68), 44)
    phrase(1, [(2,(77,80),0), (6,(73,77),-3)], 58)
    for bar, harmony, first, second in (
            (2,(66,69),(72,75),(73,77)), (3,(65,68),(70,73),(72,75)),
            (4,(63,66),(68,72),(70,73))):
        play(bar, 0, 8.94, harmony, 42)
        line = [(1,first,-2), (2,second,1), (3,first,0)]
        if bar == 3:
            line.extend([(4.5,77,3), (7.5,73,-3)])
        phrase(bar, line, 54)

    for bar, chord, turn, end in (
            (5,(61,63,66),(60,63,66), (70,72,70,75,70,68,70,68)),
            (6,(58,61,63),(57,60,63), (66,68,66,65)),
            (7,(56,58,61),(54,58,61), (65,66,65,70,65,63,65,63)),
            (8,(53,56,58),(51,54,56), (61,63,61,60))):
        play(bar, 0, 6, chord, 44)
        play(bar, 6, 3, turn, 39)
        slots = (1,2,3,4,5,6,7,8) if bar % 2 else (1,2,3,6)
        phrase(bar, [(s,k,3 if s == 4 else -2 if s > 5 else 0)
                     for s,k in zip(slots,end,strict=True)], 60-bar)
    play(8, 7.5, 1.65, 44, 39, "harp")

    # At the second statement the harp opens up the piano's left hand.
    for bar, bass, chord in (
            (9,37,(44,53,56,65,68)), (10,42,(49,54,58,61,66)),
            (11,41,(49,53,56,61,65)), (12,42,(49,54,58,61,66)),
            (13,44,(53,59,61,65,68)), (14,46,(53,58,63,65,70))):
        play(bar, 0, 8.6, bass, 43)
        for j,(start,key) in enumerate(zip((.16,1,1.33,2,2.42),chord,strict=True)):
            play(bar, start, 6-start, key, 50-j, "harp")
        if bar != 9:
            play(bar, .18, 8.4, bass+12, 42, "cello")
    phrase(9, [(3,(77,80),1),(6,(73,77),-3)], 56)
    for bar, line in (
            (10, [(1,75,0),(2,77,1),(3,75,-2)]),
            (11, [(1,73,-1),(2,75,0),(3,(73,80),3),(6,(73,77),0)]),
            (12, [(1,75,0),(2,77,1),(3,75,-1),(6,73,-2)]),
            (13, [(1,73,0),(2,75,2),(3,(77,82),4),(4.5,80,1),(7.5,77,-2)]),
            (14, [(1,75,0),(2,77,1),(3,75,-2),(4.5,73,-3),(7.5,70,-5)])):
        phrase(bar, line, 55)
        play(bar, 6, 2.88, {10:58,11:56,12:58,13:59,14:61}[bar], 41, "harp")

    # Replace the repeated six-note chords with a quiet duet. The cello
    # sustains through the repeats, leaving the individual attacks to piano.
    for bar, pitches in ((15,(77,75,75,75,73,73)), (16,(73,72,72,72,73,70)),
                         (17,(77,78,77,75,77,75)), (18,(73,75,73,72,73,70))):
        starts = (1.5,4,5,6,7,8) if bar % 2 else (0,1,2,3,4.5,6)
        phrase(bar, list(zip(starts,pitches,(0,2,-2,0,-2,-4),strict=True)), 54)
        if bar % 2:
            play(bar, 0, 12, (39,46), 42)
            play(bar, .65, 7.6, (54,58,66,70), 47, "harp", .21)
            play(bar, 1.5, 2.39, 53, 49, "cello")
            play(bar, 4, 2.83, 51, 44, "cello")
        else:
            play(bar, 0, 5.8, (54,58,66), 39)
            play(bar, 0, 2.85, 49, 46, "cello")
            play(bar, 3, 1.38, 48, 44, "cello")
            play(bar, 4.5, 4.23, 49 if bar == 16 else 51, 43, "cello")
            play(bar, 6, 2.88, (58,66), 48, "harp", .09)

    # The observatory. Each rising wave has an answering phrase, with
    # the inner notes of the rolled cadence descending by a semitone.
    for bar, bass, top, inner in (
            (19,44,(78,80,84,82,78),(54,60,63)),
            (21,46,(78,80,85,82,78),(54,58,61)),
            (23,49,(78,80,87,85,82),(54,58,61))):
        play(bar, 0, 8.88, bass, 48, "cello")
        play(bar, 1.5, 6.9, inner, 49, "harp", .32)
        phrase(bar, [(1.5+i*1.5,k,a) for i,(k,a) in
                     enumerate(zip(top,(-3,0,3,0,-4),strict=True))], 54)
        reply = {19:(45,60,63), 21:(44,58,63), 23:(39,58,61)}[bar]
        play(bar+1, 0, 8.84, reply[0], 43)
        play(bar+1, .2, 8.4, reply[0]+12, 44, "cello")
        play(bar+1, 1, 7.3, reply[1:], 40)
        tail = [(7,85,0),(8,87,-2)] if bar == 23 else []
        key = 82 if bar == 23 else 78
        phrase(bar+1, [(1,key,-2),(2,key,-3),(3,key,0),(4,key,-3),
                       (5,key+2,2),(6,key,-1),*tail], 52)
    for bar, start, chord in ((25,0,(53,56,61,65,73,80)), (25,6,(52,56,61,64,73,80)),
                              (26,0,(51,54,56,61,73,80)), (26,6,(44,51,54,60,63,68))):
        play(bar, start, 5.96 if start == 0 else 2.97, chord, 52-(bar-25)*4, "harp", .053)
    play(27, 0, 8.96, (37,44,53,56), 42)
    play(27, .08, 8.5, 49, 41, "cello")
    phrase(27, [(.5,(65,68),-1),(3,(73,77),0),(6,(68,73),-3)], 48)
    play(28, 0, 7.5, (49,56,61,65,68), 42, "harp", .16)
    return notes


NOTES = _arrange()
