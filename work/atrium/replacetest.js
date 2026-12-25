// Only used in an isolated GameTest world. Every replacement uses the hotbar.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {BlockPermutation, Direction, GameMode, ItemStack, system, world} from "@minecraft/server";
import {cases} from "./plants.js";

const wait=n=>new Promise(done=>system.runTimeout(done,n));
const log=s=>console.log("SEASONS "+s);
const part="minecraft:multi_block_part", turn="mzc:turn";
const stone="minecraft:stone", air="minecraft:air";
async function run(){
    const dim=world.getDimension("overworld");
    const at=(y,z=7)=>dim.getBlock({x:7,y,z});
    for(let x=5;x<=9;x++)for(let z=5;z<=11;z++)dim.getBlock({x,y:63,z}).setType("minecraft:dirt");
    const player=spawnSimulatedPlayer({x:7.5,y:64,z:9.5,dimension:dim},"Gardener",GameMode.Survival);
    const result={plants:0,replaced:0,tilted:0,protected:0}, failed=[];
    const assert=(ok,s)=>{if(!ok)throw Error(s);};
    const helpers=()=>["mzc:full_model","mzc:wall_art","mzc:leaf_trim"].flatMap(type=>
        dim.getEntities({type,location:at(65).center(),maxDistance:3}));
    try{
        await wait(10);
        const bag=player.getComponent("minecraft:inventory").container;
        async function use(b,id,count){
            player.teleport({x:7.5,y:64,z:9.5},{facingLocation:b.center()});
            bag.setItem(0,new ItemStack(id,count));
            player.selectedSlotIndex=0;
            await wait(4);
            player.useItemInSlotOnBlock(0,b.location,Direction.South);
            await wait(2);
            player.stopUsingItem();
            await wait(6);
            return bag.getItem(0)?.amount??0;
        }
        async function replace(name,n,index,tilt=false){
            const perm=BlockPermutation.resolve("mzc:"+name, {["minecraft:cardinal_direction"]:"north",[turn]:1});
            const cells=Array.from({length:n},(_,i)=>at(63+n-i));
            cells.forEach((b,i)=>b.setPermutation(n===1?perm:perm.withState(part,i)));
            await wait(4);
            const target=cells[index];
            if(tilt){
                await use(target,"mzc:wall_rotator",1);
                assert(helpers().some(e=>e.typeId==="mzc:wall_art"),name+" missing initial projection");
            }
            const count=await use(target,stone,3);
            const ok=count===2 && target.typeId===stone && target.south().isAir &&
                cells.every((b,i)=>i===index||b.isAir) && at(63).typeId==="minecraft:dirt" && !helpers().length;
            if(!ok){
                const detail=[name,index,count,cells.map(b=>b.typeId),target.south().typeId,helpers().map(e=>e.typeId)];
                log("unexpected "+JSON.stringify(detail));
                failed.push(name+"/"+index);
            }
            for(const b of cells) {
                if(!b.isAir)b.setType(air);
                if(!b.south().isAir)b.south().setType(air);
            }
            await wait(2);
        }
        for(const [name,n] of Object.entries(cases)){
            for(let i=0;i<n;i++){await replace(name,n,i);result.replaced++;}
            result.plants++;
        }
        for(const name of ["birch_leaves_2","vine_1"]){
            await replace(name,cases[name],0,true);result.tilted++;
        }
        for(const name of ["fern_0","red_tulip_0","wither_rose_0","jungle_sapling_1",
            "spruce_leaves_2","spruce_leaves_2a","spruce_leaves_2b","spruce_leaves_3","spruce_leaves_3a",
            "lily_of_the_valley_0","jungle_sapling_0"]){
            const b=at(64);
            b.setType("mzc:"+name);
            await use(b,stone,3);
            assert(b.typeId==="mzc:"+name,name+" protected decoration was overwritten");
            b.setType(air);
            b.south().setType(air);
            result.protected++;
        }
        assert(!failed.length,"replacement failures "+failed.join(","));
        return result;
    }finally{
        if(player.isValid)player.disconnect();
    }
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:replacetest")run().then(r=>log("SUCCESS "+JSON.stringify(r))).catch(e=>log("FAIL "+e+" "+e.stack));
});
