"""Distribute LevelDB and the exact five-pack stack. Reopen independent copies."""
from lab import *
from deliver import archiveTree,zipfiles,checkzip
from inspectdb import assess,openCopy,get,restore,placements,V,np
from surfacecheck import materials
from guidebuild import GUIDE,SCORE
from musicbook import info
import soundfile as sf
FILE=OUT/'Mizuno_Seasons_1.0.7.mcworld'
TMP=WORK/'candidate.mcworld'
def create():
 restore()
 w=clone('edition',last('twilight'),False)
 shutil.copy2(WORK/'world_icon.jpeg',w/'world_icon.jpeg')
 # 000*.log contains actual LevelDB mutations. Only omit the debug files named LOG and LOCK.
 files=[(p,name) for p,name in archiveTree(w) if name not in ('db/LOCK','db/LOG','db/LOG.old')]
 assert all(not any(a in name for a in ['/lab.js','/builder/','.tmp','.writing','desktop.ini'])for p,name in files)
 print('archive',len(files),w.name,flush=True)
 zipfiles(files,TMP)
 assert len(files)==checkzip(TMP)
 return w
def certify(file):
 summary={}
 with zipfile.ZipFile(file)as z:
  names=set(z.namelist())
  assert {x.partition('/')[0]for x in names}=={'db','level.dat','levelname.txt','world_icon.jpeg','behavior_packs','resource_packs','world_resource_packs.json','world_behavior_packs.json'}
  assert z.read('levelname.txt').decode('utf8')==TITLE
  summary['archive']=dict(files=len(names),sha256=sha(file),length=file.stat().st_size)
  assert z.read('db/CURRENT').strip().decode() in [x[3:]for x in names if x.startswith('db/MANIFEST-')]
  assert z.read('world_icon.jpeg')[:2]==b'\xff\xd8'
  doc=lambda p:json.loads(z.read(p).decode('utf-8-sig'))
  manifests={}
  for layer,stackpack in [('behavior',['guide','mzc']),('resource',['score','mzc','mizuno'])]:
   order=doc('world_'+layer+'_packs.json');assert len(order)==len(stackpack)
   assert sorted({x.split('/')[1]for x in names if x.startswith(layer+'_packs/')})==sorted(stackpack)
   for n,id in enumerate(stackpack):
    pack=doc(layer+'_packs/'+id+'/manifest.json')
    header=pack['header']
    assert header['uuid'] not in manifests and order[n]=={'pack_id':header['uuid'],'version':header['version']}
    manifests[header['uuid']]=pack
  for h,m in manifests.items():
   for dep in m.get('dependencies',[]):
    if 'uuid'in dep:assert dep['version']==manifests[dep['uuid']]['header']['version']
    else:assert dep['module_name'] in ('@minecraft/server','@minecraft/server-ui')
  summary['packs']={h:m['header']['version']for h,m in manifests.items()}
  def verify(prefix,other):
   keys={i for i in other.namelist()if not i.endswith('/')}
   assert keys=={k.removeprefix(prefix)for k in names if k.startswith(prefix)}
   for tag in keys:
    assert z.read(prefix+tag)==other.read(tag),tag
   return len(keys)
  with zipfile.ZipFile(SOURCE)as orig:
   summary['mizuno']=verify('resource_packs/mizuno/',orig)
   summary['original_sha256']=sha(SOURCE)
   assert summary['mizuno']==3697 and summary['original_sha256']=='51a55ae79093624772b94d8897d206a277d3f2977c105d2aa73863c34ea005b2'
  with zipfile.ZipFile(OUT/'Mizuno_CIT_1.2.13.mcaddon')as a:
   for k,layer in [('bp','behavior'),('rp','resource')]:
    with zipfile.ZipFile(io.BytesIO(a.read('mizuno_cit_'+k+'.mcpack')))as other:
     summary[k]=verify(layer+'_packs/mzc/',other)
  for root,pre in [(SCORE,'resource_packs/score/'),(GUIDE,'behavior_packs/guide/')]:
   for f,k in archiveTree(root):assert z.read(pre+k)==f.read_bytes(),k
  defs=doc('resource_packs/score/sounds/sound_definitions.json')['sound_definitions']
  for j in range(6):
   key=defs['seasons.piano.'+str(j)]['sounds'][0]['name']
   signal,rate=sf.read(io.BytesIO(z.read('resource_packs/score/'+key+'.ogg')),dtype='float32')
   assert 44100==rate and len(signal)>rate and np.isfinite(signal).all() and .1<np.max(abs(signal))<1
  summary['music']=[]
  for slug,name,desc in [*info(),('coda','The End of the World','暮潮听音室')]:
   sound=defs['seasons.music.'+slug];s=sound['sounds'][0]
   assert s['stream'] and sound['category']=='music'
   raw=z.read('resource_packs/score/'+s['name']+'.ogg')
   a,r=sf.read(io.BytesIO(raw),dtype='float32')
   assert r==44100 and a.shape[1]==2 and np.isfinite(a).all() and np.max(abs(a))<.95 and np.sqrt(np.mean(a**2))>.085
   summary['music'].append(dict(name=name,seconds=round(len(a)/r,3),sha256=sha(raw)))
  assert len(set(v['sha256'] for v in summary['music']))==11
  summary['seconds']=round(sum(i['seconds'] for i in summary['music']),3)
 save(WORK/'certificate.json',summary)
 print('exact assets',summary['mizuno'],summary['rp'],summary['bp'],summary['seconds'],'seconds',summary['archive'],flush=True)
 return summary
def extractWorld(key,file):
 w=newdir(key)
 unzip(file,w)
 n=nbt(w/'level.dat')
 assert str(n['LevelName'])==TITLE and not any(n['experiments'].values())
 assert int(n['Time'])==4167 and int(n['dodaylightcycle'])==1 and int(n['GameType'])==1
 assert n['texturePacksRequired']==1 and not n['MultiplayerGame']and n['randomtickspeed']==0 and n['dofiretick']==0
 return w
def pristine(w):
 restore()
 with openCopy(w)as db:
  bad=[s for s in db.keys() if s.startswith((b'~local_player',b'player_',b'ServerPlayer'))]
  assert len(bad)==0
  for x,z in [(0,18),(384,67),(-49,11),(-49,8),(447,63),(320,-64)]:
   assert get(db,x,63,z)[0]!='minecraft:air'
  for x in [-57,-53,-49,-45,-41]:
   for z in [11,15,19]:
    assert get(db,x,70,z)[0].startswith('mzc:glass_')
  assert get(db,-87,64,53)[0]=='minecraft:jukebox'
  for x in range(132,138):assert get(db,x,65,-137)[0]=='seasons:keyboard'
  for x,y,z in [(136,64,-129),(-85,64,53)]:
   assert get(db,x,y-1,z)[0]!='minecraft:air'
   for j in (0,1):assert get(db,x,y+j,z)[0]=='minecraft:air'
 r=assess(w)
 for item in ['issues','states','no_chunk','signs','missing_ids']:assert not r[item],item
 materials()
 stats=dict(placed=int(np.count_nonzero(V)),placements=len(placements),db=r,ctm=read(WORK/'ctm_check.json'),rails=read(WORK/'rail_check.json'))
 save(WORK/'audit.json',stats);print('independent level check OK',stats['placed'],flush=True)
def openTest(w):
 def go(s):
  for n,x,z in [('hub',0,18),('lights',-49,15),('quiet',384,67)]:
   s.command('tickingarea add circle '+str(x)+' 64 '+str(z)+' 2 '+n+' true')
  time.sleep(3.0)
  for x,y,z,k in [(-49,70,15,'mzc:glass_cyan'),(-53,70,11,'mzc:glass_yellow'),(384,63,61,'minecraft:grass_block'),(0,85,24,'minecraft:gold_block')]:
   s.command('testforblock '+str(x)+' '+str(y)+' '+str(z)+' '+k)
  s.command('tickingarea remove_all');time.sleep(1.1)
 s=Session(w,'world')
 errors=s.run(go)
 assert not errors,errors[:6]
 print('testforblock',[(line.split('INFO]')[-1])[:160] for line in s.lines if 'block at' in line.lower()or 'successfully found' in line.lower()],flush=True)
 assert len([v for v in s.lines if 'successfully found the block'in v.lower()])==4
def produce():
 create()
 certify(TMP)
 w=extractWorld('release',TMP)
 pristine(w)
 openTest(w)
 os.replace(TMP,FILE)
 print('verified',FILE,flush=True)
def simulateRelease(mode):
 w=extractWorld('check'+mode,FILE)
 simulate(w);sim(w,mode)
 assert not (WORK/'runs'/w.name/'lab/issues.txt').read_text('utf8').strip()
if __name__=='__main__':
 task=sys.argv[1] if len(sys.argv)>1 else 'build'
 if task=='build':produce()
 if task in ('rays','all'):simulateRelease(task)
 if task=='cert':certify(FILE)
 if task=='open':openTest(extractWorld('open',FILE))

