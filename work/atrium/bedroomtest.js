// Test driver for an isolated copy of the warm gallery. Only the visitor places bed frames.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction, GameMode, ItemStack, system, world} from "@minecraft/server";
const wait=n=>new Promise(done=>system.runTimeout(done,n));
const log=s=>console.log("SEASONS "+s);
const dirs=["north","east","south","west"], dx=[0,1,0,-1], dz=[-1,0,1,0];
const describe=b=>b.typeId+" "+JSON.stringify(b.permutation.getAllStates());
const state=(b,id)=>b.permutation.getState(id);
const part="minecraft:multi_block_part",facing="minecraft:cardinal_direction";
const assert=(ok,msg)=>{if(!ok)throw Error(msg);};

async function run(){
    const dim=world.getDimension("overworld");
    const p=spawnSimulatedPlayer({x:.5,y:-60,z:.5,dimension:dim},"BedVisitor",GameMode.Creative);
    const result={displays:0,placed:0,locked:0,installed:0,restored:0,removed:0};
    try{
        for(let n=0;n<50&&!p.hasTag("mzc_gallery_user");n++)await wait(4);
        await wait(6);
        assert(p.hasTag("mzc_gallery_user"),"gallery did not initialize");
        const base=world.getDefaultSpawnLocation();
        const at=(x,y,z)=>dim.getBlock({x:base.x+x,y:base.y+y,z:base.z-6+z});
        const chest=at(8,0,-6).getComponent("minecraft:inventory").container;
        const bed=chest.getItem(14);
        assert(bed?.typeId==="minecraft:bed","missing red bed sample");
        const bag=p.getComponent("minecraft:inventory").container;
        const trim=()=>dim.getEntities({type:"mzc:bed_trim"});
        function checkFrame(cells,form,face,stage){
            const id="mzc:bed_"+form;
            assert(cells.every((b,i)=>b.typeId===id&&state(b,facing)===dirs[face]&&state(b,part)===i&&state(b,"mzc:turn")===0),
                stage+" "+id+" "+dirs[face]+" "+cells.map(describe).join(" / "));
        }
        function display(x,y,z,form){
            const cells=[at(x,y,z),at(x,y,z-1)];
            checkFrame(cells,form,0,"display");
            result.displays++;
        }
        async function use(item,block,sneak=false){
            p.selectedSlotIndex=0;
            bag.setItem(0,typeof item==="string"?new ItemStack(item):item);
            p.isSneaking=sneak;
            await wait(2);
            p.useItemInSlotOnBlock(0,block.location,Direction.Up);
            await wait(2);
            p.stopUsingItem();
            p.isSneaking=false;
            await wait(5);
        }
        display(7,0,0,1);
        display(-7,0,0,2);
        log("tea room: two frames, four halves OK");
        for(const form of [1,0,2,3,4,5]){
            for(let face=0;face<4;face++){
                const foot=at(9,0,5),head=at(9+dx[face],0,5+dz[face]),cells=[foot,head];
                assert(cells.every(b=>b.isAir&&!b.below().isAir),"blocked test position");
                p.teleport({x:foot.x+.5-dx[face]*2,y:foot.y,z:foot.z+.5-dz[face]*2},
                    {rotation:{x:32,y:[180,-90,0,90][face]}});
                await wait(4);
                await use("mzc:bed_"+form,foot.below());
                checkFrame(cells,form,face,"placement");
                result.placed++;
                // Horizontal multi-block decorations deliberately reject the rotation wand.
                const click=(face+form)%2;
                await use("mzc:rotator",cells[click],face>=2);
                checkFrame(cells,form,face,"rotation lock");
                result.locked++;
                await use(bed,cells[click]);
                assert(cells.every((b,i)=>b.typeId==="minecraft:bed"&&!!state(b,"head_piece_bit")===!!i&&
                    (state(b,"direction")+2)%4===face&&b.getItemStack(1,true)?.localizationKey===bed.localizationKey),
                    "installed "+form+" "+face+" "+cells.map(describe).join(" / "));
                const actors=trim();
                assert(actors.length===1&&actors[0].getProperty("mzc:form")===form&&actors[0].getProperty("mzc:face")===face,
                    "wrong trim "+form+" "+face);
                result.installed++;
                p.lookAtLocation(cells[1-click].center());
                await wait(6);
                await use("minecraft:shears",cells[1-click],true);
                checkFrame(cells,form,face,"removal");
                assert(!trim().length,"leftover bed trim");
                result.restored++;
                p.breakBlock(cells[click].location,Direction.Up);
                await wait(6);
                p.stopBreakingBlock();
                assert(cells.every(b=>b.isAir),"orphan half "+cells.map(describe).join(" / "));
                result.removed++;
            }
            log("bed_"+form+" all four placements, locks, installs, removals and breaks OK");
        }
        p.runCommand("scriptevent mzc:gallery beds");
        await wait(12);
        for(const [i,form] of [0,2,1,3,4,5].entries())display(-8+i%3*8,1,i<3?-8:-15,form);
        return result;
    }finally{
        if(p.isValid)p.disconnect();
    }
}

system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:bedroom")run().then(r=>log("SUCCESS "+JSON.stringify(r))).catch(e=>log("FAIL "+e+" "+e.stack));
});
