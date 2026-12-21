import {models, originals} from "./model_materials.js";
import {installNativeLinks, needsVanilla} from "./native_links.js";
import {installModelLoot} from "./model_loot.js";
import {installModelInventory} from "./rail_inventory.js";
import {BlockPermutation, LiquidType, world} from "@minecraft/server";

const facing = "minecraft:cardinal_direction";
const headings = ["south","west","north","east"];

// Replacing a block at the same coordinates should restore the same artwork.
export function variant({x,y,z}, count) {
    const h = Math.imul(x,73856093) ^ Math.imul(y,19349663) ^ Math.imul(z,83492791);
    return (Math.imul(h ^ (h>>>15),0x2c1b3c6d)>>>0) % count;
}

// Native item placers resolve variants in the placement transaction. Preserve
// Bedrock's own placement checks, facing, inventory charge and placement sound.
installModelInventory(models);
installModelLoot(originals);
installNativeLinks(originals);

world.afterEvents.playerPlaceBlock.subscribe(({block, player})=>{
    if (!block.isValid || !player.isValid || player.hasTag("mzc_keep_vanilla")) return;
    const model = models.get(block.typeId);
    if (!model || needsVanilla(block,block.typeId)) return;
    const {id, count} = model;
    const source = block.permutation;
    const states = {};
    if (id.endsWith("_fence_gate")) {
        states[facing] = source.getState(facing);
        states["mzc:gate_open"] = source.getState("open_bit");
        states["mzc:in_wall"] = source.getState("in_wall_bit");
    } else if (id.startsWith("mzc:je_") && !id.endsWith("_fence") && !id.endsWith("_wall")) {
        states[facing] = headings[Math.round(player.getRotation().y/90) & 3];
    }
    const index = count>1 ? variant(block.location,count) : 0;
    const target = BlockPermutation.resolve(index ? id+"_"+index : id, states);
    const wet = block.isWaterlogged;
    if (wet && !target.canContainLiquid(LiquidType.Water)) return;

    // Bedrock has already validated placement and charged the correct stack.
    block.setPermutation(target);
    if (wet && !block.isWaterlogged) block.setWaterlogged(true);
}, {blockTypes:[...models.keys()]});
