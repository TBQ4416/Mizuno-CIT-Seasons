// Disposable GameTest driver. Use real hands, slots, block hits and drops.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {BlockPermutation, Direction, GameMode, ItemStack, system, world} from "@minecraft/server";
import {FLOWERS, VASES} from "./vase_data.js";

const spot={x:8,y:65,z:8}, stand={x:8.5,y:64,z:11.5};
const wait=n=>new Promise(done=>system.runTimeout(done,n));
const log=s=>console.log("SEASONS "+s);
const inventory=e=>e.getComponent("minecraft:inventory").container;
const flower=(id,n=1)=>new ItemStack("minecraft:"+id,n);
const marked=s=>s?.nameTag==="First bloom"&&s.getLore()[0]==="Picked at dawn";
function poppy(n){
    const s=flower("poppy",n);
    s.nameTag="First bloom";
    s.setLore(["Picked at dawn"]);
    return s;
}

async function run(phase){
    const dim=world.getDimension("overworld");
    const block=()=>dim.getBlock(spot);
    const actors=()=>dim.getEntities({type:"mzc:vase_flower"});
    const drops=()=>dim.getEntities({type:"minecraft:item"}).map(e=>e.getComponent("minecraft:item").itemStack);
    const first=phase==="arrange";
    if(first){
        for(let x=5;x<=11;x++)for(let z=5;z<=12;z++)
            dim.getBlock({x,y:63,z}).setType("minecraft:oak_planks");
        block().below().setType("minecraft:oak_planks");
    }
    const p=spawnSimulatedPlayer({...stand,dimension:dim},"Florist",GameMode.Survival);
    let clicks=0;
    try{
        await wait(16);
        p.teleport(stand,{facingLocation:block().center()});
        const bag=inventory(p);
        bag.clearAll();
        const contents=()=>Array.from({length:bag.size},(_,i)=>bag.getItem(i)).filter(Boolean);
        const count=id=>contents().filter(s=>s.typeId==="minecraft:"+id).reduce((n,s)=>n+s.amount,0);
        function check(ok,msg){
            if(!ok)throw Error([phase,clicks,msg,block().typeId,JSON.stringify(block().permutation.getAllStates()),
                "blooms="+actors().map(e=>e.getProperty("mzc:bloom"))].join(" "));
        }
        function expect(ids,mask=ids.length?1:0){
            const list=actors(), expected=ids.map(id=>"minecraft:"+id).sort();
            check(block().permutation.getState("mzc:flowers")===mask&&list.length===ids.length,
                "expected "+ids+" mask="+mask);
            const stacks=list.map(e=>{
                const stored=inventory(e).getItem(0);
                check(stored?.amount===1&&e.getProperty("mzc:bloom")===FLOWERS[stored.typeId.slice(10)],
                    "wrong inventory or flower view");
                check(Math.floor(e.location.x)===spot.x&&Math.floor(e.location.z)===spot.z,"unbound bloom");
                return stored;
            });
            check(stacks.map(s=>s.typeId).sort().join()===expected.join(),"expected "+expected);
            return stacks;
        }
        async function fixture(id){
            block().setPermutation(BlockPermutation.resolve("mzc:"+id,{"minecraft:cardinal_direction":"north","mzc:turn":0}));
            await wait(5);
            expect([]);
        }
        async function click(item,hit,at=spot){
            bag.setItem(0,item);
            p.selectedSlotIndex=0;
            await wait(2);
            if(item)p.useItemInSlotOnBlock(0,at,Direction.Up,hit);
            else p.interactWithBlock(at,Direction.Up);
            await wait(2);
            if(item)p.stopUsingItem();
            else p.stopInteracting();
            await wait(7);
            clicks++;
        }
        await wait(5);
        check(p.getGameMode()===GameMode.Survival,"survival setup");
        if(first){
            check(["terracotta_0","terracotta_1","terracotta_1a","flower_pot_1"].every(id=>id in VASES)&&
                  "poppy" in FLOWERS&&"red_tulip" in FLOWERS,"missing vase or flower catalogue entries");
            await click(new ItemStack("mzc:terracotta_0"),undefined,block().below().location);
            check(block().typeId==="mzc:terracotta_0","vessel placement");
            await click(new ItemStack("minecraft:dirt"));
            expect([]);
            check(block().above().typeId==="minecraft:dirt","ordinary block placement intercepted");
            block().above().setType("minecraft:air");
            await click(poppy(3));
            check(marked(expect(["poppy"])[0])&&count("poppy")===2,"deposit metadata or quantity");
            // Preserve the two flowers in hand while changing to the tulip.
            bag.moveItem(0,1,bag);
            await click(flower("red_tulip"));
            expect(["red_tulip"]);
            check(count("red_tulip")===0&&count("poppy")===3&&contents().every(marked),"swap lost metadata");
            await click();
            expect([]);
            check(count("red_tulip")===1&&drops().length===0,"withdrawal");

            bag.clearAll();
            await click(poppy(1));
            for(let i=1;i<bag.size;i++)bag.setItem(i,new ItemStack("minecraft:stone",64));
            await click(flower("red_tulip",2));
            expect(["red_tulip"]);
            const left=drops();
            check(count("red_tulip")===1&&left.length===1&&left[0].amount===1&&marked(left[0]),"full bag exchange");
            for(const e of dim.getEntities({type:"minecraft:item"}))e.remove();
            bag.clearAll();
            await click();
            expect([]);
            log("survival placement, named flowers, swap, withdrawal and full bag OK");

            p.setGameMode(GameMode.Creative);
            await wait(5);
            bag.clearAll();
            for(const id of Object.keys(VASES)){
                await fixture(id);
                if(id==="flower_pot_1"){
                    // These are two distinct mouths, even though the anchor is shared.
                    const a={x:4.5/16,y:.5,z:6.5/16}, b={x:11.5/16,y:.5,z:9.5/16};
                    await click(flower("red_tulip"),b);
                    expect(["red_tulip"],2);
                    await click(flower("poppy"),a);
                    expect(["red_tulip","poppy"],3);
                    await click(new ItemStack("mzc:rotator"));
                    check(block().permutation.getState("mzc:turn")===1,"double pot rotation");
                    expect(["red_tulip","poppy"],3);
                    // Retarget the second mouth after a full quarter turn.
                    for(let n=0;n<3;n++)await click(new ItemStack("mzc:rotator"));
                    check(actors().every(e=>e.getProperty("mzc:pose")===4),"delayed flower rotation");
                    await click(flower("cornflower"),{x:6.5/16,y:.75,z:11.5/16});
                    expect(["cornflower","poppy"],3);
                    block().setType("minecraft:air");
                    await wait(24);
                    check(!actors().length&&!drops().length,"creative double pot cleanup");
                    continue;
                }
                for(const name of id==="terracotta_0"?Object.keys(FLOWERS):["poppy"]){
                    await click(flower(name,3));
                    expect([name]);
                    check(count(name)===3&&contents().length===1&&!drops().length,"creative swap "+name);
                }
                await click();
                expect([]);
                check(!contents().length&&!drops().length,"creative spawned a copy");
            }
            log("all flower and vessel types, independent pot mouths and creative conservation OK");

            p.setGameMode(GameMode.Survival);
            await fixture("terracotta_1");
            block().above().setType("minecraft:stone");
            await click(poppy(1));
            expect([]);
            check(count("poppy")===1&&block().above().typeId==="minecraft:stone","blocked mouth consumed flower");
            block().above().setType("minecraft:air");
            await click(bag.getItem(0));
            check(count("poppy")===0&&marked(expect(["poppy"])[0]),"tall vase");
            await click(new ItemStack("mzc:rotator"));
            check(block().permutation.getState("mzc:turn")===1&&marked(expect(["poppy"])[0]),"rotation");
            bag.clearAll();
        }else{
            check(block().typeId==="mzc:terracotta_1"&&block().permutation.getState("mzc:turn")===1&&
                  marked(expect(["poppy"])[0]),"save/reload");
            await click(new ItemStack("mzc:rotator"));
            check(block().permutation.getState("mzc:turn")===2&&marked(expect(["poppy"])[0]),"second turn");
            bag.clearAll();
            p.breakBlock(spot,Direction.South);
            for(let i=0;i<40&&!block().isAir;i++)await wait(2);
            p.stopBreakingBlock();
            await wait(25);
            const returned=drops().filter(s=>s.typeId==="minecraft:poppy");
            check(block().isAir&&!actors().length&&returned.length===1&&marked(returned[0])&&
                  returned[0].amount===1&&!count("poppy"),"break did not return exactly one saved flower");
            log("reload, rotation and single survival drop OK");
        }
        return {phase,clicks,actors:actors().length,vases:Object.keys(VASES).length,flowers:Object.keys(FLOWERS).length};
    }finally{
        if(p.isValid)p.disconnect();
    }
}

system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id!=="seasons:vasetest"||!["arrange","reload"].includes(e.message))return;
    run(e.message).then(r=>log("SUCCESS "+JSON.stringify(r))).catch(err=>log("FAIL "+err+" "+err.stack));
});
