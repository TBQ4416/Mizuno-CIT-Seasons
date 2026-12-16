// Test driver only. Interact with the shipped guide via the player's hotbar.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction, GameMode, system, world} from "@minecraft/server";
import {CAT, WALL} from "./catalog.js";
const wait=n=>new Promise(resolve=>system.runTimeout(resolve,n));
const assert=(ok,msg)=>{if(!ok)throw Error(msg);};
const log=s=>console.log("SEASONS "+s);
const shelves=["painting_decor_32","painting_decor_32a","painting_decor_32b"];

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
        assert(shelves.every((k,i)=>WALL[10+i]===k),"first page shelf order");
        const pages=Math.ceil(WALL.length/15);
        const retired=new Set();
        const atAnchor=(e,b)=>{
            const p=e.location;
            return p.x===b.x+.5&&p.y===b.y&&p.z===b.z+.5;
        };
        async function inspectPage(n){
            const keys=WALL.slice(n*15,(n+1)*15);
            const expected=keys.filter(k=>!shelves.includes(k)).length;
            const label="page "+(n+1);
            let current=helpers();
            for(let t=0;t<20&&current.length!==expected;t++){
                await wait(2);
                current=helpers();
            }
            assert(current.length===expected,label+" expected "+expected+" projections, got "+current.length);
            assert(current.every(e=>!retired.has(e.id)),label+" reused previous art");
            for(const [i,k] of keys.entries()){
                const m=CAT[k],x=(i%5-2)*4,z=-11-Math.floor(i/5)*7+(m.depth?2:1);
                const y=m.count===1?2:m.direction==="down"?3:1;
                const native=shelves.includes(k),anchor=at(x,y,z);
                const found=current.filter(e=>atAnchor(e,anchor));
                assert(found.length===(native?0:1),label+" wrong projection count at "+k);
                if(native)assert(anchor.permutation.getState("mzc:wall_roll")===0,label+" tilted shelf "+k);
                else assert(found[0].getProperty("mzc:roll")===0,label+" nonzero projection "+k);
                for(let j=0;j<m.count;j++){
                    const b=at(x,y+j*(m.direction==="down"?-1:1),z);
                    assert(b.typeId==="mzc:"+k,label+" expected "+k+" got "+b.typeId);
                    assert(b.permutation.getState("mzc:turn")===(native?0:4),label+" wrong turn for "+k+" part "+j);
                }
            }
            return current;
        }
        let count=0;
        for(let n=0;n<pages;n++){
            const current=await inspectPage(n);
            if(n===0){
                const original=current.find(e=>atAnchor(e,target())).id;
                for(const step of [1,0,1]){
                    await click(wand,target(),step===0);
                    const found=helpers().filter(e=>atAnchor(e,target()));
                    assert(found.length===1&&found[0].id===original&&found[0].getProperty("mzc:roll")===step&&
                        target().permutation.getState("mzc:turn")===4,"painting projection at step "+step);
                }
            }
            for(const e of current)retired.add(e.id);
            count+=WALL.slice(n*15,(n+1)*15).length;
            if(n===0||n===pages-1)log("checked page "+(n+1)+" art="+current.length);
            await click(next,at(0,0,-9));
            assert(helpers().every(e=>!retired.has(e.id)),"leftover wall art from page "+(n+1));
        }
        assert(at(-8,2,-10).typeId==="mzc:item_frame_0","interaction page");
        await click(prev,at(0,0,-9));
        await inspectPage(pages-1);
        return {pages,walls:count,slot:wand+1,art:helpers().length};
    }finally{
        if(player.isValid)player.disconnect();
    }
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:smallroom")run().then(r=>log("SUCCESS "+JSON.stringify(r))).catch(e=>log("FAIL "+e+" "+e.stack));
});
