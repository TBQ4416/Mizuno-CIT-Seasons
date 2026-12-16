// Disposable Bedrock GameTest. Exercise the actual delivered items, blocks and callbacks.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {BlockPermutation, Direction, GameMode, ItemStack, LiquidType, system, world} from "@minecraft/server";

const woods=["oak","spruce","birch","acacia","jungle","dark_oak","mangrove","cherry","crimson","warped","nether_brick"];
const dirs=["north","east","south","west"];
const facing="minecraft:cardinal_direction", opened="mzc:gate_open", lowered="mzc:in_wall";
const wait=n=>new Promise(resolve=>system.runTimeout(resolve,n));
const log=s=>console.log("SEASONS "+s);
const state=(b,k)=>b.permutation.getState(k);
const connected=(b,dir)=>state(b,"minecraft:connection_"+dir);
const inventory=b=>b.getComponent("minecraft:inventory").container;
const open=(b)=>state(b,opened);
const air="minecraft:air";
function check(ok,msg){if(!ok)throw Error(msg);}

async function run(){
    const d=world.getDimension("overworld");
    const at=(x,z)=>d.getBlock({x,y:64,z});
    const slot=(i,m)=>at(3+i*4,3+m*3);
    let masks=0, items=0;
    const spot=at(8,55);
    const stand={x:8.5,y:64,z:58.5};
    for(let x=5;x<=12;x++)for(let z=52;z<=60;z++)at(x,z).below().setType("minecraft:stone");
    for(const [i,wood] of woods.entries())for(let m=0;m<16;m++){
        const b=slot(i,m);
        b.setType("mzc:je_"+wood+"_fence");
        for(const [j,dir] of dirs.entries())if(m&(1<<j))b[dir]().setType("mzc:je_"+wood+"_fence");
    }
    await wait(5);
    for(const [i,wood] of woods.entries())for(let m=0;m<16;m++){
        const b=slot(i,m);
        check(dirs.every((dir,j)=>connected(b,dir)===Boolean(m&(1<<j))),wood+" connection mask "+m);
        masks++;
    }
    log("all 176 rail arrangements OK");
    const furnace=at(22,56);
    furnace.setType("minecraft:furnace");
    inventory(furnace).setItem(0,new ItemStack("minecraft:cobblestone",5));
    inventory(furnace).setItem(1,new ItemStack("mzc:je_oak_fence",2));
    const mirror=at(24,56);
    mirror.setType("minecraft:furnace");
    inventory(mirror).setItem(0,new ItemStack("minecraft:cobblestone",5));
    inventory(mirror).setItem(1,new ItemStack("minecraft:oak_fence",2));
    const start=system.currentTick;
    const p=spawnSimulatedPlayer({...stand,dimension:d},"Keeper",GameMode.Survival);
    try {
        await wait(10);
        p.teleport(stand,{facingLocation:spot.center()});
        const bag=inventory(p);
        for(const wood of woods)for(const suffix of ["_fence","_fence_gate"]){
            if(wood==="nether_brick"&&suffix==="_fence_gate")continue;
            const name=wood+suffix,id="mzc:je_"+name;
            const vanilla=at(19,55);
            vanilla.setType("minecraft:"+(name==="oak_fence_gate"?"fence_gate":name));
            const stack=new ItemStack(id,2);
            check(stack.localizationKey==="tile."+id+".name",id+" name "+stack.localizationKey);
            spot.setType(air);
            bag.clearAll();
            bag.setItem(0,stack);
            p.selectedSlotIndex=0;
            await wait(2);
            p.useItemInSlotOnBlock(0,spot.below().location,Direction.Up);
            await wait(3);
            p.stopUsingItem();
            check(spot.typeId===id&&bag.getItem(0)?.amount===1,id+" placement "+spot.typeId);
            check(spot.getItemStack(1)?.typeId===id,id+" pick block");
            check(spot.canContainLiquid(LiquidType.Water),id+" waterlogging");
            const color=b=>JSON.stringify(b.getComponent("minecraft:map_color").color);
            const note=b=>b.getComponent("minecraft:instrument_sound").getInstrumentName(Direction.Up);
            const rain=b=>b.getComponent("minecraft:precipitation_interactions").accumulatesSnow();
            check(color(spot)===color(vanilla),id+" map color");
            check(note(spot)===note(vanilla),id+" note block "+note(spot)+" expected "+note(vanilla));
            check(rain(spot)===rain(vanilla),id+" snow");
            items++;
            await wait(9);
        }
        log("all 21 same-ID item placements, pick blocks, map colors, notes and snow OK");
        for(const [i,dir] of dirs.entries()){
            spot.setPermutation(BlockPermutation.resolve("mzc:je_oak_fence_gate",{[facing]:dir}));
            const side=dirs[(i+1)%4], back=dirs[(i+3)%4];
            const arm="wall_connection_type_"+back;
            spot[side]().setType("minecraft:cobblestone_wall");
            await wait(3);
            check(state(spot,lowered)&&state(spot[side](),arm)==="short",dir+" wall join");
            spot[side]().setType(air);
            await wait(3);
            check(!state(spot,lowered),dir+" wall removal");
            spot[side]().setType("minecraft:oak_fence");
            spot[dir]().setType("mzc:je_birch_fence");
            await wait(3);
            check(connected(spot[side](),back)&&!connected(spot[dir](),dirs[(i+2)%4]),dir+" hinge axis");
            spot[side]().setType(air);
            spot[dir]().setType(air);
        }
        log("four wall directions and vanilla gateside connections OK");
        // The simulated player's useItemInSlotOnBlock can dispatch a gate
        // interaction even while crouching. Require parity with the actual
        // vanilla gate on this platform, including the block above.
        const actions=[];
        for(const id of ["minecraft:fence_gate","mzc:je_birch_fence_gate"]){
            spot.setType(id);
            bag.clearAll();
            bag.setItem(0,new ItemStack("minecraft:stone",2));
            await wait(5);
            p.isSneaking=true;
            p.useItemInSlotOnBlock(0,spot.location,Direction.Up);
            await wait(3);
            p.stopUsingItem();
            p.isSneaking=false;
            actions.push([spot.above().typeId,state(spot,id.startsWith("minecraft:")?"open_bit":opened),
                          bag.getItem(0)?.amount]);
            spot.above().setType(air);
            bag.clearAll();
            await wait(9);
        }
        check(actions[0].join()===actions[1].join(),"crouching gate interaction "+JSON.stringify(actions));
        spot.setType("mzc:je_birch_fence_gate");
        spot.setWaterlogged(true);
        await wait(4);
        p.interactWithBlock(spot.location,Direction.South);
        await wait(4);
        p.stopInteracting();
        check(open(spot)&&spot.isWaterlogged&&state(spot,facing)==="north","open in water");
        spot.east().setType("minecraft:cobblestone_wall");
        await wait(4);
        check(open(spot)&&spot.isWaterlogged&&state(spot,lowered),"waterlogged wall");
        p.interactWithBlock(spot.location,Direction.South);
        await wait(4);
        p.stopInteracting();
        check(!open(spot)&&spot.isWaterlogged,"close in water");
        spot.north().setType("minecraft:redstone_block");
        await wait(5);
        check(open(spot)&&spot.isWaterlogged,"powered gate");
        spot.north().setType(air);
        await wait(5);
        check(!open(spot)&&spot.isWaterlogged,"unpowered gate");
        log("vanilla crouch parity and water retention on hand, wall and redstone changes OK");
        // Changing a block immediately after placing it must not let stale
        // onPlace callbacks write custom states to unrelated vanilla blocks.
        spot.setType("mzc:je_crimson_fence");
        spot.setType("mzc:je_cherry_fence_gate");
        spot.setType("minecraft:stone");
        await wait(4);
        check(spot.typeId==="minecraft:stone","stale callback");
        await wait(Math.max(2,start+625-system.currentTick));
        const smelted=inventory(furnace).getItem(2)?.amount;
        check(smelted===3&&smelted===inventory(mirror).getItem(2)?.amount,"smelted "+smelted);
        return {woods:woods.length,masks,items,smelted};
    }finally{if(p.isValid)p.disconnect();}
}

system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:railtest")run().then(r=>log("SUCCESS "+JSON.stringify(r))).catch(err=>log("FAIL "+err+" "+err.stack));
});
