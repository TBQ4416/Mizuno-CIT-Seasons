"""Snow-town recital for orchestra, celesta and a small swing band.

All I Want for Christmas Is You (Mariah Carey / Walter Afanasieff, 1994).
Instrumental arrangement. All sound is generated locally from oscillators and noise.
Three scene changes at ticks 960, 2880 and 3648. Curtain closes at 4800.
"""
from functools import lru_cache
from math import sqrt
import random
import subprocess

from common import WORK
import imageio_ffmpeg
import numpy as np
from scipy import signal
from scipy.ndimage import gaussian_filter1d
import soundfile as sf

from instrument import R, att, noise, rel, room, sound, timegrid
from noel_music import palette


TARGET = WORK / 'noel/recital.ogg'
TITLE = 'All I Want for Christmas Is You'
SECONDS = 240
# 4/4. The free introduction conducts two grid measures to one 75 bpm bar.
# At 48 seconds the triplets become a 150 bpm swing pulse.
BAR = 1.6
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
    'G G Em C C D',                                       # 0:00 celesta
    'G G G GB GB GB C C C Cm Cm Cm',                     # 0:09.6 woodwinds
    'GD B7 Em Cm GD E7 Am Am D9 D9 D7 D7',               # 0:28.8 introduction
    'G Em Am D7',                                         # 0:48 tutti entrance
    STROPHE, STROPHE, REFRAIN,                            # 0:54.4 / 1:20
    STROPHE, STROPHE, REFRAIN,                            # 1:39.2 / 2:04.8
    'B7 B7 Em Em B7 B7 Em Em C Cm GD E7 Am Am D9 D7',   # 2:24 bridge
    STROPHE, REFRAIN,                                      # 2:49.6 / 3:02.4
    'G Em Am D7 GB Em Am D7 G Em C D7 G B7 Em Cm GD E7 Am D7',  # 3:21.6
    'G',                                                   # 3:53.6 release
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
SNOW = (
    'g--b--D-x--- G--x-E--D--.',
    'A--G-G--x--G --x--E-D---.',
    'c--E--G-A--G B--A-G--E--.',
    'B--H--A-G--A --G--f-e---.',
)
ECHO = (
    'g--b-D--x--- G--x--E-D--G',
    'A--G--G--x-G ----x-E-D--.',
    'c--E-G--A--- B--A-G--E--G',
    'B--H-A--G-A- G---e---.D-x',
)
TURN = (*HOOK[:3], 'B--A-G--E--- e-----A--B-A', 'G--------D-G A--B--A--G--',
        'E--G-A--B-C- H--C--B-A--x')
LAST_VERSE = (*VERSE[:2], 'c--E-G--A--G B--A-G--E--G', 'B--H--A--G-- A--G--e--.D-')
CODA = (
    'B--A-G--E--- G--E--D--b-D', 'E---------G- A--B--A-x---',
    'B--A-G--E--- G--E--D--b-D', 'E--G-A--B--- H--C-B--A--G',
    'B--A-G--E--- G--E--D--b-D', 'E--G--A--B-H J---H-C-B--A',
    'G--A-x--G--E -x--e----.x-', 'B--A-A--G--E -x--e---.e-E',
    'D----E--G--- H-----C-----', 'B--A-G--E--- A-----x--A-B',
)
SECTIONS = (
    (34, VERSE, 'clarinet','harp'), (42, VARIATION, 'flute','violin'),
    (50, HOOK, 'cor','violin'),
    (62, SNOW, 'reed','felt'), (70, ECHO, 'clarinet','horn'),
    (78, TURN, 'violin','cor'), (90, INTERLUDE, 'horn','clarinet'),
    (106, LAST_VERSE, 'flute','harp'), (114, FINAL, 'violin','flute'),
    (126, CODA, 'cor','violin'),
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


@lru_cache(maxsize=768)
def sample(tone, key, duration, variant):
    if tone not in ('bell', 'side', 'roll', 'sleigh', 'tom'):
        return sound(tone, key, duration, variant)
    rng = np.random.default_rng(2405 + 29*key + variant)
    t = timegrid(duration)
    if tone == 'bell':
        f = 440*2**((key-69)/12)
        s = sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*d)
                for r,a,d in ((1,.85,1.6),(2,.55,1.3),(2.003,.35,1.1),
                              (2.99,.22,2.3),(4.18,.14,3.9),(5.41,.11,4.4)))
    elif tone == 'side':
        s = (noise(rng,len(t),[900,9400])*.50 + noise(rng,len(t),[170,540])*.58
             + .42*np.sin(2*np.pi*191*t))*np.exp(-t*17)
    elif tone == 'tom':
        s = np.sin(2*np.pi*(key*t + 1.9*(1-np.exp(-t*19))))*np.exp(-t*10)
    elif tone == 'sleigh':
        s = noise(rng,len(t),[3900,10500])*.16
        for f in (2480, 3210, 3820, 4600, 5400, 7280, 8860):
            s += .14*np.sin(2*np.pi*t*f*rng.uniform(.974,1.028))
        s *= np.exp(-t*11)*(1+.25*np.sin(2*np.pi*t*27))
    else:
        s = noise(rng,len(t),[2000,9800])*(t/t[-1])**2
    return (s*att(t,.004)*rel(t,.032)).astype('f')


def orchestra():
    rng = random.Random(241994)
    mix = np.zeros((R*SECONDS, 2), dtype='f')
    events = 0

    def play(bar, tone, key, length, gain, pan=0, offset=0):
        nonlocal events
        start = max(0, round((BAR*bar + offset + rng.uniform(-.005,.005))*R))
        length = max(1, round(length*24))/24
        buf = sample(tone, key, length, rng.randrange(2))[:max(0,len(mix)-start)]
        level = gain*rng.uniform(.944,1.055)
        if key >= 81 and tone not in ('tom','side'):
            level *= .84
        for ch, side in enumerate((1-pan, 1+pan)):
            mix[start:start+len(buf),ch] += level*sqrt(side*.5)*buf
        events += 1

    # The first solo passes between a music box, a low clarinet and the flutes.
    opening = ((79,83,86,90,91,90,86,83), (76,79,83,86,88,86,83,79),
               (72,76,79,83,84,83,79,76), (74,78,81,84,86,84,81,78))
    for group, keys in enumerate(opening):
        b = group*1.5
        for j, key in enumerate(keys):
            t = b+j*1.5/8
            play(t,'celesta',key,.67,.31 if j%4==0 else .228,.28-j*.074)
            if j%2==0:
                play(t,'harp',key-12,.83,.15,-.33,.019)
        play(b,'vibes',(67,64,60,62)[group],1.98,.19,.32)
        play(b,'violin',(62,59,55,57)[group],2.11,.061,.18)

    # A soloist takes a breath at each cadence; the string swell starts early.
    for b,key,dur,j in melody(0,VERSE):
        pos = b*1.5 + .05*np.sin(np.pi*b)
        play(6+pos,'clarinet' if j<2 else 'flute',key+12,dur*1.36,.359,.055)
        play(6+pos,'felt',key,dur*1.52,.156,-.22)
    for b,key,dur,j in melody(18,HOOK[:3]):
        play(b,'cor' if j < 2 else 'violin',key+12,dur*.94,.325,-.10)
        play(b,'flute' if j > 1 else 'felt',key+12,dur*.9,.18,.18,.012)
    for b,key,dur in ((24,83,.77),(24.54,81,.32),(24.77,79,.57),(25.25,76,1.02),
                      (26,75,2.91),(28,81,1.31),(28.88,83,.36),(29.14,81,.72)):
        play(b,'violin',key,dur,.33,-.16)
        play(b,'clarinet',key-12,dur,.234,.19)
        play(b,'celesta',key,dur,.11,.45)
    play(30,'violin',79,2.01,.313,-.14)
    play(30,'bell',67,2.4,.156,.33)
    for j,key in enumerate((67,69,71,74,76,78)):
        play(33.5+j/12,'clarinet',key,.123,.237,.14)
    for b in (29,33,49,77,89,105,113,125,141,145):
        play(b+.5,'roll',75,.8,.073,.41)

    for b in range(6,len(CHART)):
        bass, keys, pad = CHORD[CHART[b]]
        full = 50<=b<62 or 78<=b<90 or 114<=b<126 or b>=134
        bridge = 90<=b<106
        stripped = 62<=b<70 or 106<=b<110 or 126<=b<130
        intensity = (1.09 if b>=114 and full else 1 if full else
                     .73 if stripped else .89 if b>=42 else .78)
        if b==146:
            # The final tutti resolves on a G6/9 and decays into the room.
            for j,key in enumerate((43,50,55,59,62,67,71,76,79)):
                play(b,'cello' if j<3 else 'violin',key,2.0-j*.085,.161,.45-.105*j)
                play(b,'felt',key,2.1,.18,-.32,.016*j)
            for j,key in enumerate((55,62,67,71,74,79,83,86,91)):
                play(b,'harp',key,1.55,.205,.25,j*.060)
            play(b,'bell',79,3,.236,.07)
            play(b,'kick',60,.45,.44)
            play(b,'jingle',79,1.4,.124,.23)
            break

        # String chairs are split over the stereo stage. The opening is legato,
        # the verse is pizzicato, and the whole ensemble returns in the refrain.
        if b<30 or full or bridge or 42<=b<50 or 70<=b<78 or 110<=b<114:
            for j,key in enumerate(pad):
                level = (.079 if not full else .119)*intensity
                play(b,'cello' if j < 2 else 'violin',key,1.46,level,.57-j*.36,-.056)
            if full or bridge:
                play(b,'horn',pad[1],.74,.105,.32,-.028)
                play(b+.5,'horn',pad[2],.64,.085,.32)
        if b<30:
            play(b,'cello',bass+12,1.49,.187,.26)
            arp = (keys[0]-12, keys[1], keys[2], keys[0]+12)
            for j,key in enumerate(arp):
                play(b+j/4,'harp',key,.99,.153,-.42)
            if b in (8,11,14,17,19,21,23,25,27):
                play(b+.5,'vibes',pad[3]+12,1.04,.126,.48)
            continue

        # Contrabass walks toward the next chord. Keep the piano's rippling
        # triplets light enough to leave the moving wind line clear.
        nxt = CHORD[CHART[b+1]][0]
        walking = (bass, keys[1]-12, keys[2]-12, nxt+(1 if bass>nxt else -1))
        if b%2==0 and not full or stripped:
            walking = (bass, None, keys[2]-12, None)
        for j,key in enumerate(walking):
            if key is not None:
                play(b+j/4,'bass',key,.336,.334*intensity,-.03)
        for j in range(12):
            a = b+j/12
            if stripped:
                if j in (0,3,5,8,11):
                    play(a,'nylon',keys[(j+b)%3]+(12 if j==8 else 0),.32,.218,-.37)
            elif j%3==0:
                for k,key in enumerate(keys):
                    play(a,'felt',key,.147,.111*intensity,-.31,.006*k)
            else:
                play(a,'felt',keys[(j+b)%3]+(12 if j%3==2 else 0),.125,.091*intensity,-.31)
            if j%3==2 and not stripped:
                play(a,'pluck',pad[2],.128,.109*intensity,.46)
            if j%3!=1:
                play(a,'sleigh',60+j,.36,(.108 if j%3==0 else .057)*intensity,.43 if j%3 else -.43)
        for j in ((0,) if stripped else (0,2)):
            play(b+j/4,'kick',61,.34,.337*intensity)
        for j in (1,3):
            play(b+j/4,'brush' if stripped else 'side',61,.38,.185*intensity,.08,.009)
            play(b+j/4,'jingle',82,.55,.108*intensity,.51)
        if b in (33,41,49,57,61,69,77,85,89,97,105,113,121,125,133,141,145):
            for j,key in enumerate((169,147,123,103)):
                play(b+(8+j)/12,'tom',key,.29,.129+j*.048,.37-j*.2)
        if b in (30,34,50,58,70,78,86,90,98,114,122,134,142):
            play(b,'bell',keys[0]+12,1.87,.133,.31)
            play(b,'jingle',81,.60,.163,-.22)
        if full or bridge:
            for j in (0,5,9):
                play(b+j/12,'horn',keys[1],.292,.113,.49)
                play(b+j/12,'cor',keys[2],.235,.081,.31)
        if 70<=b<90 or 114<=b<126:
            for j,k in enumerate((pad[1],pad[2],pad[3],pad[2])):
                play(b+j/4,'pluck',k,.23,.116,.36)
        if b in (39,47,69,75,95,103,111,119,129,137):
            for j,k in enumerate((keys[0],keys[1],keys[2],keys[0]+12)):
                play(b+.5+j/12,'celesta',k+12,.38,.114,.54)

    for start, lines, voice, support in SECTIONS:
        for b,key,dur,j in melody(start,lines):
            if start==126:
                voice,support=(('clarinet','felt'),('flute','violin'),('cor','horn'),
                               ('horn','flute'),('violin','cor'))[j//2]
            vel = .399 if dur>.21 else .324
            play(b,voice,key+12,dur*.89,vel,-.076,.007)
            play(b,support,key+12 if start in (50,78,114) else key,dur*.94,.208,.146,.013)
            if start==114 or dur>=.52 or b>=138:
                play(b,'celesta',key+12,dur*.82,.123,-.36)
                play(b,'horn',key,dur*.90,.16,.23)
    for b in (36,40,44,48,52,54,58,60,66,72,74,76,80,82,84,86,94,98,104,112,116,118,122,124,132,136,144):
        ks = CHORD[CHART[b]][1]
        for j,k in enumerate((ks[0],ks[2],ks[1],ks[0])):
            play(b-.333+j/12,'harp',k+12,.30,.109,.48)
    print('Orchestra attacks',events,flush=True)
    return mix


def master(mix):
    # Two independent reverberation tails. Nothing from the final release is
    # wrapped to the opening bars, as it would be for a looping district cue.
    rng = np.random.default_rng(252494)
    centre = mix.mean(axis=1)
    eq = signal.butter(2, [36,13100], btype='band', fs=R, output='sos')
    for ch in (0,1):
        wet = signal.oaconvolve(centre,room(rng,2.34))[:len(mix)]
        mix[:,ch] = signal.sosfilt(eq,mix[:,ch] + .212*wet)
    energy = (mix.reshape(-1,R//20,2)**2).mean(axis=(1,2))**.5
    gain = (np.maximum(.52,gaussian_filter1d(energy,11)/energy.mean()))**(-.36)
    mix *= np.interp(np.arange(len(mix))/(R//20)-.5,np.arange(len(energy)),gain).astype('f')[:,None]
    mix *= .115 / np.sqrt((mix**2).mean())
    mix[:] = .84*np.tanh(mix/.84)
    mix[:441] *= np.linspace(0,1,441)[:,None]
    mix[-2*R:] *= np.linspace(1,0,2*R)[:,None]**2
    return mix


def render():
    assert len(CHART)==147 and 146*BAR<SECONDS
    with palette():
        mix = master(orchestra())
    sample.cache_clear()
    TARGET.parent.mkdir(exist_ok=True, parents=True)
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-loglevel','error','-y','-f','f32le',
                    '-ar',str(R),'-ac','2','-i','pipe:0','-metadata','title='+TITLE,
                    '-metadata','composer=Mariah Carey / Walter Afanasieff',
                    '-metadata','album=星灯雪镇 · 圣诞剧场','-codec:a','libvorbis','-q:a','5',str(TARGET)],
                   input=mix.astype('<f4',copy=False).tobytes(),check=True)
    wav,rate = sf.read(TARGET,dtype='float32',always_2d=True)
    assert rate==R and wav.shape==(SECONDS*R,2) and np.isfinite(wav).all()
    rms = np.sqrt((wav**2).mean())
    assert abs(wav).max()<.97 and .09<rms<.13
    assert abs(wav[-R//10:]).max()<.001
    print('Concert', len(wav)/rate, 'seconds, peak',float(abs(wav).max()),
          'RMS',float(rms),'bytes',TARGET.stat().st_size,flush=True)


if __name__=='__main__':
    render()
