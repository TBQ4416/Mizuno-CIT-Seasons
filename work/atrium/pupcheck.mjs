// node --experimental-vm-modules work/atrium/pupcheck.mjs
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
const read=file=>fs.readFileSync(new URL("../../packs/"+file,import.meta.url),"utf8");
const hooks={},event=k=>({subscribe:cb=>hooks[k]=cb});
const world={beforeEvents:{playerInteractWithBlock:event("tap")},afterEvents:{entityLoad:event("load")}};
const jobs=[],system={
    currentTick:0,beforeEvents:{startup:event("start")},
    run(cb){system.runTimeout(cb,1);},
    runTimeout(cb,n){jobs.push({cb,t:system.currentTick+n});},
    runInterval(cb,n){hooks.poll=cb;hooks.period=n;}
};
function step(n){
    for(let i=0;i<n;i++){
        const t=++system.currentTick;
        for(const task of jobs.slice())if(task.t===t){
            jobs.splice(jobs.indexOf(task),1);
            task.cb();
        }
        if(t%hooks.period===0)hooks.poll();
    }
}
const context=vm.createContext({});
const mod=name=>new vm.SourceTextModule(read("BP/scripts/"+name+".js"),{context});
const app=mod("pup");
await app.link(name=>name==="./feedback.js"?mod("feedback"):new vm.SyntheticModule(
    ["system","world"],function(){this.setExport("system",system);this.setExport("world",world);},{context}));
await app.evaluate();
const id="mzc:pup",props=JSON.parse(read("BP/entities/pup.json"))["minecraft:entity"].description.properties;
hooks.start({blockComponentRegistry:{registerCustomComponent(k,h){assert.equal(k,id);hooks.component=h;}}});
let held,actor,angle=0,serial=0,loaded=true;
const messages=[],sounds=[],at={x:-10,y:32,z:-7};
const dimension={
    id:"overworld",isChunkLoaded:()=>loaded,getBlock:()=>block,
    spawnEntity(typeId,location){
        assert.equal(typeId,id);
        assert.ok(!actor?.isValid);
        assert.deepEqual(location,block.center());
        const data={};
        return actor={
            typeId,location,dimension,isValid:true,id:String(++serial),
            getProperty:k=>data[k]??props[k].default,
            setProperty(k,v){
                const {range:[lo,hi],client_sync}=props[k];
                assert.ok(client_sync&&Number.isInteger(v)&&v>=lo&&v<=hi);
                data[k]=v;
            },
            remove(){this.isValid=false;}
        };
    },
    playSound(sound){sounds.push(sound);}
};
const block={...at,location:at,dimension,center:()=>({x:at.x+.5,y:at.y+.5,z:at.z+.5}),
    permutation:{getState:k=>k==="mzc:turn"?angle%4:["north","east","south","west"][((angle+1)>>2)%4]}};
const player={id:"one",isValid:true,dimension,location:{...at,z:at.z+3},selectedSlotIndex:8,
    getGameMode:()=>angle%2?"creative":"survival",
    getComponent:()=>({container:{getItem:()=>held}}),
    onScreenDisplay:{setActionBar:m=>messages.push(m)}};
function tap(close=false){
    player.isSneaking=close;
    const ev={player,block,itemStack:held};
    hooks.tap(ev);
    hooks.component.onPlayerInteract({player,block});
    step(4);
    return ev.cancel;
}
for(const [i,key] of ["bone_0","bone_1","bone_1a"].entries()){
    block.typeId="mzc:"+key;
    assert.deepEqual(JSON.parse(read("BP/blocks/"+key+".json"))["minecraft:block"].components[id],{});
    for(let turn=0;turn<16;turn++){
        angle=turn;
        const count=messages.length;
        assert.equal(tap(),true);
        assert.ok(actor.isValid);
        assert.equal(actor.getProperty("mzc:coat"),i);
        assert.equal(actor.getProperty("mzc:pose"),angle);
        assert.equal(actor.getProperty("mzc:trick"),0);
        const prev=actor;
        tap();
        assert.equal(actor,prev);
        assert.equal(actor.getProperty("mzc:trick"),1);
        step(42);
        assert.equal(actor.getProperty("mzc:trick"),0);
        angle=(turn+3)%16;
        step(4);
        assert.equal(actor.getProperty("mzc:pose"),angle);
        tap(true);
        assert.equal(actor.isValid,false);
        assert.equal(messages.length,count+3);
        assert.equal(sounds.length,messages.length);
    }
}
held={typeId:"mzc:rotator"};
assert.equal(tap(),undefined);
assert.equal(actor.isValid,false);
held=undefined;
tap();
step(240);
assert.equal(actor.isValid,false);
tap();
hooks.component.onBreak({block});
assert.equal(actor.isValid,false);
tap();
block.typeId="minecraft:stone";
step(4);
assert.equal(actor.isValid,false);
block.typeId="mzc:bone_0";
tap();
loaded=false;
step(4);
assert.equal(actor.isValid,false);
actor.isValid=true;
hooks.load({entity:actor});
assert.equal(actor.isValid,false);
console.log("Puppies: 3 coats x 16 poses, tricks, wand, expiry, break, replacement and unload cleanup OK");
