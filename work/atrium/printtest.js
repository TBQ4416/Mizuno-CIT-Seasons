// Drive the packaged gallery with a real simulated visitor. Never ship this driver.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction,GameMode,system,world} from "@minecraft/server";
import {CAT} from "./catalog.js";
import {prints} from "./canvas_data.js";

const pages=[
    "1b 4g 3a 2d 3 2a 2b 2e 1d 5 4h 4j 6e 6f 4k",
    "1a 2f 7 1c 4f 6 6a 6b 6c 6d 5a 5b 4i 4e 4d",
    "1 2 7a 4 4a 4b 4c 3b 2c 5c 3c 8"
].map(row=>row.split(" ").map(s=>"painting_"+s));
const wait=n=>new Promise(done=>system.runTimeout(done,n));
const check=(ok,msg)=>{if(!ok)throw Error(msg);};
const log=msg=>console.log("SEASONS "+msg);

async function run(){
    const d=world.getDimension("overworld");
    const p=spawnSimulatedPlayer({x:.5,y:-60,z:.5,dimension:d},"PrintVisitor",GameMode.Creative);
    try{
        for(let i=0;i<50&&!p.hasTag("mzc_gallery_user");i++)await wait(4);
        check(p.hasTag("mzc_gallery_user"),"guide not loaded");
        await wait(8);
        const bag=p.getComponent("minecraft:inventory").container;
        const feather=Array.from({length:9},(_,i)=>i).find(i=>bag.getItem(i)?.typeId==="minecraft:feather");
        check(feather!==undefined&&!bag.getItem(8),"missing feather or free hand");
        const base=world.getDefaultSpawnLocation();
        const actors=()=>d.getEntities({type:"mzc:canvas"});
        const visited=new Set();
        let parts=0,wide=0,duplicates=0;
        async function tap(b,sneak=false,next=false){
            p.teleport({x:b.x+.5,y:base.y,z:b.z+2.45},{facingLocation:b.center()});
            p.selectedSlotIndex=next?feather:8;
            p.isSneaking=sneak;
            await wait(3);
            if(next)p.useItemInSlotOnBlock(feather,b.location,Direction.South);
            else p.interactWithBlock(b.location,Direction.South);
            await wait(2);
            if(next)p.stopUsingItem();
            else p.stopInteracting();
            p.isSneaking=false;
            await wait(next?10:3);
        }
        p.runCommand("scriptevent mzc:gallery 动画");
        await wait(12);
        for(const [page,keys] of pages.entries()){
            for(const [slot,key] of keys.entries()){
                const index=prints.findIndex(scene=>scene.key===key);
                const meta=CAT[key],horizontal=meta.direction==="east";
                check(index>=0&&!visited.has(key),"unexpected or duplicate "+key);
                check(prints[index].parts===meta.count&&!!prints[index].wide===horizontal,key+" layout");
                const x=base.x+(slot%5-2)*4-(horizontal?1:0);
                const y=base.y+(meta.count>1&&!horizontal?1:2);
                const z=base.z-16-7*Math.floor(slot/5);
                const panels=Array.from({length:meta.count},(_,i)=>
                    d.getBlock({x:x+(horizontal?i:0),y:y+(horizontal?0:i),z}));
                const midX=(panels[0].x+panels[panels.length-1].x+1)/2;
                for(const [j,b] of panels.entries()){
                    const label=key+" part "+j;
                    check(b.typeId==="mzc:"+key,label+" got "+b.typeId);
                    if(meta.count>1)check(b.permutation.getState("minecraft:multi_block_part")===j,label+" order");
                    check(!actors().length,label+" previous projection");
                    await tap(b);
                    const active=actors(),e=active[0];
                    check(active.length===1&&e.getProperty("mzc:picture")===index,label+" picture");
                    check(e.getProperty("mzc:pose")===0&&e.getProperty("mzc:roll")===0,label+" orientation");
                    check(e.location.x===midX&&e.location.y===y&&e.location.z===z+.5,
                        label+" misplaced "+JSON.stringify(e.location));
                    const other=panels[(j+1)%panels.length];
                    if(meta.count>1&&j===0){
                        // Tapping an adjacent panel must not launch a second copy.
                        const id=e.id;
                        await tap(other);
                        const again=actors();
                        check(again.length===1&&again[0].id===id,label+" replaced or duplicated");
                        duplicates++;
                    }
                    if(slot===keys.length-1&&j===panels.length-1){
                        if(page+1<pages.length)await tap(b,false,true);
                        else await wait(62);
                    }else await tap(other,true);
                    check(!actors().length,label+" projection left behind");
                    parts++;
                }
                visited.add(key);
                if(horizontal)wide++;
            }
            log("print page "+(page+1)+" checked "+keys.length+" works, "+parts+" panels so far");
        }
        check(visited.size===prints.length,"incomplete exhibition");
        return {paintings:visited.size,parts,wide,duplicates,pages:pages.length};
    }finally{
        if(p.isValid)p.disconnect();
    }
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:prints")run().then(r=>log("SUCCESS "+JSON.stringify(r)))
        .catch(e=>log("FAIL "+e+" "+e.stack));
});
