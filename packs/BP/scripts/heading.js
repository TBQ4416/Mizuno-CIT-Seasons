export const dirs = ["north","east","south","west"];

// Placement only. A side click already uses the supporting face in mount.js.
// The rotation wands keep all sub-angles, including those saved in old worlds.
export const cardinalPlacement = new Set([
    "white_carpet_0", "orange_carpet_0", "orange_carpet_0a", "magenta_carpet_0",
    "magenta_carpet_0a", "light_blue_carpet_0", "light_blue_carpet_0a", "yellow_carpet_0",
    "yellow_carpet_0a", "lime_carpet_0", "lime_carpet_0a", "pink_carpet_0",
    "pink_carpet_0a", "gray_carpet_0", "gray_carpet_0a", "light_gray_carpet_0",
    "light_gray_carpet_0a", "cyan_carpet_0", "cyan_carpet_0a", "purple_carpet_0",
    "purple_carpet_0a", "blue_carpet_0", "blue_carpet_0a", "brown_carpet_0",
    "brown_carpet_0a", "green_carpet_0", "green_carpet_0a", "red_carpet_0",
    "red_carpet_0a", "black_carpet_0", "black_carpet_0a", "painting_decor_50",
    "painting_decor_50a", "painting_decor_50b", "painting_decor_50c", "painting_decor_50d",
    "painting_decor_50e", "painting_decor_51", "painting_decor_51a", "painting_decor_51b",
    "painting_decor_51c", "painting_decor_51d", "painting_decor_51e", "painting_decor_52",
    "painting_decor_52a", "painting_decor_52b", "painting_decor_52c", "painting_decor_52d",
    "painting_decor_52e", "painting_decor_30", "painting_decor_30a", "painting_decor_30b",
    "painting_decor_31", "painting_decor_31a", "painting_decor_31b", "painting_decor_32",
    "painting_decor_32a", "painting_decor_32b", "painting_decor_33", "painting_decor_33a",
    "painting_decor_33b", "painting_decor_34", "painting_decor_34a", "painting_decor_34b",
    "birch_leaves_2", "birch_leaves_2a", "oak_leaves_2", "oak_leaves_2a",
    "painting_0", "painting_0a", "painting_0b", "painting_0c",
    "painting_0d", "painting_1", "painting_1a", "painting_1b",
    "painting_1c", "painting_1d", "painting_2", "painting_2a",
    "painting_2b", "painting_2c", "painting_2d", "painting_2e",
    "painting_2f", "painting_3", "painting_3a", "painting_3b",
    "painting_3c", "painting_4", "painting_4a", "painting_4b",
    "painting_4c", "painting_4d", "painting_4e", "painting_4f",
    "painting_4g", "painting_4h", "painting_4i", "painting_4j",
    "painting_4k", "painting_5", "painting_5a", "painting_5b",
    "painting_5c", "painting_6", "painting_6a", "painting_6b",
    "painting_6c", "painting_6d", "painting_6e", "painting_6f",
    "painting_7", "painting_7a", "painting_8", "painting_decor_12",
    "painting_decor_13", "painting_decor_15", "painting_decor_15a", "painting_decor_15b",
    "painting_decor_15c", "painting_decor_41", "painting_decor_42"
]);

// The meshes are 0°, +22.5°, +45° and -22.5°. For the fourth step
// the last mesh belongs to the next cardinal direction, including at wraparound.
export function splitHeading(step) {
    const sub = step % 4;
    const index = Math.floor((step + 1) / 4) % 4;
    return {index, sub};
}

export function facePlayer(permutation, yaw) {
    // Bedrock already set cardinal_direction from the placement trait.
    if (cardinalPlacement.has(permutation.type.id.slice(4))) return permutation.withState("mzc:turn", 0);
    // At yaw 0 the player looks south. Our untransformed models face +Z,
    // so the south state (180°) puts their front towards the player.
    const step = (Math.round(yaw / 22.5) + 8) & 15;
    const {index, sub} = splitHeading(step);
    return permutation.withState("minecraft:cardinal_direction", dirs[index]).withState("mzc:turn", sub);
}
