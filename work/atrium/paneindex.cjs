// Export the actual BP state -> texture key mapping for the three views of a one-block-thick pane.
const fs=require("node:fs"),path=require("path"),assert=require("node:assert/strict");
const root=process.argv[2]?path.resolve(process.argv[2]):path.resolve(__dirname,process.env.MZC_PACK_ROOT||'../../packs');
const read=f=>fs.readFileSync(path.join(root,f));
const json=f=>JSON.parse(read(f));
const source=read("BP/scripts/ctm.js").toString("utf8").replace('import { system, world, BlockVolume } from "@minecraft/server";','');
const {getIndex,ids}=Function('system',source+"\nreturn {getIndex,ids};")({runInterval(){},beforeEvents:{startup:{subscribe(){}}}});
const atlas=json("RP/textures/terrain_texture.json").texture_data;
const gallery=JSON.parse(fs.readFileSync("build/handbook.json")).CATALOG;
const mats="minecraft:material_instances",imgs=[],keys=[],panes=[];
function tileId(name){
 if(!keys.includes(name)){
  keys.push(name);
  imgs.push(read("RP/"+atlas[name].textures[0]+".png").toString('base64'));
 }
 return keys.indexOf(name);
}
for(const [j,t] of gallery.entries()){
 const key=t[0];if(!ids.has('mzc:'+key)||!key.startsWith('glass_'))continue;
 const cyan=key==='glass_cyan',block=json('BP/blocks/'+key+'.json')['minecraft:block'];
 const lut=[block.components];
 for(const p of block.permutations){
  const s=Object.fromEntries([...p.condition.matchAll(/'mzc:(\w+)'\) == (\d+)/g)].map(m=>[m[1],Number(m[2])]));
  const k=cyan?s.ctm_a+8*s.ctm_b+64*s.ctm_c:s.glass_join+4*(s.cap_a??0)+32*(s.cap_b??0);
  assert.equal(lut[k],undefined);
  lut[k]=p.components;
 }
 const boards=[],across=[];
 // Columns increase east. Rows run north to south on the roof, and high to low on the upright sample.
 for(const side of ['up','down','south']){
  const map=[];
  const indices=new Map([[0,-1],[0,1],[-1,0],[1,0],[-1,-1],[1,-1],[-1,1],[1,1]].map((d,n)=>[d.toString(),1<<n]));
  for(let mask=0;mask<256;mask++){
   const state=getIndex(cyan,([x,y,z])=>{
    if(side==='south'?z!==0:y!==0)return false;
    const bit=indices.get([x,side==='south'?-y:z].toString());
    return !!(mask&bit);
   });
   const components=lut[state],name=components[mats]['pane_'+side].texture;
   // Only the twelve vertical patterns turn sideways for isolated east-west runs.
   // Keep the images byte-for-byte intact. Both views share the model orientation.
   const rotation=components['minecraft:transformation']?.rotation??[0,0,0];
   const sideways=!cyan && side!=='south' && !(mask&3) && !!(mask&12);
   // All four side faces retain the same vertical texture even if a model
   // turns about Y. It is the top/bottom UVs that need an explicit turn.
   if(side!=='south')assert.deepEqual(rotation,[0,sideways?90:0,0],key+' '+side+' '+mask);
   if(side==='up' && mask<16)across.push(rotation[1]===90);
   if(!cyan){
    const join=sideways?(mask>>2)&3:mask&3;
    const number=(side==='down'?[3,2,0,1]:[3,0,2,1])[join];
    assert.equal(name,'mzc_ctm_'+key.slice(6)+'_'+number,key+' '+side+' '+mask);
   }
   map.push(tileId(name));
  }
  assert.equal(new Set(map).size,cyan?47:4);
  boards.push(map);
 }
 panes.push({id:j+1,name:t[1].split(/竖接|无缝/)[0],boards,across});
}
assert.equal(panes.length,13);assert.equal(keys.length,47+12*4);
fs.writeFileSync("build/panes.json",JSON.stringify({keys,imgs,panes}));
console.log(panes.length,imgs.length,fs.statSync("build/panes.json").size);
