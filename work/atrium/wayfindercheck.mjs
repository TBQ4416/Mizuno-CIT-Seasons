// node --experimental-vm-modules work/atrium/wayfindercheck.mjs
import vm from "node:vm";
import fs from "node:fs";
import assert from "node:assert/strict";
const read=name=>fs.readFileSync(new URL("../../packs/"+name,import.meta.url),"utf8");
const hooks={}, actions={}, jobs=new Map(), dots=[], sounds=[];
const listen=name=>({subscribe(fn){hooks[name]=fn;}});
const system={
    currentTick:0,beforeEvents:{startup:listen("startup")},
    run:fn=>system.runTimeout(fn,1),
    runTimeout(fn,n){
        const t=system.currentTick+n;
        if(!jobs.has(t))jobs.set(t,[]);
        jobs.get(t).push(fn);
    }
};
function tick(n=1){
    while(n--){
        for(const fn of jobs.get(++system.currentTick)??[])fn();
        jobs.delete(system.currentTick);
    }
}
let moon=0, time=0, home={x:3,y:0,z:4};
const world={beforeEvents:{playerInteractWithBlock:listen("tap")},afterEvents:{playerLeave:listen("leave")},
    getMoonPhase:()=>moon,getTimeOfDay:()=>time,getDefaultSpawnLocation:()=>home};
class MolangVariableMap{setFloat(key,v){assert(Number.isFinite(v));this[key.slice(9)]=v;}}
const ctx=vm.createContext({});
const script=name=>new vm.SourceTextModule(read("BP/scripts/"+name+".js"),{context:ctx});
const api={world,system,MolangVariableMap};
const main=script("wayfinder");
await main.link(name=>{
    if(name==="./feedback.js")return script("feedback");
    if(name==="./surface.js")return script("surface");
    assert.equal(name,"@minecraft/server");
    return new vm.SyntheticModule(Object.keys(api),function(){
        for(const [key,v] of Object.entries(api))this.setExport(key,v);
    },{context:ctx});
});
await main.evaluate();
hooks.startup({blockComponentRegistry:{registerCustomComponent(k,v){actions[k]=v;}}});
const action=actions["mzc:wayfinder"];
assert(action);
const dim={id:"minecraft:overworld",isChunkLoaded:()=>true,getBlock:()=>b,
    playSound:id=>sounds.push(id),
    spawnParticle:(id,at,vars)=>{
        assert(id.startsWith("mzc:route_"));
        assert(Object.values(at).every(Number.isFinite));
        const def=JSON.parse(read("RP/particles/"+id.slice(4)+".json")).particle_effect;
        assert.equal(def.description.identifier,id);
        dots.push({id,at,vars,t:system.currentTick});
    }};
const b={x:0,y:0,z:0,location:{x:0,y:0,z:0},dimension:dim,center:()=>({x:.5,y:.5,z:.5})};
function player(id){
    const msgs=[];
    return {id,dimension:dim,isValid:true,getGameMode:()=>"survival",location:{x:.5,y:0,z:.5},msgs,
        getRotation:()=>({x:0,y:0}),getComponent:()=>({container:{getItem:()=>undefined}}),
        onScreenDisplay:{setActionBar:s=>msgs.push(s)}};
}
const p=player("A"),q=player("B");
function setup(key,face=0,turn=0,surface=0){
    b.typeId="mzc:"+key;
    b.permutation={getState:k=>k==="mzc:turn"?turn:k==="mzc:surface"?surface:["north","east","south","west"][face]};
    dots.length=sounds.length=0;
    assert.deepEqual(JSON.parse(read("BP/blocks/"+key+".json"))["minecraft:block"].components["mzc:wayfinder"],{});
}
function use(key,{visitor=p,sneak=false,face=0,turn=0,surface=0,native=false}={}){
    setup(key,face,turn,surface);
    visitor.isSneaking=sneak;
    const e={player:visitor,block:b};
    const before=visitor.msgs.length;
    if(!native){
        hooks.tap(e);
        assert(e.cancel,key);
    }
    action.onPlayerInteract(e);
    tick(key==="book_13"?36:22);
    assert.equal(visitor.msgs.length,before+1,key);
    assert(dots.length&&sounds.length,key);
    assert.equal(jobs.size,0);
    return visitor.msgs.at(-1);
}

for(let face=0;face<4;face++)for(let turn=0;turn<4;turn++){
    assert.match(use("cartography_table_0",{face,turn,native:turn===1}),/面朝 南/);
    const tip=dots.find(d=>d.at.z===.125);
    assert(tip?.at.x===.5&&tip.vars.red>.8&&tip.vars.green<.25);
    assert(dots.find(d=>d.at.z===.875)?.vars.blue>.8);
    assert.equal(dots[0].id,"mzc:route_hub");
    assert.match(use("cartography_table_0a",{face,turn}),/东南.*5 格/);
    assert(dots.some(d=>Math.abs(d.at.x-.725)<1e-8&&Math.abs(d.at.z-.8)<1e-8&&d.vars.green>.7));
    use("shield_0",{face,turn});
    assert.equal(sounds[0],"item.shield.block");
    assert.equal(dots.length,19);
}
home={x:0,y:0,z:0};
assert.match(use("cartography_table_0a"),/0 格/);
assert.match(use("leather_1"),/已记下/);
p.location={x:-3,y:1,z:-4};
assert.match(use("leather_1"),/东南约 5 格.*低 1 格/);
assert.match(use("leather_1",{visitor:q}),/已记下/);
assert.match(use("leather_1",{sneak:true}),/清除/);
assert.match(use("leather_1"),/已记下/);
assert.match(use("book_7"),/区块 .*?-1  -1/);
assert.match(use("book_8"),/下界.*-1  -1/);
dim.id="minecraft:nether";
assert.match(use("book_8"),/主世界.*-24  -32/);
assert.match(use("leather_1"),/其他维度/);
assert.match(use("cartography_table_0a"),/仅显示主世界坐标/);
dim.id="minecraft:the_end";
assert.match(use("book_8"),/末地/);
dim.id="minecraft:overworld";
assert.match(use("book_9"),/开始/);
assert.match(use("book_9"),/1\.10 游戏秒/);
assert.match(use("book_9",{sneak:true}),/归零/);
for(moon=0;moon<8;moon++){
    const msg=use("book_11");
    assert(msg.includes(moon?(8-moon)+" 天满月":"今夜月圆"));
    assert.equal(dots[0].vars.u+4*dots[0].vars.v,16*moon);
}
moon=0;
for(const [t,label] of [[0,"06∶00"],[6000,"12∶00"],[18000,"00∶00"],[23999,"05∶59"]]){
    time=t;
    assert(use("book_12").includes(label));
}
const tile=dot=>dot.vars.u/64+dot.vars.v/48*4;
for(const [name,n,start] of [["北斗七星",7,0],["仙后座",5,7],["猎户座",7,12],["北斗七星",7,0]]){
    assert(use("book_13").includes(name));
    assert.equal(dots.length,n+10);
    assert.equal(sounds.filter(id=>id==="note.chime").length,Math.ceil(n/2));
    dots.forEach((dot,i)=>{
        assert.equal(dot.id,"mzc:route_chart");
        assert.equal(tile(dot),start+Math.min(i,n-1));
        assert.equal(dot.t-dots[0].t,2*i);
        assert(dot.at.y-.5>14.25/16);
    });
}
setup("book_13");
hooks.tap({player:p,block:b});
tick(6);
hooks.tap({player:p,block:b});
tick(36);
assert.deepEqual(dots.map(tile),[7,8,9,12,13,14,15,16,17,...Array(11).fill(18)]);
use("painting_decor_16");
assert.equal(dots.filter(d=>d.id==="mzc:route_splash").length,2);
use("painting_decor_16a");
assert.equal(dots.filter(d=>d.id==="mzc:route_fish").length,1);
for(let surface=1;surface<=5;surface++)for(let face=0;face<4;face++)for(let turn=0;turn<4;turn++){
    use("painting_decor_16a",{surface,face,turn});
    for(const {at} of dots){
        const depth=surface===1?1-at.y:[at.z,1-at.x,1-at.z,at.x][face];
        assert.ok(Math.abs(depth-4.6/16)<1e-6,"ring splash left its mounting plane");
    }
}
setup("book_13");
const wand={block:b,player:p,itemStack:{typeId:"mzc:rotator"}};
hooks.tap(wand);
assert(!wand.cancel&&!jobs.size);
for(const stop of [()=>action.onBreak({block:b}),()=>b.typeId="minecraft:stone",()=>hooks.leave({playerId:p.id})]){
    setup("book_13");
    hooks.tap({player:p,block:b});
    tick(3);
    const n=dots.length;
    assert(n>0);
    stop();
    tick(22);
    assert.equal(dots.length,n);
}
assert.match(use("leather_1"),/已记下/);
assert.match(use("book_13"),/北斗七星/);
if(process.argv.includes("--preview")){
    const traces={};
    home={x:3,y:0,z:4};
    p.location={x:.5,y:0,z:.5};
    for(const key of ["cartography_table_0","cartography_table_0a","painting_decor_16a","book_13","book_13","book_13"]){
        const t=system.currentTick+1;
        const name=use(key);
        traces[key==="book_13"?name.split("§f")[1].split(" ")[0]:key]=dots.map(event=>({...event,t:event.t-t}));
    }
    console.log(JSON.stringify(traces));
    process.exit(0);
}
console.log("Wayfinder: 12 tools, 16 yaws, 8 moon phases, 3 charts, compass, markers, timers, double events and cancellation OK");
