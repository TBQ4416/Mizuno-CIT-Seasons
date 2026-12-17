// Node 22 --experimental-vm-modules. --preview emits the same placements for fairpreview.py.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const read=name=>fs.readFileSync(new URL("../../packs/"+name,import.meta.url),"utf8");
const hooks={}, subscribe=k=>({subscribe:f=>hooks[k]=f});
const world={beforeEvents:{playerInteractWithBlock:subscribe("tap")},afterEvents:{playerLeave:subscribe("leave")}};
const queue=[];
const system={currentTick:0,beforeEvents:{startup:subscribe("startup")},
    runTimeout(f,t){queue.push({f,at:system.currentTick+t});queue.sort((a,b)=>a.at-b.at);}};
function step(n){
    for(let i=0;i<n;i++){
        system.currentTick++;
        while(queue[0]?.at===system.currentTick)queue.shift().f();
    }
}
class MolangVariableMap {
    setFloat(k,v){assert.ok(Number.isFinite(v));this[k.slice(9)]=v;}
}
const context=vm.createContext({}), api={system,world,MolangVariableMap};
const module=k=>new vm.SourceTextModule(read("BP/scripts/"+k+".js"),{context});
const app=module("lantern");
await app.link(k=>k==="./feedback.js"?module("feedback"):new vm.SyntheticModule(Object.keys(api),function(){
    for(const [key,value] of Object.entries(api))this.setExport(key,value);
},{context}));
await app.evaluate();
let hand,loaded=true,mode="survival",item,start;
hooks.startup({blockComponentRegistry:{registerCustomComponent(k,c){assert.equal(k,"mzc:lantern");hand=c;}}});
const particles=[],bars=[],sounds=[],preview={};
const dimension={id:"overworld",isChunkLoaded:()=>loaded,getBlock:()=>block,
    playSound:s=>sounds.push(s),spawnParticle(id,at,vars){particles.push({id,at,vars,t:system.currentTick-start-1});}};
const location={x:0,y:0,z:0}, block={dimension,...location,location};
const player={id:"a",dimension,isValid:true,getGameMode:()=>mode,
    getComponent:k=>k==="minecraft:health"?{currentValue:12.5,effectiveMax:20}:{container:{getItem:()=>item}},
    onScreenDisplay:{setActionBar:t=>bars.push(t)}};
const keys=["glowstone_dust_0","redstone_0","gunpowder_0","blaze_powder_0","nether_wart_0","nether_wart_1",
    "cauldron_0","totem_of_undying_0","painting_decor_20","painting_decor_20a","pumpkin_0","pumpkin_1"];
function click(p=player){
    const e={player:p,block};
    hooks.tap(e);
    hand.onPlayerInteract({block,player:p});
    return e.cancel;
}
function reset(){
    particles.length=bars.length=sounds.length=0;
    start=system.currentTick;
}
for(const k of keys){
    assert.deepEqual(JSON.parse(read("BP/blocks/"+k+".json"))["minecraft:block"].components["mzc:lantern"],{});
    block.typeId="mzc:"+k;
    for(let j=0;j<16;j++){
        reset();
        mode=j%2?"survival":"creative";
        const a=j*Math.PI/8;
        player.location={x:.5+3*Math.sin(a),z:.5+3*Math.cos(a),y:0};
        assert.ok(click());
        if(k==="gunpowder_0"){
            step(4);click({...player,id:"b"});
            step(3);click();step(7);click();step(5);click();
        }
        step(80);
        assert.equal(queue.length,0);
        assert.ok(sounds.length>0 && particles.length>0,k);
        assert.equal(bars.length,k==="gunpowder_0"?3:1);
        if(k==="gunpowder_0"){
            assert.match(bars[2],/压轴/);
            assert.equal(particles.length,86);
            assert.equal(sounds.filter(x=>x==="firework.launch").length,4);
        }
        if(k==="totem_of_undying_0")assert.match(bars.at(-1),/12\.5 \/ 20/);
        if(!j)preview[k]=particles.slice();
        for(const [idx,{id,at,vars}] of particles.entries()){
            assert.ok(Object.values(at).every(Number.isFinite));
            const original=preview[k][idx];
            assert.equal(id,original.id);
            assert.ok(Math.abs(at.x-.5-(original.at.x-.5)*Math.cos(a))<1e-6);
            assert.ok(Math.abs(at.z-.5+(original.at.x-.5)*Math.sin(a))<1e-6);
            assert.ok(Math.abs(vars.vz+original.vars.vx*Math.sin(a))<1e-6);
            assert.ok(vars.life>0 && vars.radius>0);
            if(!j)assert.equal(JSON.parse(read("RP/particles/"+id.slice(4)+".json")).particle_effect.description.identifier,id);
        }
    }
}
for(const stop of [()=>hand.onBreak({block}),()=>hand.onPlace({block}),()=>loaded=false,
    ()=>hooks.leave({playerId:"a"}),()=>mode="spectator",()=>block.typeId="minecraft:stone",
    ()=>player.location.x=19]){
    reset();loaded=true;mode="creative";player.location.x=0;
    block.typeId="mzc:gunpowder_0";
    click();step(3);stop();reset();step(90);
    assert.equal(particles.length+bars.length+sounds.length,0);
    hand.onPlace({block});
}
item={typeId:"mzc:rotator"};
player.location.x=0;
hand.onPlayerInteract({block,player});
hooks.tap({block,player,itemStack:item});
step(80);
assert.equal(particles.length+bars.length+sounds.length,0);
if(process.argv.includes("--preview"))console.log(JSON.stringify(preview));
else console.log("Lantern: 12 props x 16 viewer angles, combo, ownership, duplicate taps, held item and 7 interrupts OK");
