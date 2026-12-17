// node --experimental-vm-modules work/atrium/handcraftcheck.mjs
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const read=name=>fs.readFileSync(new URL("../../packs/"+name,import.meta.url),"utf8");
const events={}, hook=name=>({subscribe(fn){events[name]=fn;}});
const jobs=[], sounds=[], particles=[], bars=[];
const world={beforeEvents:{playerInteractWithBlock:hook("tap")},afterEvents:{playerLeave:hook("leave")}};
const system={
    currentTick:0,beforeEvents:{startup:hook("start")},
    run(fn){system.runTimeout(fn,1);},
    runTimeout(fn,n){jobs.push({fn,due:system.currentTick+n});}
};
function advance(ticks) {
    for(let i=0;i<ticks;i++) {
        system.currentTick++;
        while(jobs[0]?.due===system.currentTick)jobs.shift().fn();
    }
}
class MolangVariableMap {
    setFloat(name,value) {assert.ok(Number.isFinite(value));this[name.slice(9)]=value;}
}
const api={world,system,MolangVariableMap}, context=vm.createContext({});
const mod=name=>new vm.SourceTextModule(read("BP/scripts/"+name+".js"),{context});
const app=mod("handcraft");
await app.link(name=>name==="./feedback.js"?mod("feedback"):new vm.SyntheticModule(Object.keys(api),function(){
    for(const [k,v] of Object.entries(api))this.setExport(k,v);
},{context}));
await app.evaluate();
let hand, block, mode="survival", loaded=true, slot;
events.start({blockComponentRegistry:{registerCustomComponent(k,v){
    assert.equal(k,"mzc:handcraft"); hand=v;
}}});
const dimension={id:"overworld",getBlock:()=>block,isChunkLoaded:()=>loaded,
    spawnParticle:(id,pos,vars)=>particles.push({id,pos,vars}),playSound:id=>sounds.push(id)};
const player={dimension,id:"recipient",isValid:true,location:{x:-3.1,y:1,z:1.5},
    getComponent:()=>({container:{getItem:()=>slot}}),getGameMode:()=>mode,
    onScreenDisplay:{setActionBar:text=>bars.push(text)}};
const variants=["0","0a","1","1a","5","5a","6","6a","7","7a"].map(s=>"crafting_table_"+s);
const keys=[...variants,"brick_0","nether_brick_0","gold_ingot_0","iron_ingot_0"];
const click=(extra={})=>{
    const e={player,block,...extra};
    events.tap(e);
    return e.cancel;
};
for(const key of keys) {
    const doc=JSON.parse(read("BP/blocks/"+key+".json"))["minecraft:block"];
    assert.deepEqual(doc.components["mzc:handcraft"],{});
    for(let step=0;step<16;step++) {
        const states={"minecraft:cardinal_direction":["north","east","south","west"][(step+1>>2)%4],
            "mzc:turn":step%4};
        const location={x:-1,y:1,z:-1};
        block={...location,location,dimension,typeId:"mzc:"+key,center:()=>location,
            permutation:{getState:name=>states[name]}};
        particles.length=sounds.length=bars.length=0;
        mode=step%2?"creative":"survival";
        if(step%3!==0)assert.ok(click());
        if(step%3!==1)hand.onPlayerInteract({player,block});
        advance(30);
        assert.equal(jobs.length,0);
        assert.ok(sounds.length>0 && particles.length>0,key);
        const count=id=>particles.filter(p=>p.id==="mzc:craft_"+id).length;
        for(const {pos,id} of particles) {
            assert.ok(Object.values(pos).every(Number.isFinite));
            const effect=JSON.parse(read("RP/particles/"+id.slice(4)+".json")).particle_effect;
            assert.equal(effect.description.identifier,id);
        }
        const n=keys.indexOf(key), first=particles[0];
        if(n<4) {
            assert.equal(count("chip"),n<2?6:10);
            const x=n<2?3:-5,z=n<2?-2:-3,r=step*Math.PI/8;
            assert.ok(Math.abs(first.pos.x+.5+(x*Math.cos(r)+z*Math.sin(r))/16)<1e-6);
            assert.ok(Math.abs(first.pos.z+.5+(x*Math.sin(r)-z*Math.cos(r))/16)<1e-6);
        } else if(n<6) {
            assert.equal(count("tool"),3);
            assert.equal(bars.length,1);
            assert.match(bars[0],/4 × 3.*12/);
        } else if(n<12) {
            assert.equal(count("picture"),1);
            assert.equal(first.vars.row,n-6);
            assert.equal(count("glint"),1);
        } else if(n===12)assert.equal(count("coin"),5);
        else {
            assert.equal(count("gear"),2);
            assert.equal(first.vars.spin,-particles[1].vars.spin);
        }
    }
}
for(const stop of [()=>{block.typeId="minecraft:stone";},()=>hand.onBreak({block}),
                   ()=>hand.onPlace({block}),()=>events.leave({playerId:player.id}),()=>{loaded=false;}]) {
    block.typeId="mzc:gold_ingot_0";
    particles.length=0;
    loaded=true;
    click();
    advance(1);
    stop();
    advance(32);
    assert.equal(particles.length,1);
}
loaded=true;
particles.length=0;
slot={typeId:"minecraft:oak_planks"};
assert.ok(!click({itemStack:slot}));
hand.onPlayerInteract({player,block});
slot=undefined;
player.isSneaking=true;
assert.ok(!click());
player.isSneaking=false;
mode="spectator";
click();
advance(32);
assert.equal(particles.length,0);
console.log("Handcraft: 14 props × 16 angles, material counts, dual events, held items and interruption OK");
