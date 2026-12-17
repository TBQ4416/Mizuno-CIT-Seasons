import {world,system,BlockPermutation,ItemStack} from "@minecraft/server";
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
function unpack(e){
 const code=e.getProperty(spin),n=forms[e.getProperty(kind)],quarter=((code+1)>>2)%4;
 return BlockPermutation.resolve(n,{[A]:dirs[quarter],[T]:code%4});
}
function cut(e,b,drop){
 if(!e?.isValid)return;
 const id=forms[e.getProperty(kind)],k=key(e.dimension,at(e)),loc=e.location,d=e.dimension;
 known.delete(k);e.remove();
 if(drop&&id)d.spawnItem(new ItemStack(id,1),{x:loc.x,y:loc.y+.5,z:loc.z});
}
function blockFor(id){
 const p=BlockPermutation.resolve(id);
 return p.getState("persistent_bit")!==undefined?p.withState("persistent_bit",true):p;
}
function fill(b,p,held,creative){
 const o=b.permutation,j=forms.indexOf(b.typeId),dim=b.dimension;
 if(j<0||!leaves.has(held)||active(b)||b.isWaterlogged)return false;
 const target=blockFor(held),bag=p.getComponent("minecraft:inventory")?.container,slot=p.selectedSlotIndex;
 const stack=bag?.getItem(slot);
 if(stack?.typeId!==held)return false;
 // Never consume or recreate an item with user metadata.
 if(!creative&&!stack.isStackableWith(new ItemStack(held,1))){
  p.onScreenDisplay?.setActionBar("§e请使用普通树叶，带有自定义数据的物品已保留。");return false;
 }
 const {turn:step,roll}=wallPose(b);
 const code=(dirs.indexOf(o.getState(A))*4+(step===3?-1:step)+16)%16;
 const e=dim.spawnEntity(trim,b.bottomCenter(),{initialRotation:0});
 try{
  e.setProperty(kind,j);e.setProperty(spin,code);e.setProperty(tilt,roll);
  conceal(b,e,j,code,roll,true);
  e.setDynamicProperty("mzc:leaf",held);
  b.setPermutation(target);
  if(b.typeId!==target.type.id)throw Error("leaf placement");
  if(!creative) {if(stack.amount===1)bag.setItem(slot);else{stack.amount--;bag.setItem(slot,stack);}}
  track(e);changed.set(e,system.currentTick);
 }catch(err){
  if(e.isValid)e.remove();
  restoreWrap(b,o.withState(T,step),roll);
  throw err;
 }
 if(o.getState(T)===4)clearWrap(b);
 return true;
}
function unfill(b,e,p,creative){
 const id=e.getDynamicProperty("mzc:leaf");
 if(id!==b.typeId)return false;
 const bag=p.getComponent("minecraft:inventory")?.container;
 if(!creative&&!bag)return false;
 const orig=b.permutation,n=unpack(e);
 try{restoreWrap(b,n,e.getProperty(tilt));}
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
world.afterEvents.playerBreakBlock.subscribe(({block:b,brokenBlockPermutation:q,player:p})=>{
 if(!leaves.has(q.type.id))return;
 const e=active(b);
 if(e?.isValid)cut(e,b,String(p.getGameMode()).toLowerCase()!=="creative");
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
   if(b.typeId!==e.getDynamicProperty("mzc:leaf"))cut(e,b,b.isAir);
   else conceal(b,e,e.getProperty(kind),e.getProperty(spin),e.getProperty(tilt));
  }catch{}
 }
},5);
world.beforeEvents.playerInteractWithBlock.subscribe(e=>{
 const b=e.block,p=e.player,held=e.itemStack?.typeId;
 if(e.cancel)return;
 const put=forms.includes(b.typeId)&&leaves.has(held)&&!p.isSneaking;
 const retrieve=(!held&&p.isSneaking)||held==="minecraft:shears",rotate=held==="mzc:rotator"||held==="mzc:wall_rotator";
 if(!put&&!(leaves.has(b.typeId)&&(retrieve||rotate)&&active(b)))return;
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
   if(bag?.getItem(p.selectedSlotIndex)?.typeId!==held)return;
   if(put){
    if(fill(b,p,held,mode==="creative"))p.onScreenDisplay.setActionBar("§a已装入树叶。两把旋转杖均可用，手持剪刀取出。");
    else return;
   }else{
    const ent=active(b);
    if(!ent?.isValid)return;
    if(rotate){
      const axis=held==="mzc:wall_rotator"?tilt:spin;
      const next=(ent.getProperty(axis)+16+sign)%16;
      ent.setProperty(axis,next);
      changed.set(ent,system.currentTick);
      conceal(b,ent,ent.getProperty(kind),axis===spin?next:ent.getProperty(spin),
              axis===tilt?next:ent.getProperty(tilt),true);
      p.onScreenDisplay.setActionBar((axis===tilt?"§b壁挂":"§6水平")+"  §f"+next*22.5+"°");
    }else if(!unfill(b,ent,p,mode==="creative"))return;
   }
   dim.playSound("dig.grass",b.center(),{volume:.6,pitch:1.3});
  }catch{try{p.onScreenDisplay.setActionBar("§e请靠近并重新操作。");}catch{}}
 });
});
