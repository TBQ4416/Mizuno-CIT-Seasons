// node --experimental-vm-modules work/atrium/wintercheck.mjs
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const read=file=>fs.readFileSync(new URL("../../packs/"+file,import.meta.url),"utf8");
const events={}, hook=name=>({subscribe(fn){(events[name]??=[]).push(fn);}});
const jobs=[], sounds=[], particles=[], texts=[], tags=[];
let pose, loaded=true, item;
const system={
    currentTick:0,beforeEvents:{startup:hook("start")},runInterval(){},
    run(fn){system.runTimeout(fn,1);},
    runTimeout(fn,ticks){jobs.push({due:system.currentTick+ticks,fn});}
};
function advance(ticks) {
    for(let i=0;i<ticks;i++) {
        system.currentTick++;
        while(jobs[0]?.due===system.currentTick)jobs.shift().fn();
    }
}
class MolangVariableMap {
    setFloat(id,n) {this[id.slice("variable.".length)]=n;}
}
const world={beforeEvents:{playerInteractWithBlock:hook("tap")},
    afterEvents:{playerLeave:hook("leave"),entityLoad:hook("load")},
    getDynamicProperty:()=>pose};
const api={system,world,MolangVariableMap};
const context=vm.createContext({}), modules={"@minecraft/server":new vm.SyntheticModule(
    Object.keys(api),function(){for(const [k,v] of Object.entries(api))this.setExport(k,v);},{context})};
const load=name=>modules[name]??=new vm.SourceTextModule(read("BP/scripts/"+name),{context});
const app=load("winter.js");
await app.link(load);
await app.evaluate();
const hooks={};
for(const fn of events.start)fn({blockComponentRegistry:{registerCustomComponent(k,v){hooks[k]=v;}}});
const hand=hooks["mzc:winter"];
let block;
const dimension={id:"overworld",
    getBlock:pos=>pos.y===block.y?block:undefined,isChunkLoaded:()=>loaded,
    spawnParticle:(id,pos,vars)=>particles.push({id,pos,vars}),playSound:id=>sounds.push(id)};
const player={dimension,isValid:true,id:"visitor",location:{x:.5,y:0,z:2},
    getComponent:()=>({container:{getItem:()=>item}}),getGameMode:()=>"creative",
    getHeadLocation:()=>({x:.5,y:1.62,z:2}),
    onScreenDisplay:{setActionBar:t=>texts.push(t)},hasTag:()=>true,addTag:t=>tags.push(t)};
const tap=extra=>{
    const event={block,player,...extra};
    events.tap[0](event);
    return event.cancel;
};
const expected={
    snow_block_1:"ball",snow_block_1a:"ball",spruce_sapling_0:"gift",spruce_sapling_1:"globe",
    bamboo_0:"gift",spruce_leaves_3:"gift",spruce_leaves_3a:"light",
    spruce_leaves_2:"light",spruce_leaves_2a:"light",spruce_leaves_2b:"light",
    snowball_0:"snow",painting_decor_90:"gift",candy_cane:"light",candy_cane_0:"burst",
    cookie_2:"dance",cookie_3:"burst"
};
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-6,[a,b].join(" vs "));
const definitions=new Map();
let runs=0;
for(const [key,expectedName] of Object.entries(expected)){
    const doc=JSON.parse(read("BP/blocks/"+key+".json"))["minecraft:block"];
    assert.deepEqual(doc.components["mzc:winter"],{});
    const wall=doc.description.states["mzc:turn"].includes(4);
    const multi=!!doc.description.traits["minecraft:multi_block"];
    const surfaces=doc.description.states["mzc:surface"]??[undefined];
    for(const surface of surfaces)for(let step=0;step<16;step++)for(let roll=0;roll<(wall?16:1);roll++) {
        const typeId="mzc:"+key;
        pose=typeId+"/"+step%4+"/"+roll;
        function create(part){
            const location={x:0,y:1+part,z:-1};
            const states={"minecraft:cardinal_direction":["north","east","south","west"][(step+1>>2)%4],
                "mzc:turn":roll?4:step%4,"mzc:surface":surface,"minecraft:multi_block_part":multi?part:undefined};
            return {...location,location,typeId,dimension,center:()=>location,permutation:{getState:s=>states[s]}};
        }
        block=create(0);
        const top=multi?create(1):block;
        particles.length=sounds.length=texts.length=tags.length=0;
        if(step%3!==0)assert.ok(tap({block:top}));
        if(step%3!==1)hand.onPlayerInteract({block:top,player});
        if(multi)assert.ok(tap());
        advance(45);
        assert.equal(jobs.length,0);
        assert.equal(texts.length,1,key);
        assert.deepEqual(tags,["mzc_gallery_feedback"]);
        assert.ok(!texts[0].includes("undefined"));
        assert.ok(sounds.length,key);
        const named=particles.filter(e=>e.id==="mzc:winter_"+expectedName);
        assert.ok(named.length,key);
        if(surface>0){
            const {x,y,z}=named[0].pos;
            const face=((step+1)>>2)%4;
            const distance=surface===1 ? 2-y : [z+1,1-x,-z,x][face];
            close(distance,key==="spruce_leaves_3"?12/16:10/16);
        }
        for(const {id,pos,vars} of particles){
            assert.ok([...Object.values(pos),...Object.values(vars)].every(Number.isFinite));
            if(!definitions.has(id)){
                const doc=JSON.parse(read("RP/particles/"+id.slice(4)+".json"));
                assert.equal(doc.particle_effect.description.identifier,id);
                definitions.set(id,doc);
            }
        }
        if(multi){
            assert.equal(named.length,key==="snow_block_1"?1:2);
            for(const [i,{pos,vars}] of named.entries()){
                const hit=particles.filter(e=>e.id==="mzc:winter_burst")[9*i].pos;
                close(hit.x,pos.x+.5*vars.vx);
                close(hit.y,pos.y+.5*vars.vy-1);
                close(hit.z,pos.z+.5*vars.vz);
            }
        }
        if(key==="spruce_leaves_2"){
            assert.equal(named.length,6);
            const yaw=step*Math.PI/8,tilt=roll*Math.PI/8;
            const left=named[0].pos,right=named[5].pos;
            close(right.x-left.x,.75*Math.cos(yaw)*Math.cos(tilt));
            close(right.z-left.z,.75*Math.sin(yaw)*Math.cos(tilt));
            close(right.y-left.y,-.75*Math.sin(tilt));
        }
        runs++;
    }
}
assert.equal(definitions.size,7);
for(const stop of [()=>{loaded=false;},()=>{block.typeId="minecraft:air";},
    ()=>hand.onBreak({block}),()=>hand.onPlace({block}),()=>events.leave[0]({playerId:player.id})]){
    block.typeId="mzc:cookie_3";
    loaded=true;
    particles.length=0;
    tap();
    advance(1);
    stop();
    advance(35);
    assert.equal(particles.length,1);
}
item={typeId:"mzc:rotator"};
assert.ok(!tap({itemStack:item}));
hand.onPlayerInteract({block,player});
item=undefined;
assert.ok(!tap({player:{...player,isSneaking:true}}));
assert.ok(tap({isFirstEvent:false}));
assert.equal(jobs.length,0);
console.log("Winter fair: "+runs+" poses for 16 decorations, wall tilt, snowball arcs, deduplication and cancellation OK");
