import { MolangVariableMap, system, world } from "@minecraft/server";

// Basket rims and plant tops are measured in pixels from the shelf.
const heights = new Map(Object.entries({
    apple_1: 9, golden_apple_1: 9, sweet_berries_1: 7, glow_berries_1: 8, egg_0: 5.5,
    carrot_1: 7, potato_1: 8, beetroot_1: 9, carrot_2: 21, potato_2: 21, beetroot_2: 21
}));
const active = new Map();
const address = b => [b.dimension.id, b.x, b.y, b.z].join("/");

// Simulate a toss entirely on the client. The two endpoints sit at equal
// height, so the apex is h at time T/2, and the fruit returns at T.
function toss(d, sprite, start, end, ticks, height, spin, radius, tilt = 0) {
    const T = ticks / 20, h = height / 16;
    const params = new MolangVariableMap();
    params.setFloat("variable.duration", T);
    params.setFloat("variable.vx", (end.x-start.x) / T);
    params.setFloat("variable.vy", 4*h / T);
    params.setFloat("variable.vz", (end.z-start.z) / T);
    params.setFloat("variable.gravity", -8*h / (T*T));
    params.setFloat("variable.spin", spin / T);
    params.setFloat("variable.radius", radius);
    params.setFloat("variable.tilt", tilt);
    d.spawnParticle("mzc:orchard_" + sprite, start, params);
}

function play(b, viewer) {
    const key = address(b), d = b.dimension, loc = b.location, id = b.typeId;
    if (active.has(key)) return;
    const kind = id.slice(4), height = heights.get(kind);
    const ticket = {};
    active.set(key, ticket);
    // Keep the heart facing the original viewer even if they walk away.
    const view = Math.atan2(viewer.x - loc.x - .5, viewer.z - loc.z - .5);
    function beat(t) {
        if (active.get(key) !== ticket) return;
        try {
            const block = d.getBlock(loc);
            if (block?.typeId !== id || t >= 26) return active.delete(key);
            const state = block.permutation;
            const face = ["north","east","south","west"].indexOf(state.getState("minecraft:cardinal_direction"));
            const yaw = (4*face + [0,1,2,-1][state.getState("mzc:turn")])*Math.PI/8;
            const c = Math.cos(yaw), s = Math.sin(yaw);
            const at = (x=0, y=0, z=0) => ({
                x: loc.x+.5 + (x*c-z*s)/16,
                y: loc.y + (height+y)/16,
                z: loc.z+.5 + (x*s+z*c)/16
            });
            const sound = (name, pitch, volume=.38) => d.playSound(name, at(), {volume,pitch});
            if (kind === "apple_1") {
                if (t === 0 || t === 7) {
                    const side = t === 0 ? 1 : -1;
                    toss(d,"apple",at(3*side,0,2*side),at(-3*side,0,-2*side),16,10,360*side,.19);
                    sound("random.pop", t === 0 ? .92 : 1.24);
                }
                if (t === 16 || t === 23) sound("note.xylophone", t === 16 ? 1.2 : 1.6, .27);
            } else if (kind === "golden_apple_1") {
                if (!t) {
                    toss(d,"apple_golden",at(),at(),24,10,360,.205);
                    sound("chime.amethyst_block", 1.18, .58);
                }
                if (t % 2 === 0 && t < 24) {
                    const a = t*Math.PI/12;
                    d.spawnParticle("mzc:post_spark",at(5.8*Math.cos(a),8+2*Math.sin(a),5.8*Math.sin(a)));
                    if (t % 6 === 0) sound("note.bell", .85*2**([0,4,7,12][t/6]/12), .26);
                }
            } else if (kind === "sweet_berries_1") {
                if (!t) sound("block.sweet_berry_bush.pick", 1.08);
                if (t % 2 === 0 && t <= 16) {
                    // Trace the two sides from a common point to a common notch.
                    const a = Math.PI*(1-t/16);
                    const x = 6*Math.sin(a)**3;
                    const y = 8.4+.4*(13*Math.cos(a)-5*Math.cos(2*a)-2*Math.cos(3*a)-Math.cos(4*a));
                    for (const side of (t === 0 || t === 16) ? [1] : [-1,1]) {
                        const spot = at(0,y);
                        spot.x += side*x*Math.cos(view)/16;
                        spot.z -= side*x*Math.sin(view)/16;
                        d.spawnParticle("mzc:orchard_berry",spot);
                    }
                    if (t % 4 === 0) sound("note.harp", .84*2**([0,4,7,9,12][t/4]/12), .32);
                }
            } else if (kind === "glow_berries_1") {
                if (!t) {
                    d.spawnParticle("mzc:orchard_firefly",at());
                    sound("pick_berries.cave_vines", .95);
                }
                if (t === 4 || t === 11 || t === 18) sound("note.chime", [1.6,1.2,1.43][(t-4)/7], .24);
            } else if (kind === "egg_0") {
                if (!t) {
                    toss(d,"egg",at(),at(),16,9,38,.155,-19);
                    sound("mob.chicken.plop", 1.07);
                }
                if (t === 8) {
                    d.spawnParticle("mzc:orchard_feather",at(0,9));
                    sound("mob.baby_chicken.ambient", 1.07);
                }
            } else if (kind.startsWith("carrot_")) {
                if (t === 0 || t === 10) {
                    const side = t ? 1 : -1;
                    toss(d,"carrot",at(3*side),at(-3*side),10,t ? 7 : 10,side*360,.19);
                    sound("mob.rabbit.hop", t ? 1.3 : 1.1, .52);
                }
            } else if (kind.startsWith("potato_")) {
                if (t === 0 || t === 10 || t === 18) {
                    const i = t === 0 ? 0 : t === 10 ? 1 : 2;
                    toss(d,"potato",at(-4.5+3*i),at(-1.5+3*i),10-2*i,[8,5,3][i],-180,.16);
                    sound("note.bass", .78*2**([0,4,7][i]/12), .52);
                }
            } else if (kind.startsWith("beetroot_")) {
                if (t === 0 || t === 5 || t === 13 || t === 18) {
                    const upbeat = t === 0 || t === 13;
                    toss(d,"beetroot",at(),at(),upbeat ? 5 : 8,upbeat ? 4 : 7,upbeat ? -30 : 30,.16,upbeat ? 15 : -15);
                    sound("note.bd", upbeat ? .82 : 1.16, .42);
                    if (!upbeat) d.spawnParticle("minecraft:heart_particle",at(0,8));
                }
            }
            system.runTimeout(() => beat(t+1), 1);
        } catch {
            active.delete(key);
        }
    }
    beat(0);
}

function interact(e) {
    if (e.cancel || e.itemStack || e.player.isSneaking) return;
    const b = e.block, id = b.typeId;
    if (!id.startsWith("mzc:") || !heights.has(id.slice(4))) return;
    e.cancel = true;
    if (e.isFirstEvent === false) return;
    const p = e.player, d = b.dimension, loc = b.location;
    system.run(() => {
        if (!p.isValid || p.dimension.id !== d.id || !d.isChunkLoaded(loc)) return;
        if (!["creative","survival"].includes(String(p.getGameMode()).toLowerCase())) return;
        const current = d.getBlock(loc), v = p.location;
        if (current?.typeId !== id || (v.x-loc.x-.5)**2+(v.y-loc.y-.5)**2+(v.z-loc.z-.5)**2 > 64) return;
        play(current,v);
    });
}

world.beforeEvents.playerInteractWithBlock.subscribe(interact);
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r}) => {
    const clear = ({block}) => active.delete(address(block));
    r.registerCustomComponent("mzc:orchard", {
        onPlace: clear, onBreak: clear,
        onPlayerInteract({player,block}) {
            if (player && !player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({player,block});
        }
    });
});
