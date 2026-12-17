// node --experimental-vm-modules work/atrium/kitchencheck.mjs
// Replay player input against the unmodified pack script on a deterministic tick clock.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const read=file=>fs.readFileSync(new URL("../../packs/"+file,import.meta.url),"utf8");
const events={},hook=name=>({subscribe(fn){events[name]=fn;}});
const jobs=new Map(),blocks=new Map(),particles=[],sounds=[];
const system={
    currentTick:100,beforeEvents:{startup:hook("startup")},
    run:fn=>system.runTimeout(fn,1),
    runTimeout(fn,delay){
        const tick=system.currentTick+Math.max(1,delay);
        if(!jobs.has(tick))jobs.set(tick,[]);
        jobs.get(tick).push(fn);
    }
};
function advance(ticks){
    assert(Number.isInteger(ticks)&&ticks>=0);
    for(let i=0;i<ticks;i++){
        const t=++system.currentTick;
        for(const job of jobs.get(t)??[])job();
        jobs.delete(t);
    }
}
let timeOfDay=6000;
const world={beforeEvents:{playerInteractWithBlock:hook("click")},afterEvents:{playerLeave:hook("leave")},
    getTimeOfDay:()=>timeOfDay};
class MolangVariableMap {
    setFloat(k,v){assert(Number.isFinite(v));this[k]=v;}
}
const api={system,world,MolangVariableMap};
const context=vm.createContext({});
const script=new vm.SourceTextModule(read("BP/scripts/kitchen.js"),{context});
await script.link(name=>{
    if(name==="./feedback.js")return new vm.SourceTextModule(read("BP/scripts/feedback.js"),{context});
    assert.equal(name,"@minecraft/server");
    return new vm.SyntheticModule(Object.keys(api),function(){
        for(const [k,v] of Object.entries(api))this.setExport(k,v);
    },{context});
});
await script.evaluate();
const components={};
events.startup({blockComponentRegistry:{registerCustomComponent(key,component){components[key]=component;}}});
const kitchen=components["mzc:kitchen"];
assert(kitchen);
const dim={
    id:"minecraft:overworld",getBlock:l=>blocks.get(l.x),isChunkLoaded:()=>true,
    playSound(id,pos,options){sounds.push({id,pos,pitch:options?.pitch,tick:system.currentTick});},
    spawnParticle(id,pos,vars){particles.push({id,pos,vars,tick:system.currentTick});}
};
function player(id){
    const messages=[];
    return {id,messages,dimension:dim,isValid:true,selectedSlotIndex:8,
        getGameMode:()=>"survival",getComponent:()=>({container:{getItem:()=>undefined}}),
        sendMessage:text=>messages.push(text),onScreenDisplay:{setActionBar:text=>messages.push(text)},
        playSound:(name,opts)=>dim.playSound(name,id,opts)};
}
const one=player("one"),two=player("two");
const face="minecraft:cardinal_direction",turn="mzc:turn";
function stand(key,x,facing="north",step=0){
    const pos={x,y:64,z:-7};
    const states={[face]:facing,[turn]:step};
    const b={...pos,key,location:pos,dimension:dim,typeId:"mzc:"+key,permutation:{getState:k=>states[k]},
        center:()=>({x:x+.5,y:64.5,z:-6.5})};
    assert(JSON.parse(read("BP/blocks/"+key+".json"))["minecraft:block"].components["mzc:kitchen"],key);
    blocks.set(x,b);
    kitchen.onPlace?.({block:b});
    return b;
}
function remove(block){
    kitchen.onBreak?.({block});
    blocks.delete(block.x);
}
const middle={x:.5,y:.2,z:.5};
function tap(block,{player=one,sneak=false,hit=middle,component=false}={}){
    player.location={x:block.x+.5,y:block.y-1,z:block.z+2.3};
    player.isSneaking=sneak;
    const e={block,player,faceLocation:hit,isFirstEvent:true,cancel:false};
    if(component)kitchen.onPlayerInteract(e);
    else{
        events.click(e);
        assert(e.cancel,block.key);
    }
    advance(1);
}
const pan="cauldron_2",scale="heavy_weighted_pressure_plate_0",plate="bowl_5c";
const eggs=()=>particles.filter(p=>p.id==="mzc:kitchen_egg");

// Hit the plate's two raised edges and its centre from directly above. Use
// the actual models and BP transformations rather than the input code's yaw.
const bp=JSON.parse(read("BP/blocks/"+plate+".json"))["minecraft:block"];
const pick=condition=>bp.permutations.find(p=>p.condition===condition)?.components;
function plateTargets(axis,step){
    const spin=pick("q.block_state('"+face+"') == '"+axis+"'")?.["minecraft:transformation"].rotation[1]??0;
    const cfg=pick("q.block_state('"+turn+"') == "+step)??bp.components;
    const model=cfg["minecraft:geometry"].slice("geometry.mzc.".length);
    const [geo]=JSON.parse(read("RP/models/blocks/mzc/"+model+".geo.json"))["minecraft:geometry"];
    const yaw=(geo.bones[0].rotation?.[1]??0)-spin;
    const a=yaw*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
    const hits=[3,0,4].map(i=>{
        const cube=geo.bones.at(-1).cubes[i];
        const [u,,v]=cube.origin.map((x,j)=>(x+cube.size[j]/2)/16);
        return {x:.5-u*c-v*s,y:cfg["minecraft:selection_box"].size[1]/16,z:.5-u*s+v*c};
    });
    return {yaw,hits};
}

const angles=new Set();
let pitches;
for(const facing of ["north","east","south","west"])for(let turn=0;turn<4;turn++){
    const b=stand(plate,-2,facing,turn);
    const {yaw,hits}=plateTargets(facing,turn);
    angles.add((yaw+360)%360);
    const notes=hits.map((hit,i)=>{
        const before=sounds.length;
        tap(b,{hit,component:i===1});
        assert.equal(sounds.length,before+1,"expect one note per tap");
        advance(5);
        return sounds.at(-1).pitch;
    });
    assert(notes[0]<notes[1]&&notes[1]<notes[2],"expected low to high from left to right");
    pitches??=notes;
    assert.deepEqual(notes,pitches,"wrong plate keys at "+yaw+" degrees");
    remove(b);
}
assert.equal(angles.size,16);
const music=stand(plate,-2,"west",3);
const {hits}=plateTargets("west",3);
const phrase=[0,0,2,2,1,1,2,0,1,2,0,1,0,2,1];
for(const [i,n] of phrase.entries()){
    tap(music,{hit:hits[n]});
    advance(i%3===0?9:4);
}
const beforeReplay=sounds.length;
const intervals=notes=>notes.slice(1).map((s,i)=>s.tick-notes[i].tick);
const rhythm=intervals(sounds.slice(-12));
tap(music,{sneak:true});
assert.match(one.messages.at(-1),/回放 12 音/);
advance(100);
assert.deepEqual(sounds.slice(beforeReplay).map(s=>s.pitch),phrase.slice(-12).map(n=>pitches[n]));
assert.deepEqual(intervals(sounds.slice(beforeReplay)),rhythm);
tap(music,{sneak:true,player:two});
assert.match(two.messages.at(-1),/先空手/);
tap(music,{sneak:true});
advance(12);
remove(music);
const stopped=sounds.length;
advance(100);
assert.equal(sounds.length,stopped,"notes played after removal");

const panBlock=stand(pan,3);
function launch(b,player=one){
    const previous=eggs().length;
    tap(b,{player});
    assert.equal(eggs().length,previous+1,"new game must emit one egg");
}
// Holding the button or using a tool must not start another game.
const held={block:panBlock,player:one,itemStack:{typeId:"mzc:rotator"},cancel:false};
events.click(held);
assert(!held.cancel);
events.click({block:panBlock,player:one,isFirstEvent:false});
advance(4);
assert.equal(eggs().length,0);
launch(panBlock);
// The matching component notification a tick later is not an early catch.
kitchen.onPlayerInteract({block:panBlock,player:one,faceLocation:middle});
for(const [i,length] of [36,31,26].entries()){
    const flight=eggs().at(-1);
    assert.equal(flight.vars["variable.duration"],length/20);
    const green=Math.ceil(.8*length);
    // Include both ends of the timing window. Input is applied one tick later.
    const catchAt=[green,length,length+5][i];
    advance(green-1);
    assert.doesNotMatch(one.messages.at(-1),/§a§l接！/);
    advance(catchAt-green);
    tap(panBlock);
    assert.match(one.messages.at(-2),/§a§l接！/);
    assert.match(one.messages.at(-1),/接住/);
    if(i!==2){
        advance(flight.tick+length+12-system.currentTick);
        assert.equal(eggs().length,i+2);
    }
}
advance(60);
assert.equal(eggs().length,3);
assert.match(one.messages.at(-1),/三|过关/);

launch(panBlock);
advance(Math.ceil(36*.8)-2);
tap(panBlock);
assert.match(one.messages.at(-1),/早/);
advance(55);
const missed=eggs().length;
launch(panBlock);
advance(50);
assert.match(one.messages.at(-1),/慢|晚|没接/);
assert.equal(eggs().length,missed+1);
launch(panBlock);
tap(panBlock,{player:two});
assert.match(two.messages.at(-1),/其他人在用/);
tap(panBlock,{sneak:true});
assert.match(one.messages.at(-1),/退出/);
launch(panBlock,two);
events.leave({playerId:two.id});
launch(panBlock);
remove(panBlock);
const another=stand(pan,3);
launch(another,two);
advance(3);
tap(another,{player:two,sneak:true});
assert.match(two.messages.at(-1),/退出/);
const quiet=[particles.length,sounds.length,one.messages.length,two.messages.length];
advance(100);
assert.deepEqual([particles.length,sounds.length,one.messages.length,two.messages.length],quiet);

const timer=stand(scale,0);
for(const label of ["10 秒","30 秒","1 分钟","3 分钟","10 秒"]){
    tap(timer);
    assert(one.messages.at(-1).includes("计时 "+label),one.messages.at(-1));
    advance(6);
}
tap(timer,{player:two,sneak:true});
assert.match(two.messages.at(-1),/其他人在用/);
tap(timer,{sneak:true});
assert.match(one.messages.at(-1),/取消/);
const silent=sounds.length;
advance(3601);
assert.equal(sounds.length,silent,"cancelled or superseded alarm rang");
tap(timer,{component:true});
const start=system.currentTick;
advance(59);
tap(timer);
assert.match(one.messages.at(-1),/还剩 7 秒/);
advance(139);
assert.equal(system.currentTick,start+199);
assert.match(one.messages.at(-1),/厨房计时 +1/);
advance(1);
assert.match(one.messages.at(-1),/计时到，已过 10 秒/);
advance(5);
assert.deepEqual(sounds.slice(silent).map(s=>s.id),["note.xylophone","note.hat","note.hat","note.hat","note.bell","note.bell"]);

// Simulate an exhibit change that bypasses the player-break hook.
tap(timer);
blocks.delete(timer.x);
const interrupted=sounds.length;
advance(205);
assert.equal(sounds.length,interrupted);

const cup=stand("milk_bucket_4",1);
for(const [tick,time,tea] of [[0,"06∶00","晨光"],[6000,"12∶00","午后"],[10000,"16∶00","晚霞"],
        [17999,"23∶59","月下"],[18000,"00∶00","月下"],[23999,"05∶59","晨光"]]){
    timeOfDay=tick;
    tap(cup);
    const msg=one.messages.at(-1);
    assert(msg.includes(time)&&msg.includes(tea),msg);
    advance(25);
}
advance(600);
assert.equal(jobs.size,0);
if(process.argv.includes("--preview")){
    // Feed the offline renderer the same positions, phases and launch times
    // the actual component emits. Capture one unassisted flip and one phrase.
    const trace={};
    for(const key of [pan,"honey_bottle_1","cauldron_6",plate,"barrel_2"]){
        const b=stand(key,0), start=system.currentTick+1;
        particles.length=0;
        if(key===plate){
            for(const x of [.1,.5,.9,.5,.1,.9,.5,.9]){
                tap(b,{hit:{x,y:.25,z:.5}});
                advance(5);
            }
        }else tap(b);
        advance(60);
        trace[key]=particles.filter(e=>e.id.startsWith("mzc:kitchen_")).map(e=>({
            name:e.id.slice("mzc:kitchen_".length),tick:e.tick-start,
            origin:[e.pos.x-.5,e.pos.y-64,e.pos.z+6.5],params:e.vars??{}
        }));
        remove(b);
    }
    assert.deepEqual(Object.values(trace).map(events=>events.length),[1,2,16,8,28]);
    console.log(JSON.stringify(trace));
}else console.log("Kitchen: 16 plate orientations, 12-note rhythmic replay, 3 egg catches, timing edges, exit, ownership, replacement, 4 timer settings and 6 tea times OK");
