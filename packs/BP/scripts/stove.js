import {MolangVariableMap, system, world} from "@minecraft/server";

const pose = "mzc:stove_pose";
const active = new Map();
const address = (d, at) => [d.id, at.x, at.y, at.z].join("/");

// Local coordinates in model pixels. Read the current turn on each beat so
// the two colours stay under their own mills even when turned mid-motion.
function nozzle(b) {
    const p = b.permutation;
    const dir = ["north","east","south","west"].indexOf(p.getState("minecraft:cardinal_direction"));
    const yaw = (4*dir + [0,1,2,-1][p.getState("mzc:turn")]) * Math.PI/8;
    const c = Math.cos(yaw), s = Math.sin(yaw);
    return (x,y,z) => ({
        x: b.x + .5 - (x*c + z*s)/16, y: b.y + y/16, z: b.z + .5 + (z*c - x*s)/16
    });
}

function chop(b, beat, raised) {
    if (raised) return;
    const hit = nozzle(b)(-4, 2.2, -1);
    b.dimension.playSound("hit.wood", hit, {pitch: [1.1, 1.25, 1.45, .92][beat], volume: .52});
    b.dimension.spawnParticle("mzc:stove_chop", hit);
}

function simmer(b, beat, raised) {
    const at = nozzle(b);
    if (!raised) {
        b.dimension.playSound("note.iron_xylophone", at(0,11,0), {pitch: [1.5,1.25,1][beat], volume: .23});
        return;
    }
    b.dimension.playSound("bubble.up", at(0,10,2), {pitch: [.86,1.04,1.28][beat], volume: .44});
    for (const x of [-2,0,2]) b.dimension.spawnParticle("mzc:tea_steam", at(x,10.5,4.1));
}

function grind(b, beat, raised) {
    if (!raised) return;
    const at = nozzle(b);
    b.dimension.playSound("hit.gravel", b.center(), {pitch: [1.31,1.6,1.18][beat], volume: .51});
    for (const side of [1,-1]) {
        const v = new MolangVariableMap();
        v.setFloat("variable.salt", side < 0 ? 1 : 0);
        b.dimension.spawnParticle("mzc:stove_spice", at(3*side,3.4,2*side), v);
    }
}

// Alternate raised and resting poses. The last beat always lands back at rest.
const tools = new Map([
    ["mzc:raw_beef_1", [[5,3,4,3,3,4,4], chop]],
    ["mzc:cauldron_3", [[4,4,5,5,8], simmer]],
    ["mzc:sugar_2", [[5,4,5,4,6], grind]]
]);

function setPose(b, value) {
    const state = b.permutation;
    if (state.getState(pose) !== value) b.setPermutation(state.withState(pose, value));
}

function start(b) {
    const d = b.dimension, at = b.location, id = b.typeId, key = address(d, at);
    if (active.has(key)) return;
    const token = {};
    const [durations, effect] = tools.get(id);
    active.set(key, token);
    function step(i) {
        if (active.get(key) !== token) return;
        try {
            const block = d.getBlock(at);
            if (block?.typeId !== id || (i && block.permutation.getState(pose) !== i%2)) {
                active.delete(key);
                return;
            }
            const raised = 1 - i%2;
            setPose(block, raised);
            effect(block, Math.floor(i/2), raised);
            if (i < durations.length) system.runTimeout(() => step(i+1), durations[i]);
            else active.delete(key);
        } catch {
            // The nonzero pose carries a ticking reset for unloaded chunks.
            active.delete(key);
        }
    }
    step(0);
}

function interact(e) {
    if (e.cancel || e.itemStack || e.player.isSneaking || !tools.has(e.block.typeId)) return;
    e.cancel = true;
    if (e.isFirstEvent === false) return;
    const p = e.player, d = e.block.dimension, at = e.block.location, id = e.block.typeId;
    system.run(() => {
        if (!p.isValid || p.dimension.id !== d.id || !d.isChunkLoaded(at)) return;
        if (!["creative","survival"].includes(String(p.getGameMode()).toLowerCase())) return;
        const b = d.getBlock(at);
        if (b?.typeId !== id) return;
        const pos = p.location, c = b.center();
        if ((pos.x-c.x)**2 + (pos.y-c.y)**2 + (pos.z-c.z)**2 <= 64) start(b);
    });
}

world.beforeEvents.playerInteractWithBlock.subscribe(interact);
system.beforeEvents.startup.subscribe(({blockComponentRegistry: r}) => {
    const clear = ({block}) => active.delete(address(block.dimension, block.location));
    r.registerCustomComponent("mzc:stove", {
        onPlace: clear, onBreak: clear,
        onPlayerInteract({player,block}) {
            if (player && !player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({player,block});
        }
    });
    r.registerCustomComponent("mzc:stove_reset", {
        onTick({block}) {
            if (!active.has(address(block.dimension, block.location))) setPose(block, 0);
        }
    });
});
