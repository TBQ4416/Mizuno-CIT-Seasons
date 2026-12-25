import {groundPlants, observeGrowth} from "./plant_growth.js";
import {models, originals, materialId} from "./model_materials.js";
import {needsVanilla} from "./native_links.js";
import {variant} from "./model_placement.js";
import {BlockPermutation, Direction, GameMode, LiquidType, PlayerPermissionLevel, system, world} from "@minecraft/server";

function placedVariant(source, block, states) {
    const {id,count} = models.get(source);
    const index = variant(block.location,count);
    return BlockPermutation.resolve(index ? id+"_"+index : id,states);
}

// A previous plant can mask the next patch of soil as the player walks.
// Trace through the replaceable plant only for a same-species replant.
// Leave ordinary clicks, including other blocks replacing grass, to Bedrock.
function continueRow(player, previous, source, states) {
    if (!player?.isValid || player.hasTag("mzc_keep_vanilla")) return;
    const mode = player.getGameMode(), level = player.playerPermissionLevel;
    if (mode!==GameMode.Survival && mode!==GameMode.Creative) return;
    if (level!==PlayerPermissionLevel.Member && level!==PlayerPermissionLevel.Operator) return;
    const index = player.selectedSlotIndex;
    const held = player.getComponent("minecraft:inventory")?.container?.getItem(index);
    if (held?.typeId!==models.get(source).id || !held.isStackableWith(held)) return;
    const ray = player.getBlockFromViewDirection({
        includePassableBlocks:false, includeLiquidBlocks:true,
        maxDistance:mode===GameMode.Creative ? 5 : 4.5
    });
    if (ray?.face!==Direction.Up || ray.block.y!==previous.y-1) return;
    const dx = Math.abs(ray.block.x-previous.x), dz = Math.abs(ray.block.z-previous.z);
    if (Math.max(dx,dz)!==1) return;
    const next = ray.block.above();
    if (!next?.isAir) return;
    const target = placedVariant(source,next,states);
    if (!next.canPlace(target,Direction.Up)) return;

    // Use the first writable phase, without a timer or repeating task.
    system.run(()=>{
        if (!previous.isValid || materialId(previous.typeId)!==source ||
            !next.isValid || !next.isAir || !player.isValid || player.hasTag("mzc_keep_vanilla") ||
            player.dimension.id!==next.dimension.id || player.selectedSlotIndex!==index ||
            player.playerPermissionLevel!==level || player.getGameMode()!==mode) return;
        const slot = player.getComponent("minecraft:inventory")?.container?.getSlot(index);
        if (!slot?.hasItem() || !slot.isStackableWith(held)) return;
        if (!next.canPlace(target,Direction.Up) || !next.trySetPermutation(target)) return;
        try {
            if (mode===GameMode.Survival) {
                if (slot.amount===1) slot.setItem();
                else slot.amount--;
            }
        } catch (error) {
            if (next.isValid && next.typeId===target.type.id) next.setType("minecraft:air");
            throw error;
        }
        next.dimension.playSound("place.grass",next.center(),{pitch:0.8});
    });
}

function grow({block,player}) {
    if (!player?.isValid || !block.isValid) return;
    const mode=player.getGameMode();
    if (mode!==GameMode.Survival && mode!==GameMode.Creative) return;
    const hand=player.getComponent("minecraft:inventory")?.container?.getSlot(player.selectedSlotIndex);
    if (!hand?.hasItem() || hand.typeId!=="minecraft:bone_meal") return;
    if (block.y+1>=block.dimension.heightRange.max) return;
    const top=block.above();
    if (!top?.isAir) return;
    const plant=originals.get(block.typeId)==="minecraft:fern" ? "minecraft:large_fern" : "minecraft:tall_grass";
    const lower=BlockPermutation.resolve(plant,{upper_block_bit:false});
    const upper=BlockPermutation.resolve(plant,{upper_block_bit:true});
    const old=block.permutation;
    block.setPermutation(lower);
    try {
        top.setPermutation(upper);
        if (mode===GameMode.Survival) {
            if (hand.amount===1) hand.setItem();
            else hand.amount--;
        }
    } catch (error) {
        if (top.typeId===plant) top.setType("minecraft:air");
        block.setPermutation(old);
        throw error;
    }
    block.dimension.playSound("item.bone_meal.use",block.center());
    block.dimension.spawnParticle("minecraft:crop_growth_emitter",block.center());
}
// An onPlayerInteract component consumes *all* clicks, even ordinary block
// placement on replaceable vegetation. Intercept bone meal alone.
world.beforeEvents.playerInteractWithBlock.subscribe(e=>{
    if (e.cancel || e.itemStack?.typeId!=="minecraft:bone_meal") return;
    const {block,player}=e;
    const id=block.typeId, source=originals.get(id);
    if (!groundPlants.has(source)) return observeGrowth(player,block);
    e.cancel=true;
    if (!e.isFirstEvent) return;
    const slot=player.selectedSlotIndex;
    system.run(()=>{
        if (block.isValid && block.typeId===id && player.isValid && player.selectedSlotIndex===slot &&
            player.dimension.id===block.dimension.id) grow({block,player});
    });
});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:registry})=>{

    registry.registerCustomComponent("mzc:pick_model",{
        beforeOnPlayerPlace(e) {
            const perm=e.permutationToPlace, source=originals.get(perm.type.id);
            if (groundPlants.has(source) && materialId(e.block.typeId)===source) {
                e.cancel=true;
                continueRow(e.player,e.block,source,perm.getAllStates());
                return;
            }
            if (needsVanilla(e.block,source)) {
                e.permutationToPlace=BlockPermutation.resolve(source);
                return;
            }
            e.permutationToPlace=placedVariant(source,e.block,perm.getAllStates());
        }
    });
});


// Beta 2.13: permutationToPlace is read-only. Cancel only placements we can
// replay safely. The event already gives the final cell, including side clicks.
const fenceTypes = [...models.keys()].filter(id=>id.endsWith("_fence"));
function useFencePreview(player) {
    if (!player.isValid || player.hasTag("mzc_keep_vanilla") || player.hasTag("mzc_fence_after")) return false;
    const level = player.playerPermissionLevel;
    return level===PlayerPermissionLevel.Member || level===PlayerPermissionLevel.Operator;
}

world.beforeEvents.playerPlaceBlock.subscribe(event=>{
    if (event.cancel) return;
    const {block, player, permutationToPlace} = event;
    const type = permutationToPlace.type.id;
    if (!block.isValid || !useFencePreview(player)) return;
    const mode = player.getGameMode();
    if (mode!==GameMode.Survival && mode!==GameMode.Creative) return;

    // Leave replaceable plants, flowing liquids and special stacks to Bedrock.
    const prior = block.permutation;
    const wet = block.typeId==="minecraft:water" && prior.getState("liquid_depth")===0;
    if (!block.isAir && !wet) return;
    const index = player.selectedSlotIndex;
    const held = player.getComponent("minecraft:inventory")?.container?.getItem(index);
    if (held?.typeId!==type || !held.isStackableWith(held)) return;
    const id = models.get(type).id;
    const states = id==="mzc:je_crimson_fence" ? {"mzc:grain":variant(block.location,3)} : {};
    const target = BlockPermutation.resolve(id,states);
    if (wet && !target.canContainLiquid(LiquidType.Water)) return;

    event.cancel = true;
    system.run(()=>{
        // Recheck both the destination and the actual hand after read-only mode.
        if (!block.isValid || !useFencePreview(player) || player.dimension.id!==block.dimension.id ||
            player.selectedSlotIndex!==index || player.getGameMode()!==mode ||
            !block.matches(prior.type.id,prior.getAllStates())) return;
        const slot = player.getComponent("minecraft:inventory")?.container?.getSlot(index);
        if (!slot?.hasItem() || slot.typeId!==type || !slot.isStackableWith(held)) return;
        if (!block.trySetPermutation(target)) return;
        try {
            if (wet && !block.isWaterlogged) block.setWaterlogged(true);
            if (mode===GameMode.Survival) {
                if (slot.amount===1) slot.setItem();
                else slot.amount--;
            }
        } catch (error) {
            if (block.isValid && block.typeId===id) block.setPermutation(prior);
            throw error;
        }
        const stone = type==="minecraft:nether_brick_fence";
        block.dimension.playSound(stone ? "place.stone" : "place.wood",block.center(),{pitch:0.8});
    });
}, {blockTypes:fenceTypes});
