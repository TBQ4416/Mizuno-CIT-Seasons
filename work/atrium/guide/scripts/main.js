import {world,system} from "@minecraft/server";
import {CATALOG,EXTRA,PANELS,HALLS} from "./data.js";
import {COMPASS,TOWN,volume,prop,put,tell,tip,here,wander,leaving,supplyGuide,go,studio,back,protectedCell,service,listen,exitCoda,reprise} from "./visit.js";
import {invoke,main,music,kit,search,idFor,closePlayer} from "./menu.js";

const panels=new Map(PANELS.map(([x,y,z,id])=>[[x,y,z].join("/"),id]));
const pending=new Map(), pointed=new Map(), denied=new Map();
const key=({x,y,z})=>[x,y,z].join("/");
const identify=b=>b.typeId.startsWith("mzc:")?(idFor.get(b.typeId.slice(4))||EXTRA[b.typeId.slice(4)]||0):0;
async function arrive(p,first){
 if(!p?.isValid)return;
 if(!p.hasTag("mzc_gallery_user"))p.addTag("mzc_gallery_user");
 supplyGuide(p);
 if(first&&!prop(p,"checkedIn",false)){
  if(!await go(p,HALLS[0][4]))return;
  put(p,"checkedIn",true);
  tell(p,"§e欢迎来到花时中庭。§r 空手点击装饰可以互动，手持指南针点方块打开导览。");
  tell(p,"§a想试摆？§r 潜行用指南针点方块，前往自由建造区。再做一次即可返回原处。");
 }else wander(p);
}
world.afterEvents.playerSpawn.subscribe(({player,initialSpawn})=>{
 system.runTimeout(async()=>{try{await arrive(player,initialSpawn);}catch(e){console.warn("[Seasons welcome] "+String(e));}},8);
});
world.afterEvents.playerLeave.subscribe(({playerId})=>{
 pending.delete(playerId);pointed.delete(playerId);denied.delete(playerId);leaving(playerId);closePlayer(playerId);
});
world.beforeEvents.playerInteractWithBlock.subscribe(e=>{
 const p=e.player,b=e.block;
 if(b.dimension.id!==TOWN)return;
 const compass=e.itemStack?.typeId===COMPASS;
 if(!compass&&b.typeId==="seasons:keyboard"){
  e.cancel=true;
  if(e.isFirstEvent===false)return;
  const octave=b.location.x-132;
  if(octave<0||octave>5)return;
  const at=e.faceLocation, x=Math.min(6.999,Math.max(0,at.x*7)), edge=Math.round(x);
  const black=at.z<=.67&&Math.abs(x-edge)<.31&&[1,2,4,5,6].includes(edge);
  const step=[0,2,4,5,7,9,11][black?edge:Math.floor(x)]-(black?1:0);
  system.run(()=>{
   if(p.isValid&&volume(p)>0)p.playSound("seasons.piano."+octave,{volume:volume(p)/100,pitch:2**((step-5)/12)});
  });
  return;
 }
 const action=panels.get(key(b.location));
 if(!compass&&!action){
  // Give the decoration's own action bar (e.g. a paused time) priority.
  const num=identify(b);
  if(num)pointed.set(p.id,[num,system.currentTick+4]);
  return;
 }
 e.cancel=true;
 if(e.isFirstEvent===false||system.currentTick-(pending.get(p.id)??-100)<7)return;
 const focus=identify(b),quick=p.isSneaking&&compass;
 pending.set(p.id,system.currentTick);
 system.run(()=>{
  if(!p.isValid)return;
  if(quick){if(here(p)===9)back(p);else studio(p);return;}
  if(action==="back"){back(p);return;}
  if(action==="studio"){studio(p);return;}
  if(action==="coda"){listen(p);return;}
  if(action==="exitCoda"){exitCoda(p);return;}
  if(action==="reprise"){reprise(p);return;}
  if(action==="roof"||action==="below"){
   const title=action==="roof"?"琉璃露台":"花窗仰望";
   const dest=HALLS[8][5].find(entry=>entry[0]===title);
   if(dest)go(p,dest);
   return;
  }
  if(action==="kit")invoke(p,kit);
  else if(action==="search")invoke(p,search);
  else if(action==="music")invoke(p,music);
  else invoke(p,u=>main(u,focus));
 });
});
world.beforeEvents.playerBreakBlock.subscribe(e=>{
 if(e.block.dimension.id!==TOWN||!protectedCell(e.block.location))return;
 const p=e.player;
 if(!prop(p,"guard",true))return;
 e.cancel=true;
 if(system.currentTick-(denied.get(p.id)??-100)<35)return;
 denied.set(p.id,system.currentTick);
 system.run(()=>tip(p,"§6已防止误拆 §f· 可在参观设置关闭，或潜行使用指南针去自由建造区"));
});
function caption(p){
 if(!prop(p,"hints",true)||p.dimension.id!==TOWN)return;
 const b=p.getBlockFromViewDirection({maxDistance:6,includePassableBlocks:true})?.block;
 if(!b)return;
 const i=identify(b),last=pointed.get(p.id);
 if(!i||last&&last[0]===i&&system.currentTick-last[1]<54||system.currentTick-(pending.get(p.id)??-100)<45)return;
 const r=CATALOG[i-1];
 // Construction glazing and balustrades shouldn't label every street. They
 // still have a full card via the compass, and captions in the sample rooms.
 if(i>=1009&&!r[16]&&here(p)<8)return;
 pointed.set(p.id,[i,system.currentTick]);
 tip(p,"§f"+r[1]+"   §7#"+i+(r[16]?"   §e"+r[16]:""));
}
system.runInterval(()=>{
 for(const p of world.getAllPlayers()){
  if(!p.isValid||!p.hasTag("mzc_gallery_user"))continue;
  try{wander(p);caption(p);}catch{}
 }
},10);
// Only the original meal positions are serviced. Player builds are never scanned or reset.
system.runInterval(service,100);
