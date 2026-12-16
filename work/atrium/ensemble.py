"""Render a small orchestra. Source samples are the CC0 VSCO 2 Community Edition.
https://versilian-studios.com/vsco-community/ · Versilian Studios / Sam Gossner.
Only the separate audio rebuild step needs these files. Nothing is fetched by the game.
"""
from common import D, WORK, read, sha, math, random, lru_cache
from instrument import R, sound, room, att
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
import soundfile as sf
import numpy as np
import scipy.signal as signal
from scipy.ndimage import gaussian_filter1d

BANK = WORK / 'coda_samples'
SOURCES = read(D / 'ensemble.json')
def prepare():
    BANK.mkdir(exist_ok=True)
    def ensure(item):
        dest = BANK / item['file']
        assert dest.resolve().parent == BANK.resolve()
        if dest.is_file() and sha(dest)==item['sha256']:return
        assert item['url'].startswith('https://raw.githubusercontent.com/sgossner/VSCO-2-CE/')
        with urlopen(item['url'],timeout=50) as handle:
            raw=handle.read()
        if sha(raw)!=item['sha256']:raise ValueError(dest.name)
        dest.write_bytes(raw)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(ensure,SOURCES))

@lru_cache(62)
def sample(key):
    s, rate=sf.read(BANK / key,dtype='float32',always_2d=True)
    assert rate==R and s.shape[1]==2
    s=signal.sosfilt(signal.butter(2,32,fs=R,btype='highpass',output='sos'),s,axis=0).astype('f')
    n=R//100
    power=np.sqrt((s[:len(s)//n*n].reshape(-1,n*2)**2).mean(axis=1))
    body=np.percentile(power[:400],72)
    first=np.flatnonzero(power>body*.48)[0]
    return s/body,int(first*n)

SUSTAIN={'violin','solo_violin','viola','cello','bass','clarinet','oboe','horn','flute'}
PAN=dict(violin=-.48,solo_violin=-.15,viola=.16,cello=.48,bass=.26,clarinet=.09,
         oboe=-.12,horn=.36,flute=-.31,harp=-.58,felt=.18,celesta=.45)
LEVEL=dict(oboe=.83,flute=.89,horn=.9,clarinet=.93,bass=.91,solo_violin=.83)
def stretch(raw,pos):
    # Linear interpolation at the continuously changing bow / breath pitch.
    i=pos.astype(np.int32)
    w=(pos-i).astype('f')[:,None]
    return raw[i]*(1-w)+raw[i+1]*w

class Orchestra:
    def __init__(self,timeline):
        self.time=timeline
        self.mix=np.zeros((int((timeline[-1]+4.5)*R),2),'f')
        self.rand=random.Random(127309)
        self.score=[]
    def note(self,part,pitch,beat,duration,vel,pan=None,lead=False,legato=False):
        if vel<=.0001:return
        r=self.rand
        vel*=LEVEL.get(part,1)*r.uniform(.944,1.044)
        side=(PAN[part] if pan is None else pan)+r.uniform(-.025,.025)
        def sec(b):return float(np.interp(b*3,np.arange(len(self.time)),self.time))
        at=sec(beat)+r.gauss(0,.009 if lead else .015)
        length=sec(beat+duration)-sec(beat)
        if part in SUSTAIN:
            wav=min((s for s in SOURCES if s['key']==part),key=lambda s:abs(pitch-s['midi']))
            raw,onset=sample(wav['file'])
            attack=min(length*.35,.066 if legato else .105 if lead else .225)
            tail=min(.43, .12 if legato else .22 if lead else length*.22)
            t=np.arange(round(R*(length+tail+attack*.39)),dtype='f')/R
            begin=onset+int(R*(r.uniform(.38,.68) if legato else r.uniform(.012,.06)))
            slope=r.uniform(-.034,.026)-(.22 if wav['file']=='solo_violin60.wav' else 0)
            glide=r.uniform(.08,.18) if legato and lead else .036
            steps=(pitch-wav['midi']+slope-glide*np.exp(-t/.051))
            p=begin+np.cumsum(np.exp2(steps/12),dtype='d')
            if p[-1]+2>=len(raw):
                # Extend only the steady portion, with a crossfade across the join.
                n=min(int(R*.23),len(raw)//8)
                mid=len(raw)//2
                fade=np.linspace(0,np.pi/2,n)[:,None]
                while p[-1]+2>=len(raw):
                    a=raw[mid-n:mid]*np.cos(fade)+raw[n:2*n]*np.sin(fade)
                    raw=np.concatenate([raw[:mid-n],a.astype('f'),raw[2*n:]])
            a=stretch(raw,p)
            env=att(t,attack)*att(t[::-1],tail)
            env*=1-r.uniform(.12,.30)*np.cos(2*math.pi*(t/length*.85+.08))
            a*=env[:,None]
            at-=attack*.39
        else:
            wave=sound(part,pitch,round(length*10)/10,r.randrange(3)).copy()
            wave/=max(.12,np.sqrt(np.mean(wave[:7000]**2)))
            a=np.column_stack([wave,wave])
        a*=vel*np.sqrt(np.array([1-side,1+side]))
        start=max(0,round(at*R))
        self.mix[start:start+len(a)]+=a
        self.score.append([part,int(pitch),round(at,4),round(length,3),round(vel,4),lead])
    def render(self):
        a=self.mix
        # Left/right early reflections and a shared hall tail.
        mid=a.mean(1)
        rng=np.random.default_rng(763263)
        for side in (0,1):
            ir=room(rng,2.85)
            a[:,side]+=.28*signal.oaconvolve(mid,ir)[:len(mid)]
            a[:,side]=signal.sosfilt(signal.butter(2,[36,14100],fs=R,btype='bandpass',output='sos'),a[:,side])
        n=R//20
        lvl=np.sqrt(np.mean(a[:len(a)//n*n].reshape(-1,n*2)**2,axis=1))
        adj=(np.maximum(.6,gaussian_filter1d(lvl,14)/np.mean(lvl)))**(-.39)
        a*=np.interp(np.arange(len(a))/n-.5,np.arange(len(adj)),adj).astype('f')[:,None]
        a*=.113/np.sqrt(np.mean(a**2))
        a=.87*np.tanh(a/.87)
        a[:R//4]*=np.linspace(0,1,R//4)[:,None]
        a[-3*R:]*=np.linspace(1,0,3*R)[:,None]
        return a
