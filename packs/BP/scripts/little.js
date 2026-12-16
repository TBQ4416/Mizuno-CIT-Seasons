import {world,system} from "@minecraft/server";
const moving=new Set(),motion="mzc:motion";
function sfx(b,id,pitch){try{b.dimension.playSound(id,b.center(),{pitch,volume:.53});}catch{}}
function operate(b) {
 const d=b.dimension,l=b.location,n=b.typeId,k=[d.id,l.x,l.y,l.z].join("/");
 if(moving.has(k))return;
 if(n==="mzc:milk_bucket_4a"||n==="mzc:milk_bucket_4b"){
  const stage=(b.permutation.getState(motion)+1)%4;
  b.setPermutation(b.permutation.withState(motion,stage));
  sfx(b,stage?"random.drink":"bucket.empty_water",1.23);
  if(!stage){
   const angle=(["north","east","south","west"].indexOf(b.permutation.getState("minecraft:cardinal_direction"))*4+[0,1,2,-1][b.permutation.getState("mzc:turn")])*Math.PI/8;
   for(let i=0;i<3;i++)system.runTimeout(()=>{
    try{if(d.getBlock(l)?.typeId===n)d.spawnParticle("minecraft:basic_smoke_particle",{x:l.x+.5-(Math.cos(angle)+Math.sin(angle))*.125,y:l.y+.37,z:l.z+.5+(Math.cos(angle)-Math.sin(angle))*.125});}catch{}
   },i*4+1);
  }
  return;
 }
 const type=n==="mzc:book_and_quill_3",count=type?8:15;
 moving.add(k);
 function frame(i) {
  try{
   const a=d.getBlock(l);
   if(!a||a.typeId!==n||i>1&&a.permutation.getState(motion)!==i-1)return moving.delete(k);
   a.setPermutation(a.permutation.withState(motion,i%(count+1)));
   if(i>count){if(type)sfx(a,"random.orb",1.65);moving.delete(k);return;}
   if(type)sfx(a,"random.click",.97+(i%3)*.08);
   else if(i%4===1)sfx(a,"dig.gravel",1.6);
   system.runTimeout(()=>frame(i+1),type?(i===8?6:2):i<12?1:2);
  }catch{moving.delete(k);}
 }
 frame(1);
}
world.beforeEvents.playerInteractWithBlock.subscribe(e=>{
 const held=e.itemStack?.typeId,b=e.block,p=e.player;
 if(e.cancel||p.isSneaking||held==="mzc:rotator"||!b.typeId.startsWith("mzc:")||b.permutation.getState(motion)===undefined)return;
 if(p.hasTag("mzc_gallery_user")&&["minecraft:paper","minecraft:compass","minecraft:feather"].includes(held))return;
 e.cancel=true;if(!e.isFirstEvent)return;
 const l=b.location,d=b.dimension,n=b.typeId;
 system.run(()=>{
  try{
   if(!p.isValid||p.dimension.id!==d.id||!["creative","survival"].includes(String(p.getGameMode()).toLowerCase()))return;
   const a=d.getBlock(l),v=p.location;
   if(a?.typeId===n&&(v.x-l.x-.5)**2+(v.y-l.y-.5)**2+(v.z-l.z-.5)**2<64)operate(a);
  }catch{}
 });
});
