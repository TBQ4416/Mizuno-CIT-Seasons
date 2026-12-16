import {BlockPermutation,world,system,ItemStack,DyeColor} from "@minecraft/server";
import {palette,batches,signs,containers} from "./data.js";
const say=(t)=>console.log("SEASONS "+t);
const byId=[], main=()=>world.getDimension("overworld");
let loaded=false;
function init(){
 for(let n=0;n<palette.length;n++){
  const [id,states]=palette[n];
  try{byId[n]=BlockPermutation.resolve(id,states);}
  catch(e){throw Error("Bad palette "+n+" "+id+" "+JSON.stringify(states)+" "+e);}
 }
 loaded=true;
}
function one_batch(d,key){
 const [x0,z0,sx,sz,table]=batches[key];
 let line=0,done=0,schedule=0;
 const inside=(x,z)=>x>=x0&&z>=z0&&x<x0+sx&&z<z0+sz;
 const signJobs=signs.filter(([x,y,z])=>inside(x,z));
 const supplies=containers.filter(([x,y,z])=>inside(x,z));
 function ready(){
  for(let x=x0;x<x0+sx;x+=16)for(let z=z0;z<z0+sz;z+=16){
    if(!d.getBlock({x,y:63,z}))return false;
  }
  return true;
 }
 function place(){
  try{
   if(!line&&!ready()){
    if(++schedule>260)throw Error("Region not ready "+x0+" "+z0);
    system.runTimeout(place,4);return;
   }
   const ts=Date.now();let count=0;
   while(line<table.length){
    let id=table[line++],raw=table[line++],size=table[line++], x=x0+Math.floor(raw/16384),z=z0+(Math.floor(raw/128)%128),y=61+(raw%128);
    const [k,states]=palette[id];
    if(states["minecraft:multi_block_part"]!==undefined){
     if(states["minecraft:multi_block_part"]===0){
       const card=states["minecraft:cardinal_direction"];
       const suffix=card?' ["minecraft:cardinal_direction"="'+card+'"]':'';
       const ok=d.runCommand("setblock "+x+" "+y+" "+z+" "+k+suffix);
       if(!ok.successCount&&d.getBlock({x,y,z})?.typeId!==k)throw Error("Multi "+k+" "+x+" "+y+" "+z);
     }
    }else{
     for(let i=0;i<size;i++)d.getBlock({x,y:y+i,z}).setPermutation(byId[id]);
    }
    done+=size;count+=size;
    if(count>=2100||((line%96)===0&&Date.now()-ts>=8))break;
   }
   if(line<table.length){system.run(place);return;}
   system.runTimeout(signsAndChests,4);
  }catch(e){say("FAIL "+key+" at "+line+" "+e+" "+e.stack)}
 }
 function signsAndChests(){
  try{
   for(const [x,h,z,text,glow] of signJobs){
    const b=d.getBlock({x,y:h+63,z}),s=b?.getComponent("minecraft:sign");
    if(!s)throw Error("sign missing "+[x,h,z]+" "+b?.typeId);
    s.setText(text);if(glow)s.setTextDyeColor(DyeColor.White);s.setWaxed(true);
   }
   for(const [x,h,z,keys] of supplies){
    const b=d.getBlock({x,y:h+63,z}),c=b.getComponent("minecraft:inventory").container;
    keys.forEach((k,j)=>c.setItem(j,new ItemStack(k.includes(":")?k:"minecraft:"+k)));
   }
   say("DONE "+key+" count="+done+" signs="+signJobs.length);
  }catch(e){say("FAIL finishing "+key+" "+e+" "+e.stack)}
 }
 place();
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
 if(e.id!=="seasons:bake")return;
 try{
  if(!loaded){init();say("palette OK "+palette.length);}
  one_batch(main(),Number(e.message));
 }catch(x){say("FAIL "+x+" "+x.stack);}
});


