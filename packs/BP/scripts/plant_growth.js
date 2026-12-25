import {BlockVolume, system, world} from "@minecraft/server";
import {originals} from "./model_materials.js";

export const groundPlants = new Map([
    ["minecraft:short_grass","mzc:mix_short_grass"],
    ["minecraft:fern","mzc:mix_fern"]
]);

// Check the final placement cell, not the clicked face or its supporting soil.
// This includes directly held variants that do not use mzc:pick_model.
const plantBlocks = [...originals.keys()].filter(id=>groundPlants.has(originals.get(id)));
world.beforeEvents.playerPlaceBlock.subscribe(e=>{
    if (e.cancel || !e.block.isValid) return;
    const target=e.block;
    if (target.isWaterlogged || target.typeId==="minecraft:water" ||
        target.typeId==="minecraft:flowing_water") e.cancel=true;
}, {blockTypes:plantBlocks});

// Bone meal runs natively, including the biome roll, flowers, double plants,
// particles and stack changes. The volume bounds observation, not generation.
const air = {includeTypes:["minecraft:air"]};
const shortPlants = {includeTypes:[...groundPlants.keys()]};
const pending = new Map();
const sides = [[1,0],[-1,0],[0,1],[0,-1]];

// Unlike vanilla grass, a custom block can make pale moss grow a vertical
// edge. Leave the plant native at that boundary or next to an unloaded chunk.
function preserveEdge({dimension,x,y,z}) {
    for (const [dx,dz] of sides) {
        const side={x:x+dx,y,z:z+dz};
        if (!dimension.isChunkLoaded(side) || dimension.getBlock(side)?.typeId==="minecraft:pale_moss_carpet")
            return true;
    }
    return false;
}

export function observeGrowth(player,block) {
    if (!player.isValid || !block.isValid || player.hasTag("mzc_keep_vanilla")) return;
    if (!block.typeId.startsWith("minecraft:") || groundPlants.has(block.typeId)) return;
    const {dimension,x,y,z}=block;
    const {min,max}=dimension.heightRange;
    const area=new BlockVolume(
        {x:x-8,y:Math.max(min,y-8),z:z-8},
        {x:x+8,y:Math.min(max-1,y+9),z:z+8}
    );
    const key=player.id;
    const empty=dimension.getBlocks(area,air,true);
    if (!empty.getCapacity()) return;
    const snapshot={dimension:dimension.id,x,y,z,tick:system.currentTick,empty};
    pending.set(key,snapshot);
    // Cancelled or failed uses have no after-event. Never re-use a stale mask.
    system.run(()=>{ if (pending.get(key)===snapshot) pending.delete(key); });
}

world.afterEvents.playerInteractWithBlock.subscribe(({player,block,beforeItemStack})=>{
    if (beforeItemStack?.typeId!=="minecraft:bone_meal" || !player.isValid) return;
    const prior=pending.get(player.id);
    if (!prior) return;
    pending.delete(player.id);
    if (!block.isValid || prior.tick!==system.currentTick || player.hasTag("mzc_keep_vanilla")) return;
    const {dimension,x,y,z}=block;
    if (dimension.id!==prior.dimension || x!==prior.x || y!==prior.y || z!==prior.z) return;

    // Filter the sparse list of former air cells in the engine. Never re-roll
    // an existing plant or change the kind of plant selected by Bedrock.
    const grown=dimension.getBlocks(prior.empty,shortPlants,true);
    for (const pos of grown.getBlockLocationIterator()) {
        const plant=dimension.getBlock(pos);
        if (!plant || plant.isWaterlogged || preserveEdge(plant)) continue;
        const feature=groundPlants.get(plant.typeId);
        // These are the same single_block_features used at world generation.
        // A vanilla pick can return false (no change); do not retry it.
        if (feature) dimension.placeFeature(feature,pos,false);
    }
});
