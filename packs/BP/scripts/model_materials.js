// Shared by placement, loot, inventory and the offline recipe generator.
// Each row contains the vanilla item, its primary placer and optional model count.
// Do not add independent CIT decorations (e.g. mzc:oak_fence_0).
export const materialPairs = [
    ["minecraft:oak_fence","mzc:je_oak_fence"],
    ["minecraft:fence_gate","mzc:je_oak_fence_gate"],
    ["minecraft:spruce_fence","mzc:je_spruce_fence"],
    ["minecraft:spruce_fence_gate","mzc:je_spruce_fence_gate"],
    ["minecraft:birch_fence","mzc:je_birch_fence"],
    ["minecraft:birch_fence_gate","mzc:je_birch_fence_gate"],
    ["minecraft:jungle_fence","mzc:je_jungle_fence"],
    ["minecraft:jungle_fence_gate","mzc:je_jungle_fence_gate"],
    ["minecraft:acacia_fence","mzc:je_acacia_fence"],
    ["minecraft:acacia_fence_gate","mzc:je_acacia_fence_gate"],
    ["minecraft:dark_oak_fence","mzc:je_dark_oak_fence"],
    ["minecraft:dark_oak_fence_gate","mzc:je_dark_oak_fence_gate"],
    ["minecraft:mangrove_fence","mzc:je_mangrove_fence"],
    ["minecraft:mangrove_fence_gate","mzc:je_mangrove_fence_gate"],
    ["minecraft:cherry_fence","mzc:je_cherry_fence"],
    ["minecraft:cherry_fence_gate","mzc:je_cherry_fence_gate"],
    ["minecraft:crimson_fence","mzc:je_crimson_fence"],
    ["minecraft:crimson_fence_gate","mzc:je_crimson_fence_gate"],
    ["minecraft:warped_fence","mzc:je_warped_fence"],
    ["minecraft:warped_fence_gate","mzc:je_warped_fence_gate"],
    ["minecraft:nether_brick_fence","mzc:je_nether_brick_fence"],
    ["minecraft:brick_wall","mzc:je_brick_wall"],
    ["minecraft:cobblestone_wall","mzc:je_cobblestone_wall"],
    ["minecraft:end_stone_brick_wall","mzc:je_end_stone_brick_wall"],
    ["minecraft:mossy_cobblestone_wall","mzc:je_mossy_cobblestone_wall"],
    ["minecraft:mossy_stone_brick_wall","mzc:je_mossy_stone_brick_wall"],
    ["minecraft:nether_brick_wall","mzc:je_nether_brick_wall"],
    ["minecraft:red_nether_brick_wall","mzc:je_red_nether_brick_wall"],
    ["minecraft:stone_brick_wall","mzc:je_stone_brick_wall"],
    ["minecraft:birch_double_slab","mzc:ctm_birch_double_slab"],
    ["minecraft:brick_double_slab","mzc:ctm_brick_double_slab"],
    ["minecraft:chiseled_red_sandstone","mzc:ctm_chiseled_red_sandstone"],
    ["minecraft:chiseled_sandstone","mzc:ctm_chiseled_sandstone"],
    ["minecraft:chiseled_stone_bricks","mzc:ctm_chiseled_stone_bricks"],
    ["minecraft:grass_path","mzc:ctm_grass_path"],
    ["minecraft:mossy_stone_brick_double_slab","mzc:ctm_mossy_stone_brick_double_slab"],
    ["minecraft:nether_brick_double_slab","mzc:ctm_nether_brick_double_slab"],
    ["minecraft:quartz_double_slab","mzc:ctm_quartz_double_slab"],
    ["minecraft:red_nether_brick_double_slab","mzc:ctm_red_nether_brick_double_slab"],
    ["minecraft:red_sandstone","mzc:ctm_red_sandstone"],
    ["minecraft:sandstone","mzc:ctm_sandstone"],
    ["minecraft:blue_stained_glass","mzc:glass_blue"],
    ["minecraft:brown_stained_glass","mzc:glass_brown"],
    ["minecraft:cyan_stained_glass","mzc:glass_cyan"],
    ["minecraft:gray_stained_glass","mzc:glass_gray"],
    ["minecraft:light_blue_stained_glass","mzc:glass_light_blue"],
    ["minecraft:light_gray_stained_glass","mzc:glass_light_gray"],
    ["minecraft:lime_stained_glass","mzc:glass_lime"],
    ["minecraft:magenta_stained_glass","mzc:glass_magenta"],
    ["minecraft:orange_stained_glass","mzc:glass_orange"],
    ["minecraft:pink_stained_glass","mzc:glass_pink"],
    ["minecraft:purple_stained_glass","mzc:glass_purple"],
    ["minecraft:red_stained_glass","mzc:glass_red"],
    ["minecraft:yellow_stained_glass","mzc:glass_yellow"],
    ["minecraft:blue_terracotta","mzc:terracotta_blue"],
    ["minecraft:brown_terracotta","mzc:terracotta_brown"],
    ["minecraft:cyan_terracotta","mzc:terracotta_cyan"],
    ["minecraft:gray_terracotta","mzc:terracotta_gray"],
    ["minecraft:light_blue_terracotta","mzc:terracotta_light_blue"],
    ["minecraft:light_gray_terracotta","mzc:terracotta_light_gray"],
    ["minecraft:lime_terracotta","mzc:terracotta_lime"],
    ["minecraft:magenta_terracotta","mzc:terracotta_magenta"],
    ["minecraft:orange_terracotta","mzc:terracotta_orange"],
    ["minecraft:pink_terracotta","mzc:terracotta_pink"],
    ["minecraft:purple_terracotta","mzc:terracotta_purple"],
    ["minecraft:red_terracotta","mzc:terracotta_red"],
    ["minecraft:yellow_terracotta","mzc:terracotta_yellow"],
    ["minecraft:white_terracotta","mzc:terracotta_white"],
    ["minecraft:green_terracotta","mzc:terracotta_green"],
    ["minecraft:black_terracotta","mzc:terracotta_black"],
    ["minecraft:hardened_clay","mzc:terracotta"],
    ["minecraft:bookshelf","mzc:je_bookshelf",3],
    ["minecraft:crafting_table","mzc:je_crafting_table"],
    ["minecraft:fern","mzc:je_fern",5],
    ["minecraft:short_grass","mzc:je_grass",4]
];

export const models = new Map();
export const originals = new Map();
for (const [source,id,count=1] of materialPairs) {
    models.set(source,{id,count});
    for (let i=0;i<count;i++) originals.set(i ? id+"_"+i : id,source);
}

// Canonicalize only ingredient reads. Never change the real stack or the output.
export function materialId(value) {
    const id = typeof value==="string" ? value : value?.typeId;
    return originals.get(id) ?? id;
}

export function isMaterial(value, expected) {
    const id = materialId(value);
    return id !== undefined && id === materialId(expected);
}

// For event filters and sets, expand IDs once, then register a single listener.
export function materialIds(...items) {
    const result = new Set();
    for (const value of items) {
        const source = materialId(value);
        if (!source) continue;
        result.add(source);
        const model = models.get(source);
        if (!model) continue;
        for (let i=0;i<model.count;i++) result.add(i ? model.id+"_"+i : model.id);
    }
    return [...result];
}
