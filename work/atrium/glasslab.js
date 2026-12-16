import {system,world,ItemStack} from "@minecraft/server";
// This file is used by the temporary, private server only.
import {ids,expected,fullrows,dirs,marks,samples,kit} from './table.js';
const vanish="minecraft:air";
system.afterEvents.scriptEventReceive.subscribe(({id})=>{
 if(id!=="seasons:glass")return;
 const dim=world.getDimension('overworld');
 const emit=s=>console.log('SEASONS '+s);
 const cell=(x,y,z)=>dim.getBlock({x,y,z});
 let hits=0,changes=0,edges=0,items=0,count=0;
 const assert=(ok,b)=>{if(!ok)throw new Error(b);};
 function verify(x,y,z,k){
  const b=cell(x,y,z);
  assert(b.typeId===k,"name mismatch @ "+[x,y,z]+": "+b.typeId+" expected "+k);
  const p=b.permutation;
  let key=0;
  dirs.forEach(([dx,dz],j)=>{if(cell(x+dx,y,z+dz).typeId===k){
   key|=1<<j;
   if((x>>4)!==((x+dx)>>4)||(z>>4)!==((z+dz)>>4))edges++;
  }});
  const join=+(cell(x,y+1,z).typeId===k)+2*(cell(x,y-1,z).typeId===k);
  let top,base;
  if(k==="mzc:glass_cyan"){
   const i=p.getState('mzc:ctm_a')+8*p.getState('mzc:ctm_b')+64*p.getState('mzc:ctm_c');
   [top,base]=fullrows[i];
  }else{
   const j=p.getState('mzc:glass_join');
   assert(j===join,"stack join "+k+" @ "+[x,y,z]+": "+j+" expected "+join);
   top=p.getState('mzc:cap_a')+8*p.getState('mzc:cap_b');
   base=marks[top];
  }
  const [up,down]=expected[key];
  assert((join&1 || top===up)&&(join&2 || base===down),"caps "+k+" @ "+[x,y,z]+": "+[top,base]+" expected "+[up,down]+" pattern "+key);
  hits++;
 }
 function tick(fn,wait) {
  system.runTimeout(()=>{try{fn()}catch(e){emit("FAIL "+e+" "+e.stack)}},wait);
 }
 function panel(c,t) {
  const k=ids[c],y=82+c*3;
  const xy=i=>[4*(i%16),4*Math.floor(i/16)];
  for(let i=t;i<t+8;i++){
   const [x,z]=xy(i);
   cell(x,y,z).setType(k);changes++;
   dirs.forEach(([dx,dz],j)=>{if(i&(1<<j)){cell(x+dx,y,z+dz).setType(k);changes++}});
  }
  tick(()=>{
   for(let i=t;i<t+8;i++){
    const [x,z]=xy(i);
    verify(x,y,z,k);
    dirs.forEach(([dx,dz],j)=>{if(i&(1<<j))verify(x+dx,y,z+dz,k)});
    count++;
   }
   if(t+8<256)panel(c,t+8);
   else {
    emit(k+" 256 masks verified ("+hits+" blocks)");
    if(c+1<ids.length)panel(c+1,0);else special(0);
   }
  },4);
 }
 function special(step){
  for(const [x,y,z,k] of samples[step][0]){cell(x,y,z).setType(k);changes++;}
  tick(()=>{
   for(const [x,y,z,k] of samples[step][1])verify(x,y,z,k);
   if(step+1<samples.length)special(step+1);
   else emit('SUCCESS '+JSON.stringify({hits,changes,edges,count,items}));
  },21);
 }
 tick(()=>{
  for(const [k,n] of kit){const stack=new ItemStack(k,n);assert(stack.typeId===k,"kit "+k);items++;}
  panel(0,0);
 },2);
});
