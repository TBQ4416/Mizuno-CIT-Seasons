import {system, world} from "@minecraft/server";

// Four faces around the atrium and the dial at the end of the entrance bridge.
// The initial 10:10 is also the pose built into the unopened world.
/** @type {Array<[number,number,number,number,number]>} */
const pointers=[[0,85,-24,1,0],[24,85,0,0,1],[0,85,24,-1,0],[-24,85,0,0,-1],[0,84,104,1,0]];
const oneQuadrant=[[[0,1],[0,2],[0,3]],[[1,1],[1,2],[2,3]],[[1,1],[2,1],[3,2]]];
const directions=Array.from({length:12},(_,i)=>oneQuadrant[i%3].map(([u,v])=>{
 for(let j=0;j<Math.floor(i/3);j++)[u,v]=[v,-u];
 return 7*(v+3)+u+3;
}));
const cells=[...new Set(directions.flat())];
const poses=Array.from({length:144},(_,i)=>new Set([...directions[Math.floor(i/12)].slice(0,2),...directions[i%12]]));
const pin="minecraft:gold_block",hand="minecraft:polished_deepslate",none="minecraft:air";
const defaultTime=122;
const key=i=>"seasons:hand"+i;
function coord([x,y,z,ux,uz],slot){
 const u=slot%7-3;
 return {x:x+ux*u,y:y+Math.floor(slot/7)-3,z:z+uz*u};
}
export function dialCell({x,y,z}){
 return pointers.some(([a,b,c,dx,dz])=>Math.abs(y-b)<=3&&
   (dx ? z===c && Math.abs(x-a)<=3 : x===a && Math.abs(z-c)<=3));
}
export function syncTowers(){
 const d=world.getDimension("overworld"),now=Math.floor(((world.getTimeOfDay()+6000)%12000)*12/1000);
 for(let j=0;j<pointers.length;j++){
  const dial=pointers[j];
  const prior=Number(world.getDynamicProperty(key(j))??defaultTime);
  if(now===prior||!poses[prior])continue;
  try{
   if(!d.isChunkLoaded(coord(dial,21))||!d.isChunkLoaded(coord(dial,27))||d.getBlock(coord(dial,24))?.typeId!==pin)continue;
   let valid=true;
   /** @type {Array<[import("@minecraft/server").Block,string]>} */
   const change=[];
   // Never erase or repair player edits. Move only an intact, known earlier
   // pose surrounded by its original empty cells, even across chunk loads.
   for(const t of cells){
    const b=d.getBlock(coord(dial,t)),was=poses[prior].has(t),on=poses[now].has(t);
    if(b?.typeId!==(was?hand:none)){valid=false;break;}
    if(was!==on)change.push([b,on?hand:none]);
   }
   if(!valid)continue;
   for(const [b,k]of change)b.setType(k);
   world.setDynamicProperty(key(j),now);
  }catch{} // Loading one half of a dial is temporary, retry with both chunks.
 }
}
system.runInterval(syncTowers,20);

