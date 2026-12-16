// Drive the shipped form routing with mocked Bedrock UI responses. The actual
// runtime, travel, clicks, item creation and world updates have a separate BDS suite.
import vm from 'node:vm';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const root=process.argv[2]||'guide/scripts';
const mza='build/mizuno/';
const props=new Map(),events=[],forms=[],msgs=[],todo=[],queue=[],owned=[],musicLog=[];
const overworld={
 id:"minecraft:overworld",isChunkLoaded:()=>true,
 getBlock:l=>({typeId:l.y<64?"minecraft:grass_block":"minecraft:air",isAir:l.y>=64})
};
const c={size:36,getItem(i){return owned[i]}, addItem(v){if(owned.length>=this.size)return v;owned.push(v)}};
const player={isValid:true,location:{x:.5,y:64,z:18.5},rotation:{x:0,y:180},dimension:overworld,id:'one',
 getRotation(){return this.rotation},teleport(p,opt){this.location=p;this.rotation=opt.rotation},
 getDynamicProperty:key=>props.get(key),setDynamicProperty:(key,v)=>props.set(key,v),
 getComponent(k){if(k==='minecraft:inventory')return{container:c}},
 sendMessage:t=>msgs.push(t),onScreenDisplay:{setActionBar:t=>msgs.push(t),setTitle:t=>msgs.push(t)},
 playMusic:(k,opts)=>musicLog.push([k,opts.loop,opts.volume]),stopMusic:()=>musicLog.push(["stop"])
};
const state={now:4167};
class ItemStack{constructor(typeId,amount){this.typeId=typeId;this.amount=amount}setLore(a){this.lore=a}}
const fake={
 system:{currentTick:0,runInterval(){},run:f=>queue.push(f),runTimeout:f=>queue.push(f)},
 world:{gameRules:{doDayLightCycle:true},getDimension:k=>overworld,getTimeOfDay:()=>state.now,setTimeOfDay:t=>{state.now=t},
  afterEvents:{playerSpawn:{subscribe(){}},playerLeave:{subscribe(){}}},
  beforeEvents:{playerBreakBlock:{subscribe(){}},playerInteractWithBlock:{subscribe(fn){events.push(fn)}}}},
 BlockPermutation:class {},ItemStack
};
const icons=new Set();
class Form{
 constructor(){this.icons=[];this.choice=[];this.inputs=[]}
 title(t){this.t=t;return this}
 body(t){this.b=t;return this}
 button(t,icon){this.choice.push(t);if(icon){assert.ok([mza,'../../packs/RP/'].some(dir=>fs.existsSync(dir+icon+'.png')),icon);icons.add(icon)}return this}
 textField(...x){this.inputs.push(x);return this}
 slider(...x){this.inputs.push(x);return this}
 dropdown(...x){this.inputs.push(x);return this}
 toggle(...x){this.inputs.push(x);return this}
 submitButton(t){return this}
 async show(p){
  assert.equal(p,player);assert.ok(this.t&&typeof this.t==="string");forms.push(this);
  if(!todo.length)return {canceled:true};
  let choice=todo.shift();
  if(Array.isArray(choice)){assert.equal(choice.length,this.inputs.length);return {formValues:choice}}
  const selection=typeof choice==='number'?choice:this.choice.findIndex(s=>s.includes(choice));
  assert.ok(selection>=0&&selection<this.choice.length,JSON.stringify([this.t,this.choice,choice]));
  return {selection};
 }
}
const cache=new Map();
async function get(spec){
 if(cache.has(spec))return cache.get(spec);
 let m;
 if(spec.startsWith('@minecraft')){
  const obj=spec.endsWith('ui')?{ActionFormData:Form,ModalFormData:Form}:fake;
  m=new vm.SyntheticModule(Object.keys(obj),function(){for(const k in obj)this.setExport(k,obj[k])},{identifier:spec});
 }else{
  m=new vm.SourceTextModule(fs.readFileSync(root+'/'+spec,'utf8'),{identifier:spec});
 }
 cache.set(spec,m);return m;
}
const app=await get('./menu.js');await app.link(get);await app.evaluate();
const {main,music,search,kit,invoke,findRows}=app.namespace,visit=cache.get('./visit.js').namespace;
const {HALLS,CATALOG,TRACKS,CATEGORIES,PANELS}=cache.get('./data.js').namespace;
const ui=async(...clicks)=>{
 todo.push(...clicks);let n=forms.length;
 invoke(player,main);
 for(let t=0;t<100;t++){
  await new Promise(ok=>setImmediate(ok));
  if(!queue.length)break;
  queue.shift()();
 }
 assert.ok(!todo.length&&forms.length>n,'Unreached '+JSON.stringify(todo));
 assert.ok(!msgs.find(t=>t.includes('其他界面')),JSON.stringify(msgs.slice(-2)));
 return forms.at(-1);
};
for(let i=1;i<=CATALOG.length;i++){
 assert.equal(findRows('#'+i)[0],i);
 assert.equal(findRows('mzc:'+CATALOG[i-1][0])[0],i);
}
assert.equal(findRows('').length,1059);assert.ok(findRows('咖啡').length>=7);
await ui("音乐 ·",[30,0,false]);assert.deepEqual(musicLog.at(-1),["seasons.music.bloom",true,.3]);
await ui("音乐 ·",[0,0,true]);assert.deepEqual(musicLog.at(-1),["stop"]);
for(let j=0;j<10;j++){
 await ui("音乐 ·",[75,j+1,true]);assert.deepEqual(musicLog.at(-1),["seasons.music."+TRACKS[j][0],true,.75]);
}
await ui("音乐 ·",[50,0,true]);
await ui("参观设置",[4,false,false,false]);assert.equal(state.now,17400);assert.equal(fake.world.gameRules.doDayLightCycle,false);
assert.equal(visit.prop(player,'guard',null),false);
const dest=([x,y,z])=>{assert.equal(player.location.x,x);assert.equal(player.location.y,y);assert.equal(player.location.z,z)};
let visits=0;
for(let h of HALLS.slice(0,9)){
 const hall=h[0];
 await ui("九馆地图",hall,"到达展区入口");dest(h[4][1]);visits++;
 for(const t of h[5]){
  await ui("九馆地图",hall,t[0]);dest(t[1]);visits++;
 }
 const list=await ui("九馆地图",hall,"馆内展品");assert.equal(list.t,hall);
}
assert.equal(visit.count(player),9);
await ui("九馆地图","领取九馆纪念星");assert.equal(owned.at(-1).typeId,"minecraft:nether_star");
let before=player.location;
await ui("搜索展品",["628",0,false],"领取并前往");dest(HALLS[9][4][1]);
assert.equal(owned.at(-1).typeId,"mzc:book_and_quill_3");
await ui("返回刚才");dest([before.x,before.y,before.z]);
let card=await ui("搜索展品",["glass_pink",0,false]);
for (const phrase of ["三块用 2、1、0", "顶底", "优先南北", "东西单排自动转向"]) assert.ok(card.b.includes(phrase),phrase);
let res=await ui("搜索展品",["",0,false],"下一页","下一页","上一页");assert.ok(res.b.includes('2 / 106'));
res=await ui("初次参观","搜索展品",["Missing_prop__",0,false]);assert.ok(res.b.includes("没有找到"));
await ui("人气互动","最近看过","#628","前往展品");dest([CATALOG[627][10],64,CATALOG[627][11]]);
for(const [tool,id] of [["装饰旋转杖","mzc:rotator"],["壁挂旋转杖","mzc:wall_rotator"]]){
 owned.length=0;await ui("材料与互动",tool);
 assert.deepEqual(owned.map(x=>x.typeId),[id]);
}
assert.equal(findRows("剪刀取叶",0,true).length,7);
owned.length=0;await ui("材料与互动","彩球与树叶");
assert.deepEqual(owned.map(x=>x.typeId),["mzc:spruce_leaves_1","mzc:spruce_leaves_0","mzc:spruce_leaves_1a","mzc:oak_leaves_2","minecraft:oak_leaves","minecraft:shears","mzc:rotator","mzc:wall_rotator"]);
assert.equal(findRows("插花",0,true).length,12);
owned.length=0;await ui("材料与互动","花器与鲜花");
assert.deepEqual(owned.map(x=>x.typeId),["mzc:terracotta_0","mzc:terracotta_1","mzc:terracotta_4b","mzc:flower_pot_1","minecraft:poppy","minecraft:red_tulip","minecraft:cornflower","minecraft:sunflower"]);
let num=(await ui("材料与互动")).choice.length;
for(let i=0;i<num-1;i++){owned.length=0;await ui("材料与互动",i);assert.ok(owned.length)}
// Exercise the real panel callbacks, including the nested room -> studio -> room trip.
const entry=await get('./main.js');await entry.link(get);await entry.evaluate();
const tap=async action=>{
 const panel=PANELS.find(v=>v[3]===action);
 assert.ok(panel,action);
 const location=visit.place(panel),e={player,block:{dimension:overworld,location,typeId:"minecraft:wall_sign"},isFirstEvent:true};
 assert.ok(visit.protectedCell(location),action);
 fake.system.currentTick+=10;
 events[0](e);assert.ok(e.cancel);queue.shift()();
 await new Promise(ok=>setImmediate(ok));
};
assert.equal(TRACKS.length,10);assert.equal(HALLS.length,10);
await visit.go(player,visit.RECORD);await ui("音乐 ·",[60,3,true]);
const recordPose=[player.rotation.x,player.rotation.y],fixedSong="seasons.music."+TRACKS[2][0];
const coda=(v=.6)=>assert.deepEqual(musicLog.at(-1),["seasons.music.coda",true,v]);
await tap("coda");dest(visit.LISTEN[1]);coda();
assert.equal(visit.count(player),9);assert.ok((await ui()).b.includes("The End of the World"));
// Play white and raised black keys on each octave without restarting the score.
const piano=[];
player.playSound=(k,opts)=>piano.push([k,Math.round(Math.log2(opts.pitch)*12)+5,opts.volume]);
const playKey=(octave,key,front)=>{
 const e={player,block:{dimension:overworld,location:{x:132+octave,y:65,z:-137},typeId:'seasons:keyboard'},
  faceLocation:{x:key/7,z:front ? .84 : .37,y:.59},isFirstEvent:true};
 events[0](e);assert.ok(e.cancel);queue.shift()();
};
for(let octave=0;octave<6;octave++){
 for(let n=0;n<7;n++)playKey(octave,n+.5,true);
 for(let n of [1,2,4,5,6])playKey(octave,n,false);
 assert.deepEqual(piano.slice(-12).map(a=>a[1]).sort((a,b)=>a-b),Array.from({length:12},(_,i)=>i));
 assert.ok(piano.slice(-12).every(([key,step,vol])=>key==='seasons.piano.'+octave&&vol===.6));
}
assert.equal(piano.length,72);coda();
const start=musicLog.length;
visit.wander(player);assert.equal(musicLog.length,start);
await ui("音乐 ·",[45,true]);assert.deepEqual(musicLog.at(-1),["stop"]);
visit.leaving(player.id);visit.wander(player);assert.deepEqual(musicLog.at(-1),["stop"]);
await tap("reprise");coda(.45);
await ui("从头重播");assert.deepEqual(musicLog.at(-2),["stop"]);coda(.45);
await ui("筑梦庭院");dest(HALLS[9][4][1]);assert.deepEqual(musicLog.at(-1),[fixedSong,true,.45]);
await ui("返回刚才");dest(visit.LISTEN[1]);coda(.45);
await tap("exitCoda");dest(visit.RECORD[1]);assert.deepEqual(musicLog.at(-1),[fixedSong,true,.45]);
assert.deepEqual([player.rotation.x,player.rotation.y],recordPose);
await ui("音乐 ·",[0,0,true]);await tap("coda");await tap("reprise");assert.deepEqual(musicLog.at(-1),["stop"]);
playKey(2,1,false);assert.equal(piano.length,72);
await ui("音乐 ·",[55,false]);coda(.55);
await ui("返回羊毛合奏厅");dest(visit.RECORD[1]);assert.equal(musicLog.at(-1)[0],"seasons.music."+TRACKS[7][0]);
await tap("coda");visit.leaving(player.id);visit.wander(player);coda(.55);
player.location=visit.place(HALLS[1][4][1]);visit.wander(player);
assert.deepEqual(musicLog.at(-1),["seasons.music."+TRACKS[1][0],true,.55]);
assert.ok(!(await ui()).b.includes("The End of the World"));
let result={screens:forms.length,buttons:forms.reduce((n,f)=>n+f.choice.length,0),visits,icons:icons.size,idQueries:CATALOG.length*2,settings:true,music:musicLog.length,passed:true};
console.log(result);fs.writeFileSync("build/forms.json",JSON.stringify(result));
