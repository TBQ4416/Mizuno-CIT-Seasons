// node --experimental-vm-modules work/atrium/beatcheck.mjs
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const read=file=>fs.readFileSync(new URL("../../packs/"+file,import.meta.url),"utf8");
const events={},hook=k=>({subscribe:f=>events[k]=f});
const queue=[],sounds=[],bars=[];
const world={beforeEvents:{playerInteractWithBlock:hook("tap")},afterEvents:{playerLeave:hook("leave")}};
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
const app=module("beat");
await app.link(name=>name==="./feedback.js"?module("feedback"):new vm.SyntheticModule(Object.keys(api),function(){
    for(const [k,v] of Object.entries(api))this.setExport(k,v);
},{context}));
await app.evaluate();
let hookBlock,block,loaded=true,mode="survival",slot;
events.init({blockComponentRegistry:{registerCustomComponent(id,registry){
    assert.equal(id,"mzc:beat");
    hookBlock=registry;
}}});
const dimension={id:"overworld",isChunkLoaded:()=>loaded,getBlock:()=>block,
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
    block={dimension,typeId:"mzc:"+k,x:0,y:1,z:0,location:{x:0,y:1,z:0},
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
function hear(){return sounds.map(([t,id,pitch])=>[t-sounds[0][0],id,pitch]);}
const keys=["sugar_1","sugar_1a","sugar_1b","sugar_3","sugar_5","sugar_5a","bucket_0","milk_bucket_2"];
for(const k of keys){
    const doc=JSON.parse(read("BP/blocks/"+k+".json"))["minecraft:block"];
    assert.deepEqual(doc.components["mzc:beat"],{});
    for(let angle=0;angle<16;angle++)for(const touch of [false,true]){
        place(k,angle);
        mode=angle%2?"creative":"survival";
        const key="mzc:beat_"+k;
        for(const i of [0,1,2]){
            tap(p,i,false,angle,touch,i);
            wait([6,9,3][i]);
        }
        const expected=hear();
        assert.equal(expected.length,3);
        assert.equal(new Set(expected.map(([,sound,pitch])=>sound+pitch)).size,3);
        sounds.length=0;
        tap(p,1,true);
        wait(17);
        assert.deepEqual(hear(),expected);
        assert.deepEqual(JSON.parse(p.getDynamicProperty(key)),[[0,0],[1,6],[2,9]]);
        assert.match(bars.at(-3)[1],/已保存.*回放/);
        assert.match(bars.at(-1)[1],/播完/);
        events.leave({playerId:p.id});
        sounds.length=0;
        tap(p,1,true);
        wait(17);
        assert.deepEqual(hear(),expected);
    }
}
const prop="mzc:beat_sugar_3",old=p.getDynamicProperty(prop);
place("sugar_3");
tap(p,1);wait(2);tap(p,1,true);wait(2);tap(p,1,true);wait(100);
assert.equal(p.getDynamicProperty(prop),old);
assert.equal(sounds.length,2);
assert.match(bars.at(-1)[1],/已停止/);
tap();wait(4);tap();wait(102);tap(p,1,true);wait(20);
assert.equal(p.getDynamicProperty(prop),old);
assert.match(bars.at(-1)[1],/播完/);
place("sugar_3");
for(let i=0;i<13;i++){
    tap(q,1);tap(p,0);wait(2);
}
assert.equal(sounds.length,24);
tap(q,1,true);tap(p,1,true);wait(25);
assert.equal(sounds.length,48);
for(const [who,lane] of [[p,0],[q,1]]){
    const notes=JSON.parse(who.getDynamicProperty(prop));
    assert.equal(notes.length,12);
    assert.ok(notes.every(([key,dt],i)=>key===lane&&dt===(i?2:0)));
}
for(const interrupt of [()=>loaded=false,()=>mode="adventure",()=>events.leave({playerId:p.id}),
    ()=>hookBlock.onPlace({block}),()=>hookBlock.onBreak({block}),()=>p.location.x+=30,
    ()=>block.typeId="minecraft:stone",()=>events.tap({player:p,block:{...block,x:42,typeId:"minecraft:stone"}})]){
    loaded=true;mode="creative";place("sugar_3");tap(p,1,true);wait(1);
    interrupt();wait(110);
    assert.equal(sounds.length,1);
}
place("sugar_3");
for(const bad of ["[", "[]", "[[1,0],[2,100]]", "[[3,0],[0,2]]", "x".repeat(256)]){
    p.setDynamicProperty(prop,bad);tap(p,1,true);wait(10);
}
slot={typeId:"mzc:rotator"};
assert.equal(tap(),undefined);
events.tap({block,player:p,isFirstEvent:false});
wait(100);
assert.equal(sounds.length,0);
assert.equal(queue.length,0);
console.log("Beat: 256 three-note takes, touch/aim, timing & replay, 12-note cap, isolation, 8 interrupts OK");
