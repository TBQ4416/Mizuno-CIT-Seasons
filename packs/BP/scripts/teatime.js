import {MolangVariableMap, system, world} from "@minecraft/server";

// The five kettles whistle a pentatonic scale, from copper to green.
const whistles = new Map(["", "a", "b", "c", "d"].map((suffix, i) =>
    ["mzc:cauldron_4" + suffix, .78 * 2 ** ([0, 2, 4, 7, 9][i] / 12)]));
const tea = "mzc:milk_bucket_3", coffee = "mzc:milk_bucket_5";
const cookware = new Set([...whistles.keys(), tea, coffee, "mzc:cauldron_1", "mzc:cauldron_1a"]);
const active = new Set(), hot = new Map();
const nearby = (a, b) => (a.x-b.x)**2 + (a.y-b.y)**2 + (a.z-b.z)**2 <= 64;

function whistle(p, d, at) {
    if (!p.isValid || p.dimension.id !== d.id || !nearby(p.location, at)) return;
    const id = p.id, water = {at, dim: d.id};
    hot.set(id, water);
    system.runTimeout(() => {
        if (hot.get(id) === water) hot.delete(id);
    }, 300);
    p.onScreenDisplay.setActionBar("§6水开了！§f 15 秒内点附近的茶具或滴滤咖啡壶");
}
world.afterEvents.playerLeave.subscribe(({playerId}) => hot.delete(playerId));

function brew(b, p) {
    const d = b.dimension, at = b.location, kind = b.typeId;
    const key = [d.id, at.x, at.y, at.z].join("/");
    if (active.has(key)) return;
    active.add(key);
    const water = hot.get(p.id);
    const fresh = (kind === tea || kind === coffee) && water?.dim === d.id && nearby(at, water.at);
    if (fresh) hot.delete(p.id);

    function frame(t) {
        try {
            // Only the anchor and its current angle matter. A glass shell may
            // synchronise mid-pour, independently of the coffee animation.
            const a = d.getBlock(at);
            if (a?.typeId !== kind) return active.delete(key);
            const state = a.permutation;
            const dir = ["north","east","south","west"].indexOf(state.getState("minecraft:cardinal_direction"));
            const yaw = (dir * 4 + [0,1,2,-1][state.getState("mzc:turn")]) * Math.PI / 8;
            const c = Math.cos(yaw), s = Math.sin(yaw);
            // Authored geometry units from the block's bottom centre. Model +X points west.
            const point = (x, y, z) => ({
                x: at.x + .5 + (-x*c - z*s)/16, y: at.y + y/16, z: at.z + .5 + (-x*s + z*c)/16
            });
            const puff = (x, y, z) => d.spawnParticle("mzc:tea_steam", point(x,y,z));
            const sound = (id, volume, pitch) => d.playSound(id, a.center(), {volume,pitch});
            if (whistles.has(kind)) {
                const note = whistles.get(kind);
                if (!t) sound("bubble.up", .36, .82);
                if (t === 14) sound("bubble.up", .34, 1.16);
                if (t === 26 || t === 31) sound("note.flute", .42, note * (t === 26 ? .89 : 1));
                if (t === 26) whistle(p, d, at);
                if (t % (t < 15 ? 7 : t < 33 ? 2 : 5) === 0) puff(8.2, 4.65, 0);
                if (t >= 18 && t < 35 && t % 5 === 0) puff(2, 7, 2);
            } else if (kind === tea) {
                if (!t) sound("cauldron.fillwater", .4, 1.28);
                if (t < 17) {
                    // Over .33 s the tea falls 4.5 px and moves 7.5 px
                    // from the spout (-4,8.5,-3.5) to the cup (-4,4,4).
                    const v = new MolangVariableMap();
                    const speed = 7.5/16/.33;
                    v.setFloat("variable.tea_x", -s*speed);
                    v.setFloat("variable.tea_z", c*speed);
                    d.spawnParticle("mzc:tea_pour", point(-4,8.5,-3.5), v);
                }
                if (t >= 7 && t % 5 === 2) puff(-4, 4.2, 4);
                if (t === 24) sound("note.chime", .26, 1.23);
            } else if (kind === coffee) {
                if (!t) sound("bottle.fill", .3, .89);
                if (t % 7 === 0 && t <= 28) d.spawnParticle("mzc:tea_drip", point(0, 10.9, 2));
                if (t % 7 === 5 && t <= 33) sound("bubble.pop", .34, 1.25 + t/70);
                if (t % 6 === 0 && t < 38) puff(Math.sin(t)*1.2, 23, 2);
            } else {
                if (!t) sound("cauldron.takewater", .3, .87);
                const angle = t * .33, r = 3 - t/22;
                const x = r*Math.cos(angle), z = r*Math.sin(angle);
                if (t % 2 === 0) d.spawnParticle("mzc:tea_bubble", point(x, 4.24, z));
                if (t % 5 === 0) puff(x, 4.4, z);
                if (t % 9 === 4) sound("bubble.pop", .34, 1.2 + x/6);
            }
            if (fresh && t === 34) {
                d.spawnParticle("minecraft:heart_particle", kind === tea ? point(-4, 8, 4) : point(0, 27, 2));
                sound("note.chime", .32, 1.84);
            }
            if (t < 40) system.runTimeout(() => frame(t+1), 1);
            else active.delete(key);
        } catch {
            // An unloaded shelf has no outstanding block state to restore.
            active.delete(key);
        }
    }
    frame(0);
}
function interact(e){
    if (e.cancel || e.itemStack || e.player.isSneaking || !cookware.has(e.block.typeId)) return;
    e.cancel = true;
    if (e.isFirstEvent === false) return;
    const p = e.player, d = e.block.dimension, at = e.block.location, type = e.block.typeId;
    system.run(() => {
        if (!p.isValid || p.dimension.id !== d.id || !d.isChunkLoaded(at)) return;
        if (!["creative","survival"].includes(String(p.getGameMode()).toLowerCase())) return;
        const b = d.getBlock(at);
        if (b?.typeId === type && nearby(b.center(), p.location)) brew(b, p);
    });
}

world.beforeEvents.playerInteractWithBlock.subscribe(interact);
// Some empty-hand interactions only reach a native block component.
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    r.registerCustomComponent("mzc:teatime",{
        onPlayerInteract({player,block}){
            if(player&&!player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({player,block});
        }
    });
});
