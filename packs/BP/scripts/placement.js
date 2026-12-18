import {BlockPermutation, LiquidType, world} from "@minecraft/server";

// Only blockstate models and connected tiles have vanilla counterparts.
// The similarly named CIT furniture (e.g. oak_fence_0) is deliberately separate.
const models = new Map();
function register(source, target, count=1) {
    models.set("minecraft:"+source, {id:"mzc:"+target, count});
}
for (const wood of ["oak","spruce","birch","jungle","acacia","dark_oak","mangrove","cherry","crimson","warped"]) {
    register(wood+"_fence", "je_"+wood+"_fence");
    register(wood==="oak" ? "fence_gate" : wood+"_fence_gate", "je_"+wood+"_fence_gate");
}
register("nether_brick_fence", "je_nether_brick_fence");

const glass = ["blue","brown","cyan","gray","light_blue","light_gray","lime","magenta","orange","pink","purple","red","yellow"];
for (const color of glass) register(color+"_stained_glass", "glass_"+color);
for (const color of [...glass,"white","green","black"]) register(color+"_terracotta", "terracotta_"+color);
register("hardened_clay", "terracotta");

for (const [name, count] of Object.entries({
    bookshelf:3, cake:3, coarse_dirt:1, crafting_table:1, deepslate:1, gravel:1, stone:1,
    cracked_stone_bricks:3, mossy_stone_bricks:3, infested_cracked_stone_bricks:3, infested_mossy_stone_bricks:3,
    sculk:2, grass_block:4, fern:5, large_fern:2, tall_grass:2, seagrass:3
})) register(name, "je_"+name, count);
register("short_grass", "je_grass", 4);
register("grass_path", "je_dirt_path");
register("kelp", "je_kelp_plant", 2);
register("waterlily", "je_lily_pad", 3);

const facing = "minecraft:cardinal_direction";
const headings = ["south","west","north","east"];
const axes = {x:"east", y:"up", z:"north"};
const snow = new Set(["minecraft:snow_layer","minecraft:snow","minecraft:powder_snow"]);

// Replacing a block at the same coordinates should restore the same artwork.
function variant({x,y,z}, count) {
    const h = Math.imul(x,73856093) ^ Math.imul(y,19349663) ^ Math.imul(z,83492791);
    return (Math.imul(h ^ (h>>>15),0x2c1b3c6d)>>>0) % count;
}

world.afterEvents.playerPlaceBlock.subscribe(({block, player})=>{
    if (!block.isValid || !player.isValid || player.hasTag("mzc_keep_vanilla")) return;
    const model = models.get(block.typeId);
    if (!model) return;
    let {id, count} = model;
    const source = block.permutation;
    const states = {};
    let top;
    if (id.endsWith("_fence_gate")) {
        states[facing] = source.getState(facing);
        states["mzc:gate_open"] = source.getState("open_bit");
        states["mzc:in_wall"] = source.getState("in_wall_bit");
    } else if (id==="mzc:je_deepslate") {
        states["minecraft:block_face"] = axes[source.getState("pillar_axis")];
    } else if (id.startsWith("mzc:je_") && !id.endsWith("_fence")) {
        states[facing] = headings[Math.round(player.getRotation().y/90) & 3];
        if (id==="mzc:je_cake") states["mzc:bites"] = source.getState("bite_counter");
        if (id==="mzc:je_grass_block" && block.y+1<block.dimension.heightRange.max &&
            snow.has(block.above()?.typeId)) {
            id += "_4";
            count = 1;
        }
        if (id==="mzc:je_large_fern" || id==="mzc:je_tall_grass") {
            if (source.getState("upper_block_bit")) return;
            top = block.above();
            if (top?.typeId!==block.typeId || !top.permutation.getState("upper_block_bit")) return;
        }
        if (id==="mzc:je_seagrass") {
            const part = source.getState("sea_grass_type");
            if (part==="double_top") return;
            if (part==="double_bot") {
                top = block.above();
                if (top?.typeId!==block.typeId || top.permutation.getState("sea_grass_type")!=="double_top") return;
                id = "mzc:je_tall_seagrass";
                count = 2;
            }
        }
    }
    const index = count>1 ? variant(block.location,count) : 0;
    const target = BlockPermutation.resolve(index ? id+"_"+index : id, states);
    const wet = block.isWaterlogged, wetTop = top?.isWaterlogged;
    if ((wet || wetTop) && !target.canContainLiquid(LiquidType.Water)) return;

    // Bedrock has already validated placement and charged the correct stack.
    // setPermutation alone leaves the vanilla upper half behind. Replace both
    // validated halves in this callback before either can break and drop.
    if (top) top.setPermutation(target.withState("minecraft:multi_block_part",1));
    block.setPermutation(target);
    if (wet && !block.isWaterlogged) block.setWaterlogged(true);
    if (wetTop && top.typeId===target.type.id && !top.isWaterlogged) top.setWaterlogged(true);
}, {blockTypes:[...models.keys()]});
