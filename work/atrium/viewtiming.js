// Observe the first placement event and the end of its tick, not a later poll.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {BlockPermutation, Direction, GameMode, ItemStack, system, world} from "@minecraft/server";

const wait=n=>new Promise(done=>system.runTimeout(done,n));
const log=s=>console.log("SEASONS "+s);
const check=(ok,why)=>{if(!ok)throw Error(why);};
const full="mzc:full_model",wall="mzc:wall_art",glass="mzc:glass_shell";
const air="minecraft:air",stone="minecraft:stone";
let observe;
world.afterEvents.playerPlaceBlock.subscribe(e=>observe?.(e));
async function run(){
    const dim=world.getDimension("overworld");
    const at=y=>dim.getBlock({x:7,y,z:7});
    for(let x=5;x<=9;x++)for(let z=5;z<=11;z++)dim.getBlock({x,y:63,z}).setType("minecraft:dirt");
    const p=spawnSimulatedPlayer({x:7.5,y:64,z:9.5,dimension:dim},"Timing",GameMode.Survival);
    const bag=p.getComponent("minecraft:inventory").container;
    const result={placed:0,covered:0,denied:0,late:0};
    const actors=()=>[full,wall,glass].flatMap(type=>dim.getEntities({type,location:at(65).center(),maxDistance:3}));
    const clear=async()=>{
        for(let y=64;y<=68;y++)if(!at(y).isAir)at(y).setType(air);
        await wait(10);
        check(!actors().length,"leaked helper");
    };
    async function use(id,block,face,count=3,yaw=22.5){
        p.teleport({x:7.5,y:64,z:9.5});
        bag.setItem(0,new ItemStack(id,count));p.selectedSlotIndex=0;
        await wait(4);
        p.setRotation({x:face===Direction.Down?-45:25,y:yaw});
        p.useItemInSlotOnBlock(0,block.location,face);
        await wait(2);
        p.stopUsingItem();
        await wait(8);
        return bag.getItem(0)?.amount??0;
    }
    async function measure(label,id,target,face,y,helper,flag){
        let start,initial,settled,first;
        const ready=()=>{
            const list=actors();
            return at(y).typeId===id && (helper?list.length===1 && list[0].typeId===helper &&
                list[0].location.y===y && at(y).permutation.getState(flag)===true:!list.length);
        };
        observe=e=>{
            if(e.player.id!==p.id||e.block.y!==y||start!==undefined)return;
            start=system.currentTick;
            initial=ready();
            system.runTimeout(()=>{
                settled=system.currentTick-start;
                first=ready();
            },0);
        };
        const count=await use(id,target,face);
        observe=undefined;
        log(JSON.stringify({label,start,initial,settled,first,final:ready(),count}));
        check(start!==undefined && count===2 && ready(),label+" missing block, item or helper");
        if(!initial || settled!==0 || !first)result.late++;
        if(helper)result.placed++;else result.covered++;
    }
    try{
        await wait(12);
        for(const [name,anchor,helper,replaceY] of [["fern_1",64,full,64],["painting_3",64,full],
            ["glass_bottle_1",64,glass],["vine_5",66,full,66],["vine_5",66,full,65],["vine_5",66,full,64]]){
            const hanging=anchor>64;
            if(hanging)at(anchor+1).setType("minecraft:oak_planks");
            await measure(name,"mzc:"+name,at(hanging?anchor+1:63),hanging?Direction.Down:Direction.Up,
                anchor,helper,helper===glass?"mzc:glazed":"mzc:full");
            if(replaceY){
                await measure(name+" replace "+replaceY,stone,at(replaceY),Direction.South,replaceY);
            }
            await clear();
        }
        at(64).setPermutation(BlockPermutation.resolve("mzc:birch_leaves_2"));
        await use("mzc:wall_rotator",at(64),Direction.South,1);
        check(actors().some(e=>e.typeId===wall),"missing wall projection");
        await measure("tilted flower",stone,at(64),Direction.South,64);
        await clear();
        // A new full-size model may register before the old wall actor sees
        // the placement event. Both records must not survive at this site.
        at(64).setType("mzc:oak_leaves_2a");
        await use("mzc:wall_rotator",at(64),Direction.South,1);
        check(actors().some(e=>e.typeId===wall),"missing old wall projection");
        await measure("wall to full","mzc:fern_2",at(64),Direction.South,64,full,"mzc:full");
        await measure("full to full","mzc:fern_3",at(64),Direction.South,64,full,"mzc:full");
        check(actors()[0].getProperty("mzc:kind")===6,"previous fern was retained");
        await measure("final stone",stone,at(64),Direction.South,64);
        await clear();
        at(67).setType(stone);at(65).setType(stone);
        const n=await use("mzc:vine_5",at(67),Direction.Down);
        check(n===3 && at(66).isAir && at(65).typeId===stone && !actors().length,"blocked placement");
        result.denied++;
        return result;
    }finally{
        observe=undefined;
        if(p.isValid)p.disconnect();
    }
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:viewtiming")run().then(r=>log("SUCCESS "+JSON.stringify(r))).catch(e=>log("FAIL "+e+" "+e.stack));
});
