import {world, system, BlockPermutation, ItemStack} from "@minecraft/server";
import {feedback} from "./feedback.js";

// The installed bed consists of the two *native* blocks. A persistent, non-solid
// entity renders the original woodwork. Normal use is never cancelled for sleep.
const trim="mzc:bed_trim", prop="mzc:bed_anchor", bed="minecraft:bed", straw="minecraft:straw_bed";
const part="minecraft:multi_block_part", cardinal="minecraft:cardinal_direction", turn="mzc:turn";
const dirs=["north","east","south","west"], dx=[0,1,0,-1],dz=[-1,0,1,0];
const tones="white orange magenta lightBlue yellow lime pink gray silver cyan purple blue brown green red black".split(" ");
const entries=new Map(),blocked=new Set();
const isBed=id=>id===bed||id===straw;
const isFrame=id=>/^mzc:bed_[0-5]$/.test(id);
const frameId=r=>"mzc:bed_"+r.form;
const key=(d,r)=>[d.id,r.x,r.y,r.z].join("/");
const bag=u=>u?.getComponent("minecraft:inventory")?.container;
const shift=(r,f,n)=>({x:r.x+dx[f]*n,y:r.y,z:r.z+dz[f]*n});
function say(p,s){try{feedback(p,s);}catch{}}
function sound(b,add){try{b.dimension.playSound(add?"use.wood":"dig.wood",b.center(),{volume:.6,pitch:add?1.12:.94});}catch{}}
function colorOf(s){
 if(s?.typeId===straw)return 16;
 if(s?.typeId!==bed)return -1;
 return tones.findIndex(t=>"item.bed."+t+".name"===s.localizationKey);
}
function direction(p){
 return p.type.id===bed?(p.getState("direction")+2)%4:dirs.indexOf(p.getState(cardinal));
}
function locate(at,p){
 const face=direction(p),isWood=isFrame(p.type.id);
 if(!Number.isInteger(face)||face<0)return;
 const second=isWood?p.getState(part):Number(!!p.getState("head_piece_bit"));
 if(second!==0&&second!==1)return;
 return {...shift(at,face,-second),face};
}
function pair(d,r){
 const end=shift(r,r.face,1);
 if(!d.isChunkLoaded(r)||!d.isChunkLoaded(end))return;
 const foot=d.getBlock(r),head=d.getBlock(end);
 return foot&&head?[foot,head]:undefined;
}
function goodFrame(b,r){
 return b.every((a,j)=>a.typeId===frameId(r)&&direction(a.permutation)===r.face&&a.permutation.getState(part)===j&&!a.isWaterlogged);
}
function goodBed(b,r){
 return b.every((a,j)=>a.typeId===(r.color===16?straw:bed)&&direction(a.permutation)===r.face&&!!a.permutation.getState("head_piece_bit")===!!j);
}
const busy=b=>b.some(a=>a.permutation.getState("occupied_bit")===true);
function owned(e){
 const text=e.getDynamicProperty(prop);
 if(!text)return;
 const r=JSON.parse(text);
 if(!Number.isInteger(r.face)||r.face<0||r.face>3||!isFrame(frameId(r))||!Number.isInteger(r.color)||r.color<0||r.color>16)return;
 return r;
}
function bind(e,r){
 const k=key(e.dimension,r);
 const h=entries.get(k);
 if(h?.e.isValid&&h.e.id!==e.id)return;
 const v={e,r,since:system.currentTick};
 entries.set(k,v);return v;
}
function find(d,r){
 const k=key(d,r),v=entries.get(k);
 if(v?.e.isValid)return v;
 entries.delete(k);
 for(const e of d.getEntities({type:trim,location:{x:r.x+.5,y:r.y,z:r.z+.5},maxDistance:.38})){
  const data=owned(e);
  if(data&&key(d,data)===k)return bind(e,data);
 }
}
function retire(v,drop){
 const {e,r}=v;
 if(!e?.isValid)return;
 const d=e.dimension,k=key(d,r);
 if(entries.get(k)?.e.id===e.id)entries.delete(k);
 bag(e)?.setItem(0);
 e.setDynamicProperty(prop,undefined);
 e.remove();
 if(drop)d.spawnItem(new ItemStack(frameId(r),1),{x:r.x+.5,y:r.y+.45,z:r.z+.5});
}
function makeTrim(foot,r,stored){
 const e=foot.dimension.spawnEntity(trim,foot.bottomCenter(),{initialRotation:0});
 try{
  e.setProperty("mzc:form",r.form);
  e.setProperty("mzc:face",r.face);
  e.setDynamicProperty(prop,JSON.stringify(r));
  if(stored)bag(e).setItem(0,stored);
  const v=bind(e,r);if(!v)throw Error("frame already exists");
  return v;
 }catch(err){if(e?.isValid)e.remove();throw err;}
}
function placeBed(b,r){
 const d=b[0].dimension,end=shift(r,r.face,1);
 const corner={x:Math.min(r.x,end.x),y:r.y,z:Math.min(r.z,end.z)};
 world.structureManager.place("mzc:bed_"+r.color+"_"+r.face,d,corner,{includeEntities:false});
 if(!goodBed(b,r)||b.some(a=>colorOf(a.getItemStack(1,true))!==r.color))throw Error("invalid native bed");
}
function placeFrame(b,r,old){
 const start=old??BlockPermutation.resolve(frameId(r),{[cardinal]:dirs[r.face],[part]:0,[turn]:0});
 b[0].setPermutation(start);
 if(!goodFrame(b,r))b[1].setPermutation(start.withState(part,1));
 if(!goodFrame(b,r))throw Error("incomplete frame");
}
function clearPair(b){
 // Do not invoke a break action. Replacement must not produce loot.
 for(const cell of b)if(!cell.isAir)cell.setType("minecraft:air");
}
function spend(p,s,creative){
 if(creative)return;
 const slot=p.selectedSlotIndex,a=bag(p),v=a.getItem(slot);
 if(!v||v.typeId!==s.typeId||v.amount!==s.amount||v.localizationKey!==s.localizationKey)throw Error("slot changed");
 if(v.amount===1)a.setItem(slot);else{v.amount--;a.setItem(slot,v);}
}
function install(b,p,s,creative){
 const d=b.dimension,r=locate(b.location,b.permutation);
 if(!r)return false;
 const cells=pair(d,r),ontoWood=isFrame(b.typeId);
 if(!cells||find(d,r))return false;
 const formId=ontoWood?b.typeId:s?.typeId;
 if(!isFrame(formId)||!(ontoWood?isBed(s?.typeId):isBed(b.typeId)))return false;
 r.form=Number(formId.slice(-1));
 const source=ontoWood?s:cells[0].getItemStack(1,true);
 r.color=colorOf(source);
 if(r.color<0){say(p,"§e暂时无法识别这张床的颜色。");return false;}
 if(ontoWood?!goodFrame(cells,r):!goodBed(cells,r)||busy(cells)){
  say(p,"§e需要完整且无人使用的床或床架。");return false;
 }
 const original=cells[0].permutation;
 const stored=ontoWood&&!creative?s.clone():undefined;
 if(stored)stored.amount=1;
 const v=makeTrim(cells[0],r,stored);
 try{
  if(ontoWood){clearPair(cells);placeBed(cells,r);}
  spend(p,s,creative);
 }catch(err){
  retire(v,false);
  if(ontoWood){clearPair(cells);placeFrame(cells,r,original);}
  throw err;
 }
 sound(cells[0],true);say(p,"§f已装好床。点击使用，潜行持剪刀点击取下床。");
 return true;
}
function detach(b,p,creative){
 const d=b.dimension,w=locate(b.location,b.permutation);
 if(!w)return false;
 const v=find(d,w);if(!v)return false;
 const {e,r}=v,cells=pair(d,r);
 if(!cells||!goodBed(cells,r))return false;
 if(busy(cells)){say(p,"§e有人正在使用这张床。");return false;}
 const stored=bag(e)?.getItem(0),actual=cells[0].getItemStack(1,true);
 const actualColor=colorOf(actual);
 if(actualColor<0||!creative&&!bag(p))return false;
 // If an external block edit replaced a bed in place, return its present color.
 const back=actualColor===r.color&&stored?stored:actual;
 r.color=actualColor;
 try{
  clearPair(cells);placeFrame(cells,r);
  if(!creative){
   const extra=bag(p).addItem(back);if(extra)d.spawnItem(extra,cells[0].center());
  }
 }catch(err){clearPair(cells);placeBed(cells,r);throw err;}
 retire(v,false);
 sound(cells[0],false);say(p,"§f已取下床，床架保留在原位。");return true;
}
function interact(ev){
 if(ev.cancel)return;
 const b=ev.block,id=b.typeId;
 if(!isFrame(id)&&!isBed(id))return;
 const p=ev.player,stack=ev.itemStack,held=stack?.typeId,sneak=p.isSneaking;
 const remove=isBed(id)&&(!held||held==="minecraft:shears")&&sneak;
 if(!remove&&(sneak||!(isFrame(id)?isBed(held):isFrame(held))))return;
 const dim=b.dimension,pos=b.location,was=b.permutation,r=locate(pos,was);
 if(!r)return;
 if(isBed(id)&&!!find(dim,r)!==remove)return;
 ev.cancel=true;
 const uid=p.id,slot=p.selectedSlotIndex;
 if(ev.isFirstEvent===false||blocked.has(uid))return;
 blocked.add(uid);system.runTimeout(()=>blocked.delete(uid),4);
 system.run(()=>{
  try{
   if(!p.isValid||p.dimension.id!==dim.id||slot!==p.selectedSlotIndex)return;
   const a=dim.getBlock(pos),pt=p.location,mode=String(p.getGameMode()).toLowerCase();
   if(!a||a.typeId!==id||direction(a.permutation)!==r.face||!["survival","creative"].includes(mode))return;
   if((pt.x-pos.x-.5)**2+(pt.y-pos.y-.5)**2+(pt.z-pos.z-.5)**2>64)return;
   const actual=bag(p)?.getItem(slot);
   if(actual?.typeId!==held||actual?.localizationKey!==stack?.localizationKey)return;
   if(remove)detach(a,p,mode==="creative");else install(a,p,actual,mode==="creative");
  }catch(err){say(p,"§e床未能调整，请确认两个位置均已加载。");console.warn("[Mizuno] bed interaction "+err);}
 });
}
world.beforeEvents.playerInteractWithBlock.subscribe(interact);
world.afterEvents.playerInteractWithBlock.subscribe(({block:b,player:p})=>{
 if(b.typeId!==straw||p.isSneaking)return;
 const r=locate(b.location,b.permutation);
 if(!r)return;
 const v=find(b.dimension,r);
 if(v&&v.r.color===16)v.used=system.currentTick;
});
world.afterEvents.entityLoad.subscribe(({entity:e})=>{
 if(e.typeId!==trim)return;
 try{const r=owned(e);if(!r||!bind(e,r))e.remove();}catch{}
});
world.afterEvents.playerBreakBlock.subscribe(({block:b,brokenBlockPermutation:old,player:p})=>{
 if(!isBed(old.type.id))return;
 const r=locate(b.location,old);if(!r)return;
 const v=find(b.dimension,r);
 if(v&&v.r.face===r.face)retire(v,String(p.getGameMode()).toLowerCase()!=="creative");
});
// Check loaded pairs only. Never infer removal from a missing neighbouring chunk.
let cursor;
system.runInterval(()=>{
 if(!entries.size){cursor=undefined;return;}
 if(!cursor)cursor=entries.entries();
 for(let i=0;i<32;i++){
  const step=cursor.next();if(step.done){cursor=undefined;break;}
  const [k,v]=step.value,{e,r,since}=v;
  if(!e?.isValid){entries.delete(k);continue;}
  if(system.currentTick-since<5)continue;
  try{
   const b=pair(e.dimension,r);if(!b)continue;
   if(!goodBed(b,r)){
    if(r.color===16&&v.used!==undefined&&system.currentTick-v.used<100&&b.every(a=>a.isAir)){
     placeFrame(b,r);retire(v,false);
    }else retire(v,true);
    continue;
   }
   if(r.color===16&&busy(b))v.used=system.currentTick;
   const pos=e.location;
   if(Math.abs(pos.x-r.x-.5)>.001||Math.abs(pos.y-r.y)>.001||Math.abs(pos.z-r.z-.5)>.001)e.teleport(b[0].bottomCenter());
  }catch{}
 }
},10);

