"""Small physical / modal instrument palette. All samples are computed from scratch."""
from common import *
import numpy as np, scipy.signal as sig
R=44100
pi=math.pi
def noise(r,n,band):
 x=r.standard_normal(n,dtype=np.float32)
 sos=sig.butter(2,band,btype='bandpass',fs=R,output='sos')
 a=sig.sosfilt(sos,x).astype('f')
 return a/(a.std()+1e-6)
def att(t,seconds):return np.sin((pi/2)*np.minimum(t/seconds,1))**2
def rel(t,seconds):return att(t[::-1],seconds)
def timegrid(d):return np.arange(round(R*d),dtype=np.float32)/R
def hertz(key):return 440*2**((key-69)/12)
# Attacks, vibrato depth, and harmonic energy of sustained wind and ensemble tones.
winds={
 'flute':(.086,.0021,[1,.19,.10,.035,.023,.014],.049),
 'whistle':(.065,.0035,[1,.12,.07,.025,.019,.009],.034),
 'clarinet':(.065,.0017,[1,.09,.43,.052,.19,.023,.078,.011,.033],.022),
 'bassoon':(.074,.0018,[.86,.42,.49,.18,.12,.09,.05,.04,.014],.027),
 'reed':(.095,.0018,[1,.59,.29,.15,.075,.063,.022,.016,.012],.019),
 'violin':(.23,.0026,[1,.52,.34,.27,.18,.127,.099,.07,.045,.03,.025,.015],.015),
 'choir':(.42,.0016,[1,.6,.32,.19,.06,.01,.073,.09,.03],.015),
 'cello':(.225,.00185,[1,.58,.30,.14,.1,.06,.045,.024],.019)}
# Decay (s), inharmonicity, spectral weights, release and strike strength.
woods={
 'felt':(.98,.00031,[1,.46,.2,.17,.074,.045,.038,.022,.012,.006,.004],.48,.049),
 'harp':(.89,.00009,[1,.33,.15,.075,.07,.022,.01,.014,.006],.68,.032),
 'nylon':(.78,.000039,[1,.56,.09,.22,.123,.037,.061,.011,.025,.018],.29,.042),
 'koto':(.59,.000047,[1,.38,.26,.16,.14,.039,.025,.041,.024,.007],.34,.049),
 'pluck':(.35,.00014,[1,.61,.28,.24,.15,.11,.07,.045],.20,.083),
 'bass':(.59,.000032,[1,.66,.33,.11,.068,.032,.007,.006],.20,.076)}
metals={
 'toy':([(1,1),(.999,.17),(1.998,.12),(3.08,.042),(5.28,.11),(7.74,.055),(8.19,.032)],.61,.0023),
 'celesta':([(1,1),(1.002,.16),(2.004,.10),(3.042,.036),(5.18,.142),(9.16,.025)],.95,.004),
 'marimba':([(1,1),(1.997,.056),(4.03,.27),(9.78,.075),(13.45,.027)],.41,.0037),
 'vibes':([(1,1),(1.002,.17),(3.99,.06),(4.03,.16),(9.24,.022)],1.10,.005),
 'drops':([(1,1),(2.019,.07),(4.42,.10),(7.4,.04)],.20,.003)}
@lru_cache(72)
def sound(name,key,dur,rnd):
 r=np.random.default_rng(123451*key+41*rnd+sum(map(ord,name)))
 freq=hertz(key)*r.uniform(.9988,1.0012)
 if name in woods:
  dec,inh,amp,release,click=woods[name]
  dec*=min(1.38,(268/freq)**.33)
  t=timegrid(min(dur+release*1.8,dec*6))
  s=np.zeros(len(t),'f')
  isf=name=='felt'
  a=t*freq*2*pi
  a+=.25*(1-np.exp(-t/.023)) if name in ('pluck','nylon','koto','bass')else .026*(1-np.exp(-40*t))
  for j,A in enumerate(amp,1):
   if freq*j>9600:break
   rate=j*(1+inh*j*j)**.5
   p=a*rate
   sustain=dec/(1+.29*(j-1))
   amp=A*r.uniform(.83,1.12)*np.exp(-t/sustain)
   phase=r.uniform(0,pi*.48)
   oscillator=np.sin(p+phase)
   if isf and j<5:
    oscillator=.60*oscillator+.23*np.sin(p*1.00165+phase*.96)+.17*np.sin(p*.9982+phase*1.03)
   s+=oscillator*amp
  # A few short body modes and the felt/plectrum itself.
  for rate in ([178,281,430]if isf else[106,212,394.3]):
   s+=.063*np.exp(-t*24)*np.sin(2*pi*t*rate)
  s+=noise(r,len(t),[250,1650 if isf else 2650])*click*np.exp(-t*66)
  s*=att(t,.0055 if isf else .0033)*np.exp(-np.maximum(0,t-dur)/(.33*release))*rel(t,.043)
  s*=1.09 if isf else (.86 if name in ('bass','pluck')else 1)
 elif name in winds:
  attack,depth,amp,n=wind=winds[name]
  soft=name in ['cello','violin','choir']
  end=.32 if soft else .12
  t=timegrid(dur+end)
  s=np.zeros(len(t),'f')
  env=att(t,min(attack,dur*.54))*rel(t,end+.04)
  w=r.uniform(4.55,5.32)
  vib=att(t,.44)*np.sin(2*pi*t*w)*depth*freq/w
  chord=[-.0033,0,.0039,-.0065,.007]if soft else([-.0028,.0028]if name=='reed' else [0])
  for detune in chord:
   a=t*freq*(1+detune)*2*pi+vib
   a+=r.uniform(-.2,.2)if not soft else r.uniform(-.95,.95)
   a-=.36*att(t,.055)
   for j,v in enumerate(amp,1):
    if freq*j>6300:break
    s+=np.sin(a*j+r.uniform(-.6,.6))*v*(1+.03*np.cos(j*3*t))
  s/=len(chord)**.78
  s*=1+.052*np.sin(2*pi*w*t)+.06*np.sin(2*pi*1.63*t)
  s+=noise(r,len(t),[875,4300 if not soft else 2340])*n*(1+.8*np.exp(-t*17))
  s*=env*(.72+.2*np.sin(pi*t/t[-1]))
 elif name in metals:
  modes,dec,attack=metals[name]
  t=timegrid(min(dur+.8,dec*6))
  s=np.zeros(len(t),'f');a=2*pi*freq*t
  for j,(k,v)in enumerate(modes):
   if k*freq>12500:continue
   s+=np.sin(a*k+r.random()*.25)*v*np.exp(-t/dec*(1+(k-1)*(.71 if name=='marimba' else .36)))
  s+=.046*np.exp(-52*t)*noise(r,len(t),[470,3300])
  if name=='vibes':s*=.89+.11*np.sin(2*pi*3.8*t)
  s*=att(t,attack)*np.exp(-np.maximum(0,t-dur)*3.5)*rel(t,.066)
 elif name=='kick':
  t=timegrid(.32);s=np.sin(2*pi*(57*t+1.97*(1-np.exp(-29*t))))*np.exp(-t*12)*att(t,.003)*rel(t,.016)
 elif name in ['brush','grain','rain','shuffle','jingle','tick']:
  if name=='brush':
   t=timegrid(.30);s=noise(r,len(t),[700,8000])*.4+noise(r,len(t),[170,1350])*.67;s*=np.exp(-t*13)*att(t,.004)
  elif name=='shuffle':
   t=timegrid(dur);s=noise(r,len(t),[2700,8700])*np.sin(pi*t/t[-1])**2
  elif name=='grain':
   t=timegrid(.17);s=noise(r,len(t),[3300,9600])*.5*np.exp(-t*30)*att(t,.01)
  elif name=='jingle':
   t=timegrid(.67);s=sum(np.sin(t*2*pi*freq*r.uniform(4.4,12))*r.uniform(.15,.27) for _ in range(10))*np.exp(-t*5.4)*att(t,.012)
   s+=.14*noise(r,len(t),[2500,8300])*np.exp(-t*12)*att(t,.01)
  elif name=='tick':
   t=timegrid(.18);s=np.sin(2*pi*freq*t)*np.exp(-t*34)+.27*noise(r,len(t),[630,3300])*np.exp(-t*48)
   s*=att(t,.002)
  else:
   t=timegrid(.16);s=np.sin(2*pi*freq*(t-.002*np.exp(-t*120)))*np.exp(-t*48)*att(t,.002)
  s*=rel(t,.013)
 else:raise KeyError(name)
 s=s.astype('f')
 return s
def room(r,t60=1.9):
 # A short wood-lined space; diffuse tail loses highs more rapidly than mids.
 t=timegrid(t60*1.03)
 out=noise(r,len(t),[175,4900])*.52*np.exp(-11*t/t60)
 out+=noise(r,len(t),[115,2350])*.65*np.exp(-6.9*t/t60)
 out*=att(t,.105)
 out/=np.linalg.norm(out)
 for lag,scale in [(.022,.28),(.041,.25),(.061,.17),(.079,-.14),(.107,.11),(.134,.09)]:
  out[round(R*(lag+r.uniform(-.002,.002)))]+=scale
 return out.astype('f')
def resound(sig0,rv):
 # Circular convolution, including reverb from the end in the beginning.
 conv=sig.oaconvolve(sig0,rv)
 conv[:len(rv)-1]+=conv[len(sig0):]
 return conv[:len(sig0)]
def finish(mix,wet,idx):
 r=np.random.default_rng(786+idx)
 n=len(mix)
 mono=(mix[:,0]+mix[:,1])*.47
 for j in (0,1):
  s=mix[:,j]
  s+=wet*resound(mono,room(r,[2.5,1.85,1.64,1.29,1.48,3.2,1.83,1.97,3.9,1.84][idx]))
  # Gentle band limitation, time-compression of peaks and limiting.
  f=sig.butter(2,[45,10700],fs=R,btype='bandpass',output='sos')
  s[:]=sig.sosfilt(f,np.r_[s[-12000:],s])[12000:]
 length=n//2205*2205; frames=mix[:length].reshape(-1,2205*2)
 loud=np.sqrt((frames**2).mean(axis=1))
 from scipy.ndimage import gaussian_filter1d
 gain=(np.maximum(.50,gaussian_filter1d(loud,11,mode='wrap')/loud.mean()))**(-.43)
 gain=np.interp(np.arange(n,dtype='f')/2205-.5,np.arange(len(gain)),gain,period=len(gain))
 mix*=gain.astype('f')[:,None]
 mix*=.112/(np.sqrt((mix*mix).mean())+1e-7)
 mix[:]=.84*np.tanh(mix/.84)
 return mix
