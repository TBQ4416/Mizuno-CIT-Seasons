import {system, world} from "@minecraft/server";
import {watch,unwatch} from "./view_cells.js";
import {dirs} from "./heading.js";
import {forms} from "./full_data.js";
import {rotateWall} from "./wall.js";

// The block owns the inventory, hit box, drops and interactions. Render one
// complete upright model per assembly, never a separate entity for every cell.
const actor = "mzc:full_model", full = "mzc:full", turn = "mzc:turn";
const part = "minecraft:multi_block_part", direction = "minecraft:cardinal_direction";
const active = new Map(), pending = new Map();
let scheduled = false, cursor;

function queue(dim, p) {
    pending.set([dim.id,p.x,p.y,p.z].join("/"), {dim,p});
    if (!scheduled) {
        scheduled = true;
        system.run(flush);
    }
}

function changed({block, brokenBlockPermutation}) {
    const perm = brokenBlockPermutation ?? block.permutation;
    const spec = forms[perm.type.id];
    if (!spec) return;
    const p = block.location;
    p.y -= (perm.getState(part) ?? 0) * Math.sign(spec.height);
    queue(block.dimension, p);
}

// Blocks saved before they had a ticking component have no scheduled tick.
// Share the existing filtered scan for glass skins rather than scanning twice.
const fern = "mzc:fern_0_wall";
export const fullTypes = [...Object.keys(forms), fern];
export function recoverModel(block) {
    const perm = block.permutation;
    if (block.typeId === fern) {
        const t = perm.getState(turn);
        if (t > 0 && t < 4) rotateWall(block,0);
    } else if (perm.getState(turn) !== 4) {
        changed({block});
    }
}

function forget(id) {
    unwatch(active.get(id));
    active.delete(id);
}

function discard(e) {
    forget(e.id);
    if (e.isValid) e.remove();
}

function reveal(cells, hidden) {
    for (const b of cells) {
        const perm = b.permutation;
        if (perm.getState(full) !== hidden) b.setPermutation(perm.withState(full, hidden));
    }
}

function sync(dim, p, placing=false) {
    if (!dim.isChunkLoaded(p)) return;
    const base = dim.getBlock(p);
    if (!base) return;
    const center = {x:p.x+.5,y:p.y,z:p.z+.5};
    const entities = dim.getEntities({type:actor,location:center,maxDistance:.32});
    const spec = forms[base.typeId], first = base.permutation;
    if (!spec || first.getState(part) > 0) {
        for (const e of entities) discard(e);
        return;
    }
    const t = first.getState(turn), facing = first.getState(direction);
    const cells = [base];
    for (let i=1; i<Math.abs(spec.height); i++) {
        const b = dim.getBlock({x:p.x,y:p.y+i*Math.sign(spec.height),z:p.z});
        if (b?.typeId !== base.typeId || b.permutation.getState(part) !== i ||
            b.permutation.getState(turn) !== t || b.permutation.getState(direction) !== facing) break;
        cells.push(b);
    }
    // A redirected hanger can receive its remaining sections later this tick.
    // Keep its initial hidden mesh until the last section is committed.
    if (placing && cells.length !== Math.abs(spec.height)) {
        queue(dim,p);
        return;
    }
    // A tilted picture already has a wall actor. For angle-only models the
    // orthogonal native mesh is full size, so save an actor at those angles.
    if (cells.length !== Math.abs(spec.height) || t===4 || (!spec.always && t===0)) {
        reveal(cells, false);
        for (const e of entities) discard(e);
        return;
    }
    const pose = (4*dirs.indexOf(facing) + (t===3 ? -1 : t) + 16) % 16;
    let e = entities.shift();
    for (const other of entities) discard(other);
    try {
        if (!e) e = dim.spawnEntity(actor,center,{initialRotation:0});
        if (placing || e.getProperty("mzc:kind") !== spec.kind) e.setProperty("mzc:kind",spec.kind);
        if (placing || e.getProperty("mzc:pose") !== pose) e.setProperty("mzc:pose",pose);
        let view = active.get(e.id);
        if (!view || view.type!==base.typeId || view.p.x!==p.x || view.p.y!==p.y || view.p.z!==p.z) {
            unwatch(view);
            view={e,dim,p};
            watch(view,p,spec.height,base.typeId,()=>discard(e));
            active.set(e.id,view);
        }
        view.turn=t;
        view.facing=facing;
        // A failed spawn must leave the ordinary, smaller mesh visible.
        reveal(cells, true);
    } catch (error) {
        if (e?.isValid) discard(e);
        reveal(cells, false);
        throw error;
    }
}

let warned = false;
function flush() {
    let budget = 32;
    for (const [key,{dim,p}] of pending) {
        pending.delete(key);
        try { sync(dim,p); } catch (err) {
            if (!warned && !/unloaded|invalid entity/i.test(String(err))) {
                warned = true;
                console.warn("[Mizuno] Full model will retry on block tick: "+err);
            }
        }
        if (!--budget) break;
    }
    scheduled = pending.size > 0;
    if (scheduled) system.run(flush);
}

system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    r.registerCustomComponent("mzc:full_view", {
        onPlace({block}) {
            const perm=block.permutation, spec=forms[perm.type.id];
            if (!spec) return;
            const p=block.location;
            p.y-=(perm.getState(part)??0)*Math.sign(spec.height);
            try { sync(block.dimension,p,true); }
            catch { queue(block.dimension,p); }
        },
        onBlockStateChange:changed, onBreak:changed, onTick:changed,
    });
});
function load({entity:e}) {
    if (!e.isValid || e.typeId !== actor) return;
    const {x,y,z} = e.location;
    queue(e.dimension,{x:Math.floor(x),y:Math.round(y),z:Math.floor(z)});
}
world.afterEvents.entityLoad.subscribe(load);
world.afterEvents.entitySpawn.subscribe(load);
world.afterEvents.entityRemove.subscribe(({removedEntityId:id,typeId})=>{
    if (typeId !== actor) return;
    const old = active.get(id);
    forget(id);
    if (old) queue(old.dim,old.p);
});
// Commands can replace blocks without a break event. Check only tracked actors.
system.runInterval(()=>{
    if (!active.size) return;
    cursor ??= active.entries();
    for (let i=0; i<24; i++) {
        const next = cursor.next();
        if (next.done) {cursor=undefined; break;}
        const [id,{e,dim,p,type,turn:t,facing}] = next.value;
        if (!dim.isChunkLoaded(p)) {forget(id); continue;}
        try {
            const b = dim.getBlock(p);
            if (!e.isValid || b?.typeId !== type || b.permutation.getState(turn)!==t ||
                b.permutation.getState(direction)!==facing || !b.permutation.getState(full)) {
                forget(id);
                queue(dim,p);
                continue;
            }
            const a=e.location;
            if (a.x!==p.x+.5 || a.y!==p.y || a.z!==p.z+.5 || e.dimension.id!==dim.id)
                e.teleport({x:p.x+.5,y:p.y,z:p.z+.5},{dimension:dim});
        } catch { forget(id); queue(dim,p); }
    }
},5);
