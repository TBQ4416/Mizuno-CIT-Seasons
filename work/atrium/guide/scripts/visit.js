import {world, system, BlockPermutation, ItemStack} from "@minecraft/server";
import {dialCell} from "./tower.js";
import {HALLS, TRACKS, MEALS, COLUMNS} from "./data.js";

export const TOWN="minecraft:overworld";
export const COMPASS="minecraft:compass";
export const prop=(p,key,fallback)=>p.getDynamicProperty("seasons:"+key)??fallback;
export const put=(p,key,value)=>p.setDynamicProperty("seasons:"+key,value);
export function tip(p,text){try{p.onScreenDisplay.setActionBar(text);}catch{}}
export function tell(p,text){try{p.sendMessage("§6四季馆 §r· "+text);}catch{}}
export const place=([x,y,z])=>({x,y,z});
// A listening room outside the nine-stamp route and the public playlist.
export const CODA=10;
export const CODA_TRACK=["coda","The End of the World","交响器乐版"];
/** @type {[string,number[],number[]]} */
export const LISTEN=["暮潮听音室",[136.5,64,-128.5],[136.5,67,-142.5]];
export const RECORD=["羊毛合奏厅",[-84.5,64,53.5],[-86.5,65.4,53.5]];
export function district(x,z,y=64){
 if(x>=117&&x<156&&z>=-155&&z< -116&&y>=61&&y<83)return CODA;
 if(x>=288&&x<480&&z>=-96&&z<106)return 9;
 if(Math.abs(x-.5)>105||Math.abs(z-.5)>105)return 0;
 return [[1,2,3],[8,0,4],[7,6,5]][z<-31.5?0:z>=32.5?2:1][x<-31.5?0:x>=32.5?2:1];
}
export function here(p){const {x,y,z}=p.location;return district(x,z,y);}
export const volume=p=>Number(prop(p,"volume",55));
export const fixed=p=>Number(prop(p,"fixed",-1));
export const marks=p=>Number(prop(p,"stamp",0));
export const count=p=>HALLS.slice(0,9).filter((_,i)=>marks(p)&(1<<i)).length;
export function remember(p,id){
 const ids=recent(p).filter(i=>i!==id);
 put(p,"recent",JSON.stringify([id,...ids].slice(0,12)));
}
export function recent(p){try{return JSON.parse(prop(p,"recent","[]"));}catch{return [];}}
export function give(p,items){
 const c=p.getComponent("minecraft:inventory")?.container;
 if(!c)return false;
 let added=0,miss=0;
 for(let spec of items){
  const [type,amount]=Array.isArray(spec)?spec:[spec,1];
  try{
   const item=new ItemStack(type.includes(":")?type:"minecraft:"+type,amount);
   if(type===COMPASS){
    item.nameTag="§r§6四季馆导览 §7· 对方块使用";
    item.setLore(["§r在展馆潜行使用，前往筑梦庭院","§r在庭院潜行使用，返回参观处"]);
   }
   if(c.addItem(item))miss++;else added++;
  }catch{miss++;}
 }
 if(miss)tell(p,"§7已放入 "+added+" 项。有 "+miss+" 项未能放入，留出空位后可以重新领取。");
 else tip(p,"§a已放入背包 §f· "+added+" 项");
 return !miss;
}
export function supplyGuide(p){
 const c=p.getComponent("minecraft:inventory")?.container;
 if(!c)return false;
 for(let k=0;k<c.size;k++)if(c.getItem(k)?.typeId===COMPASS)return true;
 return give(p,[COMPASS]);
}
const state=new Map();
function runtime(p){
 if(!state.has(p.id))state.set(p.id,{hall:-1,tryHall:-1,ticks:0,song:"",from:-1,last:0});
 return state.get(p.id);
}
function selection(p,n){
 return n===CODA?CODA_TRACK:TRACKS[fixed(p)<0?n:fixed(p)];
}
export function soundtrack(p,n=here(p),immediate=false){
 const data=runtime(p), vol=volume(p), track=selection(p,n)[0];
 const silent=vol<=0||n===CODA&&prop(p,"codaStopped",false);
 const key=silent?"silent":track+":"+vol;
 if(data.song===key&&!immediate)return;
 try{
  if(silent||immediate&&n===CODA)p.stopMusic();
  if(!silent)p.playMusic("seasons.music."+track,{loop:true,volume:vol/100,fade:1.35});
  data.song=key;
 }catch(error){
  if(data.warned)return;
  data.warned=true;console.warn("[Seasons] "+error);tell(p,"§7音乐未启动，可从导览里的音乐页重新播放。");
 }
}
export function reprise(p){
 if(here(p)!==CODA)return;
 put(p,"codaStopped",false);
 soundtrack(p,CODA,true);
 tip(p,volume(p)?"§e《"+CODA_TRACK[1]+"》  §f从头播放":"§7当前已静音，可用指南针打开音乐设置。");
}
export function title(p,n){
 const art=n===CODA?[LISTEN[0],"§b",CODA_TRACK[2]]:HALLS[n],song=selection(p,n)[1];
 if(!prop(p,"headings",true))return;
 try{p.onScreenDisplay.setTitle(art[1]+art[0],{subtitle:volume(p)>0?"§f《"+song+"》":"§f"+art[2],fadeInDuration:8,stayDuration:28,fadeOutDuration:13});}catch{}
}
export function enter(p,n,announce=true){
 const a=runtime(p);
 if(n!==CODA&&prop(p,"codaStopped",false))put(p,"codaStopped",false);
 a.hall=n;a.tryHall=n;a.ticks=0;
 if(n<9&&!(marks(p)&(1<<n))){
  put(p,"stamp",marks(p)|(1<<n));
  if(count(p)===9){tell(p,"§6九枚印章都集齐了！导览里的旅程页可以领取一枚纪念星。");}
 }
 if(announce)title(p,n);
 soundtrack(p,n);
}
export function wander(p){
 const a=runtime(p);
 if(p.dimension.id!==TOWN){
  if(a.song!=="away"){p.stopMusic();a.song="away";a.hall=-1;}
  return;
 }
 const n=here(p);
 if(a.hall<0){enter(p,n,false);return;}
 if(n===a.hall){a.tryHall=n;a.ticks=0;return;}
 if(n===CODA||a.hall===CODA){enter(p,n);return;}
 if(n!==a.tryHall){a.tryHall=n;a.ticks=1;return;}
 if(++a.ticks>=4)enter(p,n);
}
export function leaving(id){state.delete(id);}
export function memory(p,key="origin"){
 try{
  const v=JSON.parse(prop(p,key,"null"));
  if(Array.isArray(v)&&v.length===5&&v.every(Number.isFinite)&&Math.abs(v[0])<170&&Math.abs(v[2])<170&&v[1]>=-63&&v[1]<320)return v;
 }catch{}
 return undefined;
}
function depart(p){
 try{if(p.getComponent("minecraft:riding")){tell(p,"请先潜行离座，再使用传送。");return false;}}catch{}
 if(p.isSleeping){tell(p,"请先起床，再使用传送。");return false;}
 return true;
}
let trip=0;
async function prepare(d,x,y,z){
 const m=world.tickingAreaManager;
 const loc={x:Math.floor(x),y:Math.max(-64,Math.min(319,Math.floor(y))),z:Math.floor(z)};
 if(d.isChunkLoaded(loc))return;
 const id="seasons.trip."+(++trip);
 const opts={dimension:d,from:{x:loc.x-5,y:64,z:loc.z-5},to:{x:loc.x+5,y:64,z:loc.z+5}};
 if(!m.hasCapacity(opts))throw Error("travel queue full");
 try{await m.createTickingArea(id,opts);}
 finally{system.runTimeout(()=>{try{if(m.hasTickingArea(id))m.removeTickingArea(id);}catch{}},160);}
 if(!d.isChunkLoaded(loc))throw Error("unloaded destination");
}
function clearAt(d,x,y,z){
 return [0,1].every(t=>d.getBlock({x:Math.floor(x),y:Math.floor(y)+t,z:Math.floor(z)})?.isAir);
}
export async function go(p,dest,announce=true,rotation=null,spaceKey="space"){
 if(!p.isValid||!depart(p))return false;
 const a=runtime(p);
 if(a.moving)return false;
 a.moving=true;
 let [name,arrive,look]=dest;
 const d=world.getDimension("overworld");
 try{
  let [x,y,z]=arrive;
  await prepare(d,x,y,z);
  if(!p.isValid)return false;
  const now=occupancy(d,x,y,z),then=rotation?prop(p,spaceKey,""):"";
  if(!clearAt(d,x,y,z)&&!(rotation&&now===then)){
   let nearby=null;
   for(let r=1;r<=4&&!nearby;r++)for(const [i,j]of [[1,0],[0,-1],[-1,0],[0,1],[1,-1],[-1,1],[1,1],[-1,-1]]){
    const u=Math.floor(x)+i*r,w=Math.floor(z)+j*r,v=Math.floor(y);
    const floor=d.getBlock({x:u,y:v-1,z:w});
    if(floor&&!floor.isAir&&!floor.isLiquid&&clearAt(d,u,v,w)){nearby=[u+.5,v,w+.5];break;}
   }
   if(!nearby){tell(p,"原来的位置被挡住了，请从导览选择其他落点。");return false;}
   tell(p,"原来的位置被挡住了，改到旁边的空位。");arrive=nearby;
  }
  const opt={dimension:d,keepVelocity:false};
  if(rotation)opt.rotation=rotation;
  else{
   const dx=look[0]-arrive[0], dz=look[2]-arrive[2], dy=look[1]-arrive[1]-1.62;
   opt.rotation={x:-Math.atan2(dy,Math.hypot(dx,dz))*180/Math.PI,y:Math.atan2(-dx,dz)*180/Math.PI};
  }
  const n=district(arrive[0],arrive[2],arrive[1]),change=n!==a.hall;
  p.teleport(place(arrive),opt);
  enter(p,n,announce&&change);
  tip(p,"§f"+name+"  §7·  "+(n===9?"潜行用指南针点方块可返回":"手持指南针点方块打开导览"));
  return true;
 }catch(e){tell(p,"§e目的地还没准备好，请稍后再试。");console.warn("[Seasons trip] "+String(e));return false;}
 finally{a.moving=false;}
}
function occupancy(d,x,y,z){
 try{
  const u={x:Math.floor(x),y:Math.floor(y+.001),z:Math.floor(z)};
  return [d.getBlock(u)?.typeId,d.getBlock({...u,y:u.y+1})?.typeId].join("|");
 }catch{return "";}
}
// The studio and the listening room each get their own return point.
async function excursion(p,dest,key,spaceKey){
 const {x,y,z}=p.location,rot=p.getRotation();
 const saveOrigin=p.dimension.id===TOWN&&Math.abs(x)<170&&Math.abs(z)<170&&y>=-63&&y<320;
 const space=saveOrigin?occupancy(p.dimension,x,y,z):"";
 if(!await go(p,dest))return false;
 if(saveOrigin){put(p,key,JSON.stringify([x,y,z,rot.x,rot.y]));put(p,spaceKey,space);}
 return true;
}
export function listen(p){
 return excursion(p,LISTEN,"codaOrigin","codaSpace");
}
export async function studio(p){
 if(!await excursion(p,HALLS[9][4],"origin","space"))return;
 if(!prop(p,"built",false)){
  tell(p,"§a北侧是 128 × 128 的自由建造草坪。§r 身后的木亭有补给箱、试装墙、吊梁和返回牌。建造内容随世界保存。");
  put(p,"built",true);
 }
}
function restore(p,key,spaceKey,fallback){
 const v=memory(p,key);
 if(!v)return go(p,fallback);
 const [x,y,z,ax,ay]=v;
 return go(p,["返回参观处",[x,y,z],null],true,{x:ax,y:ay},spaceKey);
}
export function back(p){
 return restore(p,"origin","space",HALLS[0][4]);
}
export function exitCoda(p){
 return restore(p,"codaOrigin","codaSpace",RECORD);
}
export function badge(p){
 if(count(p)!==9||prop(p,"badge",false))return;
 const c=p.getComponent("minecraft:inventory")?.container;
 const item=new ItemStack("minecraft:nether_star",1);
 item.nameTag="§r§6四季馆 · 九馆纪念星";
 item.setLore(["§r§7在樱树下启程，在彩窗前驻足。","§r§7愿每一个小房间都成为家。"]);
 if(!c||c.addItem(item)){tell(p,"背包需要一个空位。");return;}
 put(p,"badge",true);tell(p,"§6九馆纪念星已放进背包，可以拿去庭院装进展示框。");
}
const guards=new Map();
export function protectedCell({x,y,z}){
 if(district(x,z,y)===CODA)return true;
 if((y>=81&&y<=88)&&dialCell({x,y,z}))return true;
 if(x>=380&&x<=388&&z>=77&&z<=78&&y>=63&&y<=67)return true;
 if(x===384&&z===67&&y===63)return true;
 if(x< -104||x>104||z< -104||z>134||y<61||y>132)return false;
 if(!guards.has(x))guards.set(x,COLUMNS[x+104].split("|"));
 const code=guards.get(x)[z+104];
 for(let i=0;i<code.length;i+=2)if(code.charCodeAt(i)-1024<=y&&y<code.charCodeAt(i+1)-1024)return true;
 return false;
}
const waiting=new Map();
export function service(){
 const d=world.getDimension("overworld");
 for(let j=0;j<MEALS.length;j++){
  try{
   const [x,y,z,id,states,total,tray]=MEALS[j],l={x,y,z};
   if(!d.isChunkLoaded(l))continue;
   const b=d.getBlock(l),ok=b?.typeId==="mzc:"+id;
   if(!b||!(!tray&&b.isAir||ok&&b.permutation.getAllStates()["mzc:bites"]===total)){
    waiting.delete(j);continue;
   }
   if(!waiting.has(j)){waiting.set(j,system.currentTick);continue;}
   if(system.currentTick-waiting.get(j)<900)continue;
   if(b.isAir)b.setPermutation(BlockPermutation.resolve("mzc:"+id,states));
   else b.setPermutation(BlockPermutation.resolve(b.typeId,{...b.permutation.getAllStates(),"mzc:bites":0}));
   waiting.delete(j);
  }catch{}
 }
}
