from baker import *
from roofpane import COLS
script='''import {system,world} from "@minecraft/server";
const ids=__IDS__;
const d=()=>world.getDimension("overworld");
const b=(x,y,z)=>d().getBlock({x,y,z});
const wait=n=>new Promise(resolve=>system.runTimeout(resolve,n));
system.afterEvents.scriptEventReceive.subscribe(async e=>{
 if(e.id!=="season:verify")return;
 try{
 const old=e.message==="old";
 if(old){
  for(let i=0;i<ids.length;i++){
   let y=88+i*8;
   for(let x=14;x<=18;x++)for(let z=14;z<=18;z++)b(x,y,z).setType(ids[i]);
   for(let k=0;k<4;k++)b(24,y+k,20).setType(ids[i]);
  }
 }
 await wait(85);
 const report={old,count:0,match:0,vertical:0,already:0,missing:[],after:0};
 const joined=t=>(t.permutation.getAllStates()['mzc:cap_a']??0)+(t.permutation.getAllStates()['mzc:cap_b']??0)*8;
 for(let i=0;i<ids.length;i++){
  const y=88+i*8;
  for(let x=14;x<=18;x++)for(let z=14;z<=18;z++){
   const t=b(x,y,z);report.count++;
   if(t.typeId===ids[i])report.match++;
   else if(report.missing.length<3)report.missing.push([i,t.typeId,x,z]);
   if(joined(t)>0)report.already++;
  }
  const col=[];
  for(let k=0;k<4;k++)col.push(b(24,y+k,20).permutation.getAllStates()['mzc:glass_join']);
  if(JSON.stringify(col)==="[1,3,3,2]")report.vertical++;
  if(!i){report.first=col;report.center=b(16,y,16).permutation.getAllStates()}
 }
 if(!old){
  for(let i=0;i<ids.length;i++)b(16,88+i*8,16).setType("minecraft:air");
  await wait(50);
  for(let i=0;i<ids.length;i++)b(16,88+i*8,16).setType(ids[i]);
  await wait(60);
  for(let i=0;i<ids.length;i++)for(let x=14;x<=18;x++)for(let z=14;z<=18;z++)if(joined(b(x,88+i*8,z))>0)report.after++;
 }
 console.log("SEASONS SUCCESS "+JSON.stringify(report));
 }catch(x){console.error("SEASONS FAIL "+x+" "+x.stack)}
});
'''.replace('__IDS__',js(['mzc:glass_'+c for c in COLS]))
def verify(name,w):
 def check(s):
  s.command('tickingarea add 0 0 0 47 220 47 joins true');time.sleep(2.8)
  s.command('scriptevent season:verify '+name)
  line=s.until('SEASONS SUCCESS',60)
  r=json.loads(line.split('SEASONS SUCCESS ')[1])
  save(WORK/('legacy_'+name+'.json'),r)
  s.command('tickingarea remove_all');time.sleep(1.0)
 issues=Session(w,'legacy').run(check)
 print('issues',issues[:2])
def compare():
 ensure_baseline()
 w=startworld('oldpane',script)
 stack(w,dict(builder=None,mzc=ORIG_BP),dict(mzc=ORIG_RP))
 verify('old',w)
 nw=newdir('newpane')
 shutil.copytree(w/'db',nw/'db')
 for k in ['level.dat','levelname.txt']:shutil.copy2(w/k,nw/k)
 shutil.copytree(w/'behavior_packs/builder',nw/'behavior_packs/builder')
 stack(nw,dict(builder=None,mzc=BP),dict(mzc=RP))
 verify('new',nw)
if __name__=='__main__':compare()

