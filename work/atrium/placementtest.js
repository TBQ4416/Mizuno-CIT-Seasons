// Only the temporary GameTest pack imports server-gametest.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {BlockPermutation, Direction, GameMode, ItemStack, system, world} from "@minecraft/server";
import {cases} from "./cases.js";

const wait = n=>new Promise(resolve=>system.runTimeout(resolve,n));
const state = (b,key)=>b.permutation.getState(key);
const facing = "minecraft:cardinal_direction";
const log = s=>console.log("SEASONS "+s);
function check(ok,message) { if (!ok) throw Error(message); }

async function run() {
    const dimension = world.getDimension("overworld");
    const at = (x,z)=>dimension.getBlock({x,y:64,z});
    const ids = Object.values(cases).flat();
    for (const id of ids) BlockPermutation.resolve(id);
    const p = spawnSimulatedPlayer({x:4.5,y:64,z:5.5,dimension},"Builder",GameMode.Survival);
    let placed=0, index=0;
    try {
        await wait(10);
        const bag = p.getComponent("minecraft:inventory").container;
        const next = ()=>{
            const i=index++, b=at(4+(i%8)*5,3+Math.floor(i/8)*5);
            b.below().setType("minecraft:dirt");
            b.south(2).below().setType("minecraft:stone");
            return b;
        };
        async function place(b,name,amount=2,face=Direction.Up) {
            const id = "minecraft:"+name;
            const stack = new ItemStack(id,amount);
            stack.nameTag = "Fixture";
            bag.clearAll();
            bag.setItem(0,stack);
            p.selectedSlotIndex=0;
            p.teleport({x:b.x+.5,y:b.y,z:b.z+2.5},{rotation:{x:15,y:180}});
            const base = face===Direction.East ? b.west() : face===Direction.South ? b.north() : b.below();
            await wait(3);
            p.useItemInSlotOnBlock(0,base.location,face);
            await wait(7);
            p.stopUsingItem();
            const left = bag.getItem(0);
            const expected = p.getGameMode()===GameMode.Creative ? amount : amount-1;
            check((left?.amount??0)===expected && (!left || (left.typeId===id && left.nameTag==="Fixture")),
                name+" inventory "+left?.amount+" at "+b.typeId);
        }
        for (const [name,targets] of Object.entries(cases)) {
            const b=next();
            const wet = name==="fence_gate" || name==="oak_fence";
            if (wet) b.setType("minecraft:water");
            if (name==="waterlily") b.below().setType("minecraft:water");
            if (name==="fence_gate") b.east().setType("minecraft:cobblestone_wall");
            const ctm = name.endsWith("_stained_glass") || name.endsWith("_terracotta") || name==="hardened_clay";
            if (ctm) b.west().setType(targets[0]);
            await place(b,name);
            check(targets.includes(b.typeId),name+" became "+b.typeId);
            if (wet) check(b.isWaterlogged,name+" lost water");
            if (name==="fence_gate") {
                check(state(b,"mzc:in_wall") && state(b,facing)==="south","oak gate wall/facing");
                b.west().setType("minecraft:redstone_block");
                await wait(5);
                check(state(b,"mzc:gate_open") && b.isWaterlogged,"powered gate");
                b.west().setType("minecraft:air");
                await wait(5);
                check(!state(b,"mzc:gate_open") && b.isWaterlogged,"gate did not close");
            }
            if (ctm) for (const tile of [b,b.west()]) {
                check(Object.values(tile.permutation.getAllStates()).some(v=>v>0),name+" missing seam update");
            }
            placed++;
            if (placed%12===0) log("placements "+placed);
        }
        check(!dimension.getEntities({type:"minecraft:item"}).length,"unexpected drops");
        for (const [face,axis] of [[Direction.East,"east"],[Direction.South,"north"]]) {
            const b=next();
            b.west().setType("minecraft:dirt");
            b.north().setType("minecraft:dirt");
            await place(b,"deepslate",1,face);
            check(state(b,"minecraft:block_face")===axis,"deepslate "+axis);
        }
        for (const name of ["bamboo_fence","white_stained_glass","oak_planks"]) {
            const b=next();
            await place(b,name);
            check(b.typeId==="minecraft:"+name,"unmapped "+name);
        }
        // These variants come from terrain_texture.json. Test with conversion enabled.
        let vanilla=0;
        for (const name of ["cake","large_fern","tall_grass","gravel","cracked_stone_bricks",
                            "mossy_stone_bricks","stone_bricks","mossy_cobblestone","grass_block",
                            "dirt","coarse_dirt","infested_stone_bricks","infested_cracked_stone_bricks",
                            "infested_mossy_stone_bricks","kelp","seagrass"]) {
            const b=next();
            const wet=name==="kelp" || name==="seagrass";
            if (wet) b.setType("minecraft:water");
            if (name==="seagrass") b.above().setType("minecraft:water");
            await place(b,name);
            check(b.typeId==="minecraft:"+name,name+" converted to "+b.typeId);
            if (wet) check(b.isWaterlogged,name+" lost water");
            if (name==="cake") check(state(b,"bite_counter")===0,"fresh cake");
            if (name==="tall_grass" || name==="large_fern") {
                const top=b.above();
                check(top.typeId===b.typeId && state(b,"upper_block_bit")===false &&
                      state(top,"upper_block_bit")===true,name+" split");
            }
            vanilla++;
            if (name==="seagrass") {
                check(state(b,"sea_grass_type")==="default","short seagrass");
                await place(b.above(),"bone_meal");
                const top=b.above();
                check(top.typeId===b.typeId && state(b,"sea_grass_type")==="double_bot" &&
                      state(top,"sea_grass_type")==="double_top" && b.isWaterlogged && top.isWaterlogged,
                      "tall seagrass");
                vanilla++;
            }
        }
        const book = next();
        await place(book,"bookshelf");
        const first = book.typeId;
        book.setType("minecraft:air");
        await place(book,"bookshelf");
        check(cases.bookshelf.includes(first) && first===book.typeId,"unstable variant");
        const snowy = next();
        snowy.above().setType("minecraft:snow");
        await place(snowy,"grass_block");
        check(snowy.typeId==="minecraft:grass_block","snowy grass converted");
        const old = next(), skip = next(), creative = next();
        old.setType("minecraft:stone");
        p.addTag("mzc_keep_vanilla");
        await place(skip,"stone");
        p.removeTag("mzc_keep_vanilla");
        p.setGameMode(GameMode.Creative);
        await place(creative,"stone");
        check(old.typeId==="minecraft:stone" && skip.typeId===old.typeId,"opt-out or scripted placement");
        check(creative.typeId==="mzc:je_stone","creative placement");
        return {placed,models:ids.length,vanilla};
    } finally {
        if (p.isValid) p.disconnect();
    }
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if (e.id==="seasons:placementtest") run().then(r=>log("SUCCESS "+JSON.stringify(r))).catch(err=>log("FAIL "+err+" "+err.stack));
});
