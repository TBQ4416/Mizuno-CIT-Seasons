import {world,system,BlockPermutation,ItemStack,GameMode} from "@minecraft/server";
import {facePlayer} from "./heading.js";
import {feedback} from "./feedback.js";
import {wallPose,clearWrap,restoreWrap} from "./wall.js";
import {forms,leaves,conceal} from "./leaf_cover.js";
const trim="mzc:leaf_trim",kind="mzc:form",spin="mzc:step",tilt="mzc:roll";
const dirs=["north","east","south","west"],A="minecraft:cardinal_direction",T="mzc:turn";
const known=new Map(),heldLocks=new Set();
function key(dim,p){return dim.id+"/"+p.x+"/"+p.y+"/"+p.z;}
function at(e){const p=e.location;return {x:Math.floor(p.x),y:Math.floor(p.y+.01),z:Math.floor(p.z)};}
function active(b){
 const k=key(b.dimension,b.location),e=known.get(k);
 if(e?.isValid)return e;
 known.delete(k);
 return b.dimension.getEntities({type:trim,location:b.bottomCenter(),maxDistance:.35})[0];
}
function track(e){
 if(!e.isValid||e.typeId!==trim)return;
 const k=key(e.dimension,at(e)),prev=known.get(k);
 if(prev?.isValid&&prev.id!==e.id){e.remove();return;}
 known.set(k,e);
}
// setProperty is observable only on the next tick. A second player can
// shear, rotate or break this exact decoration during the placement tick.
const poses=new WeakMap();
function poseOf(e){
 const pending=poses.get(e);
 if(pending?.tick===system.currentTick)return pending;
 return {form:e.getProperty(kind),step:e.getProperty(spin),roll:e.getProperty(tilt)};
}
function setPose(e,b,form,step,roll){
 e.setProperty(kind,form);e.setProperty(spin,step);e.setProperty(tilt,roll);
 poses.set(e,{tick:system.currentTick,form,step,roll});
 changed.set(e,system.currentTick);
 conceal(b,e,form,step,roll,true);
}
function unpack({form,step:code}){
 const n=forms[form],quarter=((code+1)>>2)%4;
 return BlockPermutation.resolve(n,{[A]:dirs[quarter],[T]:code%4});
}
function cut(e,b,drop){
 if(!e?.isValid)return;
 const id=forms[poseOf(e).form],k=key(e.dimension,at(e)),loc=e.location,d=e.dimension;
 known.delete(k);e.remove();
 if(drop&&id)d.spawnItem(new ItemStack(id,1),{x:loc.x,y:loc.y+.5,z:loc.z});
}
function fill(b,p,held,creative,yaw){
 // Either order produces the same persistent leaf and pose record.
 const original=b.permutation,direct=leaves.has(b.typeId),dim=b.dimension;
 const j=forms.indexOf(direct?held:b.typeId),leaf=direct?b.typeId:held;
 if(j<0||!leaves.has(leaf)||active(b)||b.isWaterlogged)return false;
 const bag=p.getComponent("minecraft:inventory")?.container,slot=p.selectedSlotIndex;
 const stack=bag?.getItem(slot);
 if(stack?.typeId!==held)return false;
 // Never consume or recreate an item with user metadata.
 if(!creative&&!stack.isStackableWith(new ItemStack(held,1))){
  feedback(p,"§e请使用普通树叶或装饰，带有自定义数据的物品已保留。");return false;
 }
 const source=direct?original:BlockPermutation.resolve(leaf);
 const target=source.getState("persistent_bit")===undefined?source:source.withState("persistent_bit",true);
 // For direct placement there is no engine-supplied placement trait. Seed
 // the nearest cardinal direction before applying the normal CIT yaw rule.
 const pose=direct?facePlayer(BlockPermutation.resolve(held,{[A]:dirs[(Math.round(yaw/90)+2)&3]}),yaw):original;
 const {turn:step,roll}=direct?{turn:pose.getState(T),roll:0}:wallPose(b);
 const code=(dirs.indexOf(pose.getState(A))*4+(step===3?-1:step)+16)%16;
 const e=dim.spawnEntity(trim,b.bottomCenter(),{initialRotation:0});
 try{
  setPose(e,b,j,code,roll);
  e.setDynamicProperty("mzc:leaf",leaf);
  if(!direct||!original.getState("persistent_bit"))b.setPermutation(target);
  if(b.typeId!==leaf)throw Error("leaf placement");
  track(e);
  if(!creative) {if(stack.amount===1)bag.setItem(slot);else{stack.amount--;bag.setItem(slot,stack);}}
 }catch(err){
  if(e.isValid)e.remove();
  if(direct)b.setPermutation(original);
  else restoreWrap(b,original.withState(T,step),roll);
  throw err;
 }
 if(!direct&&original.getState(T)===4)clearWrap(b);
 return true;
}
function unfill(b,e,p,creative){
 const id=e.getDynamicProperty("mzc:leaf");
 if(id!==b.typeId)return false;
 const bag=p.getComponent("minecraft:inventory")?.container;
 if(!creative&&!bag)return false;
 const orig=b.permutation,pose=poseOf(e);
 try{restoreWrap(b,unpack(pose),pose.roll);}
 catch(err){b.setPermutation(orig);throw err;}
 if(!creative){
  try{
   const remainder=bag.addItem(new ItemStack(id,1));
   if(remainder)b.dimension.spawnItem(remainder,b.center());
  }catch(err){b.setPermutation(orig);clearWrap(b);throw err;}
 }
 cut(e,b,false);return true;
}
world.afterEvents.entityLoad.subscribe(({entity:e})=>{if(e.typeId===trim)track(e);});
// Let the engine finish breaking the real leaf (sound, durability and
// protection checks). Only reconcile drops created by that successful break.
const breaking=new Map();
function dropsAt(b){
 return b.dimension.getEntitiesAtBlockLocation(b.location).filter(e=>e.isValid&&e.typeId==="minecraft:item");
}
world.beforeEvents.playerBreakBlock.subscribe(({block:b,player:p,cancel})=>{
 if(cancel||!leaves.has(b.typeId))return;
 const e=active(b);
 if(!e||e.getDynamicProperty("mzc:leaf")!==b.typeId)return;
 // Maintenance may run after the block disappears but before the after-event.
 changed.set(e,system.currentTick);
 const drop=world.gameRules.doTileDrops && p.getGameMode()!==GameMode.Creative;
 const k=p.id+"/"+key(b.dimension,b.location);
 const before={actor:e.id,items:drop?new Set(dropsAt(b).map(item=>item.id)):undefined};
 breaking.set(k,before);
 system.runTimeout(()=>{if(breaking.get(k)===before)breaking.delete(k);},2);
});
world.afterEvents.playerBreakBlock.subscribe(({block:b,brokenBlockPermutation:q,player:p})=>{
 const leaf=q.type.id;
 if(!leaves.has(leaf))return;
 const e=active(b);
 if(!e?.isValid||e.getDynamicProperty("mzc:leaf")!==leaf)return;
 const k=p.id+"/"+key(b.dimension,b.location),before=breaking.get(k);
 breaking.delete(k);
 if(before?.actor!==e.id)return;
 if(!before.items||!world.gameRules.doTileDrops||p.getGameMode()===GameMode.Creative){cut(e,b,false);return;}
 // Shears and Silk Touch already produce the right leaf. Bare hands and
 // Fortune can instead roll saplings, sticks and fruit, including empty rolls.
 let found=false;
 for(const item of dropsAt(b)){
  if(before.items.has(item.id))continue;
  const stack=item.getComponent("minecraft:item").itemStack,id=stack.typeId;
  if(stack.nameTag)continue;
  if(id===leaf){
   if(!found&&stack.amount===1){found=true;continue;}
  }else if(!/^minecraft:(?:stick|apple|(?:\w+_)?sapling|(?:flowering_)?azalea|mangrove_propagule)$/.test(id))continue;
  item.remove();
 }
 if(!found)b.dimension.spawnItem(new ItemStack(leaf),b.center());
 cut(e,b,true);
});
// Bound the work per tick, also for very large trees. Block replacement,
// explosion and /fill do not all issue a player break event.
let cursor;
const changed=new WeakMap();
system.runInterval(()=>{
 if(!cursor)cursor=known.entries();
 for(let i=0;i<48;i++){
  const next=cursor.next();
  if(next.done){cursor=undefined;break;}
  const [k,e]=next.value;
  try{
   if(!e.isValid){known.delete(k);continue;}
   // Entity properties become visible on the following tick.
   if(changed.get(e)===system.currentTick)continue;
   const point=at(e);
   if(!e.dimension.isChunkLoaded(point))continue;
   const b=e.dimension.getBlock(point);
   if(!b)continue;
   if(b.typeId!==e.getDynamicProperty("mzc:leaf"))cut(e,b,b.isAir&&world.gameRules.doTileDrops);
   else conceal(b,e,e.getProperty(kind),e.getProperty(spin),e.getProperty(tilt));
  }catch{}
 }
},5);
world.beforeEvents.playerInteractWithBlock.subscribe(e=>{
 const b=e.block,p=e.player,held=e.itemStack?.typeId;
 if(e.cancel)return;
 const direct=leaves.has(b.typeId)&&forms.includes(held);
 const put=!p.isSneaking&&(direct||forms.includes(b.typeId)&&leaves.has(held));
 const retrieve=(!held&&p.isSneaking)||held==="minecraft:shears",rotate=held==="mzc:rotator"||held==="mzc:wall_rotator";
 if(!put&&!(leaves.has(b.typeId)&&(retrieve||rotate)&&active(b)))return;
 const slot=p.selectedSlotIndex,yaw=direct?p.getRotation().y:0;
 const was=b.permutation,loc=b.location,dim=b.dimension,sign=p.isSneaking?-1:1;
 e.cancel=true;
 if(e.isFirstEvent===false||heldLocks.has(p.id))return;
 const uid=p.id;heldLocks.add(uid);system.runTimeout(()=>heldLocks.delete(uid),3);
 system.run(()=>{
  try{
   if(!p.isValid||p.dimension.id!==dim.id)return;
   const b=dim.getBlock(loc),mode=String(p.getGameMode()).toLowerCase(),point=p.location;
   if(!b||b.typeId!==was.type.id||!["creative","survival"].includes(mode))return;
   if((point.x-loc.x)**2+(point.y-loc.y)**2+(point.z-loc.z)**2>81)return;
   const bag=p.getComponent("minecraft:inventory")?.container;
   if(slot!==p.selectedSlotIndex||bag?.getItem(slot)?.typeId!==held)return;
   if(put){
    if(!fill(b,p,held,mode==="creative",yaw))return;
    feedback(p,"§a已组合树叶和装饰。两把旋转杖均可用，手持剪刀取出树叶。");
   }else{
    const ent=active(b);
    if(!ent?.isValid)return;
    if(rotate){
      const axis=held==="mzc:wall_rotator"?tilt:spin;
      const {form,step,roll}=poseOf(ent);
      const next=((axis===spin?step:roll)+16+sign)%16;
      setPose(ent,b,form,axis===spin?next:step,axis===tilt?next:roll);
      feedback(p,(axis===tilt?"§b壁挂":"§6水平")+"  §f"+next*22.5+"°");
    }else if(!unfill(b,ent,p,mode==="creative"))return;
   }
   dim.playSound("dig.grass",b.center(),{volume:.6,pitch:1.3});
  }catch{try{feedback(p,"§e请靠近并重新操作。");}catch{}}
 });
});
