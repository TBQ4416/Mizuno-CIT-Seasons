// node --experimental-vm-modules work/atrium/topiarycheck.mjs
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const read=file=>fs.readFileSync(new URL("../../packs/"+file,import.meta.url),"utf8");
const hooks={},event=key=>({subscribe:cb=>hooks[key]=cb});
const world={beforeEvents:{playerInteractWithBlock:event("tap")},
    afterEvents:{entityLoad:event("load"),entityRemove:event("remove")}};
const jobs=[],system={
    beforeEvents:{startup:event("start")},currentTick:0,
    run(fn){system.runTimeout(fn,1);},
    runTimeout(fn,n){jobs.push({fn,t:system.currentTick+n});},
    runInterval(fn,n){assert.equal(n,5);hooks.poll=fn;}
};
function step(n){
    for(let i=0;i<n;i++){
        system.currentTick++;
        for(const job of jobs.slice()){
            if(job.t===system.currentTick){
                jobs.splice(jobs.indexOf(job),1);
                job.fn();
            }
        }
        if(!(system.currentTick%5))hooks.poll();
    }
}
const context=vm.createContext({});
const source=name=>new vm.SourceTextModule(read("BP/scripts/"+name+".js"),{context});
const app=source("topiary");
await app.link(name=>name==="./feedback.js"?source("feedback"):
    new vm.SyntheticModule(["system","world"],function(){
        this.setExport("system",system);this.setExport("world",world);
    },{context}));
await app.evaluate();
const id="mzc:topiary",sides=["mzc:left","mzc:middle","mzc:right"];
let hand,live,angle=0,serial=0,air=true,held,loaded=true,bagSlot=7;
hooks.start({blockComponentRegistry:{registerCustomComponent(k,v){assert.equal(k,id);hand=v;}}});
const bars=[],sounds=[];
const props=JSON.parse(read("BP/entities/topiary.json"))["minecraft:entity"].description.properties;
const loc={x:-32,y:45,z:-15};
const dimension={id:"overworld",isChunkLoaded:()=>loaded,getBlock:()=>block,
    getEntities(opts){assert.equal(opts.type,id);return live?.isValid?[live]:[];},
    spawnEntity(typeId,location){
        assert.equal(typeId,id);
        assert.ok(!live?.isValid);
        assert.deepEqual(location,block.center());
        const state={};
        return live={
            dimension,id:String(++serial),typeId,location,isValid:true,state,
            getProperty:k=>state[k]??props[k].default,
            setProperty(k,v){
                const {range:[lo,hi],client_sync}=props[k];
                assert.ok(client_sync&&Number.isInteger(v)&&v>=lo&&v<=hi);
                state[k]=v;
            },
            setDynamicProperty:(k,v)=>state[k]=v,getDynamicProperty:k=>state[k],
            remove(){this.isValid=false;hooks.remove({removedEntityId:this.id});}
        };
    },
    playSound(k){sounds.push(k);}
};
const block={...loc,location:loc,dimension,
    center:()=>({x:loc.x+.5,y:loc.y+.5,z:loc.z+.5}),above:()=>({isAir:air}),
    permutation:{getState:s=>s==="mzc:turn"?angle%4:["north","east","south","west"][((angle+1)>>2)%4]}};
let ray;
const player={id:"one",isValid:true,dimension,selectedSlotIndex:bagSlot,inputInfo:{},
    getGameMode:()=>angle%2?"survival":"creative",
    getComponent:()=>({container:{getItem:()=>held}}),
    onScreenDisplay:{setActionBar:msg=>bars.push(msg)},
    getViewDirection:()=>ray,getHeadLocation:()=>player.location};
const aim=(yaw,zone,touch=false)=>{
    const x=-Math.sin(yaw),z=Math.cos(yaw),u=.2*(zone-1);
    player.location={x:loc.x+.5+3*x,y:loc.y+.5,z:loc.z+.5+3*z};
    const hit={x:.5+u*z,y:.5,z:.5-u*x};
    ray=touch?{x:-x,z:-z}:{x:u*z-3*x,z:-u*x-3*z};
    player.inputInfo.lastInputModeUsed=touch?"Touch":"KeyboardAndMouse";
    return hit;
};
function tap(hit,sneak=false){
    player.isSneaking=sneak;
    const e={block,player,faceLocation:hit,itemStack:held};
    hooks.tap(e);
    hand.onPlayerInteract({block,player,faceLocation:hit});
    step(4);
    return e.cancel;
}
const branch=i=>live?.isValid?live.getProperty(sides[i]):0;
for(let k=4;k<=8;k++){
    const key="oak_sapling_"+k;
    block.typeId="mzc:"+key;
    assert.deepEqual(JSON.parse(read("BP/blocks/"+key+".json"))["minecraft:block"].components[id],{});
    for(angle=0;angle<16;angle++){
        for(const touch of [false,true]){
            for(let i=0;i<3;i++){
                const center=aim(angle*Math.PI/8,i,touch);
                for(let n=1;n<=3;n++){
                    assert.ok(tap(center));
                    assert.equal(branch(i),n);
                    assert.equal(live.getProperty("mzc:shape"),k-4);
                    assert.equal(live.getProperty("mzc:pose"),angle);
                    assert.ok(bars.at(-1).includes(["左枝","中枝","右枝"][i]));
                }
                tap(center);
                assert.equal(branch(i),3);
            }
            // Reverse the visitor's view. Clicking screen left must trim the
            // original right branch, leaving the other two branches alone.
            for(let i=0;i<3;i++){
                const hit=aim(angle*Math.PI/8+Math.PI,i,touch);
                for(let n=2;n>=0;n--){
                    tap(hit,true);
                    assert.equal(branch(2-i),n);
                }
            }
            assert.equal(live.isValid,false);
        }
    }
}
angle=0;
const mid=aim(0,1);
tap(mid);
const original=live;
assert.equal(branch(1),1);
for(angle=1;angle<16;angle++){
    hand.onBlockStateChange({block});
    assert.equal(live.getProperty("mzc:pose"),angle);
    assert.equal(branch(1),1);
}
air=false;step(10);
assert.equal(live.getProperty("mzc:compact"),1);
air=true;step(10);
assert.equal(live.getProperty("mzc:compact"),0);
assert.equal(live,original);
hooks.remove({removedEntityId:live.id});
hooks.load({entity:live});
loaded=false;
block.typeId="minecraft:air";
step(11);
assert.ok(live.isValid);
loaded=true;
step(11);
assert.ok(!live.isValid);
angle=0;
block.typeId="mzc:oak_sapling_6";
held={typeId:"mzc:rotator"};
assert.ok(!tap(mid));
held=undefined;
assert.ok(!live.isValid);
tap(mid);
const old=block.typeId;
block.typeId="minecraft:stone";
hand.onBreak({block,brokenBlockPermutation:{type:{id:old}}});
assert.ok(!live.isValid);
assert.equal(jobs.length,0);
assert.ok(sounds.length>0);
assert.ok(!bars.some(t=>t.includes("没准备好")));
console.log("Topiary: 5 pots x 16 turns x 2 input modes, all three shoots and levels, reversed aim, compact growth, reload, wand and cleanup OK");
