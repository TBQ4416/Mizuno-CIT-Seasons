"""初雪玩具街 · 糖梅仙子之舞，柴可夫斯基《胡桃夹子》组曲 Op. 71a。

E minor, 2/4. Chamber reduction for a looping clockwork theatre, with the
celesta line brought down one octave. Bar numbers follow the suite score.
Orchestral reference: https://www.mfiles.co.uk/scores/Sugar-Plum-Fairy.htm
"""

BPM = 62
LENGTH = 52 * 2
NOTES = []


def _put(t, dur, voice, vel, *notes):
    for n in notes:
        NOTES.append((t, dur, n, voice, vel))


def _pluck(t, bass, chord, vel, together=False, echo=False):
    _put(t, .35, "pizz", vel, bass)
    off = t if together else t + .5
    _put(off, .23, "pizz2", vel - 9, *chord)
    if echo:
        _put(off + .017, .43, "harp", vel - 17, chord[-1] + 12)


# The E pedal alternates with three independently moving voices.
_EM = (55, 59, 64)
_F = (57, 60, 66)
_G = (58, 61, 67)
for _i, _chord in enumerate((_EM, _F, _G, (57, 60, 63)) * 2):
    _pluck(_i, 40, _chord, (53, 49, 51, 45, 52, 49, 50, 43)[_i])


def _line(t, notes, step, voice, vel, gate=.75):
    for j, n in enumerate(notes):
        _put(t + step*j, step*gate, voice, vel - (0, 5, 2, 7)[j % 4], n)


def _theme(t, reprise):
    # mm. 5–20, 37–52. Staccato sixteenths, with the little gap after
    # every group of three. The return picks out inner notes from the
    # celesta chords on the music box, and swaps reeds for flute.
    def sing(at, top, inner, vel, step=.25):
        for j, (n, harmony) in enumerate(zip(top, inner, strict=True)):
            time = t + at + step*j
            v = vel - (0, 6, 3, 5, 4)[j % 5]
            _put(time, step*.82, "lead", v, n)
            if reprise or j == 0:
                _put(time + .012, step*.73, "bells" if reprise else "harp", v-24, harmony)

    reply = "flute" if reprise else "clarinet"
    for offset in (0, 16):
        p = t + offset
        amp = (67 if offset == 0 else 62) + 2*reprise
        for j, chord in enumerate((_EM, _F, _G, (59, 62, 68), (61, 64, 70), (63, 66, 72))):
            _pluck(p+j, 40, chord, 53 - (j % 2)*4, echo=reprise)
        for j, chord in enumerate(((59, 67, 71), (57, 66, 72), (59, 67, 71))):
            _pluck(p+6+j*.5, 52, chord, 47-j*2, together=True)
        sing(offset+.5, (91, 88, 91), (83, 79, 83), amp)
        sing(offset+1.5, (90, 87, 88), (81, 78, 79), amp-2, .5)
        for i, (high, low) in enumerate(((86, 80), (85, 79), (84, 78))):
            sing(offset+3+i, [high]*3, [low]*3, amp-i*2)
        sing(offset+6, (83, 88, 84, 88, 83), (76, 79, 76, 78, 76), amp)

    # The lower answer walks down to F sharp, then resolves to B major.
    _line(t+7.5, (52, 50, 48, 47), .125, "bassoon", 49, .98)
    for j, (bass, chord) in enumerate((
        (46, (52, 55, 60)), (45, (54, 60, 63)), (43, (52, 59, 64)),
        (42, (54, 58, 61, 64)), (54, (56, 59, 62, 66)), (42, (54, 58, 61, 64)),
    )):
        _pluck(t+8+j, bass, chord, (48, 49, 51, 56, 53, 49)[j])
    for j, (bass, chord) in enumerate(((47, (54, 59, 63)), (48, (54, 57, 64)), (47, (54, 59, 63)))):
        _pluck(t+14+j*.5, bass, chord, 51-j*2, together=True)
    if reprise:
        sing(8.5, (79, 79, 79), (72, 76, 72), 62)
    else:
        sing(8.5, (79, 76, 79), (72, 67, 72), 62)
    sing(9.5, (78, 84, 83), (72, 78, 79), 65, .5)
    for i, (high, low) in enumerate(((91, 85), (90, 86), (88, 82))):
        sing(11+i, [high]*3, [low]*3, 71-3*i)
    sing(14, (87, 90, 88, 90, 87), (83, 75, 82, 78, 83), 66)
    _line(t+15.5, (59, 57, 55, 54), .125, "clarinet", 49, .98)

    # Wind echoes reach across the bar line into the next celesta rest.
    _line(t+23.5, (67, 66, 64, 62), .125, reply, 50, .98)
    for j in range(3):
        a = 24 + 2*j
        n = 88 - 2*j
        _put(t+a, .65, "pizz", 46, n-27)
        sing(a+.5, (n, n-3, n), (n-6, n-10, n-6), 64-j)
        sing(a+1.5, (n-1,), (n-5,), 60-j)
        _line(t+a+1.5, (n-22, n-24, n-25, n-27), .125, reply, 46, .98)
    _put(t+30, .48, "pizz", 46, 55)
    _line(t+30.5, (83, 87, 90, 95), .125, "lead", 63)
    _put(t+31, .39, "lead", 67, 88)
    _put(t+31, .37, "bells", 40, 79, 83)
    if reprise:
        _put(t+31, .44, "pizz", 50, 40)
        _put(t+31, .42, "pizz2", 39, *_EM)


_theme(8, False)


def _middle():
    # mm. 21–32. Pass the two-register figure between harp and celesta.
    scale = (73, 75, 76, 78, 79, 81, 83)
    ground = (52, 54, 55, 57, 59, 60, 63)

    def step(t, i, v):
        _put(t, .31, "pizz", v-11, ground[i])
        _put(t, .24, "harp", v-6, scale[i])
        _put(t+.25, .21, "lead", v, scale[i]+12)

    for r, start in enumerate((40, 48)):
        _put(start-.5, .62, "clarinet", 52-r*3, 71)
        _put(start-.5, .31, "pizz", 51, 47)
        for j, i in enumerate((0, 1, 2, 3, 4, 2, 1)):
            step(start+j*.5, i, 58+min(j, 6-j)*2-r*4)
        _put(start+3.5, .49, "strings", 35, 51, 54)
        _put(start+4, 1.41, "strings", 34, 52, 59)
        _put(start+5.5, .47, "strings", 32, 49)
        _put(start+6, 1.36, "strings", 33, 50, 57)
        for k, motif in enumerate(((63, 64), (61, 62))):
            _line(start+4.5+2*k, motif, .5, "flute" if r else "clarinet", 48, .96)
        # A toy turning its key. Let the third note of each triplet recede.
        for k, triple in enumerate(((59,61,59), (57,55,55), (55,55,55), (55,55,55),
                                    (55,59,57), (55,54,54), (54,54,54), (54,54,54))):
            _line(start+3.5+k*.5, triple, 1/6, "pizz2", 43-k, .73)
    for j in range(3):
        _put(55.5+j*2, .52, "clarinet", 49+j*2, 71)
        _put(55.5+j*2, .31, "pizz", 50, 47)
        for k in range(3):
            step(56+2*j+.5*k, k+j, 57+j*3)
    for at, i in ((61.75, 4), (62, 5), (62.25, 5), (62.75, 5), (63, 6)):
        _put(at, .19, "lead", 60, scale[i]+12)
        _put(at, .19, "pizz2", 45, ground[i])
    # mm. 32–36. One octave per gesture leaves air between the harp notes
    # in place of the original two-octave celesta flourishes.
    runs = ((62, 66, 69, 72), (63, 66, 69, 71), (65, 69, 72, 76),
            (66, 69, 72, 75), (69, 72, 75, 79), (71, 75, 78))
    for k, i in enumerate((0,1,0,1,2,3,2,3,4,5,4,5,0,1,0,1)):
        t = 63.5 + k*.5
        line = [pitch + (12 if k >= 12 else 0) for pitch in runs[i]]
        _line(t, line, .5/len(line), "harp", 46+min(k, 15-k), .97)
        if k % 2:
            _put(t+.375, .17, "bells", 36, line[-1]+12)
    _line(71, (71, 69, 67, 66, 64), .25, "flute", 50, .98)


_middle()
_theme(72, True)
NOTES.sort()
