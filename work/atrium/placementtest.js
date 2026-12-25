// Only the temporary GameTest pack imports server-gametest.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {BlockPermutation, Direction, GameMode, ItemStack, system, world} from "@minecraft/server";
import {cases} from "./cases.js";

const wait = n=>new Promise(resolve=>system.runTimeout(resolve,n));
const state = (b,key)=>b.permutation.getState(key);
const facing = "minecraft:cardinal_direction";
const log = s=>console.log("SEASONS "+s);
function check(ok,message) { if (!ok) throw Error(message); }

// Aim through the last plant, as opposed to selecting 18 known soil blocks
// directly. This reproduces the masked hit that used to consume a duplicate.
async function plantRow(p,bag,at,name,z) {
    const length=18, targets=cases[name];
    for (let x=6;x<8+length;x++) at(x,z).below().setType("minecraft:dirt");
    bag.clearAll();
    bag.setItem(0,new ItemStack("minecraft:"+name,length));
    p.selectedSlotIndex=0;
    await wait(12);
    check(bag.getItem(0)?.typeId===targets[0],name+" row material");
    let masked=0;
    for (let i=0;i<length;i++) {
        const b=at(8+i,z), prev=b.west();
        check(b.isAir,name+" unexpected obstruction "+b.x);
        const prior=prev.typeId;
        p.teleport({x:b.x-1.8,y:b.y,z:z+.5});
        p.setRotation({x:35.7,y:-90});
        const hit=p.getBlockFromViewDirection({maxDistance:5,includePassableBlocks:true,includeLiquidBlocks:true});
        check(hit,name+" row missing hit "+i);
        if (targets.includes(hit.block.typeId)) masked++;
        p.useItemInSlotOnBlock(0,hit.block.location,hit.face);
        await wait(1);
        check(targets.includes(b.typeId) && prev.typeId===prior,name+" row gap/rewrite "+i);
        check((bag.getItem(0)?.amount??0)===length-i-1,name+" row charge "+i);
        // The simulated player's useItemInSlotOnBlock accepts one use per 10 ticks.
        await wait(9);
    }
    p.stopUsingItem();
    check(masked>0,name+" row did not exercise same-species redirection");
    log(name+" row "+length+" cells, "+masked+" masked hits");
    return length;
}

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
            // Keep z=58 and 61 clear for plants as the material table grows.
            const i=index++, b=at(4+(i%10)*4,3+Math.floor(i/10)*4);
            check(b.z<56,"placement grid would overlap plant rows");
            b.below().setType("minecraft:dirt");
            b.south(2).below().setType("minecraft:stone");
            return b;
        };
        async function place(b,name,amount=2,face=Direction.Up,{named=false,native=false}={}) {
            const id = "minecraft:"+name;
            const stack = new ItemStack(id,amount);
            if (named) stack.nameTag="Fixture";
            bag.clearAll();
            bag.setItem(0,stack);
            p.selectedSlotIndex=0;
            p.teleport({x:b.x+.5,y:b.y,z:b.z+2.5},{rotation:{x:15,y:180}});
            const base = face===Direction.East ? b.west() : face===Direction.South ? b.north() : b.below();
            await wait(4);
            const held = named || p.hasTag("mzc_keep_vanilla") ? id : cases[name]?.[0] ?? id;
            check(bag.getItem(0)?.typeId===held,name+" wrong held item "+bag.getItem(0)?.typeId);
            p.useItemInSlotOnBlock(0,base.location,face);
            const immediate=b.typeId;
            await wait(7);
            p.stopUsingItem();
            if (!named && cases[name]) {
                const targets=native || p.hasTag("mzc_keep_vanilla") ? [id] : cases[name];
                check(targets.includes(immediate) && b.typeId===immediate,
                    name+" delayed placement "+immediate+" -> "+b.typeId);
            }
            const left = bag.getItem(0);
            const expected = p.getGameMode()===GameMode.Creative ? amount : amount-1;
            check((left?.amount??0)===expected && (!left || (left.typeId===held && (!named || left.nameTag==="Fixture"))),
                name+" inventory "+left?.amount+" at "+b.typeId);
        }
        for (const [name,targets] of Object.entries(cases)) {
            const b=next();
            const wet = name==="fence_gate" || name==="oak_fence";
            if (wet) b.setType("minecraft:water");
            if (name==="fence_gate") b.east().setType("minecraft:cobblestone_wall");
            const ctm = name.endsWith("_stained_glass") || name.endsWith("_terracotta") || name==="hardened_clay";
            const fixed = /^mzc:glass_(brown|light_gray|lime|magenta|pink)$/.test(targets[0]);
            const joining = fixed ? b.below() : b.west();
            if (ctm) joining.setType(targets[0]);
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
            if (ctm) for (const tile of [b,joining]) {
                check(Object.values(tile.permutation.getAllStates()).some(v=>v>0),name+" missing seam update");
            }
            placed++;
            if (placed%12===0) log("placements "+placed);
        }
        check(!dimension.getEntities({type:"minecraft:item"}).length,"unexpected drops");
        for (const [face,axis] of [[Direction.East,"x"],[Direction.South,"z"]]) {
            const b=next();
            b.west().setType("minecraft:dirt");
            b.north().setType("minecraft:dirt");
            await place(b,"deepslate",1,face);
            check(b.typeId==="minecraft:deepslate" && state(b,"pillar_axis")===axis,"deepslate "+axis);
        }
        for (const name of ["bamboo_fence","white_stained_glass","oak_planks"]) {
            const b=next();
            await place(b,name);
            check(b.typeId==="minecraft:"+name,"unmapped "+name);
        }
        // Vanilla mechanisms must survive both model retirement and RP variations.
        let vanilla=0;
        for (const name of ["stone","sculk","waterlily",
                            "cake","large_fern","tall_grass","gravel","cracked_stone_bricks",
                            "mossy_stone_bricks","stone_bricks","mossy_cobblestone","grass_block",
                            "dirt","coarse_dirt","infested_stone_bricks","infested_cracked_stone_bricks",
                            "infested_mossy_stone_bricks","kelp","seagrass"]) {
            const b=next();
            const wet=name==="kelp" || name==="seagrass";
            if (name==="waterlily") b.below().setType("minecraft:water");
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
        await place(book,"bookshelf",2,Direction.Up,{named:true});
        check(cases.bookshelf.includes(first) && first===book.typeId,"unstable variant");
        // Enchanting and beacon logic requires the original vanilla IDs.
        book.setType("minecraft:air");
        book.west(2).setType("minecraft:enchanting_table");
        await place(book,"bookshelf",2,Direction.Up,{native:true});
        const glass=next();
        glass.below(3).setType("minecraft:beacon");
        await place(glass,"blue_stained_glass",2,Direction.Up,{native:true});
        const snowy = next();
        snowy.above().setType("minecraft:snow");
        await place(snowy,"grass_block");
        check(snowy.typeId==="minecraft:grass_block","snowy grass converted");
        const old = next(), skip = next(), creative = next();
        old.setType("minecraft:bookshelf");
        p.addTag("mzc_keep_vanilla");
        await place(skip,"bookshelf");
        p.removeTag("mzc_keep_vanilla");
        check(old.typeId==="minecraft:bookshelf" && skip.typeId===old.typeId,"opt-out or scripted placement");
        const grass=await plantRow(p,bag,at,"short_grass",58);
        const fern=await plantRow(p,bag,at,"fern",61);
        p.setGameMode(GameMode.Creative);
        await place(creative,"bookshelf");
        return {placed,models:ids.length,vanilla,planted:grass+fern};
    } finally {
        if (p.isValid) p.disconnect();
    }
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if (e.id==="seasons:placementtest") run().then(r=>log("SUCCESS "+JSON.stringify(r))).catch(err=>log("FAIL "+err+" "+err.stack));
});
