// Test driver only. Interact with the shipped guide via the player's hotbar.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction, GameMode, system, world} from "@minecraft/server";
import {CAT, WALL} from "./catalog.js";
const wait=n=>new Promise(resolve=>system.runTimeout(resolve,n));
const assert=(ok,msg)=>{if(!ok)throw Error(msg);};
const log=s=>console.log("SEASONS "+s);

async function run(){
    const dim=world.getDimension("overworld");
    const player=spawnSimulatedPlayer({x:.5,y:-60,z:.5,dimension:dim},"TestVisitor",GameMode.Creative);
    try{
        for(let n=0;n<50&&!player.hasTag("mzc_gallery_user");n++)await wait(4);
        await wait(6);
        log("spawn "+JSON.stringify([player.location,world.seed===undefined?"":String(world.seed)]));
        assert(player.hasTag("mzc_gallery_user"),"guide did not initialize");
        const bag=player.getComponent("minecraft:inventory").container;
        const slot=id=>Array.from({length:bag.size},(_,i)=>i).find(i=>bag.getItem(i)?.typeId===id);
        const wand=slot("mzc:wall_rotator"),next=slot("minecraft:feather"),prev=slot("minecraft:paper");
        assert(wand===player.selectedSlotIndex&&slot("mzc:rotator")<9&&slot("minecraft:compass")<9&&
            next<9&&prev<9&& !bag.getItem(8),"starter inventory");
        const base=world.getDefaultSpawnLocation();
        const at=(x,y,z)=>dim.getBlock({x:base.x+x,y:base.y+y,z:base.z-6+z});
        const target=()=>at(0,1,-10);
        const helpers=()=>dim.getEntities({type:"mzc:wall_art"});
        const chest=at(8,0,-6).getComponent("minecraft:inventory").container;
        assert(chest.getItem(25)?.typeId==="mzc:wall_rotator","supply chest");
        assert(at(7,1,2).typeId==="mzc:skeleton_skull_0","cafe light");
        const hit=player.getBlockFromViewDirection({maxDistance:5.5,includePassableBlocks:true});
        log("start "+JSON.stringify([base,hit?.block.typeId,target().typeId,player.getRotation()]));
        assert(hit?.block.typeId==="mzc:painting_2c","spawn aim");
        async function click(i,b=target(),crouch=false){
            player.selectedSlotIndex=i;
            player.isSneaking=crouch;
            await wait(1);
            player.useItemInSlotOnBlock(i,b.location,Direction.South);
            await wait(2);
            player.stopUsingItem();
            player.isSneaking=false;
            await wait(10);
        }
        await click(wand);
        assert(helpers().length===1&&helpers()[0].getProperty("mzc:roll")===1,"turn");
        await click(wand,target(),true);
        assert(helpers().length===0&&target().permutation.getState("mzc:turn")===0,"undo");
        await click(wand);
        const pages=Math.ceil(WALL.length/15);
        let count=0;
        for(let n=0;n<pages;n++){
            for(const [i,k] of WALL.slice(n*15,(n+1)*15).entries()){
                const m=CAT[k],x=(i%5-2)*4,z=-11-Math.floor(i/5)*7+(m.depth?2:1);
                const y=m.count===1?2:m.direction==="down"?3:1;
                for(let j=0;j<m.count;j++){
                    const b=at(x,y+j*(m.direction==="down"?-1:1),z);
                    assert(b.typeId==="mzc:"+k,"page "+(n+1)+" expected "+k+" got "+b.typeId);
                }
                count++;
            }
            if(n===0||n===pages-1)log("checked page "+(n+1));
            await click(next,at(0,0,-9));
            assert(helpers().length===0,"leftover wall art");
        }
        assert(at(-8,2,-10).typeId==="mzc:item_frame_0","interaction page");
        await click(prev,at(0,0,-9));
        assert(at(-8,2,-10).typeId==="mzc:"+WALL[(pages-1)*15],"previous page");
        return {pages,walls:count,slot:wand+1,art:helpers().length};
    }finally{
        if(player.isValid)player.disconnect();
    }
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:smallroom")run().then(r=>log("SUCCESS "+JSON.stringify(r))).catch(e=>log("FAIL "+e+" "+e.stack));
});
