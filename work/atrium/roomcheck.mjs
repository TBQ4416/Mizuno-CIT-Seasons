// node --experimental-vm-modules work/atrium/roomcheck.mjs
// Exercise the real room guide with a simulated inventory, UI and command sink.
import vm from 'node:vm';
import fs from 'node:fs';
import assert from 'node:assert/strict';

const read = path => fs.readFileSync(new URL(path, import.meta.url), 'utf8');
const data = Object.fromEntries(['CAT','HINTS','TAKE','SPECIAL'].map(k => [k, JSON.parse(read('build/'+k+'.json'))]));
const {CAT, TAKE} = data;
const groups = Object.groupBy(Object.keys(CAT), k => CAT[k].group);
const G = Object.entries(groups).map(([id,keys]) => ({id,keys,title:'Group '+id}));
const WALL = Object.keys(JSON.parse(read('../../packs/BP/scripts/wall_data.js').split('views=')[1].trim().replace(/;$/, '')));
const VERSION = JSON.parse(read('../../packs/BP/manifest.json')).header.version.join('.');

const props = new Map(), events = {}, slots = Array(36), warnings = [], placed = [];
const hook = name => ({subscribe(fn){ events[name] = fn; }});
const store = {getDynamicProperty:k=>props.get(k), setDynamicProperty:(k,v)=>props.set(k,v)};
const bag = {size:slots.length, getItem:i=>slots[i], setItem:(i,v)=>{slots[i]=v;},
  addItem(v){const i=slots.indexOf(undefined); if(i<0)return v; slots[i]=v;}};
slots.fill(undefined);
const actors = [-9.5, -2.5].map(z=>({typeId:'mzc:wall_art', location:{x:.5,y:2,z}, isValid:true,
  remove(){ this.isValid=false; }}));
const dim = {id:'minecraft:overworld',
  getEntities:({type})=>actors.filter(a=>a.typeId===type&&a.isValid),
  getBlock:p=>({typeId:p.y===-1&&p.z===6?'minecraft:dark_oak_planks':'minecraft:air',isAir:true,getComponent(){}}),
  runCommand(cmd){
    const [verb,x,y,z,id] = cmd.split(' ');
    if(verb==='setblock'&&id.startsWith('mzc:')) placed.push({x:+x,y:+y,z:+z,key:id.slice(4)});
    return {successCount:1};
  }};
const player = {...store,id:'one',typeId:'minecraft:player',dimension:dim,location:{x:0,y:-2,z:0},
  getComponent:k=>k==='minecraft:inventory'?{container:bag}:undefined,
  hasTag:()=>true, sendMessage(){}, teleport(p){this.location=p;}};
let time=6000, selection, buttons;
const world = {...store,seed:23072016,getDimension:()=>dim,getTimeOfDay:()=>time,setTimeOfDay:t=>{time=t;},
  beforeEvents:{playerInteractWithBlock:hook('click')},afterEvents:{playerLeave:hook('leave'),playerSpawn:hook('spawn')}};
const system = {currentTick:1,run:f=>f(),runTimeout:f=>f(),runInterval(){},afterEvents:{scriptEventReceive:hook('script')}};
class ItemStack { constructor(typeId){this.typeId=typeId;} }
class Form {
  labels=[];
  title(){return this;} body(){return this;} button(label){this.labels.push(label);return this;}
  textField(){return this;} submitButton(){return this;}
  async show(){
    if(!this.labels.length)return {formValues:['mzc:book_and_quill_3']};
    buttons=this.labels;
    return selection===undefined?{canceled:true}:{selection};
  }
}
const modules = {'./catalog.js':{...data,G,WALL,VERSION},'@minecraft/server':{world,system,ItemStack},
  '@minecraft/server-ui':{ActionFormData:Form,ModalFormData:Form}};
const context = vm.createContext({console:{warn:t=>warnings.push(t)}});
const app = new vm.SourceTextModule(read('room.js')+'\nexport {directory, sampleID, failures};',{context});
await app.link(name=>new vm.SyntheticModule(Object.keys(modules[name]),function(){
  for(const [key,value] of Object.entries(modules[name]))this.setExport(key,value);
},{context}));
await app.evaluate();
const page = ()=>JSON.parse(props.get('mzc:catalog'));
const choose = async (i,id) => {
  selection=i; placed.length=0;
  await app.namespace.directory(player);
  if(id)assert.equal(page().id,id,buttons[i]);
};
function click(typeId,key='painting_2'){
  const e={player,itemStack:{typeId},block:{typeId:'mzc:'+key},cancel:false,isFirstEvent:true};
  events.click(e);
  return e.cancel;
}

events.spawn({player,initialSpawn:true});
assert.equal(slots[player.selectedSlotIndex].typeId,'mzc:wall_rotator');
assert.equal(slots[8],undefined);
assert.equal(page().id,'wall');
assert.equal(click('mzc:wall_rotator'),false);
assert.equal(click('mzc:rotator'),false);
await choose(0,'wall');
assert.match(buttons[0],/壁挂试转/);
assert.equal(buttons.length,G.length+18);
assert.equal(slots.filter(v=>v?.typeId==='mzc:wall_rotator').length,1);
assert.deepEqual(actors.map(a=>a.isValid),[false,true]); // shelf cleared, café preserved
const pages=Math.ceil(WALL.length/15);
for(let p=0;p<pages;p++){
  assert.equal(page().index,p);
  assert.deepEqual(placed.map(row=>row.key),WALL.slice(p*15,p*15+15));
  for(const [i,{x,y,z,key}] of placed.entries()){
    const m=CAT[key];
    assert.equal(m.mount,'wall');
    assert.equal(x,-8+4*(i%5));
    assert.equal(z,-10-7*Math.floor(i/5)+(m.depth?1:0));
    assert.ok(y>=1&&y<=3&&m.count<=3&&(m.count===1||y===(m.direction==='up'?1:3)),key);
  }
  placed.length=0;
  assert.ok(click('minecraft:feather'));
}
assert.equal(page().id,'life');
assert.ok(click('minecraft:paper'));
assert.deepEqual(page(),{id:'wall',index:pages-1});
await choose(7,'life');
await choose(8,'wall');
await choose(9);
assert.ok(player.location.z>0);
await choose(4);
assert.equal(time,14500);
await choose(6,'query');
assert.equal(placed[0].key,'book_and_quill_3');
for(const [i,id] of Object.entries({1:'toys',2:'life',3:'beds',5:'links',10:'featured',11:'full',
  12:'review',13:'shutters',14:'render',15:'front',17:'depth'}))await choose(+i,id);
const before=slots.filter(Boolean).length;
await choose(16);
assert.equal(slots.filter(Boolean).length,before+6);
for(const [i,g] of G.entries()){
  await choose(18+i,g.id);
  assert.ok(buttons[18+i].includes(g.title));
  assert.equal(placed[0].key,g.keys[0]);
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
console.log({buttons:buttons.length,groups:G.length,samples:Object.keys(CAT).length,merged:Object.keys(TAKE).length,walls:WALL.length,pages});
