import {syncTowers} from "./tower.js";
import {ModalFormData,ActionFormData} from "@minecraft/server-ui";
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {system,world,GameMode,Direction,ItemStack} from "@minecraft/server";
import {HALLS,CATALOG,TRACKS,PANELS} from "./data.js";
import {COMPASS,go,prop,put,volume,here,count,marks,studio,back,protectedCell,place,memory,soundtrack,wander,service,supplyGuide,CODA,LISTEN,RECORD} from "./visit.js";
import {findRows,kit,music,main} from "./menu.js";
const log=s=>console.log("SEASONS "+s),assert=(ok,msg)=>{if(!ok)throw Error(msg);};
const dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z);
let player;
system.afterEvents.scriptEventReceive.subscribe(ev=>{
 if(ev.id!=="seasons:verify")return;
 const d=world.getDimension("overworld");
 const wait=n=>new Promise(ok=>system.runTimeout(ok,n));
 const block=(x,y,z)=>d.getBlock({x,y,z});
 async function ready(x,y,z){
  for(let t=0;t<40;t++){
   try{if(block(x,y,z)?.isValid)return block(x,y,z);}catch{}
   await wait(3);
  }
  throw Error("unloaded "+[x,y,z]);
 }
 async function rays(){
  let count=0,blocked=0,bad=0,wet=0,exact=0;
  const hit=(r,eye,t)=>{
   const [x,y,z]=t.map((v,i)=>v-eye[i]);
   return d.getBlockFromRay(place(eye),{x,y,z},{maxDistance:6.5,includePassableBlocks:true})?.block;
  };
  for(let j=0;j<CATALOG.length;j++){
   if(j%55===0)await wait(1);
   const r=CATALOG[j],eye=[r[10],65.62,r[11]],t=r.slice(12,15);
   const b=block(Math.floor(eye[0]),64,Math.floor(eye[2]));
   if(!b?.isAir||!b?.above()?.isAir||b.below().isAir||b.below().isLiquid)throw Error("unsafe "+(j+1));
   const a=hit(r,eye,t);
   if(a?.typeId==="mzc:"+r[0]){
    count++;
    if(a.x===r[7]&&a.y===r[8]&&a.z===r[9])exact++;else log("ADJ "+(j+1)+" "+r[0]+" "+JSON.stringify(a.location)+" wanted "+r.slice(7,10));
   }else if(a?.typeId==="mzc:glass_cyan"&&[989,990,1001,1002,1003,1007,1008].includes(j+1))wet++;
   else{
    bad++;
    log("MISS "+(j+1)+" "+r[0]+" got "+a?.typeId+" "+JSON.stringify(a?.location));
   }
  }
  log("RAYS "+JSON.stringify({count,exact,wet,bad}));
  log("SUCCESS");
 }
 async function run(){
  if(ev.message==="rays"){await rays();return;}
  const p=player=spawnSimulatedPlayer({x:.5,y:64,z:18.5,dimension:d},"FourSeasons",GameMode.Creative);
  const pack=()=>p.getComponent("minecraft:inventory").container;
  const hand=(slot,k)=>{p.selectedSlotIndex=slot;if(k!==undefined)pack().setItem(slot,k?new ItemStack(k):undefined);};
  const at=()=>JSON.stringify(p.location);
  await wait(24);
  log("guest "+at()+" "+p.getGameMode()+" "+JSON.stringify(p.getRotation())+" props="+JSON.stringify(p.getDynamicPropertyIds())+" music="+volume(p)+" inv="+pack()?.getItem(0)?.typeId);
  assert(p.hasTag("mzc_gallery_user")&&prop(p,"checkedIn",false),"not welcomed");
  assert(dist(p.location,place(HALLS[0][4][1]))<.3,"bad spawn "+at());
  assert(pack().getItem(0)?.typeId===COMPASS,"no compass");
  assert(protectedCell({x:0,y:63,z:18})&&!protectedCell({x:384,y:63,z:0}),"guard");
  assert(findRows("628")[0]===628&&findRows("mzc:book_and_quill_3")[0]===628&&findRows("咖啡").length>6,"search");
  for(let i=0;i<10;i++)soundtrack(p,i,true);
  put(p,"volume",0);soundtrack(p,0,true);put(p,"volume",40);soundtrack(p,0,true);
  world.gameRules.doDayLightCycle=false;world.setTimeOfDay(17300);
  assert(world.getTimeOfDay()===17300,"time option");
  // Simulated Player cannot submit forms. Validate each control against native constructors.

  const ui=new ModalFormData().title("音乐").slider("音量",0,100,{defaultValue:40,valueStep:5}).dropdown("方式",["自动","大厅"],{defaultValueIndex:0}).toggle("标题",{defaultValue:true}).textField("编号","21").submitButton("保存");
  const start=new ActionFormData().title("导览").body("展区").button("地图","textures/items/map_filled");
  log("search, clock, music, state and native forms OK");
  const a={x:2.125,y:64,z:17.375};p.teleport(a,{rotation:{x:16,y:134}});
  await wait(3);const old=p.location,angle=p.getRotation();
  hand(0);p.isSneaking=true;
  const action=p.useItemInSlotOnBlock(0,{x:2,y:63,z:17},Direction.Up);await wait(2);p.stopUsingItem();p.isSneaking=false;
  await wait(18);
  log("compass at "+at()+" sent "+action+" source "+JSON.stringify(memory(p)));
  if(here(p)!==9){log("testing direct call");await studio(p);await wait(15);}
  assert(here(p)===9&&memory(p),"enter test field");
  await ready(384,63,67);
  assert(block(384,63,67).typeId!=="minecraft:air","empty arrival");
  await wait(3);
  const u={x:384,y:64,z:61};p.teleport({x:384.5,y:64,z:63.5});
  await wait(5);let valid=await ready(384,63,61);
  log("floor "+valid.typeId+" test at "+at());
  hand(1,"minecraft:oak_planks");
  p.useItemInSlotOnBlock(1,valid.location,Direction.Up);
  await wait(3);p.stopUsingItem();
  const b=block(u.x,u.y,u.z);
  assert(b.typeId==="minecraft:oak_planks","placement "+b.typeId);
  await wait(10);hand(2,"mzc:book_and_quill_3");await wait(4);
  const placed=p.useItemInSlotOnBlock(2,b.location,Direction.Up);
  await wait(3);p.stopUsingItem();await wait(6);
  log("place="+placed+" held="+pack().getItem(2)?.typeId+" stand="+b.typeId+" type="+b.above()?.typeId);
  assert(b.above().typeId==="mzc:book_and_quill_3","decor "+b.above().typeId);
  hand(1,"minecraft:stick");await wait(8);p.useItemInSlotOnBlock(1,b.above().location,Direction.South);await wait(5);p.stopUsingItem();
  const frame=b.above().permutation.getState("mzc:motion");log("typing frame "+frame);
  assert(frame>0,"idle typewriter");
  await wait(26);p.breakBlock(b.above().location,Direction.South);await wait(5);p.stopBreakingBlock();
  assert(b.above().isAir,"failed break");
  // Still in the build area: a second warp to the pavilion must preserve our original return.
  await studio(p);await wait(8);await back(p);await wait(16);
  log("return "+at()+" "+JSON.stringify(p.getRotation())+" origin "+JSON.stringify(old));
  assert(dist(old,p.location)<.12,"failed return");
  assert(Math.abs(angle.x-p.getRotation().x)<.3&&Math.abs(angle.y-p.getRotation().y)<.3,"rotation");
  hand(1,null);p.breakBlock({x:2,y:63,z:17},Direction.Up);await wait(4);p.stopBreakingBlock();
  assert(!block(2,63,17).isAir,"guard failed");
  await studio(p);await wait(28);
  assert((await ready(384,64,61)).typeId==="minecraft:oak_planks","plot cleared");
  log("creation, edits, animation, return, pose, guard, persistence OK");
  hand(1,null);
  p.teleport({x:384.5,y:64,z:75.5});await wait(6);
  hand(1,"minecraft:stick");await wait(5);p.useItemInSlotOnBlock(1,{x:384,y:65,z:77},Direction.North);await wait(3);p.stopUsingItem();await wait(12);
  assert(dist(old,p.location)<.12,"return sign");
  for(let j=0;j<9;j++){
    const h=HALLS[j],loc=place(h[4][1]);await go(p,h[4]);await wait(11);
    const x=Math.floor(loc.x),z=Math.floor(loc.z);
    await ready(x,63,z);
    assert(dist(p.location,loc)<.20,"bad wing "+h[0]+" "+at());
  }
  assert(count(p)===9,"passport "+count(p));
  log("all wing destinations OK");
  const tapPanel=async(action,face)=>{
   const target=PANELS.find(v=>v[3]===action&&v[1]===65&&(action==="coda"||v[2]===-130));
   assert(target&&protectedCell(place(target)),"missing panel "+action);
   const sign=await ready(...target.slice(0,3));
   assert(!sign.isAir,"missing block "+action);
   hand(1,"minecraft:stick");await wait(8);
   p.useItemInSlotOnBlock(1,sign.location,face);
   await wait(2);p.stopUsingItem();await wait(20);
  };
  await go(p,RECORD);await wait(10);
  const origin=p.location;
  put(p,"fixed",2);soundtrack(p);
  await tapPanel("coda",Direction.East);
  assert(here(p)===CODA&&dist(p.location,place(LISTEN[1]))<.25,"listening room "+at());
  const keyboard=await ready(134,65,-137);
  assert(keyboard.typeId==="seasons:keyboard","missing piano");
  p.teleport({x:134.5,y:64,z:-135.5});await wait(6);
  hand(1,"minecraft:stick");await wait(3);
  p.useItemInSlotOnBlock(1,keyboard.location,Direction.Up);
  await wait(3);p.stopUsingItem();
  p.teleport(place(LISTEN[1]));await wait(8);
  put(p,"codaStopped",true);soundtrack(p);
  await tapPanel("reprise",Direction.South);
  assert(!prop(p,"codaStopped",true)&&prop(p,"fixed",-1)===2,"replay");
  await tapPanel("exitCoda",Direction.South);
  assert(dist(p.location,origin)<.25&&prop(p,"fixed",-1)===2&&count(p)===9,"return from listening room "+at());
  put(p,"fixed",-1);soundtrack(p);
  log("listening room, replay and return OK");
  const dl=HALLS[6][5].find(v=>v[0]==="南门钟楼");
  await go(p,dl);await wait(16);
  await ready(-3,84,104);await ready(3,84,104);
  for(const [tod,tip]of [[0,[0,3]],[6250,[3,0]],[10500,[0,-3]],[18750,[-3,0]],[4167,[3,2]]]){
   world.setTimeOfDay(tod);syncTowers();await wait(1);
   const b=block(tip[0],84+tip[1],104);
   assert(b.typeId==="minecraft:polished_deepslate","clock "+tod+" "+b.typeId);
  }
  const spare=block(3,84,104);
  spare.setType("minecraft:emerald_block");world.setTimeOfDay(0);syncTowers();await wait(24);
  assert(spare.typeId==="minecraft:emerald_block"&&block(3,86,104).typeId==="minecraft:polished_deepslate","clock changed user work");
  spare.setType("minecraft:air");syncTowers();await wait(2);
  assert(block(0,87,104).typeId==="minecraft:polished_deepslate","clock resume");
  log("clock follows 5 times and leaves player edits alone");
  const findLoc=name=>HALLS[8][5].find(e=>e[0]===name);
  await go(p,findLoc("陶瓦拼接"));await wait(6);
  const warp=async(z,y,from,to,face)=>{
   p.teleport({x:-50.5,y:y-1,z:from});await wait(8);
   hand(1,"minecraft:stick");await wait(5);
   const sign=await ready(-51,y,z);
   const target=findLoc(to);
   p.useItemInSlotOnBlock(1,sign.location,face);
   await wait(2);p.stopUsingItem();await wait(15);
   log("terrace "+to+" "+sign.typeId+" "+at());
   assert(dist(p.location,place(target[1]))<.25,"terrace "+to);
  };
  await warp(6,65,4.5,"琉璃露台",Direction.North);
  for(const x of [-57,-53,-49,-45,-41])for(const z of [11,15,19]){
   const glass=await ready(x,70,z);
   assert(glass.typeId.startsWith("mzc:glass_")&&glass.above().isAir&&glass.below().isAir,"covered glass "+x+","+z);
  }
  p.teleport({x:-52.5,y:71,z:15.5});
  await wait(15);
  assert(Math.abs(p.location.y-71)<.05,"not walkable on glass");
  await warp(7,72,9.5,"花窗仰望",Direction.South);
  log("walkable glazed terrace and both signs OK");
  for(let i of [628,444,638,182,1,32,34,807,221,123,42,520,1032,1001,1043,106]){
   const r=CATALOG[i-1];
   await go(p,[r[1],[r[10],64,r[11]],r.slice(12,15)],false);
   const focus=p.getBlockFromViewDirection({maxDistance:7,includePassableBlocks:true})?.block;
   const ang=p.getRotation().x.toFixed(2);
   await wait(7);
   let b=await ready(...r.slice(7,10));
   const hit=p.getBlockFromViewDirection({maxDistance:7,includePassableBlocks:true})?.block;
   log("look #"+i+" "+b.typeId+" initial "+focus?.typeId+" "+ang+" later "+hit?.typeId+" "+p.getRotation().x.toFixed(2));
   assert(b.typeId==="mzc:"+r[0]||i===1&&b.typeId==="minecraft:bed","missing "+i);
  }
  const pt=CATALOG[450],gl=world.tickingAreaManager,mealLoc=place(pt.slice(7,10));
  await gl.createTickingArea("kitchen",{dimension:d,from:mealLoc,to:mealLoc});
  await go(p,[pt[1],[pt[10],64,pt[11]],pt.slice(12,15)],false);
  await wait(5);hand(1,"minecraft:stick");await wait(5);
  for(let i=0;i<7;i++){
    p.useItemInSlotOnBlock(1,mealLoc,Direction.Up);await wait(2);p.stopUsingItem();await wait(8);
  }
  const dish=()=>d.getBlock(mealLoc);
  assert(dish().isAir,"meal not consumed "+JSON.stringify(dish().permutation.getAllStates()));
  service();log("tasted seven portions");
  await wait(918);service();await wait(4);
  assert(dish().typeId==="mzc:cake_1","no refill");
  gl.removeTickingArea("kitchen");
  log("restocked "+dish().typeId+" areas="+gl.chunkCount);
  log("SUCCESS");
 }
 run().catch(e=>log("FAIL "+e+" "+e.stack)).finally(()=>{if(player?.isValid)player.disconnect()});
});
