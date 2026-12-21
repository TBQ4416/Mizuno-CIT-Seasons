import {system} from "@minecraft/server";

const state = "mzc:vertical_join";
const prefix = "mzc:ctm_";

// Also used by the vanilla placement handler before it writes the custom block.
// A double slab matches only another double slab, never either single half.
export function verticalPermutation(block, permutation) {
    const current = permutation.getState(state);
    if (current === undefined) return permutation;
    const id = permutation.type.id;
    const vanilla = "minecraft:" + id.slice(prefix.length);
    const {dimension, x, y, z} = block;
    const {min, max} = dimension.heightRange;
    function matches(at) {
        if (at < min || at >= max) return false;
        const other = dimension.getBlock({x, y:at, z})?.typeId;
        return other === id || other === vanilla;
    }
    const join = (matches(y + 1) ? 1 : 0) | (matches(y - 1) ? 2 : 0);
    return current === join ? permutation : permutation.withState(state, join);
}

// Let simultaneous placements and breaks settle before reading the column.
// Vertically adjacent cells share a chunk, so no border scan or timer is needed.
const pending = new Map();
function queue({dimension, x, y, z}, neighbours) {
    const {min, max} = dimension.heightRange;
    if (!pending.size) system.run(flush);
    const radius = neighbours ? 1 : 0;
    for (let at = Math.max(y - radius, min); at <= y + radius && at < max; at++) {
        pending.set(dimension.id + "/" + x + "/" + at + "/" + z, {dimension, x, y:at, z});
    }
}

function flush() {
    try {
        let budget = 128;
        for (const [key, pos] of pending) {
            if (!budget--) break;
            pending.delete(key);
            if (!pos.dimension.isChunkLoaded(pos)) continue;
            const block = pos.dimension.getBlock(pos);
            if (!block?.typeId.startsWith(prefix)) continue;
            const current = block.permutation;
            const next = verticalPermutation(block, current);
            if (next !== current) block.setPermutation(next);
        }
    } finally {
        if (pending.size) system.run(flush);
    }
}

system.beforeEvents.startup.subscribe(({blockComponentRegistry}) => {
    blockComponentRegistry.registerCustomComponent("mzc:vertical", {
        beforeOnPlayerPlace(event) {
            event.permutationToPlace = verticalPermutation(event.block, event.permutationToPlace);
        },
        onPlace({block, previousBlock}) {
            if (previousBlock?.type.id !== block.typeId) queue(block, true);
        },
        onBreak({block}) {
            queue(block, true);
        },
        onNeighborChanged(event) {
            // A neighbour's own join bits cannot change our membership.
            if (event.getChanges().some(c => c.previousPermutation.type.id !== c.blockPermutation.type.id))
                queue(event.block, false);
        },
    });
});
