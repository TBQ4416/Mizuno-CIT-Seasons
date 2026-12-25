// Independent decoding of the Bedrock pack, not the source CTM table.
const fs=require("node:fs"), path=require("node:path"),eq=require("node:assert/strict");
const {execFileSync}=require("node:child_process");
const {PNG}= require('pngjs');
const root=process.argv[2]?path.resolve(process.argv[2]):path.resolve(__dirname,process.env.MZC_PACK_ROOT||'../../packs');
const python=process.env.PYTHON||(process.platform==='win32'?'python':'python3');
const art=JSON.parse(execFileSync(python,['-B',path.join(__dirname,'check_art.py'),root],{encoding:'utf8'}));
const read=p=>fs.readFileSync(path.join(root,p));
const json=p=>JSON.parse(read(p));
const src=read('BP/scripts/ctm.js').toString('utf8').replace(/^import .*?;$/gm,'').replace(/^export /gm,'');
const sys={runInterval(){},beforeEvents:{startup:{subscribe(){}}}};
const {getIndex,connected,ids,pathTile}=Function("system",src+"\nreturn {getIndex,connected,ids,pathTile};")(sys);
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
const rotation="minecraft:transformation";
const direction=(prior,next)=>prior?(next?1:0):(next?2:3);
const strip=n=>n===1?[3]:[2,...Array(n-2).fill(1),0];
let checks=0,patterns=0,turns=0,columns=0,colors=0,comparisons=0,horizontal=0,fixedFaces=0;
const foundColors=[];
for(const id of ids){
 if(!id.startsWith("mzc:glass_"))continue;
 const n=id.slice(4),color=n.slice(6),full=color==="cyan";colors++;
 foundColors.push(color);
 const tile=i=>"mzc_ctm_"+color+"_"+i;
 const cap=art.ends.includes(color)?tile('top'):null;
 const o=json("BP/blocks/"+n+".json")["minecraft:block"];
 eq.deepEqual(new Set(o.components['minecraft:neighbor_change'].neighbor_directions),new Set(labels));
 const item=o.components["minecraft:item_visual"].material_instances;
 eq.ok(Object.values(item).every(i=>i.texture===color+"_stained_glass" && i.render_method==="blend"));
 const mats=[o.components[mat]];
 const rotations=[o.components[rotation]?.rotation??[0,0,0]];
 if(cap)eq.deepEqual(o.description.states,{'mzc:glass_join':[0,1,2,3]});
 eq.equal(o.permutations.length,full?481:cap?3:141);
 for(const p of o.permutations){
  const states=Object.fromEntries([...p.condition.matchAll(/'mzc:(\w+)'\) == (\d+)/g)].map(s=>[s[1],+s[2]]));
  if(cap)eq.equal(p.condition,`q.block_state('mzc:glass_join') == ${states.glass_join}`);
  const idx=full?states.ctm_a+(states.ctm_b<<3)+(states.ctm_c<<6):cap?states.glass_join:states.glass_join+(states.cap_a<<2)+(states.cap_b<<5);
  eq.equal(mats[idx],undefined);mats[idx]=p.components[mat];
  rotations[idx]=p.components[rotation]?.rotation??rotations[0];
 }
 if(full){mats[482]=mats[0];rotations[482]=rotations[0];}
 const shapes=mats.map((row,index)=>labels.map((side,f)=>{
  const id=row["pane_"+side].texture;
  eq.equal(row['pane_'+side].render_method,row['*'].render_method);
  // Check every material set, including faces culled inside a stack.
  if(cap&&f<2){
   eq.equal(id,cap,[color,side,index].join('/'));
   fixedFaces++;
  }
  if(full){
   const v=sig(id);
   eq.equal(v,mapped[+id.split('_').pop()],id);
   eq.equal(id,tile(mapped.indexOf(v)));
   return v;
  }
  image(id);
  return id;
 }));
 // Exercise the actual placement/update path for columns with no planar states.
 // All four incoming states must converge, even when only a side neighbour changes.
 function indexFor(same){
  if(!cap)return getIndex(full,same);
  const dim={heightRange:{min:-64,max:320},getBlock:({x,y,z})=>({
   typeId:same([x,y,z])?id:'minecraft:air'
  })};
  const state='mzc:glass_join';
  const indices=o.description.states[state].map(join=>{
   const perm={
    type:{id},join,
    getState(key){eq.equal(key,state);return this.join;},
    withState(key,value){eq.equal(key,state);return {...this,join:value};}
   };
   const result=connected(dim,{x:0,y:0,z:0},perm);
   const next=result.perm.getState(state);
   eq.equal(!!result.changed,join!==next);
   return next;
  });
  eq.ok(indices.every(i=>i===indices[0]));
  return indices[0];
 }
 const neigh=[];
 for(let x=-1;x<=1;x++)for(let y=-1;y<=1;y++)for(let z=-1;z<=1;z++){
  const score=Math.abs(x)+Math.abs(y)+Math.abs(z);
  if((score===1||score===2)&&(full||!y||score===1))neigh.push(code(x,y,z));
 }
 const lookup=new Map(neigh.map((k,i)=>[k,1<<i]));
 const seen=labels.map(()=>new Set()),seenIndex=new Set();
 for(let p=0;p<1<<neigh.length;p++){
  const same=k=>!!(p&lookup.get(k));
  const idx=indexFor(([x,y,z])=>same(code(x,y,z)));
  eq.ok(shapes[idx]); seenIndex.add(idx);patterns++;
  // Fixed Java column ends have no planar state and never rotate.
  // For the other vertical colours, north/south takes precedence at junctions.
  const hidden=same(3)&&same(-3);
  const eastWest=!full&&!cap&&!hidden&&!same(-1)&&!same(1)&&(same(-9)||same(9));
  eq.deepEqual(rotations[idx],eastWest?[0,90,0]:[0,0,0]);
  if(!full){
   eq.equal(cap?idx:idx&3,+same(3)+2*same(-3));
  }
  if(!full&&!cap){
   const [t,d,l,h]=[-1,1,-9,9].map(same);
   const mask=[t,d,l,h,t&&l&&same(-10),t&&h&&same(8),d&&l&&same(-8),d&&h&&same(10)]
      .reduce((v,ok,k)=>v+(ok?1<<k:0),0);
   eq.equal(mapped[idx>>2],hidden?0:mask);
  }
  for(let face=0;face<6;face++) {
   if(same(normal[face]))continue;
   const r=du[face],b=dv[face];
   if(!full){
    // On the underside, the near and far ends trade places in UV space.
    const v=face>=2?-3:(eastWest?9:1)*(face===0?1:-1);
    const expected=cap&&face<2?cap:tile(direction(same(-v),same(v)));
    eq.equal(shapes[idx][face],expected,[color,face,idx,p].join('/'));
   } else {
    const [t,d,l,h]=[-b,b,-r,r].map(same);
    const bits=[t,d,l,h,t&&l&&same(-b-r),t&&h&&same(-b+r),d&&l&&same(b-r),d&&h&&same(b+r)].reduce((v,ok,k)=>v+(ok?1<<k:0),0);
    eq.equal(shapes[idx][face],bits,[color,face,idx,p].join('/'));
    if((bits&0xf)!==15&&(bits&0xf0))turns++;
   }
   checks++;seen[face].add(shapes[idx][face]);
  }
 }
 eq.equal(seenIndex.size,full?483:cap?4:142);
 seen.forEach((s,face)=>eq.equal(s.size,full?47:cap&&face<2?1:4));
 if(!full) {
  for(let height=1;height<=32;height++){
   const col=[];
   for(let y=0;y<height;y++){
    const idx=indexFor(([x,dy,z])=>!x&&!z&&y+dy>=0&&y+dy<height);
    for(const end of ['pane_up','pane_down'])eq.equal(mats[idx][end].texture,cap??tile(3));
    col.unshift(+mats[idx].pane_north.texture.split('_').pop());
   }
   eq.deepEqual(col,strip(height));columns++;
  }
 }
 // Trace both faces of a horizontal strip along each world axis. The original
 // art varies in colour and opacity at the joins. Compare the frame/aperture
 // mask at all 16 texels rather than requiring repeated RGB rows.
 for(const axis of [0,2])for(let length=1;length<=32;length++){
  const indices=Array.from({length},(_,i)=>indexFor(d=>
    !d[1]&&!d[2-axis]&&i+d[axis]>=0&&i+d[axis]<length));
  for(const side of ['pane_up','pane_down']){
   const run=indices.map(i=>mats[i][side].texture);
   if(cap){
    eq.deepEqual(run,Array(length).fill(cap));
    continue;
   }
   const across=full&&axis===0;
   const forward=side==='pane_up'||across;
   if(!full){
    const expected=strip(length).map(tile);
    eq.deepEqual(run,forward?expected:expected.reverse());
   }
   const edge=(key,last)=>{
    const im=image(key),k=last===forward?15:0;
    return Array.from({length:16},(_,j)=>im.data[(across?k+j*16:j+k*16)*4+3]===255);
   };
   eq.ok(edge(run[0],false).every(Boolean)&&edge(run[length-1],true).every(Boolean));
   for(let i=1;i<length;i++){
    const left=edge(run[i-1],true),right=edge(run[i],false);
    eq.ok(left.includes(false));
    eq.deepEqual(left,right,[color,axis,side,length,i].join('/'));comparisons+=16;
   }
  }
  horizontal++;
 }
}
eq.equal(colors,13);
eq.deepEqual(foundColors.sort(),art.colors);
eq.equal(imgs.size,art.originals);
eq.equal(fixedFaces,art.ends.length*4*2);
// Compare every quartz face against the independently decoded cyan CTM.
const quartz=json("BP/blocks/ctm_quartz_double_slab.json")["minecraft:block"];
const cyan=json("BP/blocks/glass_cyan.json")["minecraft:block"];
eq.equal(quartz.permutations.length,cyan.permutations.length);
for(const [i,q] of [quartz,...quartz.permutations].entries()){
 const g=i?cyan.permutations[i-1]:cyan;
 eq.equal(q.condition,g.condition);
 for(const side of labels){
  const slot="pane_"+side;
  eq.equal(q.components[mat][slot].texture,g.components[mat][slot].texture.replace("_cyan_","_quartz_"));
 }
}
const pathBlock=json("BP/blocks/ctm_grass_path.json")["minecraft:block"];
eq.equal(pathBlock.permutations.length,60);
for(let tile=0;tile<47;tile++){
 const group=[0,2,14,24,25,27,38].indexOf(tile);
 const counts=new Map();
 for(let x=-64;x<64;x++)for(let z=-64;z<64;z++){
  const index=pathTile(tile,{x,y:72,z});
  counts.set(index,(counts.get(index)||0)+1);
 }
 if(group<0)eq.deepEqual([...counts],[[tile,16384]]);
 else{
  eq.equal(counts.size,3);
  for(const [slot,n] of [[tile,8192],[47+2*group,4096],[48+2*group,4096]])
   eq.ok(Math.abs(counts.get(slot)-n)<400,"path distribution "+tile+"/"+slot);
 }
}
let result={colors,patterns,checks,turns,columns,horizontal,fixedFaces,seams:comparisons,decoded:imgs.size,originals:art.originals};
const build=path.join(__dirname,'build');
fs.mkdirSync(build,{recursive:true});
fs.writeFileSync(path.join(build,'capcheck.json'),JSON.stringify(result));
console.log(result);
