"""Make and check local copies using the user's isolated Bedrock test server."""
from common import *
import nbtlib as nb
import threading,msvcrt,time,socket,contextlib
TITLE='水野四季馆 · 花时漫游'
VERSION=[1,0,7]
def uid(k):
 return str(uuid.uuid5(uuid.NAMESPACE_URL,'mizuno-seasons/'+k))
def manifest(title,k,kind='script',deps=None):
 mod={'type':kind,'uuid':uid(k+'/module'),'version':VERSION}
 m={'format_version':2,'header':{'name':title,'description':'花时漫游 · 四季馆','min_engine_version':[1,26,70],'version':VERSION,'uuid':uid(k)},'modules':[mod]}
 if kind=='script':
  if k=='guide' or k.startswith('temporary/'):m['modules'].insert(0,{'type':'data','uuid':uid(k+'/blocks'),'version':VERSION})
  mod.update(language='javascript',entry='scripts/main.js')
  m['dependencies']=[{'module_name':'@minecraft/server','version':'2.10.0'},{'module_name':'@minecraft/server-ui','version':'2.0.0'}]
 if deps:m.setdefault('dependencies',[]).extend(deps)
 return m
def reference(path):
 h=read(path/'manifest.json')['header']
 return {'pack_id':h['uuid'],'version':h['version']}
def unzip(src,to):
 with zipfile.ZipFile(src) as z:
  for name in z.namelist():
   if name.endswith('/'):continue
   path=(to/name).resolve()
   assert path.is_relative_to(to.resolve())and ':'not in name and '\\'not in name
   save(path,z.read(name))
def nbt(p):
 raw=p.read_bytes()
 assert struct.unpack('<II',raw[:8])==(10,len(raw)-8)
 return nb.File.parse(io.BytesIO(raw[8:]),byteorder='little')
def level(dat,src=None,surface='grass_block'):
 n=nbt(src or INPUTS/'flat.dat')
 conf=dict(LevelName=TITLE,Generator=2,SpawnX=0,SpawnY=64,SpawnZ=18,spawnradius=0,Time=4167,Difficulty=0,GameType=1,commandsEnabled=1,cheatsEnabled=1,
           hasBeenLoadedInCreative=1,randomtickspeed=0,domobspawning=0,spawnMobs=0,doinsomnia=0,dofiretick=0,tntexplodes=0,dodaylightcycle=1,doweathercycle=0,
           rainLevel=0,lightningLevel=0,MultiplayerGame=0,MultiplayerGameIntent=0,LANBroadcast=0,LANBroadcastIntent=0,showcoordinates=0,showdaysplayed=0,keepinventory=1,
           texturePacksRequired=1,mobgriefing=0,pvp=0,commandblockoutput=0,doimmediaterespawn=1,falldamage=0,RandomSeed=161227,
           prid='',sendcommandfeedback=1)
 for k,v in conf.items():
  n[k]=type(n[k])(v)
 flat=json.loads(str(n['FlatWorldLayers']))
 flat['block_layers']=[{'block_name':'minecraft:'+k,'count':v}for k,v in [('bedrock',1),('stone',120),('dirt',3),(surface,1)]]
 n['FlatWorldLayers']=nb.String(js(flat)+'\n')
 assert not any(n['experiments'].values())
 if not src:n['currentTick']=nb.Long(0)
 dst=io.BytesIO()
 n.write(dst,byteorder='little')
 save(dat,struct.pack('<II',10,len(dst.getvalue()))+dst.getvalue())
def newdir(key):
 p=BDS/'worlds'/('Seasons'+key+uuid.uuid4().hex[:8])
 p.mkdir(parents=True)
 save(WORK/(key+'.txt'),p.name)
 return p
def gallery_copy(key,title,script):
 """Check the packaged gallery before installing GameTest in a disposable copy."""
 version=read(BP/'manifest.json')['header']['version']
 name='Mizuno_Gallery_'+'.'.join(map(str,version))+'.mcworld'
 archive=ROOT/'dist'/name
 if not archive.is_file():archive=OUT/name
 if not archive.is_file():raise FileNotFoundError(f'Build {name} with python tools/gallery.py')
 world=newdir(key)
 unzip(archive,world)
 (world/'db').mkdir(exist_ok=True)
 bp=read(world/'behavior_packs/mzc/manifest.json')
 assert bp['header']['version']==version,archive
 deps=bp['dependencies']
 assert not any(d.get('module_name')=='@minecraft/server-gametest' for d in deps),archive
 server,=[d for d in deps if d.get('module_name')=='@minecraft/server']
 beta=server['version'].endswith('-beta')
 dat=world/'level.dat'
 level=nbt(dat)
 assert int(level['RandomSeed'])==23072016 and int(level['GameType'])==1
 assert str(level['LevelName'])==(world/'levelname.txt').read_text('utf8')
 flags=('gametest','experiments_ever_used','saved_with_toggled_experiments')
 enabled={k for k,v in level.get('experiments',{}).items() if v}
 assert enabled==(set(flags) if beta else set()),(archive,server,enabled)
 if not beta:
  # Stable deliveries have the experiments disabled. Enable only the three
  # Beta API flags required by the test driver in this extracted world.
  settings=level.setdefault('experiments',nb.Compound())
  for flag in flags:settings[flag]=nb.Byte(1)
  raw=io.BytesIO()
  level.write(raw,byteorder='little')
  save(dat,struct.pack('<II',10,len(raw.getvalue()))+raw.getvalue())
 temp=world/'behavior_packs/test'
 m=manifest(title,'temporary/'+key,deps=[{'module_name':'@minecraft/server-gametest','version':'1.0.0-beta'}])
 m['dependencies'][0]=server
 save(temp/'manifest.json',m)
 save(temp/'scripts/main.js',(D/script).read_bytes())
 packs=world/'world_behavior_packs.json'
 save(packs,read(packs)+[reference(temp)])
 return world
def stack(world,bp,rp):
 for k,items in [('behavior',bp),('resource',rp)]:
  refs=[]
  for name,src in items.items():
   out=world/(k+'_packs')/name
   if src and not out.exists():shutil.copytree(src,out,copy_function=os.link)
   refs.append(reference(out))
  save(world/('world_'+k+'_packs.json'),refs)
def last(name):return BDS/'worlds'/(WORK/(name+'.txt')).read_text()
def startworld(key,jsbody='',files=None,packs=False,sky=False,music=False,surface='grass_block'):
 world=newdir(key)
 (world/'db').mkdir()
 level(world/'level.dat',surface=surface)
 save(world/'levelname.txt',TITLE)
 b={};r={}
 if jsbody:
  p=world/'behavior_packs/builder'
  save(p/'manifest.json',manifest('Seasons test · '+key,'temporary/'+key))
  save(p/'scripts/main.js',jsbody)
  if files:
   for k,v in files.items():save(p/k,v)
  b['builder']=None
 if sky:
  b['guide']=D/'guide'
 if music:
  r['score']=D/'score'
 if packs:
  b['mzc']=BP;r['mzc']=RP
  if not (WORK/'mizuno/manifest.json').is_file():unzip(SOURCE,WORK/'mizuno')
  r['mizuno']=WORK/'mizuno'
 stack(world,b,r)
 return world
@contextlib.contextmanager
def lock():
 with open(BDS.parent/'bds.lock','a+') as f:
  for i in range(600):
   try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1);break
   except OSError:time.sleep(.5)
  else:raise RuntimeError('BDS already occupied')
  try:yield
  finally:msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
class Session:
 def __init__(self,world,label='build',verbose=False):
  self.world=world
  self.verbose=verbose
  self.records=WORK/'runs'/world.name/label
  self.records.mkdir(exist_ok=True,parents=True)
  self.lines=[];self.pointer=0
 def reader(self):
  with (self.records/'console.log').open('w',encoding='utf8')as f:
   for s in iter(self.proc.stdout.readline,b''):
    l=s.decode('utf-8','replace').strip()
    if l:
     self.lines.append(l);print(l,file=f,flush=True)
     if self.verbose or re.search(r'(?i)SEASONS |Server started|Pack Stack|Server stopping|error|exception|failed|invalid |fatal|out of |watchdog|unsupported',l):
      if not re.search(r'(?i)HTTP|errorMessage=\(null\)',l):print(l[:300],flush=True)
 def command(self,*lines):
  msg='\n'.join(lines)+'\n'
  with (self.records/'cmds.log').open('a',encoding='utf8') as f:f.write(msg)
  self.proc.stdin.write(msg.encode('utf-8'));self.proc.stdin.flush()
 def until(self,key,timeout=90):
  t=time.monotonic()
  while True:
   while self.pointer<len(self.lines):
    s=self.lines[self.pointer];self.pointer+=1
    if key in s:return s
    if 'SEASONS FAIL' in s:raise RuntimeError(s[:500])
   if self.proc.poll()!=None or time.monotonic()-t>timeout:raise RuntimeError('Stopped or timeout '+key+' '+str(self.lines[-4:])[:1200])
   time.sleep(.08)
 def run(self,steps):
  assert self.world.parent==BDS/'worlds' and self.world.name.startswith('Seasons')
  print(self.world.name,self.records,flush=True)
  with lock():
   assert not read(BDS/'allowlist.json')
   props=BDS/'server.properties'
   original=props.read_bytes()
   with socket.socket()as sk:sk.bind(('127.0.0.1',0));port=sk.getsockname()[1]
   body=(INPUTS/'props.txt').read_text('utf-8-sig')
   body=re.sub(r'(?m)^(server-port|server-udp-ports)=\d+',lambda m:m[1]+'='+str(port),body)
   body=re.sub(r'(?m)^level-name=.*','level-name='+self.world.name,body)
   body=body.replace('level-seed=7389','level-seed=161227').replace('max-threads=4','max-threads=3')
   body+='\nlevel-type=FLAT\ndefault-player-permission-level=member\n'
   assert all(x in body for x in ['allow-list=true','enable-lan-visibility=false','online-mode=true','enable-sentry=false','server-ip=127.0.0.1','allow-outbound-script-debugging=false','allow-inbound-script-debugging=false'])
   env=dict(os.environ,HOME=str(BDS.parent/'local'),USERPROFILE=str(BDS.parent/'local'),APPDATA=str(BDS.parent/'local/app'),LOCALAPPDATA=str(BDS.parent/'local/local'))
   try:
    save(props,body)
    self.proc=subprocess.Popen([str(BDS/'bedrock_server.exe')],cwd=BDS,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,env=env)
    th=threading.Thread(target=self.reader,daemon=True);th.start()
    try:
     self.until('Server started',100);steps(self)
    finally:
     if self.proc.poll()==None:
      try:self.command('stop');self.proc.wait(60)
      except Exception:self.proc.kill();self.proc.wait()
     th.join(4)
   finally:save(props,original)
  issues=[l for l in self.lines if re.search(r'(?i)ERROR|FATAL|exception|failed|invalid |SEASONS FAIL|unsupported|WARN\]',l) and not re.search(r' WARN\](?:$| =+| Allow list| Use allowlist)|errorMessage=\(null\)',l)]
  save(self.records/'issues.txt','\n'.join(issues))
  print('Exited',self.proc.returncode,'issues',len(issues),'generator',nbt(self.world/'level.dat')['Generator'],flush=True)
  assert self.proc.returncode==0
  return issues
def probe():
 w=startworld('pilot',"""import {system,world,BlockPermutation} from "@minecraft/server";
system.afterEvents.scriptEventReceive.subscribe(e=>{
 if(e.id!=="seasons:test")return;
 const dim=world.getDimension("overworld");
 const emit=(k)=>console.log("SEASONS "+k);
 let a=0;
 function fill(){
  try{
   if(!a){
    emit('top '+dim.getTopmostBlock({x:0,z:0}).y+' '+dim.getBlock({x:0,y:60,z:0}).typeId);
    for(let k of ['spruce_stairs','dark_oak_stairs','stone_brick_stairs','stone_brick_slab','dark_oak_slab','oak_fence','spruce_trapdoor','barrel','lantern','chain','iron_chain','oak_leaves','cherry_leaves','azalea_leaves_flowered','flowering_azalea_leaves','spruce_wall_sign','wall_sign','standing_sign','spruce_log','orange_terracotta','oak_slab','water','grass_block','sea_lantern','oak_planks','dark_oak_log','grass_path','dirt_path','mossy_stone_bricks','quartz_pillar','end_bricks','end_stone_bricks','mzc:bed_0']){
     try{let p=BlockPermutation.resolve(k.includes(':')?k:'minecraft:'+k);emit(k+' '+JSON.stringify(p.getAllStates()))}catch{emit('NO '+k)}
    }
   }
   let t=Date.now(),p=BlockPermutation.resolve("minecraft:oak_planks");
   for(let j=0;j<3500;j++){
    dim.getBlock({x:a%64,y:64+(a>>12),z:(a>>6)%64}).setPermutation(p);a++
   }
   if(a<20001){emit(a+' blocks '+(Date.now()-t)+' ms');system.run(fill);return}
   const b=dim.getBlock({x:12,y:100,z:12});b.setPermutation(BlockPermutation.resolve("mzc:bed_0",{"minecraft:cardinal_direction":"north"}));
   emit('multi '+b.typeId+' '+b.north().typeId);
   emit('DONE');
  }catch(x){emit('FAIL '+x+' '+x.stack)}
 }
 fill();
})""",packs=True)
 def go(s):
  s.command('tickingarea add 0 0 0 63 100 63 pilot true');time.sleep(3)
  s.command('scriptevent seasons:test');s.until('SEASONS DONE',25)
  s.command('tickingarea remove_all');time.sleep(1)
 Session(w).run(go)
if __name__=='__main__':probe()

