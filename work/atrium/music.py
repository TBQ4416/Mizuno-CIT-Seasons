from musicbook import *
from instrument import *
import soundfile as sf, time
TRACK=D/'score/sounds/music/seasons'
TRACK.mkdir(exist_ok=True,parents=True)
AUDIO=WORK/'audio';AUDIO.mkdir(exist_ok=True)
scale=(0,2,4,5,7,9,11)
def key(x):
 a,b=divmod(x-1,7);return a*12+scale[b]
def number(c):
 if c in '123456789':return int(c)
 if c.islower():return ord(c)-ord('g')
 return 10+ord(c)-ord('A')
def notes(text):
 j=0
 while j<len(text):
  ch=text[j];k=j+1
  while k<len(text)and text[k]=='-':k+=1
  if ch!='.':yield j,number(ch),k-j
  j=k
soft={'violin','cello','choir'}
def build(idx,album='水野四季馆 · 花时漫游'):
 start=time.time()
 slug,title,m,bpm,root,groove,voices,desc=BOOK[idx]
 lead,chord,answer,low,detail=voices.split()
 c,sa,sb=SHEETS[idx]
 sec=.5*60/bpm
 rng=random.Random(2746396+idx*6404)
 r=np.random.default_rng(7522+idx*67)
 # Leave space for a four-measure intro, an eight-measure middle eight and a coda.
 base=c.split()
 changes=list(map(int,(base[0][:3]+'5'+''.join(base)+'4251')))
 count=len(changes)
 assert count==40
 # Breathe at the end of phrases, and swing very softly at the bakery.
 tempi=[1+(.018 if j in [3,7]else -.006)+(.042 if j==7 else 0)+rng.uniform(-.009,.009)for j in [n%8 for n in range(-4,36)]]
 durations=[sec*tempi[a]*(1+(-1)**j*(.167 if groove=='swing' else .033 if groove in ['field','wood']else .006)) for a in range(count)for j in range(m)]
 times=np.cumsum([0]+durations)
 N=round(R*times[-1]);mix=np.zeros((N,2),'f')
 total=0; events=[]
 def add(at,tone,pitch,units,vel,pan,human=.013,lag=0):
  nonlocal total
  if not tone or vel<=.002:return
  t=float(np.interp(at,np.arange(len(times)),times))+rng.gauss(0,human)+lag
  strength=vel*rng.uniform(.91,1.065)
  if pitch>=80:strength*=.94
  if tone in soft:strength*=1.08
  if tone in ('flute','whistle','clarinet'):strength*=.85
  pan=min(.91,max(-.91,pan+rng.uniform(-.046,.046)))
  env=sound(tone,pitch,round(max(.11,units*sec)*24)/24,rng.randrange(3))
  offset=round(t*R)%N
  n=min(len(env),N-offset)
  for k in range(2):
   w=math.sqrt(.5*(1+pan*(2*k-1)))*strength
   mix[offset:offset+n,k]+=env[:n]*w
   if n<len(env):mix[:len(env)-n,k]+=env[n:]*w
  total+=1;events.append((round(t,4),tone,pitch,round(units*sec,2),round(strength,3)))
 def tune(line,start,tone,gain,pan=0,rise=0,stretch=1.0):
  if tone not in soft and tone in winds:stretch*=.90
  if tone=='violin':gain*=.68
  for j,deg,note_len in notes(line):
   midi=root+key(deg)+rise
   if tone in ('toy','celesta'):midi+=12
   if tone=='bassoon':midi-=12
   if tone=='whistle'and root<63:midi+=0
   v=gain*(.77 if note_len==1 else 1.04 if j==0 else .92)
   add(start+j,tone,midi,max(.47,note_len*stretch-(.08 if note_len<2 else .13)),v,pan,.012,.018)
 for bi,deg in enumerate(changes):
  startbeat=bi*m
  bar=(bi-4)%8
  section=-1 if bi<4 else (bi-4)//8
  dynamic=[.72,.90,1,.77,.94,.62][section+1]
  if section==-1:dynamic*=.69+bi*.10
  if section==4:dynamic*=[1,.85,.75,.65][bar]
  if bar==7:dynamic*=.87
  tonic=root+key(deg)
  bass=tonic-24 if tonic>=64 else tonic-12
  # Close inversions with a ninth or seventh in the upper voice.
  voicing=[root+key(deg+j)for j in [0,2,4,6,8]]
  if deg in (1,4) and bi%3:voicing[3]=root+key(deg+5)
  if deg==5 and bi%2:voicing[3]=root+key(deg+7)
  if bi in (35,39):voicing[3]=root+9;voicing[4]=root+12
  def place(j,lo=52):
   a=voicing[j%5]
   while a>=lo+12:a-=12
   while a<lo:a+=12
   return a
  tr=sorted(set([place(j,53) for j in [0,1,2,3]]))
  while len(tr)<4:tr.append(tr[0]+12)
  upper=sorted(set([place(j,61)for j in [0,1,2,3,4]]))
  if len(upper)<5:upper.append(upper[0]+12)
  def play(offset,tone,midi,length,v,pan,jit=.013,delay=0):
   add(startbeat+offset,tone,midi,length,v*dynamic,pan,jit,delay)
  def roll(offset,tone,ns,length,strength,pan,arp=.025):
   for p,n in enumerate(ns):
    play(offset,tone,n,length,strength*(.82+.22*(p==len(ns)-1)),pan,.007,p*arp)
  if low=='cello':
   play(0,low,bass+12 if bass<39 else bass,m*.91,.132 if groove!='stars' else .166,-.05)
  else:
   play(0,low,bass,3.32 if m==8 else 2.68,.305 if groove!='swing'else .338,-.03)
   if bi>1 and bi<39 and (bi%2 or section in [0,1,3]):
    nextnote=voicing[2]-24 if bar!=7 else root+key(changes[bi+1])-12
    if nextnote<38:nextnote+=12
    if nextnote>54:nextnote-=12
    if groove=='swing' and bi%2==1:
     play(4,low,nextnote,1.67,.23,-.03)
     target=root+key(changes[bi+1])-12
     if target>=52:target-=12
     play(6,low,target+(2 if nextnote>target else -1),1.34,.20,0)
    else:play(4 if m==8 else 3,low,nextnote,2.25,.198,0)
  # Small identity ostinatos leave rests and change texture between sections.
  if groove=='waltz':
   play(0,'felt',tonic-12,3.0,.31,-.33)
   if bi%4!=3 and section not in [-1,2]:
    roll(2,'felt',tr[1:],1.9,.156,-.22)
    roll(4,'felt',tr[:3],1.41,.114,-.22)
   else:
    for j in (1,2,4,5):play(j,'harp',tr[(j+1)%4]+(12 if j>3 else 0),2,.17,.30)
   if section in (1,3):roll(.09,'violin',tr[1:3],5.8,.072,.28,.136)
  elif groove=='brook':
   for j,l in enumerate(([0,2,4,1,3,2],[0,2,1,3,4,1])[bi%2]):
    if j==5 and bi%4!=1 or j in [3,4] and section in [-1,4]:continue
    n=[tr[0],tr[2],upper[1],upper[2],upper[3]][l]
    play(j,'harp',n,2.38,.21 if j%3==0 else .147,-.32)
   if section in [0,3]:roll(2,'koto',tr[:2],1.7,.106,.39,.08)
   if bi%2==0:play(4.44,'drops',upper[(bar+2)%5]+12,.71,.066,.57)
  elif groove=='wave':
   for beat in [0,3]:
    play(beat,'nylon',tonic-12 if not beat else voicing[2]-12,2.7,.24,-.26)
    if beat==3 and section==-1:continue
    if bi%2!=1 or beat==3:
     roll(beat+1,'nylon',tr[1:3],2.14,.174,-.19,.036)
    else:
     for j in [1,2]:play(beat+j,'nylon',tr[j+1],2,.182,-.19)
   if section in [0,1,3]and bar<7:roll(.073,'reed',tr[:2],5.5,.058,.35,.11)
  elif groove=='swing':
   accents=[[0,3,6],[1,4,7],[0,3,5],[0,2,6]][bar%4]
   for j in accents[:2 if section==2 else 3]:
    if j>=5 and (bi%3==2 or bar==7):continue
    ns=[tr[0],tr[2],tr[3]] if j%2 else [tr[1],tr[2],upper[2]]
    roll(j,'nylon' if j!=0 else 'felt',sorted(set(ns)),1.67,.127 if j%2 else .15,-.32,.015)
   if section in [1,3]:
    play(3,'vibes',upper[1],1,.093,.39);play(7,'vibes',upper[0],2,.089,.39)
  elif groove=='wood':
   for j,l in enumerate(([0,2,-1,1,3,-1,1,-1],[2,-1,1,3,0,2,-1,-1])[bi%2]):
    if l<0:continue
    play(j,'koto',tr[l],1.83,.19 if not j else .145,-.34)
   if bi%2==0 or section==1:roll(.07,'bassoon',tr[:2],3.6,.063,.28,.092)
  elif groove=='stars':
   roll(.01,'felt',[tonic-12,tr[1],tr[3]],5.0,.197,-.30,.12)
   if bi%3!=0:play(4,'felt',upper[1],3.86,.172,-.26)
   if section in [1,2,3]:
    roll(.02,'violin',tr[1:3],7.76,.075,.27,.22)
   elif bi%2:play(6,'felt',upper[0],2.6,.15,-.25)
  elif groove=='lull':
   for j,l in enumerate([0,2,-1,1,3,-1]if bi%2 else [0,-1,2,1,2,3]):
    if l<0:continue
    play(j,'felt',tr[l],3,.208 if not j else .14,-.31)
   if bi%3==1:play(4,'celesta',upper[-2]+12,3,.091,.39)
  elif groove=='snow':
   play(0,'pluck',tr[0],2.34,.286,-.25)
   if bi!=39:roll(2,'pluck',tr[1:3],1.7,.181,-.25)
   if bi%4!=3:roll(4,'pluck',tr[1:4],1.04,.14,-.25)
   if section==1 or section==3:play(0,'flute',tr[1],5,.081,.31)
  elif groove=='air':
   roll(.08,'choir',tr[:3],m*.97,.10,-.32,.13)
   if bi%3==2 or section in (1,2):
    play(4,'vibes',upper[0],4,.137,.38)
   for j in [0,3,6]:
    if j==6 and bar in [1,3,7]:continue
    play(j,'harp',tr[j//3],3,.203,-.24)
  elif groove=='field':
   if bi%2==0:roll(0,'felt',tr[:3],4.5,.166,-.22,.056)
   else:
    play(0,'felt',tr[0],4,.23,-.22)
    play(2,'felt',tr[2],3.5,.157,-.25)
   for j,l in [(3,1),(4,2),(5,1),(6,3),(7,2)]:
    if j%2 and (bar%2 or section<0 or section>3):continue
    play(j,'nylon',tr[l],2.63,.139,.29)
   if section==3:play(0,'violin',tr[2],7.5,.097,.22)
  # Muted brushwork, wood-on-wood, tiny sleigh bells. Avoid hard transients in the quiet rooms.
  if 3<=bi<36:
   if groove in ('wood','swing','field','wave'):
    for j in range(0,m,2 if m==8 else 3):
     play(j,'grain',60,.6,.038 if groove in ['wood','swing']else .022,.35)
    if groove in ('wood','swing'):
     for j in [0,4]:play(j,'kick',60,1,.117,0)
     for j in ([2,6] if groove=='swing' else [3,6]):
      play(j,'brush'if groove=='swing'else'tick',66+(j%2)*5,.7,.036 if groove=='swing'else .111,.19)
     if bi%2==0:play(5,'shuffle',60,1.27,.012,.25)
    if groove=='field'and section in [1,3]:
     play(0,'kick',60,1,.081,0);play(4,'brush',60,1,.029,.22)
   if groove=='snow'and bi%2==0:
    play(0,'jingle',70,1,.041,.53);play(4,'jingle',66,1,.024,-.51)
  # Melodic theme, contrast, miniature solo, recapitulation with high answers.
  if section in (0,1,3):
   isB=section==1
   line=(sb if isB else sa).split()[bar]
   tone=answer if isB else lead
   if section==3 and bar<4 and groove not in ['lull','wave','snow']:tone=detail if detail!='drops'else 'koto'
   if section==3 and bar==7:line='1'+'-'*(m-2)+'.'
   tune(line,startbeat,tone,.465 if tone not in winds else .338,.11 if not isB else .245)
   if section==3 and bar in (0,2,5):
    play(m-2, 'celesta' if lead not in ['celesta','toy'] else 'harp',upper[1]+(12 if lead not in ['celesta','toy'] else 0),2,.084,-.36)
   if isB and line[-1]=='.':play(m-1,lead,upper[0]+(12 if lead in ['toy','celesta']else 0),1.35,.206,-.28)
  elif section==2:
   timbre=detail if detail not in ('drops','violin')else 'harp'
   order=([1,3,2,0],[2,1,0,2],[0,2,3,4],[3,2,1,0])[bar%4]
   for j,pulse in enumerate([0,2,3,5]if m==6 else[0,2,5,6]):
    if bar%2 and j>=2:continue
    if bar==7 and j>0:continue
    play(pulse,timbre,upper[order[j]]+(12 if timbre=='celesta'else 0),1.79 if j else 2.13,.29 if j else .34,.24)
   if bar%2:
    play(m//2,lead,upper[3]+(12 if lead in ['toy','celesta']else 0),2.79,.239,-.025)
  elif section==-1:
   if bar in [5,7]:play(m-2,'celesta'if idx in (0,5,7)else 'harp',upper[1]+(12 if idx in (0,5,7)else 0),2,.225,.31)
  else:
   if bar in [0,1,2]:play(1,lead,root+key([6,5,2][bar])+(12 if lead in ['toy','celesta']else 0),m-1,.227,.19)
   else:roll(.05,'felt',[root-12,root+4,root+12],m,.164,-.14,.102)
 # A small, deliberately quiet, synthesised soundscape in the outdoor rooms.
 if groove in ('brook','wave','field'):
  for j in (0,1):
   t=np.arange(N,dtype='f')/R
   if groove=='wave':
    motion=.45+.23*np.cos(t*2*pi*13/t[-1]+j*.32)+.19*np.cos(t*2*pi*18/t[-1]+j)
    s=noise(r,N,[130,1650])*.017*motion+noise(r,N,[800,6400])*.009*motion**2
   else:
    s=noise(r,N,[490,4750]if groove=='brook'else[210,2500])*(.0029 if groove=='brook'else .002)*(.72+.28*np.sin(t*2*pi*18/t[-1]+j))
   s*=att(t,.2)*rel(t,.2)
   mix[:,j]+=s
  if groove=='brook':
   for i in range(90):add(rng.uniform(.8,count*m-.7),'rain',rng.randint(88,102),.5,rng.uniform(.011,.041),rng.uniform(-.8,.8))
  del t,s
 mix=finish(mix,[.29,.25,.235,.17,.207,.39,.237,.257,.47,.22][idx],idx)
 save(AUDIO/(slug+'.json'),events)
 target=TRACK/(slug+'.ogg')
 import imageio_ffmpeg
 subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-f','f32le','-ar',str(R),'-ac','2','-i','pipe:0','-metadata','title='+title,'-metadata','album='+album,'-codec:a','libvorbis','-q:a','4.5',str(target)],input=mix.astype('<f4',copy=False).tobytes(),check=True,creationflags=subprocess.CREATE_NO_WINDOW)
 chk,sr=sf.read(target,dtype='float32',always_2d=True)
 assert chk.shape==mix.shape and sr==R and np.isfinite(chk).all()
 err=np.sqrt(np.mean((chk-mix)**2))
 result=dict(slug=slug,name=title,seconds=round(len(chk)/sr,3),count=total,mib=round(target.stat().st_size/1048576,3),peak=round(float(abs(chk).max()),3),rms=round(float(np.mean(chk**2)**.5),4),seam=round(float(abs(chk[0]-chk[-1]).max()),4),error=round(float(err),4))
 print(idx,round(time.time()-start,2),result,flush=True)
 save(AUDIO/(slug+'.result.json'),result)
if __name__=='__main__':
 for k in map(int,sys.argv[1:] or range(10)):build(k)
