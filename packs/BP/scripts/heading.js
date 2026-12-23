export const dirs = ["north","east","south","west"];

// The meshes are 0°, +22.5°, +45° and -22.5°. For the fourth step
// the last mesh belongs to the next cardinal direction, including at wraparound.
export function splitHeading(step) {
    const sub = step % 4;
    const index = Math.floor((step + 1) / 4) % 4;
    return {index, sub};
}

export function facePlayer(permutation, yaw) {
    // At yaw 0 the player looks south. Our untransformed models face +Z,
    // so the south state (180°) puts their front towards the player.
    const step = (Math.round(yaw / 22.5) + 8) & 15;
    const {index, sub} = splitHeading(step);
    return permutation.withState("minecraft:cardinal_direction", dirs[index]).withState("mzc:turn", sub);
}
