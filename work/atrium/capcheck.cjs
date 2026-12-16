// Independent decoding of the Bedrock pack, not the source CTM table.
const fs=require("node:fs"), path=require("node:path"),eq=require("node:assert/strict");
const {PNG}= require('pngjs');
const root=process.argv[2]?path.resolve(process.argv[2]):path.resolve(__dirname,process.env.MZC_PACK_ROOT||'../../packs');
const read=p=>fs.readFileSync(path.join(root,p));
const json=p=>JSON.parse(read(p));
const src=read('BP/scripts/ctm.js').toString('utf8').replace('import { system, world, BlockVolume } from "@minecraft/server";','');
const sys={runInterval(){},beforeEvents:{startup:{subscribe(){}}}};
const {getIndex,ids}=Function("system",src+"\nreturn {getIndex,ids};")(sys);
const terrain=json("RP/textures/terrain_texture.json").texture_data;
const imgs=new Map();
function image(short){
 if(imgs.has(short))return imgs.get(short);
 const im=PNG.sync.read(read("RP/"+terrain[short].textures[0]+".png"));
 eq.equal(im.width,16); eq.equal(im.height,16);
 imgs.set(short,im); return im;
}
const geom=json("RP/models/blocks/mzc/connected_glass.geo.json")["minecraft:geometry"][0].bones[0].cubes[0];
for(const key of ['up','down']) {
 eq.deepEqual(geom.uv[key],{uv:[16,16],uv_size:[-16,-16],material_instance:"pane_"+key});
}
const cull=json("RP/block_culling/mzc_ctm_glass.json")["minecraft:block_culling_rules"].rules;
eq.equal(cull.length,6);
for(let r of cull){eq.equal(r.geometry_part.face,r.direction);eq.equal(r.condition,'same_block');}
const code=(x,y,z)=>9*x+3*y+z;
const labels=['up','down','north','south','west','east'];
const du=[9,9,-9,9,1,-1],dv=[1,-1,-3,-3,-3,-3],normal=[3,-3,-1,1,-9,9];
const sig=tex=>{
 const i=image(tex);
 const open=(x,y)=>i.data[(x+16*y)*4+3]<240;
 return [[7,0],[7,15],[0,7],[15,7],[0,0],[15,0],[0,15],[15,15]].reduce((v,p,j)=>v+(open(...p)?1<<j:0),0);
};
const mapped=Array.from({length:47},(_,i)=>sig('mzc_ctm_cyan_'+i));
eq.equal(new Set(mapped).size,47);
eq.equal(mapped[0],0);
const mat="minecraft:material_instances";
let checks=0,patterns=0,turns=0,columns=0,colors=0,comparisons=0;
for(const id of ids){
 if(!id.startsWith("mzc:glass_"))continue;
 const n=id.slice(4),color=n.slice(6),full=color==="cyan";colors++;
 const o=json("BP/blocks/"+n+".json")["minecraft:block"];
 const item=o.components["minecraft:item_visual"].material_instances;
 eq.ok(Object.values(item).every(i=>i.texture.endsWith(full?'_0':'_3')));
 const mats=[o.components[mat]];
 for(const p of o.permutations){
  const states=Object.fromEntries([...p.condition.matchAll(/'mzc:(\w+)'\) == (\d+)/g)].map(s=>[s[1],+s[2]]));
  const idx=full?states.ctm_a+(states.ctm_b<<3)+(states.ctm_c<<6):states.glass_join+(states.cap_a<<2)+(states.cap_b<<5);
  eq.equal(mats[idx],undefined);mats[idx]=p.components[mat];
 }
 if(full)mats[482]=mats[0];
 const shapes=mats.map((row,index)=>labels.map((side,f)=>{
  const id=row["pane_"+side].texture;
  eq.equal(row['pane_'+side].render_method,row['*'].render_method);
  if(full||f<2){
   if(!full&&id==='mzc_ctm_'+color+'_3')return 0;
   const v=sig(id);
   eq.equal(v,mapped[+id.split('_').pop()],id);
   return v;
  }
  return id;
 }));
 const neigh=[];
 for(let x=-1;x<=1;x++)for(let y=-1;y<=1;y++)for(let z=-1;z<=1;z++){
  const score=Math.abs(x)+Math.abs(y)+Math.abs(z);
  if((score===1||score===2)&&(full||!y||score===1))neigh.push(code(x,y,z));
 }
 const lookup=new Map(neigh.map((k,i)=>[k,1<<i]));
 const seen=labels.map(()=>new Set()),seenIndex=new Set();
 for(let p=0;p<1<<neigh.length;p++){
  const same=k=>!!(p&lookup.get(k));
  const idx=getIndex(full,([x,y,z])=>same(code(x,y,z)));
  eq.ok(shapes[idx]); seenIndex.add(idx);patterns++;
  for(let face=0;face<6;face++) {
   if(same(normal[face]))continue;
   const r=du[face],b=dv[face];
   if(!full&&face>=2){
    const side=[3,0,2,1][+same(3)+2*same(-3)];
    eq.equal(shapes[idx][face],"mzc_ctm_"+color+"_"+side);
   } else {
    const [t,d,l,h]=[-b,b,-r,r].map(same);
    const bits=[t,d,l,h,t&&l&&same(-b-r),t&&h&&same(-b+r),d&&l&&same(b-r),d&&h&&same(b+r)].reduce((v,ok,k)=>v+(ok?1<<k:0),0);
    eq.equal(shapes[idx][face],bits,[color,face,idx,p].join('/'));
    if((bits&0xf)!==15&&(bits&0xf0))turns++;
   }
   checks++;seen[face].add(shapes[idx][face]);
  }
 }
 eq.equal(seenIndex.size,full?483:142);
 seen.forEach((s,i)=>eq.equal(s.size,full||i<2?47:4));
 if(!full) {
  for(let height=1;height<=32;height++){
   const col=[];
   for(let y=0;y<height;y++){
    const idx=getIndex(false,([x,dy,z])=>!x&&!z&&y+dy>=0&&y+dy<height);
    eq.ok(mats[idx].pane_up.texture.endsWith('_3')&&mats[idx].pane_down.texture.endsWith('_3'));
    col.unshift(+mats[idx].pane_north.texture.split('_').pop());
   }
   eq.deepEqual(col,height===1?[3]:[2,...Array(height-2).fill(1),0]);columns++;
  }
  // For any two tiles which can actually meet, compare every texel on a
  // straight, unobstructed seam including the two end pixels.
  const keys=[...Array(47).keys()].slice(1);
  for(let a of keys)for(let b of keys)for(let axis of [0,1]){
   const x=mapped[a],y=mapped[b],pair=axis?3:12,resp=axis?12:3;
   if((x&(axis?2:8))===0||(y&(axis?1:4))===0||(x&resp)!==(y&resp))continue;
   if(axis?((x>>6)!==((y>>4)&3)):(((x>>5)&5)!==((y>>4)&5)))continue;
   const hi=image("mzc_cap_"+color+"_"+a),lo=image("mzc_cap_"+color+"_"+b);
   for(let p=0;p<16;p++){
    const u=axis?240+p:p*16+15,v=axis?p:p*16;
    eq.equal(hi.data.readUInt32BE(4*u),lo.data.readUInt32BE(4*v),[color,a,b,axis,p].join('/'));comparisons++;
   }
  }
 }
}
eq.equal(colors,13);
let result={colors,patterns,checks,turns,columns,seams:comparisons,decoded:imgs.size};
fs.writeFileSync('build/capcheck.json',JSON.stringify(result));
console.log(result);
