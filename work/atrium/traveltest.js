// Disposable GameTest driver. All interactions go through the visitor's actual hand.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction, GameMode, system, world} from "@minecraft/server";

const keys=["crafting_table_0","crafting_table_1a","crafting_table_5","crafting_table_7","crafting_table_6a","cartography_table_0","cartography_table_0a","leather_1","painting_decor_16","shield_0","book_1a","paper_4","chest_10","book_11","enchanted_book_2"];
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
        const extras=["crafting_table_0a","crafting_table_1","crafting_table_5a","crafting_table_6","crafting_table_7a","brick_0","nether_brick_0","gold_ingot_0","iron_ingot_0","painting_decor_16a","book_7","book_8","book_9","book_12","book_13","enchanted_book_0","book_0","book_0a","book_2","book_2a","paper_0","paper_1","paper_3","paper_5"];

        function inspect(){
            for(const [i,k] of keys.entries()){
                const b=at(i);
                check(b.typeId==="mzc:"+k&&state(b,"turn")===0,"wrong stand "+k);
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
        inspect();
        check(p.getBlockFromViewDirection({maxDistance:6,includePassableBlocks:true})?.block.typeId==="mzc:crafting_table_5","toolbox aim");
        for(const [i,k] of keys.entries()){
            await approach(i);
            const b=at(i);
            if(i===3){
                mark("rotate");
                await tap(b,wand);
                check(state(b,"turn")===1,"paint rotation");
            }
            mark(k);
            await tap(b);
            if(k==="chest_10"){
                await wait(65);
                await tap(b);
                await wait(12);
                mark("cancelGame");
                await tap(b);
                await wait(5);
                await tap(b,8,true);
            }else{
                await wait(30);
                if(k==="leather_1"){
                    await tap(b);
                    await wait(21);
                    await tap(b,8,true);
                    await wait(21);
                }
                if(k==="book_1a"){
                    for(let j=0;j<3;j++){await tap(b);await wait(22);}
                }
            }
            if(i===3){
                check(state(b,"turn")===1,"paint lost heading");
                mark("rotate");
                await tap(b,wand,true);
            }
            check(!bag.getItem(8),"unexpected inventory change "+k);
        }
        inspect();
        await approach(0);
        const b=at(0);
        for(const k of extras){
            b.setType("mzc:"+k);
            await wait(2);
            mark(k);
            await tap(b);
            await wait(30);
            check(b.typeId==="mzc:"+k&&!bag.getItem(8),"changed "+k);
        }
        // All three kinds of callback must stop when a display is replaced.
        for(const i of [0,5,12]){
            await approach(i);
            const a=at(i);
            a.setType("mzc:"+keys[i]);
            await wait(2);
            mark("interrupt");
            await tap(a);
            a.setType("minecraft:stone");
            mark("quiet");
            await wait(35);
            check(a.typeId==="minecraft:stone","replacement "+i);
        }
        mark("reload");
        await tap(at(12).below(),next);
        await wait(10);
        check(at(2).typeId==="mzc:cauldron_3","kitchen next");
        await tap(at(12).below(),prev);
        await wait(10);
        inspect();
        return {keys,extras};
    }finally{
        if(p.isValid)p.disconnect();
    }
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:travel")run().then(r=>console.log("SEASONS SUCCESS "+JSON.stringify(r)))
        .catch(e=>console.log("SEASONS FAIL "+e+" "+e.stack));
});
