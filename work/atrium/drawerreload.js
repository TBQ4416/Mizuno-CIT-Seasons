// The second process receives only the phase name, never an item or its data.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {GameMode,ItemStack,system,world} from "@minecraft/server";
const wait=n=>new Promise(done=>system.runTimeout(done,n));
const check=(ok,msg)=>{if(!ok)throw Error(msg);};
const inventory=e=>e.getComponent("minecraft:inventory").container;
function describe(s){
    check(s,"missing item");
    return {type:s.typeId,count:s.amount,name:s.nameTag,lore:s.getLore(),
        damage:s.getComponent("minecraft:durability")?.damage};
}
async function run(phase){
    const store=phase==="store", d=world.getDimension("overworld");
    const p=spawnSimulatedPlayer({x:.5,y:-60,z:.5,dimension:d},store?"Keeper":"Reader",GameMode.Survival);
    try{
        for(let i=0;i<50&&!p.hasTag("mzc_gallery_user");i++)await wait(4);
        await wait(10);
        const base=world.getDefaultSpawnLocation(),bag=inventory(p);
        const b=d.getBlock({x:base.x,y:base.y+2,z:base.z-23});
        const holders=()=>d.getEntities({type:"mzc:drawer_store",location:b.center(),maxDistance:.35});
        check(p.hasTag("mzc_gallery_user")&&p.getGameMode()===GameMode.Survival,"visitor setup");
        check(b.typeId==="mzc:painting_decor_51"&&!bag.getItem(8),"gallery setup");
        check(holders().length===(store?0:1),"wrong initial holder count");
        p.teleport({x:b.x+.5,y:base.y,z:b.z+3.4});
        p.selectedSlotIndex=8;
        await wait(3);
        const items=[];
        for(const index of (store?[0,1]:[1,0])){
            check(!bag.getItem(8)&&holders().length===(store&&index===0?0:1),"slot setup");
            if(store){
                const s=index?new ItemStack("minecraft:diamond_pickaxe"):new ItemStack("minecraft:amethyst_shard",37);
                s.nameTag=index?"旧矿镐":"溪畔紫晶";
                s.setLore(["画里的小街",String(Date.now())]);
                if(index)s.getComponent("minecraft:durability").damage=283;
                bag.setItem(8,s);
                items[index]=describe(bag.getItem(8));
            }
            p.lookAtLocation({x:b.x+.5,y:b.y+(index?.25:.75),z:b.z+1/16});
            await wait(5);
            const hit=p.getBlockFromViewDirection({maxDistance:5,includePassableBlocks:true});
            check(hit?.block.typeId===b.typeId&&(hit.faceLocation.y<.5)===!!index,"missed layer "+index);
            if(store)p.useItemInSlotOnBlock(8,b.location,hit.face,hit.faceLocation);
            else p.interactWithBlock(b.location,hit.face);
            await wait(2);
            if(store)p.stopUsingItem();else p.stopInteracting();
            await wait(6);
            if(store){
                check(!bag.getItem(8)&&holders().length===1,"deposit "+index);
                const actual=describe(inventory(holders()[0]).getItem(index));
                check(JSON.stringify(items[index])===JSON.stringify(actual),"altered deposit");
            }else{
                items[index]=describe(bag.getItem(8));
                if(index){
                    check(!bag.getItem(20),"occupied backpack slot");
                    bag.swapItems(8,20,bag);
                }
            }
        }
        await wait(25);
        check(!d.getEntities({type:"mzc:drawer_slide"}).length,"stale animation");
        return {phase,items,holders:holders().length};
    }finally{if(p.isValid)p.disconnect();}
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:drawerreload")run(e.message)
        .then(r=>console.log("SEASONS SUCCESS "+JSON.stringify(r)))
        .catch(err=>console.log("SEASONS FAIL "+err+" "+err.stack));
});
