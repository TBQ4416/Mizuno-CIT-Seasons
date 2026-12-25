// node --experimental-vm-modules work/atrium/roomcheck.mjs
// Exercise the real room guide with a simulated inventory, UI and command sink.
import vm from 'node:vm';
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';

const read = path => fs.readFileSync(new URL(path, import.meta.url), 'utf8');
// Use the shipped category order and first page without writing a test world.
const catalogSource = execFileSync('python', ['-B', '-c', `
import contextlib, json, sys
from gallery import BASE, ZipFile, catalog
from project import ROOT
bp = ROOT / "packs/BP"
files = {"blocks/" + f.name: f.read_bytes() for f in (bp/"blocks").glob("*.json")}
for key in ("wall_data.js", "vase_data.js", "leaf_data.js"):
    files["scripts/"+key] = (bp/"scripts"/key).read_bytes()
version = json.loads((bp/"manifest.json").read_bytes())["header"]["version"]
with ZipFile(BASE) as old, contextlib.redirect_stdout(sys.stderr):
    source = catalog(old, files, ".".join(map(str, version)))
sys.stdout.buffer.write(source)
`], {cwd:new URL('../../tools/', import.meta.url),encoding:'utf8'});

const props = new Map(), events = {}, slots = Array(36), warnings = [], messages = [], placed = [];
const hook = name => ({subscribe(fn){ events[name] = fn; }});
const store = {getDynamicProperty:k=>props.get(k), setDynamicProperty:(k,v)=>props.set(k,v)};
const bag = {size:slots.length, getItem:i=>slots[i], setItem:(i,v)=>{slots[i]=v;},
  addItem(v){const i=slots.indexOf(undefined); if(i<0)return v; slots[i]=v;}};
slots.fill(undefined);
const actor = (x,y,z,typeId='mzc:wall_art')=>({typeId,location:{x:x+.5,y,z:z+.5},isValid:true,
  remove(){ this.isValid=false; }});
const cafe = actor(0,2,-3);
const visitorVase = actor(0,1,-7,'mzc:vase_flower');
const actors = [cafe,visitorVase,actor(0,2,-10)];
const projections = ()=>actors.filter(a=>a!==cafe&&a!==visitorVase&&a.isValid);
const dim = {id:'minecraft:overworld',
  getEntities:({type})=>actors.filter(a=>a.typeId===type&&a.isValid),
  getBlock:p=>({typeId:p.y===-1&&p.z===6?'minecraft:dark_oak_planks':'minecraft:air',isAir:true,getComponent(){}}),
  runCommand(cmd){
    const [verb,x,y,z,id,state=''] = cmd.split(' ');
    if(verb==='setblock'&&id.startsWith('mzc:')){
      placed.push({x:+x,y:+y,z:+z,key:id.slice(4),state});
    }
    return {successCount:1};
  }};
function visitor(id){
  const tags=new Set(), bars=[];
  return {...store,id,typeId:'minecraft:player',dimension:dim,location:{x:0,y:-2,z:0},isValid:true,
    getComponent:k=>k==='minecraft:inventory'?{container:bag}:undefined,
    hasTag:t=>tags.has(t), addTag(t){if(tags.has(t))return false; tags.add(t);return true;}, removeTag:t=>tags.delete(t),
    bars,onScreenDisplay:{setActionBar:text=>bars.push(text)},
    getBlockFromViewDirection(){return this.hovered?{block:this.hovered}:undefined;},
    sendMessage(text){messages.push(text);}, teleport(p,opts){this.location=p;this.rotation=opts?.rotation;}};
}
const player=visitor('one'), viewers=[player];
const sample=(key,x=0)=>({typeId:'mzc:'+key,dimension:dim,x,y:1,z:-11,location:{x,y:1,z:-11}});
let time=6000, selection, buttons, searchTerm='mzc:book_and_quill_3';
const world = {...store,seed:23072016,getDimension:()=>dim,getTimeOfDay:()=>time,setTimeOfDay:t=>{time=t;},
  getPlayers:()=>viewers,
  beforeEvents:{playerInteractWithBlock:hook('click')},afterEvents:{playerInteractWithBlock:hook('afterClick'),playerLeave:hook('leave'),playerSpawn:hook('spawn')}};
const system = {currentTick:1,run:f=>f(),runTimeout:f=>f(),runInterval(fn,t){if(t===6)events.hints=fn;},afterEvents:{scriptEventReceive:hook('script')}};
class ItemStack { constructor(typeId){this.typeId=typeId;} }
class Form {
  labels=[];
  title(){return this;} body(){return this;} button(label){this.labels.push(label);return this;}
  textField(){return this;} submitButton(){return this;}
  async show(){
    if(!this.labels.length)return {formValues:[searchTerm]};
    buttons=this.labels;
    return selection===undefined?{canceled:true}:{selection};
  }
}
const modules = {'@minecraft/server':{world,system,ItemStack},
  '@minecraft/server-ui':{ActionFormData:Form,ModalFormData:Form}};
const context = vm.createContext({console:{warn:t=>warnings.push(t)}});
const catalog = new vm.SourceTextModule(catalogSource,{context});
const app = new vm.SourceTextModule(read('room.js')+'\nexport {directory, sampleID, failures};',{context});
await app.link(name=>name==='./catalog.js'?catalog:new vm.SyntheticModule(Object.keys(modules[name]),function(){
  for(const [key,value] of Object.entries(modules[name]))this.setExport(key,value);
},{context}));
await app.evaluate();
const {CAT,TAKE,G,VERSION} = catalog.namespace;
// The room's exhibit pages predate the 20 terrain blocks in Life. Account
// for them explicitly so a missing frame or another unlisted ID still fails.
const terrainOnly = [
  ...['birch','brick','mossy_stone_brick','nether_brick','quartz','red_nether_brick']
    .map(material=>'ctm_'+material+'_double_slab'),
  'ctm_chiseled_red_sandstone','ctm_chiseled_sandstone','ctm_chiseled_stone_bricks',
  'ctm_grass_path','ctm_red_sandstone','ctm_sandstone',
  ...['brick','cobblestone','end_stone_brick','mossy_cobblestone','mossy_stone_brick',
    'nether_brick','red_nether_brick','stone_brick'].map(material=>'je_'+material+'_wall'),
];
const blockIds=fs.readdirSync(new URL('../../packs/BP/blocks/',import.meta.url))
  .filter(file=>file.endsWith('.json')).map(file=>file.slice(0,-5));
assert.deepEqual([...Object.keys(CAT),...terrainOnly].sort(),blockIds.sort());
for(let i=0;i<6;i++)assert.ok(CAT['bed_'+i], 'Missing bed frame '+i);
assert.ok(G.every(group=>group.keys.length>0&&group.id!=='je_food'));
assert.ok(Object.keys(catalog.namespace.HINTS).every(key=>key in CAT));
const VASES = Array.from(catalog.namespace.VASES);
assert.equal(new Set(VASES).size,12);
assert.equal(Object.values(catalog.namespace.HINTS).filter(x=>x.includes("剪刀取叶")).length,7);
assert.equal(Object.values(catalog.namespace.HINTS).filter(x=>x.includes("持装饰点树叶")&&x.includes("生存挖回两件")).length,7);
assert.equal(Object.values(catalog.namespace.HINTS).filter(x=>x.includes("可平放、贴墙、贴顶")).length,6);
assert.deepEqual(VASES.slice(0,5),['flower_pot_1','terracotta_1','terracotta_0','terracotta_1a','bowl_6']);
for(const k of VASES)assert.match(catalog.namespace.HINTS[k],/持花.*换花.*空手取回/);
const WALL = Array.from(catalog.namespace.WALL);
const shelves = ['painting_decor_32','painting_decor_32a','painting_decor_32b'];
assert.deepEqual(WALL.slice(0,5),['torch_5_wall','spruce_leaves_2a','painting_2c','poppy_0_wall','red_tulip_0_wall']);
assert.deepEqual(WALL.slice(10,13),shelves);
assert.equal(new Set(WALL).size,438);
const page = ()=>JSON.parse(props.get('mzc:catalog'));
function checkUpright(){
  assert.ok(cafe.isValid);
  assert.ok(visitorVase.isValid);
  assert.equal(projections().length,0);
  assert.ok(placed.every(v=>!v.state.includes('"mzc:turn"')));
}
const choose = async (i,id) => {
  selection=i; placed.length=0;
  await app.namespace.directory(player);
  if(id)assert.equal(page().id,id,buttons[i]);
  checkUpright();
};
function click(typeId,key='painting_2'){
  const e={player,itemStack:{typeId},block:sample(key),cancel:false,isFirstEvent:true};
  events.click(e);
  return e.cancel;
}

async function checkFeedback(){
  // Separate script contexts share only the simulated player, as the two packs do.
  const bp=vm.createContext({});
  const mod=name=>new vm.SourceTextModule(read('../../packs/BP/scripts/'+name+'.js'),{context:bp});
  const signals=mod('feedback'), post=mod('post');
  const server=new vm.SyntheticModule(['world','system'],function(){
    this.setExport('world',{beforeEvents:{playerInteractWithBlock:hook('postClick')},afterEvents:{playerLeave:hook('postLeave')}});
    this.setExport('system',{...system,beforeEvents:{startup:hook('postStartup')}});
  },{context:bp});
  await post.link(name=>name==='./feedback.js'?signals:server);
  await post.evaluate();
  const {feedback}=signals.namespace;
  const components={};
  events.postStartup({blockComponentRegistry:{registerCustomComponent:(k,v)=>{components[k]=v;}}});
  const tag='mzc_gallery_feedback', other=visitor('two');
  feedback(other,'独立装饰包');
  assert.deepEqual(other.bars,['独立装饰包']);
  assert.ok(!other.hasTag(tag));
  viewers.push(other);
  events.spawn({player:other,initialSpawn:true});
  assert.ok(player.hasTag('mzc_gallery_user')&&other.hasTag('mzc_gallery_user'));
  const polls=n=>{for(let i=0;i<n;i++){system.currentTick+=6; events.hints();}};
  const book=sample('book_1');
  player.hovered=other.hovered=book;
  polls(1);
  assert.match(player.bars.at(-1),/mzc:book_1.*空手翻页/);
  player.bars.length=other.bars.length=0;

  // Empty-hand component callback without before/after click events in the guide.
  const previous=player.location;
  player.location=book.location;
  player.getGameMode=()=>'creative';
  book.dimension={id:dim.id,getBlock:()=>book,isChunkLoaded:()=>true,playSound(){},spawnParticle(){}};
  book.center=()=>({x:book.x+.5,y:book.y+.5,z:book.z+.5});
  const pose=page=>({getState:k=>({'minecraft:cardinal_direction':'north','mzc:page':page,'mzc:turn':0})[k],
    withState:(k,v)=>pose(v)});
  book.permutation=pose(0);
  book.setPermutation=v=>{book.permutation=v;};
  components['mzc:post'].onPlayerInteract({block:book,player});
  assert.match(player.bars[0],/燕子衔泥过/);
  assert.ok(player.hasTag(tag));
  polls(1);
  assert.ok(!player.hasTag(tag));
  assert.match(other.bars.at(-1),/mzc:book_1/);
  player.hovered=sample('book_1'); // New block wrapper, same sample.
  polls(24);
  assert.equal(player.bars.length,1,'guide overwrote the verse while still aiming');
  player.hovered=undefined;
  polls(1);
  player.hovered=book;
  polls(1);
  assert.match(player.bars.at(-1),/mzc:book_1/);

  // A quick turn before the next poll must not silence the newly targeted book.
  const click={player,block:book,isFirstEvent:true,cancel:false};
  events.click(click);
  events.postClick(click);
  player.location=previous;
  assert.match(player.bars.at(-1),/荷叶藏新雨/);
  player.hovered=sample('book_1',4);
  polls(14);
  assert.match(player.bars.at(-1),/荷叶藏新雨/);
  polls(1);
  assert.match(player.bars.at(-1),/mzc:book_1/);

  // Delayed result, then rapid updates. A shorter click cooldown must not cut it off.
  player.hovered=book;
  events.afterClick({player,block:book});
  polls(10);
  player.bars.length=0;
  feedback(player,'第一条');
  polls(10);
  feedback(player,'第二条');
  feedback(player,'最后一条');
  assert.deepEqual(player.bars,['第一条','第二条','最后一条']);
  polls(1);
  assert.ok(!player.hasTag(tag));
  events.afterClick({player,block:book});
  player.hovered=sample('book_1',4);
  polls(13); // 78 ticks after the latest signal was consumed.
  assert.equal(player.bars.length,3,'feedback window did not restart');
  polls(1);
  assert.match(player.bars.at(-1),/mzc:book_1/,'same decoration at a different position');
  feedback(player,'换展品');
  polls(1);
  player.hovered=sample('book_and_quill_1',4);
  polls(14);
  assert.match(player.bars.at(-1),/mzc:book_and_quill_1/,'replacement at the same position');
  // On rejoin both an active hold and a newer, unconsumed tag must be gone.
  feedback(player,'离开前');
  polls(1);
  feedback(player,'离开前的最后一条');
  events.spawn({player,initialSpawn:false});
  assert.ok(player.hasTag(tag));
  events.postLeave({playerId:player.id});
  events.leave({playerId:player.id});
  events.spawn({player,initialSpawn:true});
  assert.ok(!player.hasTag(tag));
  polls(1);
  assert.match(player.bars.at(-1),/mzc:book_and_quill_1/,'feedback survived rejoining');
  events.leave({playerId:other.id});
  viewers.pop();
}

events.spawn({player,initialSpawn:true});
assert.equal(player.selectedSlotIndex,8);
assert.deepEqual(slots.slice(5,8).map(v=>v.typeId),['minecraft:poppy','minecraft:red_tulip','minecraft:cornflower']);
assert.deepEqual(slots.slice(9,14).map(v=>v.typeId),['minecraft:apple','minecraft:oak_sign','minecraft:oak_leaves','minecraft:clock','minecraft:shears']);
assert.equal(slots[8],undefined);
assert.equal(page().id,'home_demo');
const street=placed.slice(-15).map(v=>v.key);
assert.deepEqual([street[2],street[7],street[12]],['painting_3b','painting_decor_51','egg_3']);
for(const k of street)assert.ok(catalog.namespace.HINTS[k],k);
const drawer=actor(0,2,-17,'mzc:drawer_store');
actors.push(drawer,actor(0,2,-10,'mzc:canvas'),actor(0,2,-17,'mzc:drawer_slide'));
assert.ok(click('minecraft:feather'));
assert.ok(drawer.isValid&&messages.at(-1).includes('抽屉'));
assert.equal(page().id,'home_demo');
drawer.remove();
assert.ok(click('minecraft:feather'));
assert.equal(projections().length,0);
assert.equal(page().id,'pocket_demo');
const pocket=placed.slice(-15).map(v=>v.key);
assert.deepEqual([pocket[2],pocket[7],pocket[12]],['barrel_0','glass_bottle_5','chest_2a']);
assert.ok(messages.some(t=>t.includes('33 件')&&t.includes('游园')));
actors.push(actor(0,2,-9,'mzc:peek'),actor(-8,1,-9,'mzc:pup'));
const carnival=[...pocket];
for(const n of [15,3]){
  const start=placed.length;
  assert.ok(click('minecraft:feather'));
  assert.equal(placed.length-start,n);
  carnival.push(...placed.slice(-n).map(v=>v.key));
  assert.equal(page().id,'pocket_demo');
  checkUpright();
}
assert.equal(new Set(carnival).size,33);
for(const k of carnival){
  assert.equal(CAT[k].mount,'floor',k);
  assert.equal(CAT[k].count,1,k);
  assert.ok(catalog.namespace.HINTS[k],k);
}
assert.ok(click('minecraft:feather'));
assert.equal(page().id,'studio_demo');
assert.ok(placed.some(v=>v.key==='painting_decor_32a'&&v.z===-3));
const studio=placed.slice(-15).map(v=>v.key);
assert.deepEqual(studio,[
  'painting_0d','painting_0a','painting_0','painting_0c','painting_0b',
  'oak_sapling_4','oak_sapling_5','oak_sapling_6','oak_sapling_7','oak_sapling_8',
  'sugar_1a','sugar_3','book_3','book_3a','book_4'
]);
assert.equal(player.rotation.x,-12.5);
assert.ok(messages.some(t=>t.includes('黑板')&&t.includes('擦除')));
assert.ok(messages.some(t=>t.includes('搜索「创作」')&&t.includes('26 件')));
assert.ok(messages.some(t=>t.includes('画框恢复')&&t.includes('录音')));
for(const [i,{key,x,y,z}] of placed.slice(-15).entries()){
  assert.equal(CAT[key].mount,i<5?'wall':'floor',key);
  assert.equal(CAT[key].count,1,key);
  assert.deepEqual([x,y,z],[4*(i%5-2),i<5?2:1,(i<5?-10:-9)-7*Math.floor(i/5)],key);
  assert.match(catalog.namespace.HINTS[key],/空手/,key);
}
actors.push(actor(0,2,-10,'mzc:chalk'),actor(0,1,-16,'mzc:topiary'));
assert.ok(click('minecraft:feather'));
assert.equal(player.rotation.x,7.5);
assert.equal(page().id,'fair_demo');
checkUpright();
const fair=placed.slice(-15).map(v=>v.key);
assert.equal(new Set(fair).size,15);
assert.deepEqual([fair[2],fair[7],fair[12]],['spruce_sapling_1','water_bottle_2','gunpowder_0']);
assert.ok(messages.some(t=>t.includes('白树')&&t.includes('雪人')));
assert.ok(messages.some(t=>t.includes('冰桶')&&t.includes('金框')&&t.includes('潜行')));
assert.ok(messages.some(t=>t.includes('火药')&&t.includes('压轴烟花')));
assert.ok(messages.some(t=>t.includes('搜索「雪夜」')&&t.includes('44 件')));
for(const [i,{key,x,y,z}] of placed.slice(-15).entries()){
  assert.equal(CAT[key].mount,'floor',key);
  assert.deepEqual([x,y,z],[4*(i%5-2),1,-9-7*Math.floor(i/5)],key);
  assert.equal(CAT[key].count,i===1||i===3?2:1,key);
  if(CAT[key].count>1)assert.equal(CAT[key].direction,'up',key);
  assert.match(catalog.namespace.HINTS[key],/空手/,key);
}
assert.ok(click('minecraft:feather'));
assert.equal(page().id,'travel_demo');
const travel=placed.slice(-15).map(v=>v.key);
assert.equal(new Set(travel).size,15);
assert.deepEqual([travel[2],travel[7],travel[12]],['crafting_table_5','leather_1','chest_10']);
assert.ok(messages.some(t=>t.includes('红蓝油漆罐')&&t.includes('小鱼')));
assert.ok(messages.some(t=>t.includes('蓝宝石')&&t.includes('潜行')));
for(const k of travel){
  assert.equal(CAT[k].mount,'floor',k);
  assert.equal(CAT[k].count,1,k);
  assert.match(catalog.namespace.HINTS[k],/空手/,k);
}
assert.ok(click('minecraft:feather'));
assert.equal(page().id,'kitchen_demo');
const kitchen=placed.slice(-15).map(v=>v.key);
assert.equal(new Set(kitchen).size,15);
assert.deepEqual([kitchen[2],kitchen[7],kitchen[3],kitchen[12]],['cauldron_3','sweet_berries_1','cauldron_2','heavy_weighted_pressure_plate_0']);
assert.ok(messages.some(t=>t.includes('接煎蛋')&&t.includes('潜行')));
for(const k of kitchen)assert.match(catalog.namespace.HINTS[k],/空手/);
for(const [key,duration] of [['cauldron_2',85],['heavy_weighted_pressure_plate_0',100]]){
  player.hovered=sample(key);
  events.afterClick({block:player.hovered,player});
  player.bars.length=0;
  system.currentTick+=duration-1;
  events.hints();
  assert.equal(player.bars.length,0,'timer or game prompt overwritten');
  system.currentTick++;
  events.hints();
  assert.ok(player.bars.at(-1).includes(player.hovered.typeId));
}
assert.ok(click('minecraft:paper'));
assert.equal(page().id,'travel_demo');
assert.deepEqual(placed.slice(-15).map(v=>v.key),travel);
assert.ok(click('minecraft:paper'));
assert.equal(page().id,'fair_demo');
assert.deepEqual(placed.slice(-15).map(v=>v.key),fair);
assert.ok(click('minecraft:paper'));
assert.deepEqual(placed.slice(-15).map(v=>v.key),studio);
await choose(0,'home_demo');
assert.match(buttons[0],/画里的小街/);
assert.deepEqual(placed.map(v=>v.key),street);
assert.equal(buttons[1],'会动的画 · 42 幅');
const paintings=[
  '1b 4g 3a 2d 3 2a 2b 2e 1d 5 4h 4j 6e 6f 4k',
  '1a 2f 7 1c 4f 6 6a 6b 6c 6d 5a 5b 4i 4e 4d',
  '1 2 7a 4 4a 4b 4c 3b 2c 5c 3c 8'
].map(row=>row.split(' ').map(id=>'painting_'+id));
assert.equal(new Set(paintings.flat()).size,42);
function checkCanvas(index){
  assert.deepEqual(page(),{id:'query',query:'动画',index});
  assert.equal(player.selectedSlotIndex,8);
  assert.equal(player.rotation.x,-12.5);
  assert.deepEqual(placed.map(v=>v.key),paintings[index]);
  assert.ok(messages.at(-1).includes((index+1)+' / 3'));
  assert.match(messages.at(-1),/空手.*潜行.*羽毛.*纸/);
  for(const [i,{key,x,y,z,state}] of placed.entries()){
    const m=CAT[key];
    assert.equal(m.mount,'wall',key);
    assert.match(catalog.namespace.HINTS[key],/空手/,key);
    assert.equal(state,'["minecraft:cardinal_direction"="'+m.face+'"]',key);
    assert.deepEqual([x,y,z],[4*(i%5-2)-(m.direction==='east'?1:0),
      m.count>1&&m.direction==='up'?1:2,-10-7*Math.floor(i/5)],key);
  }
  checkUpright();
}
player.selectedSlotIndex=0;
await choose(1,'query');
checkCanvas(0);
for(const [tool,indices] of [['feather',[1,2,0]],['paper',[2,1,0]]]){
  for(const index of indices){
    const {x,y,z}=placed[0];
    actors.push(actor(x,y,z,'mzc:canvas'));
    placed.length=0;
    player.selectedSlotIndex=tool==='feather'?1:2;
    assert.ok(click('minecraft:'+tool));
    checkCanvas(index);
  }
}
await choose(2,'pocket_demo');
assert.match(buttons[2],/口袋游园会/);
assert.deepEqual(placed.map(v=>v.key),pocket);
await choose(3,'studio_demo');
assert.match(buttons[3],/小小创作室/);
assert.deepEqual(placed.map(v=>v.key),studio);
await choose(4,'fair_demo');
assert.match(buttons[4],/雪夜集市/);
assert.deepEqual(placed.map(v=>v.key),fair);
await choose(5,'travel_demo');
assert.match(buttons[5],/旅人工坊/);
assert.deepEqual(placed.map(v=>v.key),travel);
await choose(6,'kitchen_demo');
assert.match(buttons[6],/炉边小厨/);
assert.deepEqual(placed.map(v=>v.key),kitchen);
assert.ok(click('minecraft:feather'));
assert.equal(page().id,'creek');
const creek=placed.slice(-15).map(v=>v.key);
assert.equal(new Set(creek).size,15);
assert.deepEqual([creek[2],creek[7],creek[12]],['water_bucket_3','fishing_rod_1','book_and_quill_1']);
for(const k of creek)assert.match(catalog.namespace.HINTS[k],/空手/);
assert.ok(click('minecraft:paper'));
assert.equal(page().id,'kitchen_demo');
assert.deepEqual(placed.slice(-15).map(v=>v.key),kitchen);
await choose(7,'creek');
assert.match(buttons[7],/花溪邮局/);
assert.deepEqual(placed.map(v=>v.key),creek);
await checkFeedback();
assert.ok(click('minecraft:feather'));
assert.equal(page().id,'moments');
const moments=placed.slice(-15).map(v=>v.key);
assert.equal(new Set(moments).size,15);
assert.deepEqual([moments[2],moments[7],moments[12]],['milk_bucket_3','cauldron_0a','book_and_quill_4']);
for(const k of moments)assert.match(catalog.namespace.HINTS[k],/空手/);
for(const k of [...creek,...moments]){
  assert.doesNotMatch(catalog.namespace.HINTS[k],/先点|先烧|哨响后|再点|秒内|寄信地点|选料|邮戳/);
  if(k==="book_and_quill_4")assert.match(catalog.namespace.HINTS[k],/亮灯顺序.*潜行退出/);
}
await choose(8,'moments');
assert.match(buttons[8],/茶香与星光/);
assert.deepEqual(placed.map(v=>v.key),moments);
assert.ok(click('minecraft:feather'));
assert.equal(page().id,'vases');
assert.ok(messages.some(t=>t.includes(VERSION)));
assert.ok(messages.some(t=>['插花','换花','空手','旋转杖'].every(word=>t.includes(word))));
assert.deepEqual(placed.slice(-12).map(v=>v.key),VASES);
actors.push(actor(0,1,-9,'mzc:vase_flower'));
// Remaining actions follow the showcase buttons; categories start after 18 actions.
const showcaseCount=9;
const action=(i,id)=>choose(showcaseCount+i,id);
await action(0,'vases');
assert.match(buttons[showcaseCount],/插花/);
assert.equal(buttons.length,G.length+showcaseCount+18);
assert.ok(buttons.every(label=>!label.includes('原尺寸')));
assert.deepEqual(placed.map(v=>v.key),VASES);
assert.deepEqual(placed.map(v=>v.x),[-8,-4,0,4,8,-8,-4,4,8,-4,0,4]);
assert.equal(slots.filter(v=>v?.typeId==='minecraft:poppy').length,1);
assert.equal(slots[8],undefined);
assert.equal(click('minecraft:poppy','terracotta_0'),false);
for(const {x,y,z} of placed)actors.push(actor(x,y,z,'mzc:vase_flower'));
assert.ok(click('minecraft:feather'));
assert.equal(page().id,'wall');
assert.ok(messages.some(t=>['第一排','烛台','红饰松枝','虞美人','红色郁金香'].every(word=>t.includes(word))));
assert.ok(messages.some(t=>t.includes('第三排')&&t.includes('调料架')));
checkUpright();
assert.deepEqual(placed.slice(-15).map(v=>v.key),WALL.slice(0,15));
assert.ok(click('minecraft:paper'));
assert.equal(page().id,'vases');
await action(1,'wall');
assert.match(buttons[showcaseCount+1],/壁挂试转/);
actors.push(actor(0,1,-10)); // Simulate a tilted painting before resetting the display.
assert.equal(click('mzc:wall_rotator'),false);
assert.equal(click('mzc:rotator'),false);
await action(1,'wall');
assert.equal(slots.filter(v=>v?.typeId==='mzc:wall_rotator').length,1);
const pages=Math.ceil(WALL.length/15);
let upright=0;
for(let p=0;p<pages;p++){
  assert.equal(page().index,p);
  assert.deepEqual(placed.map(row=>row.key),WALL.slice(p*15,p*15+15));
  checkUpright();
  for(const [i,{x,y,z,key,state}] of placed.entries()){
    const m=CAT[key];
    assert.equal(state,'["minecraft:cardinal_direction"="'+m.face+'"]',key);
    assert.equal(m.mount,'wall');
    assert.equal(x,-8+4*(i%5));
    assert.equal(z,-10-7*Math.floor(i/5)+(m.depth?1:0));
    assert.ok(y>=1&&y<=3&&m.count<=3&&(m.count===1||y===(m.direction==='up'?1:3)),key);
    upright++;
  }
  // A change of page must clean up an earlier tilt without touching the café.
  const {x,y,z}=placed.at(-1);
  actors.push(actor(x,y,z));
  placed.length=0;
  assert.ok(click('minecraft:feather'));
  checkUpright();
}
assert.equal(upright,WALL.length);
assert.equal(page().id,'life');
assert.equal(placed[6].key,'cake_1');
assert.equal(catalog.namespace.HINTS.cake_1,'品尝');
assert.ok(click('minecraft:paper'));
assert.deepEqual(page(),{id:'wall',index:pages-1});
checkUpright();
await action(8,'life');
await action(9,'wall');
await action(10);
assert.ok(player.location.z>0);
await action(5);
assert.equal(time,14500);
await action(7,'query');
assert.equal(placed[0].key,'book_and_quill_3');
for(const text of [' 动画 ','会动的画']){
  searchTerm=text;
  await action(7,'query');
  checkCanvas(0);
}
for(const message of ['canvas','动画']){
  placed.length=0;
  events.script({id:'mzc:gallery',message,sourceEntity:player});
  checkCanvas(0);
}
for(const [i,id] of Object.entries({2:'toys',3:'life',4:'beds',6:'links',11:'featured',
  12:'review',13:'shutters',14:'render',15:'front',17:'depth'}))await action(+i,id);
const before=slots.filter(Boolean).length;
await action(16);
assert.equal(slots.filter(Boolean).length,before+6);
assert.equal(slots[8],undefined);
for(const [i,g] of G.entries()){
  await action(18+i,g.id);
  assert.ok(buttons[showcaseCount+18+i].includes(g.title));
  assert.equal(placed[0].key,g.keys[0]);
}
// Shortcuts don't change the full category IDs (including "kitchen") in saves.
for(const [message,keys] of [['studio',studio],['fair',fair],['travel',travel],['kitchen',kitchen]]){
  placed.length=0;
  events.script({id:'mzc:gallery',message,sourceEntity:player});
  assert.equal(page().id,message+'_demo');
  assert.deepEqual(placed.map(v=>v.key),keys);
}
searchTerm=' 游园 ';
await action(7,'query');
assert.deepEqual(placed.map(v=>v.key),pocket);
for(const index of [1,2,0]){
  placed.length=0;
  assert.ok(click('minecraft:feather'));
  assert.equal(page().index,index);
  assert.deepEqual(placed.map(v=>v.key),carnival.slice(index*15,index*15+15));
}
// A studio search includes each playable instrument and branching book.
searchTerm=' 创作 ';
player.selectedSlotIndex=0;
await action(7,'query');
assert.equal(player.selectedSlotIndex,8);
assert.equal(player.rotation.x,-12.5);
assert.deepEqual(placed.map(v=>v.key),studio);
placed.length=0;
assert.ok(click('minecraft:feather'));
assert.equal(player.rotation.x,7.5);
assert.equal(page().index,1);
assert.equal(placed.length,11);
const extras=placed.map(v=>v.key);
assert.deepEqual(extras,['sugar_1','sugar_1b','sugar_5','sugar_5a','bucket_0','milk_bucket_2','book_4a','book_5','book_5a','book_6','book_6a']);
assert.equal(new Set([...studio,...extras]).size,26);
for(const k of extras){
  assert.equal(CAT[k].mount,'floor',k);
  assert.equal(CAT[k].count,1,k);
  assert.match(catalog.namespace.HINTS[k],/空手/,k);
}
placed.length=0;
assert.ok(click('minecraft:feather'));
assert.equal(page().index,0);
assert.deepEqual(placed.map(v=>v.key),studio);
placed.length=0;
events.script({id:'mzc:gallery',message:'小小创作室',sourceEntity:player});
assert.deepEqual(placed.map(v=>v.key),studio);
placed.length=0;
assert.ok(click('minecraft:paper'));
assert.deepEqual(placed.map(v=>v.key),extras);
// A market search loops over all three pages, independent of the opening tour.
searchTerm=' 雪夜 ';
player.selectedSlotIndex=0;
await action(7,'query');
assert.equal(player.selectedSlotIndex,8);
assert.deepEqual(placed.map(v=>v.key),fair);
const market=[...fair];
for(const [i,size] of [[1,15],[2,14],[0,15]]){
  placed.length=0;
  assert.ok(click('minecraft:feather'));
  assert.equal(page().id,'query');
  assert.equal(page().index,i);
  assert.equal(placed.length,size);
  checkUpright();
  if(i===0)assert.deepEqual(placed.map(v=>v.key),fair);
  else for(const [j,{key,x,y,z}] of placed.entries()){
    const m=CAT[key];
    assert.equal(m.count,1,key);
    const wall=m.mount==='wall';
    assert.deepEqual([x,y,z],[4*(j%5-2),wall?2:1,(wall?-10:-9)-7*Math.floor(j/5)],key);
    assert.match(catalog.namespace.HINTS[key],/空手/,key);
    market.push(key);
  }
}
assert.equal(new Set(market).size,44);
assert.deepEqual([market[22],market[32]],['painting_decor_90','totem_of_undying_0']);
placed.length=0;
events.script({id:'mzc:gallery',message:'雪夜集市',sourceEntity:player});
assert.deepEqual(placed.map(v=>v.key),fair);
placed.length=0;
assert.ok(click('minecraft:paper'));
assert.deepEqual(placed.map(v=>v.key),market.slice(30));
placed.length=messages.length=0;
player.selectedSlotIndex=0;
events.spawn({player,initialSpawn:true});
assert.equal(placed.length,0);
assert.equal(player.selectedSlotIndex,8);
assert.ok(messages.some(t=>t.includes('雪夜集市')&&t.includes('3 / 3')&&t.includes('14 件')));
assert.ok(click('minecraft:feather'));
assert.deepEqual(placed.map(v=>v.key),fair);
// The nine standard exhibits remain searchable and use the normal single-cell display.
const single=['birch_sapling_4','fern_1','fern_2','fern_3','fern_4','painting_3','painting_3a','painting_3b','painting_3c'];
for(const key of single){
  const m=CAT[key];
  assert.equal(m.count,1,key);
  assert.equal(WALL.includes(key),key.startsWith('painting_'),key);
  assert.ok(G.some(group=>group.keys.includes(key)),key);
  placed.length=0;
  events.script({id:'mzc:gallery',message:m.zh,sourceEntity:player});
  assert.equal(page().id,'query');
  assert.deepEqual(placed.map(v=>v.key),[key]);
  assert.equal(placed[0].state,'["minecraft:cardinal_direction"="'+m.face+'"]',key);
}
// Existing saves retain their shelves and page ID even when the menu order changes.
props.set('mzc:catalog',JSON.stringify({id:'travel_demo',index:0}));
placed.length=messages.length=0;
events.spawn({player,initialSpawn:true});
assert.equal(placed.length,0);
assert.ok(messages.some(t=>t.includes('旅人工坊')));
assert.ok(click('minecraft:paper'));
assert.deepEqual(placed.map(v=>v.key),fair);
// An older save can resume on a retired page. Keep the shelves intact until the visitor changes pages.
for (const id of ['full','je_food']) {
  props.set('mzc:catalog',JSON.stringify({id,index:0}));
  placed.length=0;
  events.spawn({player,initialSpawn:true});
  assert.equal(placed.length,0);
  assert.ok(click('minecraft:feather'));
  assert.deepEqual(placed.map(v=>v.key),street);
}
player.isSneaking=true;
for(const key of Object.keys(CAT)){
  const expected='mzc:'+(TAKE[key]||key);
  assert.equal(app.namespace.sampleID('mzc:'+key),expected);
  slots.fill(undefined);
  assert.ok(click('minecraft:compass',key));
  assert.equal(slots[0].typeId,expected);
}
assert.deepEqual(warnings,[]);
assert.equal(app.namespace.failures,0);
console.log({version:VERSION,buttons:buttons.length,groups:G.length,samples:Object.keys(CAT).length,merged:Object.keys(TAKE).length,vases:VASES.length,walls:WALL.length,upright,pages,paintings:paintings.flat().length});
