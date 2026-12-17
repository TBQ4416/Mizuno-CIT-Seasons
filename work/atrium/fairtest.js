// Disposable GameTest. Discover the bonus items through the real gallery search.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction,GameMode,system,world} from "@minecraft/server";
const wait=n=>new Promise(done=>system.runTimeout(done,n));
const mark=k=>console.log("MOMENT_AT "+k);
const check=(ok,what)=>{if(!ok)throw Error(what);};

async function run(){
    const d=world.getDimension("overworld");
    const p=spawnSimulatedPlayer({x:.5,y:-60,z:.5,dimension:d},"Visitor",GameMode.Creative);
    try{
        for(let i=0;i<50&&!p.hasTag("mzc_gallery_user");i++)await wait(4);
        await wait(10);
        const base=world.getDefaultSpawnLocation(),bag=p.getComponent("minecraft:inventory").container;
        const slot=id=>Array.from({length:bag.size},(_,i)=>i).find(i=>bag.getItem(i)?.typeId===id);
        const feather=slot("minecraft:feather"),wand=slot("mzc:rotator");
        const keys=[],extras=[];
        const table=i=>d.getBlock({x:base.x+4*(i%5-2),y:base.y+1,z:base.z-15-7*Math.floor(i/5)});
        function stand(i){
            const a=table(i);
            return [a,a.above().north(),a.above()].find(b=>b.typeId.startsWith("mzc:"));
        }
        function approach(b){
            p.teleport({x:b.x+.5,y:base.y,z:b.z+2.45},{facingLocation:b.center()});
            return wait(3);
        }
        async function tap(b,item=8,sneak=false){
            p.selectedSlotIndex=item;
            p.isSneaking=sneak;
            await wait(1);
            if(item===8)p.interactWithBlock(b.location,Direction.South);
            else p.useItemInSlotOnBlock(item,b.location,Direction.South);
            await wait(2);
            if(item===8)p.stopInteracting();else p.stopUsingItem();
            p.isSneaking=false;
            await wait(2);
        }
        check(p.selectedSlotIndex===8&&feather<8&&wand<8,"tools");
        p.runCommand("scriptevent mzc:gallery studio");
        await wait(10);
        check(stand(2)?.typeId==="mzc:painting_0","studio opener");
        await tap(stand(2),feather);
        await wait(10);
        check(stand(2)?.typeId==="mzc:spruce_sapling_1","fair display");
        for(let page=0;page<3;page++){
            if(page){
                mark("search");
                if(page===1){
                    p.runCommand("scriptevent mzc:gallery 雪夜");
                    await wait(10);
                }
                await approach(table(0));
                await tap(table(0).below(),feather);
                await wait(8);
                check(p.selectedSlotIndex===8,"free hand");
            }
            for(let i=0;i<(page===2?14:15);i++){
                const a=stand(i);
                check(a,"missing stand "+page+"/"+i);
                const k=a.typeId.slice(4);
                (page?extras:keys).push(k);
                await approach(a);
                if(k==="redstone_0"){
                    mark("wand");
                    await tap(a,wand);
                    check(a.permutation.getState("mzc:turn")===1,"rotated");
                }
                mark(k);
                await tap(a);
                if(k==="gunpowder_0"){
                    await tap(a);
                    await tap(a);
                    await wait(39);
                }else if(k==="water_bottle_2"){
                    await wait(29);
                    await tap(a);
                    await wait(10);
                    await tap(a);
                    await wait(4);
                    await tap(a,8,true);
                    await wait(6);
                }else if(k==="sugar_6"){
                    for(let j=0;j<2;j++){await wait(25);await tap(a);}
                    await wait(25);
                }else if(k.startsWith("snow_block_1")){
                    await wait(28);
                    mark(k+"_head");
                    await tap(a.above());
                    await wait(28);
                }else await wait(k.startsWith("painting_decor_20")?49:28);
                if(k==="redstone_0")check(a.permutation.getState("mzc:turn")===1,"rotation lost");
                check(a.typeId==="mzc:"+k&&!bag.getItem(8),"changed "+k);
            }
        }
        mark("return");
        p.runCommand("scriptevent mzc:gallery fair");
        await wait(10);
        for(const i of [2,7,12]){
            const a=table(i);
            await approach(a);
            mark("stop");
            await tap(a);
            a.setType("minecraft:stone");
            mark("quiet");
            await wait(19);
            check(a.typeId==="minecraft:stone","replaced "+i);
        }
        return {keys,extras};
    }finally{if(p.isValid)p.disconnect();}
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:fair")run().then(r=>console.log("SEASONS SUCCESS "+JSON.stringify(r)))
        .catch(e=>console.log("SEASONS FAIL "+e+" "+e.stack));
});
