"""Instrumental settings of traditional songs and classical themes for the snow town.

Small scores use eighth-note cells unless noted. c..b are C4..B4, capitals
C5..B5, L/M/N the G/A/B below middle C. A dash sustains, a dot rests.
All note lists and the three through-composed scores use quarter-note time.
"""
from importlib import import_module
from typing import Callable, NamedTuple


class Tune(NamedTuple):
    slug: str
    title: str
    description: str
    voice: str
    meter: float
    wet: float
    source: str | Callable

    def score(self):
        if isinstance(self.source, str):
            part = import_module(self.source)
            return part.BPM, part.LENGTH, part.NOTES
        return self.source()


PITCH = dict(zip("LMNcdefgabCDEFGABUV",
                 (55, 57, 59, 60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83,
                  56, 54)))
# Bass note and three close harmony notes. Slash chords give the lower line a
# direction of its own. Additional colours are confined to the cafe.
VOICINGS = {
    "C": (36, 52, 55, 60), "C/E": (40, 55, 60, 64), "C/G": (43, 52, 55, 60),
    "F": (41, 53, 57, 60), "G": (43, 55, 59, 62),
    "G7": (43, 53, 59, 62), "G/B": (47, 55, 59, 62),
    "Am": (45, 52, 57, 60), "Dm": (38, 53, 57, 62),
    "E": (40, 52, 56, 59),
    "E7": (40, 50, 56, 59),
    "C6": (36, 52, 57, 60), "Dm7": (38, 53, 57, 60), "Am7": (45, 55, 60, 64),
    "F6": (41, 53, 57, 62), "C7": (36, 52, 58, 60),
    "D9": (38, 54, 60, 64), "Em7": (40, 55, 59, 62),
}


class Part:
    def __init__(self, bpm, meter, transpose=0):
        self.bpm, self.meter, self.shift = bpm, meter, transpose
        self.notes = []
        self.time = 0

    def note(self, offset, length, pitch, tone, velocity):
        key = pitch if tone in ("brush", "sleigh") else pitch + self.shift
        self.notes.append((self.time + offset, length, key, tone, velocity))

    def roll(self, offset, length, pitches, tone, velocity, spread=.026):
        for i, key in enumerate(pitches):
            self.note(offset + i*spread, length, key, tone, velocity - (i % 2)*3)

    def tune(self, bar, tone, velocity, octave=0, swing=0, gate=.94):
        unit = self.meter / len(bar)
        assert unit in (.25, .5), bar

        def at(index):
            return index * unit + (swing if index % 2 else 0)

        i = 0
        while i < len(bar):
            token = bar[i]
            j = i+1
            while j < len(bar) and bar[j] == "-":
                j += 1
            if token != ".":
                accent = 4 if not i else -4 if j-i == 1 else 0
                self.note(at(i), (at(j)-at(i))*gate, PITCH[token] + 12*octave, tone, velocity+accent)
            i = j

    def bars(self, melody, chords):
        for bar, symbols in zip(melody.split(), chords.split(), strict=True):
            yield bar, [VOICINGS[s] for s in symbols.split("+")]
            self.time += self.meter

    def score(self):
        return self.bpm, self.time, self.notes


def jingle():
    """Jingle Bells, J. Pierpont. Chorus, verse, chorus around the ice rink."""
    chorus = """
    e-e-e--- e-e-e--- e-g-c--d e------- f-f-f--f f-e-e-ee e-d-d-e- d---g---
    e-e-e--- e-e-e--- e-g-c--d e------- f-f-f--f f-e-e-ee g-g-f-d- c-----..
    """
    harmony = "C C C C F C G7 G7 C C C C F C G7 C"
    verse = """
    L-e-d-c- L-----LL L-e-d-c- M------- M-f-e-d- N-----NN g-g-f-d- e-----..
    L-e-d-c- L-----LL L-e-d-c- M------- M-f-e-d- g-g-g-g- a-g-f-d- c---g---
    """
    p = Part(111, 4, 2)
    p.note(0, .5, 60, "sleigh", 76)
    p.roll(.04, 1.25, (43, 55, 59, 62), "harp", 59, .43)
    p.note(2, .48, 60, "sleigh", 58)
    p.roll(2, 1.75, (55, 59, 62), "piano", 56)
    p.time += 4
    for section, (melody, chords) in enumerate([
        (chorus, harmony), (verse, "C C C F F G7 G7 C C C C F F G7 G7 C+G"), (chorus, harmony)
    ]):
        for i, (bar, changes) in enumerate(p.bars(melody, chords)):
            tone = ("celesta", "clarinet", "keys")[section]
            p.tune(bar, tone, (76, 74, 82)[section] + (3 if i >= 8 else 0), gate=.84)
            if section == 2 or (section == 0 and i >= 8):
                p.tune(bar, "bells", 60 if i % 4 == 0 else 54, 1, gate=.72)
            for half, chord in enumerate((changes[0], changes[-1])):
                root, a, b, c = chord
                t = half * 2
                if i == 15 and half == 1 and section != 1:
                    continue
                p.note(t, .87, root if not half or len(changes) > 1 else root+7, "pizz", 67-half*6)
                p.roll(t+1, .52, (a, b, c), "piano" if section != 1 else "guitar", 52-half*4)
                if section != 1 or i % 4 == 0:
                    p.note(t, .32, 60, "sleigh", 63 if half == 0 else 51)
                if section == 2 and half == 0:
                    p.roll(0, 3.75, (a, c), "strings", 49, .006)
            if i in (3, 7, 11, 15) and not (section == 1 and i == 15):
                p.roll(2, 1.4, [k+12 for k in changes[-1][1:]], "harp", 54, .27)
    return p.score()


def greensleeves():
    """Greensleeves / What Child Is This. Two strains in 6/8, ornamented turnarounds."""
    a = """
    c---d-e--fe- d---N-L--MN- c---M-M--UM- N---U-......
    c---d-e--fe- d---N-L--MN- c--NM-U--VU- M---------..
    """
    b = """
    g-----g--fe- d---N-L--MN- c---M-M--UM- N---U-......
    g-----g--fe- d---N-L--MN- c--NM-U--VU- M---------..
    """
    # Leave a half-beat for the pickup before each new strain.
    p = Part(65, 3, 2)
    p.roll(0, 2.45, (45, 52, 57, 60), "harp", 59, .48)
    p.note(2.5, .48, 69, "flute", 66)
    p.time += 3
    for section, melody in enumerate([a, b, a, b]):
        start = "Am" if section % 2 == 0 else "C"
        chords = f"{start} G Am E {start} G Am+E7 Am"
        tone = ["flute", "flute", "clarinet", "flute"][section]
        for i, (bar, changes) in enumerate(p.bars(melody, chords)):
            p.tune(bar, tone, 67 + (3 if section % 2 else 0) + (2 if i % 4 == 1 else 0), 1, gate=.98)
            if i == 3:
                p.note(1.5, .92, 64, tone, 60)
            if (i == 3 and section % 2 == 0) or (i == 7 and section == 1):
                p.note(2.5, .48, 69, "clarinet" if i == 7 else tone, 61)
            for side, (root, lo, mid, hi) in enumerate((changes[0], changes[-1])):
                off = side * 1.5
                if not side or len(changes) > 1:
                    p.note(off, 1.42 if len(changes) > 1 else 2.86, root+12, "cello", 49)
                pattern = (root, lo, mid) if not side else (hi, mid, lo)
                if section == 2:
                    pattern = (root, mid, hi) if not side else (lo, hi, mid)
                for j, key in enumerate(pattern):
                    if i == 7 and side and (j or section == 3):
                        break
                    p.note(off+j*.5, 1.32, key+(12 if j == 2 and side and section == 1 else 0),
                           "harp", (68, 60, 52)[j] - side*4)
            if section in (1, 3) and len(changes) == 1:
                p.roll(.04, 2.82, (changes[0][1]+12, changes[0][2]+12), "violas", 49)
    return p.score()


def wish():
    """We Wish You a Merry Christmas. A brushed jazz waltz at the cafe."""
    refrain = "c-cdcN M-M-M- d-dedc N-L-L- e-efed c-M-LL M-d-N- c---L-"
    tidings = "c-c-c- N---N- c-N-MM L---L- f-e-d- g-L-LL M-d-N- c---L-"
    chords = "C6 F D9 G7 Em7+Am7 F6+C/E Dm7+G7 C6+G7"
    p = Part(91, 3, -2)
    p.roll(.16, 1.66, (43, 53, 59, 64), "electric", 51)
    p.note(2, .8, 55, "clarinet", 73)
    p.time += 3
    for k in range(3):
        lead = ("clarinet", "vibes", "clarinet")[k]
        answer = ("vibes", "clarinet", "vibes")[k]
        tune = refrain + " " + tidings
        if k == 2:
            tune = tune[:-2] + ".."
        for i, (bar, changes) in enumerate(p.bars(tune, chords+" C6 G/B Am7 G7 G7 C6 Dm7+G7 C6+G7")):
            voice = lead if i < 7 or i >= 12 else answer
            octave = 1 if voice == "vibes" else 0
            if i in (7, 11):
                p.tune(bar[:4]+"..", voice, 74, octave, .095)
                new = answer if i == 7 else lead
                p.tune("...."+bar[-2:], new, 70, int(new=="vibes"), .095)
            else:
                p.tune(bar, voice, 74 + (i % 4 == 0)*3, octave, .095, .9)
            final = k == 2 and i == 15
            root, *left = changes[0]
            p.note(0, 1.68, root, "bass", 53)
            p.roll(.61 if i%2 else .98, 1.24 if final else .56, left, "electric", 53)
            if final:
                continue
            if len(changes) == 2 or k == 2:
                p.note(1.98, .72, changes[-1][0] if len(changes) > 1 else root+7, "bass", 41)
            p.roll(2.05 if i%4 else 2.59, .34, changes[-1][1:], "electric", 43)
            if k != 1 or i >= 8:
                p.note(0, .36, 38, "brush", 41)
                p.note(2, .33, 42, "brush", 38)
    return p.score()


def tannenbaum():
    """O Tannenbaum. The two mallets and a bassoon trade the German tune."""
    tree = "c-c-cd e-e-ee def-N- d-c-L-"
    bridge = "g-g-ea g-g-ff f-f-dg f-f-eL"
    chords = "C C Dm+G7 G7+C"
    p = Part(89, 3, 5)
    p.roll(0, .77, (48, 55, 60), "pizz", 55, .42)
    p.note(2, .78, 55, "marimba", 74)
    p.time += 3
    for k in range(3):
        tune = " ".join([tree, tree[:-2]+"g-", bridge, tree])
        if k == 2:
            tune = tune[:-2]+".."
        for i, (bar, changes) in enumerate(p.bars(tune, f"{chords} {chords} C C7 G7 G7+C {chords}")):
            solo = "bassoon" if (4 <= i < 8) != (k == 1) else "marimba"
            p.tune(bar, solo, 74 if solo=="marimba" else 81, gate=.83)
            if k == 2 and i < 12:
                p.tune(bar, "musicbox", 48, 1, gate=.74)
            root, a, b, c = changes[0]
            p.note(0, .82, root, "pizz", 57)
            if i == 15 and k == 2:
                p.roll(1, 1.64, changes[-1][1:], "guitar", 62)
                continue
            if k == 1:
                for j, key in enumerate((a, b, c, changes[-1][2])):
                    p.note(.5*(j+1), .66, key, "guitar", 48-j*2)
            else:
                p.roll(1, .5, (a, c), "guitar", 57)
                p.roll(2, .43, changes[-1][1:3], "guitar", 51)
            if i % 4 == 3:
                p.note(1, .37, changes[-1][0]+12, "pizz", 64)
    return p.score()


def silent_night():
    """Gruber's Stille Nacht. A rocking guitar and two verses by the hearth."""
    melody = """
    g--ag- e----- g--ag- e----- D---D- b----- C---C- g-----
    a---a- C--ba- g--ag- e----- a---a- C--ba- g--ag- e-----
    D---D- F--Db- C----- E----- C-g-e- g--fd- c----- ......
    """
    chords = "C C C C G G7 C C/E F F C C/E F F C C G G7 C Am C/G G7 C C"
    p = Part(70, 3, -2)
    p.roll(.03, 2.39, (43, 50, 55, 59, 62), "guitar", 49, .47)
    p.time += 3
    for k, voice in enumerate(("clarinet", "cello")):
        for i, (bar, changes) in enumerate(p.bars(melody, chords)):
            if i < 23:
                p.tune(bar, voice, (63 if k else 66)+(4 if 16 <= i < 20 else 0),
                       -k, gate=.99 if i % 4 != 3 else .91)
            root, a, b, c = changes[0]
            strings = (root, b, c, a, c, b) if k == 0 else (root, a, c, b, a, b)
            for j, key in enumerate(strings):
                if i == 23 and j >= 3:
                    break
                p.note(j*.5, 1.8 if not j else 1.11, key, "guitar", (55, 43, 40, 48, 41, 38)[j])
            if k and i in (1, 3, 7, 11, 15, 19, 23):
                p.roll(.11, 2, (b+12, c+12, a+24), "harp", 42, .47)
            if 16 <= i <= 21:
                p.roll(.03, 2.85, (a+12, b+12), "violas", 40)
    return p.score()


def grace():
    """Amazing Grace, NEW BRITAIN. A processional into the glass chapel."""
    tune = "c---ec e---d- c---M- L---L- c---ec e---d- g----- ....e-"
    answer = "g---eg e-ccL- M---cM L---L- c---ec e---d- c----- ......"
    chords = "C C/E F C/G C Am G G7 C C/E F C/G Am Dm+G7 C C"
    p = Part(59, 3, 3)
    p.roll(0, 2.56, (48, 55, 60, 64), "harp", 59, .45)
    p.note(2, .98, 55, "horn", 75)
    p.time += 3
    for k, voice in enumerate(("horn", "flute")):
        for i, (bar, changes) in enumerate(p.bars(tune+" "+answer, chords)):
            if i == 6:
                p.note(0, 4.83, 67+12*k, voice, 72)
            else:
                p.tune(bar, voice, (76, 62)[k]-(4 if i%4==3 else 0), k, gate=.97)
            root, low, mid, high = changes[0]
            # Sustained inner lines support the long vowels, with no metrical
            # attack in the space after a cadence.
            if i != 15:
                p.note(.015, 2.98, root, "organ", 51)
                p.roll(0, 1.55 if len(changes) > 1 else 2.94, (low, high), "organ", 47)
                if len(changes) > 1:
                    p.roll(1.56, 1.4, changes[-1][1:], "organ", 47)
                if k:
                    p.note(.07, 2.85, mid+12, "strings", 52)
            if i in (0, 4, 8, 14):
                p.note(0, 2.81, high+12, "chimes", 62)
            if i % 4 in (1, 3) or k:
                p.roll(.05, 1.9, (root+12, mid, high, low+12), "harp", 54, .49)
            if i == 15 and not k:
                p.note(2, .94, 67, "flute", 58)
    return p.score()


def canon():
    """Pachelbel, Canon in D. A four-bar ground in half time, one entry apart."""
    # The first eight variations of the original violin line. Each player
    # follows exactly one ground later. The bass can also resolve into bar one.
    variations = (
        "EDCbagab", "Cbagfefd", "cegfecedcMcgfagf", "ecdabDEgafgecEED",
        "CbCcNgdecCbabEGA", "FEDFEDCbagfedfed",
        "cdefgdgfeagfgfed", "cMabCbagfedagagf",
    )
    p = Part(79, 4, 2)
    for cycle in range(10):
        for i, key in enumerate((48, 43, 45, 40, 41, 36, 41, 43)):
            p.note(i*2, 1.86, key, "cello", 52 if i % 2 else 57)
            if cycle < 3 or cycle >= 8:
                p.note(i*2+.014, 1.78, key, "piano", 52)
        for offset, (voice, level) in enumerate((("keys", 72), ("strings", 70), ("harp", 76))):
            n = cycle - offset
            if not 0 <= n < len(variations):
                continue
            notes = variations[n]
            spacing = 16 / len(notes)
            for j, name in enumerate(notes):
                vel = level + (3 if j % 4 == 0 else -3) - (6 if n >= 4 else 0)
                if cycle == 9:
                    vel -= j // 2
                length = spacing * (.995 if voice == "strings" else 1.12)
                p.note(j * spacing + .009 * offset, length, PITCH[name], voice, vel)
        p.time += 16
    return p.score()


BOOK = [
    Tune("bloom", "铃儿响叮当", "雪松下的钢片琴敲出副歌，单簧管和雪橇铃沿冰场绕了一圈。", "celesta", 4, .215, jingle),
    Tune("moss", "绿袖子", "竖琴在睡莲池边铺开六八拍，长笛和单簧管轮流唱出英国民谣。", "flute", 3, .27, greensleeves),
    Tune("tide", "桑塔·露琪亚", "那不勒斯的船歌随三拍子轻摇，手风琴和曼陀铃把小船送回灯塔下。", "accordion", 3, .205, "noel_santa_lucia"),
    Tune("crumb", "祝你圣诞快乐", "榛果咖啡馆里的小乐队，用颤音琴、单簧管和鼓刷摇摆着送上祝福。", "clarinet", 3, .145, wish),
    Tune("amber", "圣诞树", "马林巴的木音和巴松管的低音一问一答，像木匠在为小树打磨挂件。", "marimba", 3, .176, tannenbaum),
    Tune("orbit", "月光", "德彪西《月光》选段。钢琴从阅览室轻轻响起，竖琴和大提琴在星轨观象台下接过旋律。", "keys", 4.5, .265, "noel_moon"),
    Tune("linen", "平安夜", "尼龙弦吉他在壁炉旁分解和弦，单簧管和大提琴轻声道晚安。", "clarinet", 3, .212, silent_night),
    Tune("wool", "糖梅仙子之舞", "柴可夫斯基《胡桃夹子》选段。拨弦托着钢片琴，像发条玩具踮起脚尖。", "celesta", 2, .19, "noel_sugar"),
    Tune("azure", "奇异恩典", "圆号和管风琴在彩窗下奏起赞美诗，竖琴的余音落在水晶球里。", "horn", 3, .36, grace),
    Tune("draft", "D 大调卡农", "帕赫贝尔的低音一遍遍回到原点，钢琴、竖琴和弦乐逐声部加入。", "keys", 4, .205, canon),
]
