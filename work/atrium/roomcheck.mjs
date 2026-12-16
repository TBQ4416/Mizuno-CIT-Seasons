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
files["scripts/wall_data.js"] = (bp/"scripts/wall_data.js").read_bytes()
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
const actor = (x,y,z)=>({typeId:'mzc:wall_art',location:{x:x+.5,y,z:z+.5},isValid:true,
  remove(){ this.isValid=false; }});
const cafe = actor(0,2,-3);
const actors = [cafe,actor(0,2,-10)];
const projections = ()=>actors.filter(a=>a!==cafe&&a.isValid);
const dim = {id:'minecraft:overworld',
  getEntities:({type})=>actors.filter(a=>a.typeId===type&&a.isValid),
  getBlock:p=>({typeId:p.y===-1&&p.z===6?'minecraft:dark_oak_planks':'minecraft:air',isAir:true,getComponent(){}}),
  runCommand(cmd){
    const [verb,x,y,z,id,state=''] = cmd.split(' ');
    if(verb==='setblock'&&id.startsWith('mzc:')){
      const projected=state.includes('"mzc:turn"=4');
      placed.push({x:+x,y:+y,z:+z,key:id.slice(4),state,projected});
      if(projected)actors.push(actor(+x,+y,+z));
    }
    return {successCount:1};
  }};
const player = {...store,id:'one',typeId:'minecraft:player',dimension:dim,location:{x:0,y:-2,z:0},
  getComponent:k=>k==='minecraft:inventory'?{container:bag}:undefined,
  hasTag:()=>true, sendMessage(text){messages.push(text);}, teleport(p){this.location=p;}};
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
const WALL = Array.from(catalog.namespace.WALL);
const shelves = ['painting_decor_32','painting_decor_32a','painting_decor_32b'];
assert.deepEqual(Array.from(catalog.namespace.NATIVE_WALL),shelves);
assert.deepEqual(WALL.slice(0,5),['item_frame_0','torch_0_wall','painting_2c','clock_0b','painting_0a']);
assert.deepEqual(WALL.slice(10,13),shelves);
assert.equal(new Set(WALL).size,438);
const page = ()=>JSON.parse(props.get('mzc:catalog'));
function checkOtherPage(){
  assert.ok(cafe.isValid);
  assert.equal(projections().length,0);
  assert.ok(placed.every(v=>!v.state.includes('"mzc:turn"')));
}
const choose = async (i,id) => {
  selection=i; placed.length=0;
  await app.namespace.directory(player);
  if(id)assert.equal(page().id,id,buttons[i]);
  if(page().id!=='wall')checkOtherPage();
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
assert.ok(messages.some(t=>t.includes(VERSION)));
assert.ok(messages.some(t=>t.includes('第三排')&&t.includes('调料架')));
assert.ok(placed.some(v=>v.key==='painting_decor_32a'&&v.z===-3));
assert.ok(placed.filter(v=>v.z>=-3).every(v=>!v.state.includes('"mzc:turn"')));
assert.deepEqual(placed.slice(-15).map(v=>v.key),WALL.slice(0,15));
assert.equal(projections().length,12);
const initial=projections();
assert.equal(click('mzc:wall_rotator'),false);
assert.equal(click('mzc:rotator'),false);
await choose(0,'wall');
assert.match(buttons[0],/壁挂试转/);
assert.equal(buttons.length,G.length+18);
assert.equal(slots.filter(v=>v?.typeId==='mzc:wall_rotator').length,1);
assert.ok(initial.every(a=>!a.isValid));
const pages=Math.ceil(WALL.length/15);
let projectedCount=0;
for(let p=0;p<pages;p++){
  assert.equal(page().index,p);
  assert.deepEqual(placed.map(row=>row.key),WALL.slice(p*15,p*15+15));
  const previous=projections();
  assert.equal(previous.length,placed.filter(v=>v.projected).length);
  projectedCount+=previous.length;
  for(const [i,{x,y,z,key,state}] of placed.entries()){
    const m=CAT[key];
    const turn=shelves.includes(key)?'':',"mzc:turn"=4';
    assert.equal(state,'["minecraft:cardinal_direction"="'+m.face+'"'+turn+']',key);
    assert.equal(m.mount,'wall');
    assert.equal(x,-8+4*(i%5));
    assert.equal(z,-10-7*Math.floor(i/5)+(m.depth?1:0));
    assert.ok(y>=1&&y<=3&&m.count<=3&&(m.count===1||y===(m.direction==='up'?1:3)),key);
  }
  placed.length=0;
  assert.ok(click('minecraft:feather'));
  assert.ok(previous.every(a=>!a.isValid),'stale projections on page '+(p+1));
  assert.ok(cafe.isValid);
}
assert.equal(projectedCount,435);
assert.equal(page().id,'life');
checkOtherPage();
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
console.log({version:VERSION,buttons:buttons.length,groups:G.length,samples:Object.keys(CAT).length,merged:Object.keys(TAKE).length,walls:WALL.length,projectedCount,pages});
