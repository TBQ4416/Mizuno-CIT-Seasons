import {system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";
import {wallPose} from "./wall.js";

const D="minecraft:cardinal_direction",T="mzc:turn",F="mzc:drape",H="mzc:lift",G="mzc:spin",W="mzc:swing";
const seatType="mzc:wood_seat", seats=new Set(["mzc:oak_log_1","mzc:oak_log_2"]);
const dirs=["north","east","south","west"];
const delayed=new Map(), claims=new Set(), occupied=new Map(), locks=new Map();
const key=(d,p)=>[d.id,p.x,p.y,p.z].join("/");
function angle(p,r=p.getState(T)){
 return dirs.indexOf(p.getState(D))*90+(r===3?-1:r)*22.5;
}
function tell(player,s){
 try{feedback(player,s);}catch{}
}
function sound(b,name,pitch=1){
 try{b.dimension.playSound(name,b.center(),{volume:.38,pitch});}catch{}
}
function frames(b,state,list,delays){
 const d=b.dimension,at=b.location,id=b.typeId,k=key(d,at);
 if(delayed.has(k))return;
 let i=0,v=b.permutation.getState(state);
 const ticket={};
 delayed.set(k,ticket);
 function next(){
  if(delayed.get(k)!==ticket)return;
  try{
   const current=d.getBlock(at);
   if(current?.typeId===id&&current.permutation.getState(state)===v){
    v=list[i++];
    current.setPermutation(current.permutation.withState(state,v));
    if(i<list.length){system.runTimeout(next,delays[i-1]);return;}
   }
  }catch{}
  delayed.delete(k);
 }
 next();
}
import {HudElement,HudVisibility} from "@minecraft/server";
const hudRiders=new Map(), seatKey="mzc:seat_hidden_health";
function hideSeatHud(p,seat) {
 if(p.typeId!=="minecraft:player")return;
 try{
  const screen=p.onScreenDisplay;
  const owned=p.getDynamicProperty(seatKey)===true||!screen.isForcedHidden(HudElement.HorseHealth);
  if(owned){
   p.setDynamicProperty(seatKey,true);
   screen.setHudVisibility(HudVisibility.Hide,[HudElement.HorseHealth]);
  }
  hudRiders.set(seat.id,{p,owned});
 }catch{}
}
function resetRider(p) {
 try{
  if(!p.isValid||p.getDynamicProperty(seatKey)!==true)return;
  p.onScreenDisplay.setHudVisibility(HudVisibility.Reset,[HudElement.HorseHealth]);
  p.setDynamicProperty(seatKey,undefined);
 }catch{}
}
function restoreSeatHud(id) {
 const v=hudRiders.get(id);hudRiders.delete(id);
 if(v?.owned)resetRider(v.p);
}
world.afterEvents.playerSpawn.subscribe(({player})=>system.run(()=>{
 try{
  const seat=player.getComponent("minecraft:riding")?.entityRidingOn;
  if(seat?.typeId===seatType)hideSeatHud(player,seat);
  else resetRider(player);
 }catch{}
}));

function dismantle(e){
 restoreSeatHud(e.id);
 try{occupied.delete(e.id);if(e.isValid){e.getComponent("minecraft:rideable")?.ejectRiders();if(e.isValid)e.remove();}}catch{}
}
function track(e){
 if(!e?.isValid||e.typeId!==seatType)return;
 const p=e.location;
 occupied.set(e.id,{e,p:{x:Math.floor(p.x),y:Math.floor(p.y),z:Math.floor(p.z)},since:system.currentTick});
}
world.afterEvents.entityLoad.subscribe(({entity:e})=>{if(e.typeId===seatType)track(e);});
world.afterEvents.entitySpawn.subscribe(({entity:e})=>{if(e.typeId===seatType)track(e);});
function checkSeats(){
 for(const [id,{e,p,since}] of occupied){
  if(!e.isValid){restoreSeatHud(id);occupied.delete(id);continue;}
  if(system.currentTick-since<4)continue;
  try{
   const d=e.dimension;
   if(!d.isChunkLoaded(p))continue;
   const b=d.getBlock(p),a=e.location;
   if(!b||!seats.has(b.typeId)||!e.getComponent("minecraft:rideable")?.getRiders().length||
      Math.abs(a.x-p.x-.5)>.05||Math.abs(a.z-p.z-.5)>.05||Math.abs(a.y-p.y-.4)>.1){
    dismantle(e); continue;
   }
   const seated=e.getComponent("minecraft:rideable")?.getRiders()[0];
   if(seated && !hudRiders.has(id))hideSeatHud(seated,e);
   const yaw=angle(b.permutation);
   if(Math.abs(((e.getRotation().y-yaw+540)%360)-180)>.1)e.setRotation({x:0,y:yaw});
  }catch{if(!e.isValid){restoreSeatHud(id);occupied.delete(id);}}
 }
}
system.runInterval(checkSeats,4);
function mount(b,player){
 const p=b.location,d=b.dimension,k=key(d,p);
 if(claims.has(k))return;
 if(player.getComponent("minecraft:riding"))return;
 if(!b.above()?.isAir){tell(player,"§e请给座位上方留出空间。");return;}
 claims.add(k);system.run(()=>claims.delete(k));
 const point={x:p.x+.5,y:p.y+.4,z:p.z+.5};
 const existing=d.getEntities({type:seatType,location:point,maxDistance:.3});
 if(existing.some(e=>e.getComponent("minecraft:rideable")?.getRiders().length)){
  tell(player,"§e这个位置有人坐了。");return;
 }
 for(const e of existing)dismantle(e);
 const rider=d.spawnEntity(seatType,point,{initialRotation:angle(b.permutation)});
 track(rider);
 let ok=false;
 try{ok=rider.getComponent("minecraft:rideable").addRider(player);}
 finally{if(!ok)dismantle(rider);}
 if(ok)hideSeatHud(player,rider);
}
export function operate(b,player,hit={x:.5,z:.5}){
 const p=b.permutation;
 if(seats.has(b.typeId)){mount(b,player);return;}
 if(p.getState(F)!==undefined){
  // A tied curtain from an old save has a different default than a new closed one.
  const def=Number(b.typeId.slice(-1))-1,state=p.getState(F);
  const tied=state>2?state-2:(def+state)%3;
  const step=p.getState(T),{turn,roll}=step===4?wallPose(b):{turn:step,roll:0};
  // Undo yaw and then the clockwise wall tilt before choosing the tied side.
  const a=angle(p,turn)*Math.PI/180,r=roll*Math.PI/8;
  const across=(hit.x-.5)*Math.cos(a)+(hit.z-.5)*Math.sin(a);
  const localX=across*Math.cos(r)-((hit.y??.5)-.5)*Math.sin(r);
  const side=tied||(localX<=0?1:2);
  frames(b,F,[side+2,((tied?0:side)-def+3)%3],[3]);sound(b,"step.cloth",tied?.82:1.1);
 }else if(p.getState(H)!==undefined){
  const v=p.getState(H),down=v>=2,parts=[];
  for(let i=v;i!==(down?0:4);){i+=down?-1:1;parts.push(i);}
  frames(b,H,parts,[2,2,2]);sound(b,"step.cloth",down?.9:1.2);
 }else if(p.getState(G)!==undefined){
  const j=p.getState(G);
  frames(b,G,Array.from({length:16},(_,i)=>(j+i+1)%16),[1,1,1,1,1,1,1,1,1,1,2,2,2,3,4]);
  sound(b,"random.click",1.3);
 }else if(p.getState(W)!==undefined){
  b.setPermutation(p.withState(W,1-p.getState(W)));sound(b,"random.door_open",1.25);
 }
}
function relevant(b){
 return seats.has(b.typeId)||[F,H,G,W].some(s=>b.permutation.getState(s)!==undefined);
}
world.beforeEvents.playerInteractWithBlock.subscribe(e=>{
 const held=e.itemStack?.typeId;
 if(["minecraft:compass","minecraft:feather","minecraft:paper"].includes(held)&&e.player.hasTag("mzc_gallery_user"))return;
 if(e.cancel||!e.block.typeId.startsWith("mzc:")||held==="mzc:rotator"||held==="mzc:wall_rotator"||e.player.isSneaking||!relevant(e.block))return;
 const player=e.player,at=e.block.location,d=e.block.dimension,hit=e.faceLocation,was=e.block.permutation;
 e.cancel=true;
 if(e.isFirstEvent===false||locks.has(player.id))return;
 const id=player.id;
 locks.set(id,true);system.runTimeout(()=>locks.delete(id),3);
 system.run(()=>{
  try{
   if(!player.isValid||player.dimension.id!==d.id||!["creative","survival"].includes(String(player.getGameMode()).toLowerCase()))return;
   const b=d.getBlock(at);
   if(!b||b.typeId!==was.type.id||!Object.entries(was.getAllStates()).every(([k,v])=>v===b.permutation.getState(k)))return;
   if((player.location.x-at.x-.5)**2+(player.location.y-at.y-.5)**2+(player.location.z-at.z-.5)**2>64)return;
   operate(b,player,hit);
  }catch{tell(player,"§e暂时无法使用这件装饰。");}
 });
});

