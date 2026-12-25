import {LiquidType, system} from "@minecraft/server";
import {materialId} from "./model_materials.js";
import {variant} from "./model_placement.js";

// In 26.71 the connection trait sees stone but misses both vanilla walls
// and custom ones. Keep the incoming connection rule and compute our own
// arms (N=1, E=2, S=4, W=8) on placement and neighbour changes only.
const mask = "mzc:wall_mask";
const sides = [[0,-1],[1,0],[0,1],[-1,0]];
const stairBack = [2,1,3,0];
function joins(block, index) {
    if (block.isAir || block.isLiquid) return false;
    const id = materialId(block);
    if (id.startsWith("minecraft:") && (id.endsWith("_wall") ||
        id.endsWith("_pane") || id.endsWith("_bars"))) return true;
    if (id.endsWith("fence_gate")) {
        const facing = block.permutation.getState("minecraft:cardinal_direction");
        return (facing === "north" || facing === "south") === !!(index & 1);
    }
    if (id.endsWith("_stairs")) {
        return block.permutation.getState("weirdo_direction") === stairBack[index];
    }
    if (id.endsWith("_fence") || id.endsWith("_leaves") || id.endsWith("_door") ||
        id.endsWith("_trapdoor") || id.endsWith("_bed") || id.endsWith("_sign") ||
        id.endsWith("_torch") || id.endsWith("_carpet") || id === "minecraft:barrier" ||
        id === "minecraft:torch" || id === "minecraft:bed" || id === "minecraft:ladder") return false;
    if (id.endsWith("_slab")) return id.includes("double");
    // Standalone 3D cannot import the CTM material table. Recognize its full
    // blocks without treating numbered CIT glass bottles or pots as solids.
    if (id.startsWith("mzc:") && !id.startsWith("mzc:ctm_") &&
        !/^mzc:(?:glass_[a-z_]+|terracotta(?:_[a-z_]+)?)$/.test(id)) return false;
    return block.isLiquidBlocking(LiquidType.Water) && !block.canContainLiquid(LiquidType.Water);
}

function connections(block, previous) {
    const {dimension, x, y, z} = block;
    let result = previous;
    for (let i = 0; i < sides.length; i++) {
        const [dx, dz] = sides[i];
        const at = {x:x+dx, y, z:z+dz};
        // Retain the last arm across a temporarily unloaded chunk boundary.
        if (!dimension.isChunkLoaded(at)) continue;
        const other = dimension.getBlock(at);
        if (!other?.isValid) continue;
        if (joins(other, i)) result |= 1 << i;
        else result &= ~(1 << i);
    }
    return result;
}

// Java's vertical 0 0 1 1 pattern only distinguishes a matching block above.
// Profile 1 raises the masonry under a different wall or a solid ceiling
// without extending the matching texture. The underside never uses CTM.
const profile = "mzc:wall_profile", moss = "mzc:wall_moss";
function cap(block, type) {
    if (block.y + 1 >= block.dimension.heightRange.max) return 0;
    const above = block.above();
    if (!above?.isValid || above.isAir || above.isLiquid) return 0;
    const id = materialId(above);
    if (id === materialId(type)) return 2;
    if (id.endsWith("_wall") && id.startsWith("minecraft:")) return 1;
    const half = above.permutation.getState("minecraft:vertical_half");
    if (half !== undefined) return half === "bottom" ? 1 : 0;
    return above.isLiquidBlocking(LiquidType.Water) &&
        !above.canContainLiquid(LiquidType.Water) && !id.endsWith("_fence_gate") ? 1 : 0;
}

function resolve(block, p) {
    const prev = p.getState(mask);
    const arms = connections(block, prev);
    if (prev !== arms) p = p.withState(mask, arms);
    const next = cap(block, p.type.id);
    if (p.getState(profile) !== next) p = p.withState(profile, next);
    const index = p.getState(moss);
    if (index !== undefined) {
        const shade = variant(block.location, 3);
        if (shade !== index) p = p.withState(moss, shade);
    }
    return p;
}

function refresh({block}) {
    if (!block.isValid) return;
    const before = block.permutation;
    if (before.getState(profile) === undefined) return;
    const after = resolve(block, before);
    if (after === before) return;
    const wet = block.isWaterlogged;
    block.setPermutation(after);
    if (wet && !block.isWaterlogged) block.setWaterlogged(true);
}

system.beforeEvents.startup.subscribe(({blockComponentRegistry})=>{
    blockComponentRegistry.registerCustomComponent("mzc:masonry_wall", {
        beforeOnPlayerPlace(e) {
            e.permutationToPlace = resolve(e.block, e.permutationToPlace);
        },
        onPlace: refresh,
        onNeighborChanged: refresh
    });
});
