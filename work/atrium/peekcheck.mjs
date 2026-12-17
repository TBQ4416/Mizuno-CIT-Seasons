// node --experimental-vm-modules work/atrium/peekcheck.mjs
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const read=file=>fs.readFileSync(new URL("../../packs/"+file,import.meta.url),"utf8");
const events={},hook=k=>({subscribe:f=>events[k]=f});
const queue=[],sounds=[],bars=[];
const world={beforeEvents:{playerInteractWithBlock:hook("tap")},afterEvents:{playerLeave:hook("leave"),entityLoad:hook("load")}};
const system={
    currentTick:0,beforeEvents:{startup:hook("init")},
    run(fn){this.runTimeout(fn,1);},
    runTimeout(fn,n){queue.push({fn,t:this.currentTick+n});queue.sort((a,b)=>a.t-b.t);}
};
function wait(n){
    while(n--){
        system.currentTick++;
        while(queue[0]?.t===system.currentTick)queue.shift().fn();
    }
}
const api={world,system},context=vm.createContext({});
const module=name=>new vm.SourceTextModule(read("BP/scripts/"+name+".js"),{context});
const app=module("peek");
await app.link(name=>name==="./feedback.js"?module("feedback"):new vm.SyntheticModule(Object.keys(api),function(){
    for(const [k,v] of Object.entries(api))this.setExport(k,v);
},{context}));
await app.evaluate();
let hookBlock,block,loaded=true,mode="survival",slot,roof=false;
const actors=new Set();
events.init({blockComponentRegistry:{registerCustomComponent(id,registry){
    assert.equal(id,"mzc:peek");
    hookBlock=registry;
}}});
const dimension={id:"overworld",isChunkLoaded:()=>loaded,getBlock:()=>block,
    spawnEntity(typeId,location){
        const props=new Map();
        const e={id:system.currentTick,typeId,location,isValid:true,
            getProperty:k=>props.get(k),setProperty:(k,v)=>props.set(k,v),
            remove(){this.isValid=false;actors.delete(this);}};
        actors.add(e);
        return e;
    },
    playSound:(id,pos,data)=>sounds.push([system.currentTick,id,data.pitch])};
function visitor(id){
    const saved=new Map();
    return {id,dimension,isValid:true,inputInfo:{},location:{x:.5,y:1,z:2.5},
        getComponent:()=>({container:{getItem:()=>slot}}),getGameMode:()=>mode,
        getHeadLocation(){return this.location;},getViewDirection(){return this.ray;},
        getRotation(){return {y:180};},
        getDynamicProperty:key=>saved.get(key),setDynamicProperty:(k,v)=>saved.set(k,v),
        onScreenDisplay:{setActionBar:text=>bars.push([id,text])}};
}
const p=visitor("a"),q=visitor("b");
function place(k,angle=0){
    const states={"minecraft:cardinal_direction":["north","east","south","west"][(angle+1>>2)%4],
        "mzc:turn":angle%4};
    block={dimension,above:()=>({isAir:!roof}),typeId:"mzc:"+k,x:0,y:1,z:0,location:{x:0,y:1,z:0},
        center:()=>({x:.5,y:1.5,z:.5}),permutation:{getState:name=>states[name]}};
    hookBlock.onPlace({block});
    sounds.length=bars.length=0;
}
// Deliberately aim the touch crosshair at the opposite side of the actual tap.
function tap(who=p,lane=1,sneak=false,angle=0,touch=false,route=0){
    const a=angle*Math.PI/8,c=Math.cos(a),s=Math.sin(a),u=(lane-1)*.19;
    who.location={x:.5+s*2,y:1.6,z:.5+c*2};
    who.inputInfo.lastInputModeUsed=touch?"Touch":"KeyboardAndMouse";
    who.isSneaking=sneak;
    who.ray={x:-2*s+c*(touch?-u:u),z:-2*c-s*(touch?-u:u)};
    const e={player:who,block,itemStack:slot,faceLocation:{x:.5+c*u,z:.5-s*u}};
    if(route!==1)events.tap(e);
    if(route!==2)hookBlock.onPlayerInteract(e);
    return e.cancel;
}
const here=()=>{assert.equal(actors.size,1);return [...actors][0];};
const keys=["0","1"].flatMap(n=>["","a","b","c","d"].map(suffix=>"barrel_"+n+suffix));
let runs=0;
for(const k of keys)for(let i=0;i<16;i++)for(const touch of [true,false]){
    place(k,i);
    assert.equal(tap(p,1,false,i,touch),true);
    wait(6);
    const a=i*Math.PI/8;
    let prev;
    for(let round=0;round<5;round++){
        const e=here();
        assert.equal(e.typeId,"mzc:peek");
        assert.equal(e.getProperty("mzc:pose"),(16-i)%16);
        assert.equal(e.getProperty("mzc:otter"),Number(k.endsWith("d")));
        assert.equal(e.location.y,k.startsWith("barrel_1")?1.5:2);
        const h=(e.location.x-.5)*Math.cos(a)-(e.location.z-.5)*Math.sin(a);
        const lane=Math.round(h/.296875)+1;
        assert.ok([0,1,2].includes(lane)&&lane!==prev);
        assert.ok(bars.at(-1)[1].includes("点桶"+"左中右"[lane]+"部"));
        prev=lane;
        tap(p,lane,false,i,touch,round%3);
        wait(3);
        assert.equal(e.getProperty("mzc:caught"),1);
        wait(15);
        assert.equal(e.isValid,false);
    }
    assert.match(bars.at(-1)[1],/全中/);
    assert.equal(p.getDynamicProperty("mzc:peek_"+k),5);
    assert.equal(actors.size,0);
    runs++;
}
function idle(){
    const last=bars.length;
    wait(320);
    assert.equal(actors.size,0);
    assert.equal(bars.length,last);
}
place("barrel_0");
tap();wait(5);tap(q);wait(6);
assert.match(bars.at(-1)[1],/有人/);
tap(p,0);wait(4);
assert.match(bars.at(-1)[1],/扑空/);
tap(p,0,true);wait(4);idle();
for(const n of [0,1]){
    place("barrel_"+n);
    tap();wait(1+(n?33:56));
    assert.match(bars.at(-1)[1],/溜走了/);
    wait(290);
    assert.equal(actors.size,0);
    assert.match(bars.at(-1)[1],/0\/5/);
    assert.equal(p.getDynamicProperty("mzc:peek_barrel_"+n),5);
}
for(const cause of ["leave","break","unload","other","replace","far","tool","load"]){
    place("barrel_0d");tap();wait(7);
    const e=here();
    events.load({entity:e});
    assert.ok(e.isValid);
    if(cause==="leave")events.leave({playerId:p.id});
    if(cause==="break")hookBlock.onBreak({block});
    if(cause==="unload")loaded=false;
    if(cause==="other")events.tap({player:p,block:{...block,x:6,typeId:"mzc:chest_4"}});
    if(cause==="replace")block.typeId="minecraft:air";
    if(cause==="far")p.location.x=16;
    if(cause==="tool")events.tap({player:p,block,itemStack:{typeId:"mzc:rotator"}});
    if(cause==="load"){
        const stale=dimension.spawnEntity("mzc:peek",e.location);
        events.load({entity:stale});
        assert.equal(stale.isValid,false);
        events.leave({playerId:p.id});
    }
    idle();
    loaded=true;
}
roof=true;
place("barrel_0");tap();wait(6);
assert.match(bars.at(-1)[1],/空气/);idle();
console.log("Peek:",runs,"perfect games, 2 timeouts, ownership, ceiling and cleanup OK");
