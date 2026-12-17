// Disposable GameTest driver. All interactions go through the visitor's actual hand.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction, GameMode, system, world} from "@minecraft/server";

const keys=[
  "raw_beef_1","sugar_2","cauldron_3","cauldron_2","barrel_2",
  "apple_1","golden_apple_1","sweet_berries_1","glow_berries_1","egg_0",
  "honey_bottle_1","milk_bucket_7","heavy_weighted_pressure_plate_0","bowl_5c","milk_bucket_4"
];
const wait=n=>new Promise(done=>system.runTimeout(done,n));
const mark=key=>console.log("MOMENT_AT "+key);
const check=(ok,msg)=>{if(!ok)throw Error(msg);};
const state=(b,name)=>b.permutation.getState("mzc:"+name);

async function run(){
    const dim=world.getDimension("overworld");
    const p=spawnSimulatedPlayer({x:.5,y:-60,z:.5,dimension:dim},"Visitor",GameMode.Creative);
    try{
        for(let i=0;i<50&&!p.hasTag("mzc_gallery_user");i++)await wait(4);
        await wait(15);
        const base=world.getDefaultSpawnLocation();
        const bag=p.getComponent("minecraft:inventory").container;
        const slot=id=>Array.from({length:bag.size},(_,i)=>i).find(i=>bag.getItem(i)?.typeId===id);
        const next=slot("minecraft:feather"),prev=slot("minecraft:paper");
        const wand=slot("mzc:rotator"),compass=slot("minecraft:compass");
        check([next,prev,wand,compass].every(i=>i<8)&&p.selectedSlotIndex===8&&!bag.getItem(8),"starter tools");
        const at=i=>dim.getBlock({x:base.x+4*(i%5-2),y:base.y+1,z:base.z-15-7*Math.floor(i/5)});
        async function approach(i){
            const b=at(i);
            p.teleport({x:b.x+.5,y:base.y,z:b.z+2.35},{facingLocation:b.center()});
            await wait(4);
        }
        async function tap(b,hand=8,sneak=false){
            p.selectedSlotIndex=hand;
            p.isSneaking=sneak;
            await wait(1);
            if(hand===8)p.interactWithBlock(b.location,Direction.South);
            else p.useItemInSlotOnBlock(hand,b.location,Direction.South);
            await wait(2);
            if(hand===8)p.stopInteracting();
            else p.stopUsingItem();
            p.isSneaking=false;
            await wait(2);
        }
        const extras=["carrot_1","potato_1","beetroot_1","carrot_2","potato_2","beetroot_2","cauldron_5","cauldron_6","bowl_0","bowl_1","bowl_2","bowl_2a","bowl_3","bowl_3a","bowl_4","bowl_4a","bowl_4b","bowl_5","bowl_5a","bowl_5b"];
        function inspect(){
            for(const [i,key] of keys.entries()){
                const b=at(i);
                check(b.typeId==="mzc:"+key&&state(b,"turn")===0,key+" wrong stand "+b.typeId);
                if(i<=2)check(state(b,"stove_pose")===0,key+" not at rest");
            }
        }
        p.runCommand("scriptevent mzc:gallery studio");
        await wait(10);
        const canvas=at(2).above().north();
        check(canvas.typeId==="mzc:painting_0","studio opener");
        await tap(canvas,next);
        await wait(10);
        check(at(2).typeId==="mzc:spruce_sapling_1","fair display");
        await tap(at(2).below(),next);
        await wait(10);
        check(at(2).typeId==="mzc:crafting_table_5","travel display");
        await tap(at(2).below(),next);
        await wait(10);
        inspect();
        for(const [i,key] of keys.entries()){
            await approach(i);
            const b=at(i);
            mark(key);
            if(i===3){
                // Click relative to the first input. Flights start at 0, 48 and 91.
                const t=system.currentTick;
                await tap(b);
                for(const tick of [34,78,116]){
                    await wait(t+tick-system.currentTick);
                    await tap(b);
                }
                await wait(12);
            }else if(i===12){
                await tap(b);
                await wait(210);
                await tap(b);
                await tap(b);
                await tap(b,8,true);
            }else if(i===13){
                for(let n=0;n<3;n++)await tap(b);
                await tap(b,8,true);
                await wait(24);
            }else{
                if(i===1)await tap(b,wand);
                if(i<=2){
                    const press=tap(b);
                    const states=[];
                    for(let t=0;t<34;t++){
                        const n=state(b,"stove_pose");
                        if(n!==states.at(-1))states.push(n);
                        await wait(1);
                    }
                    await press;
                    check(states.join("")===(i===0?"010101010":"0101010"),"bad sequence "+key+" "+states);
                }else{
                    await tap(b);
                    await wait(i===10?44:34);
                }
                if(i===1){
                    check(state(b,"turn")===1,"lost rotation");
                    await tap(b,wand,true);
                }
            }
            check(!bag.getItem(8),"unexpected item");
            inspect();
        }
        await approach(0);
        for(const key of extras){
            const b=at(0);
            b.setType("mzc:"+key);
            await wait(2);
            mark(key);
            await tap(b);
            if(!key.startsWith("bowl_"))await wait(35);
            check(b.typeId==="mzc:"+key,"unexpected replacement "+key);
        }
        // Check that changing pages retires pending effects and timers.
        mark("interrupt");
        await approach(12);
        await tap(at(12));
        await approach(3);
        await tap(at(3));
        await tap(at(3).below(),next);
        await wait(5);
        check(at(2).typeId==="mzc:water_bucket_3","creek page");
        mark("quiet");
        await wait(38);
        await tap(at(3).below(),prev);
        await wait(5);
        inspect();
        for(const i of [7,2,4]){
            await approach(i);
            mark("interrupt");
            await tap(at(i));
            at(i).setType("minecraft:stone");
            mark("quiet");
            await wait(35);
            check(at(i).typeId==="minecraft:stone","replacement "+i);
        }
        await wait(45);
        return {keys,extras};
    }finally{
        if(p.isValid)p.disconnect();
    }
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:kitchen")run().then(r=>console.log("SEASONS SUCCESS "+JSON.stringify(r)))
        .catch(e=>console.log("SEASONS FAIL "+e+" "+e.stack));
});
