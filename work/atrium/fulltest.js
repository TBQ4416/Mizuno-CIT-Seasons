// Test-only driver. Independently list the original nine scaled meshes and seven
// diagonal-only cases so that losing an entry in production cannot skip a test.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {BlockPermutation, Direction, GameMode, ItemStack, system, world} from "@minecraft/server";

const large = ["birch_sapling_4","fern_1","fern_2","fern_3","fern_4",
               "painting_3","painting_3a","painting_3b","painting_3c"];
const wallFern = "fern_0_wall";
const diagonal = ["birch_sapling_6","fern_0","fern_0_top","grass_5","vine_4","vine_5"];
const kinds = [...large, ...diagonal].sort();
const heights = {birch_sapling_6:2, fern_0_top:-2, vine_4:-2, vine_5:-3};
const facing = "minecraft:cardinal_direction", turn = "mzc:turn", part = "minecraft:multi_block_part";
const full = "mzc:full_model", art = "mzc:wall_art";
const directions = ["north","north","north","east", "east","east","east","south",
                    "south","south","south","west", "west","west","west","north"];
const wait = n => new Promise(done => system.runTimeout(done,n));
const log = s => console.log("SEASONS " + s);
function check(ok, why) { if (!ok) throw Error(why); }

async function run(standalone) {
    const dim = world.getDimension("overworld");
    const start = standalone ? {x:9.5,y:64,z:7.5} : {x:.5,y:-60,z:.5};
    if (standalone) for(let x=7;x<=11;x++) for(let z=3;z<=9;z++)
        dim.getBlock({x,y:63,z}).setType("minecraft:stone");
    const p = spawnSimulatedPlayer({...start,dimension:dim}, "SizeVisitor", GameMode.Creative);
    const result = {ids:0, poses:0, cells:0, full:0, wall:0, native:0,
                    wand:0, recovered:0, deduplicated:0, cleared:0};
    try {
        if (!standalone) {
            for (let n=0; n<50 && !p.hasTag("mzc_gallery_user"); n++) await wait(4);
            check(p.hasTag("mzc_gallery_user"), "guide did not initialize");
        }
        await wait(6);
        const base = standalone ? {x:0,y:64,z:6} : world.getDefaultSpawnLocation();
        const at = y => dim.getBlock({x:base.x+9,y:base.y+y,z:base.z-1});
        const column = [at(0),at(1),at(2)];
        check(column.every(b=>b.isAir) && !at(-1).isAir, "blocked café test column");
        p.teleport({x:at(0).x+.5,y:base.y,z:at(0).z+2.5},{facingLocation:at(1).center()});
        const bag = p.getComponent("minecraft:inventory").container;
        await wait(6);

        // Include every part of the column but exclude the gallery's own exhibits.
        function actors() {
            const query = {location:at(1).center(),maxDistance:2.2};
            return [full,art].flatMap(type=>dim.getEntities({type,...query})).filter(e=>{
                const pos = e.location;
                return Math.floor(pos.x)===at(0).x && Math.floor(pos.z)===at(0).z;
            });
        }
        function describe() {
            return JSON.stringify({
                blocks:column.map(b=>[b.typeId,b.permutation.getAllStates()]),
                helpers:actors().map(e=>[e.typeId,e.id,e.location,e.getProperty("mzc:pose"),
                    e.getProperty(e.typeId===full ? "mzc:kind" : "mzc:roll")])
            });
        }
        function cells(id) {
            const h = heights[id] ?? 1;
            const list = column.slice(0,Math.abs(h));
            return h < 0 ? list.reverse() : list;
        }
        function set(id,pose) {
            // No full flag or helper. This also covers old native placements that
            // were pasted into a world before the display components existed.
            const list = cells(id);
            const perm = BlockPermutation.resolve("mzc:"+id,{[facing]:directions[pose],[turn]:pose%4});
            list.forEach((b,i)=>b.setPermutation(list.length===1 ? perm : perm.withState(part,i)));
        }
        async function settle(ok,stage) {
            await wait(3);
            for (let retry=0; retry<35; retry++) {
                if (ok()) return;
                await wait(2);
            }
            throw Error(stage + " " + describe());
        }
        async function expect(id,pose,roll=0) {
            const list = cells(id), root = list[0];
            const wall = roll!==0 || (id===wallFern && pose%4!==0);
            const show = !wall && (large.includes(id) || pose%4!==0);
            const target = wall ? art : show ? full : undefined;
            await settle(()=>{
                for (const [i,b] of list.entries()) {
                    const perm = b.permutation;
                    if (b.typeId!=="mzc:"+id || perm.getState(facing)!==directions[pose] ||
                        perm.getState(turn)!==(wall?4:pose%4) ||
                        (list.length>1 && perm.getState(part)!==i) ||
                        (id!==wallFern && perm.getState("mzc:full")!==show)) return false;
                }
                const found = actors();
                if (!target) return found.length===0;
                if (found.length!==1 || found[0].typeId!==target) return false;
                const e = found[0], pos = e.location;
                return pos.x===root.x+.5 && pos.y===root.y && pos.z===root.z+.5 &&
                    e.getProperty("mzc:pose")===pose &&
                    (wall ? e.getProperty("mzc:roll")===roll : e.getProperty("mzc:kind")===kinds.indexOf(id));
            },id+" pose="+pose+" roll="+roll);
            return wall ? "wall" : show ? "full" : "native";
        }
        async function clear(id) {
            for (const b of cells(id)) if (!b.isAir) b.setType("minecraft:air");
            await settle(()=>column.every(b=>b.isAir) && !actors().length,id+" leaked display");
            result.cleared++;
        }
        async function recover(id,pose,roll=0) {
            const [e] = actors(), old = e.id;
            e.remove();
            await expect(id,pose,roll);
            check(actors()[0].id!==old, id+" missing helper was not replaced");
            result.recovered++;
        }
        async function click(id,pose,roll=0,wall=false,reverse=false,index=0) {
            const b = cells(id)[index];
            p.teleport({x:b.x+.5,y:base.y,z:b.z+2.5},{facingLocation:b.center()});
            p.selectedSlotIndex = 0;
            bag.setItem(0,new ItemStack(wall?"mzc:wall_rotator":"mzc:rotator"));
            p.isSneaking = reverse;
            await wait(5);
            p.useItemInSlotOnBlock(0,b.location,Direction.Up);
            await wait(2);
            p.stopUsingItem();
            p.isSneaking = false;
            await wait(5);
            await expect(id,pose,roll);
            result.wand++;
        }

        for (const id of [...kinds,wallFern]) {
            for (let pose=0; pose<16; pose++) {
                set(id,pose);
                const mode = await expect(id,pose);
                result[mode]++;
                result.poses++;
                result.cells += cells(id).length;
            }
            if (id==="fern_1" || id==="vine_5") await recover(id,15);
            if (id==="fern_1") {
                const extra = dim.spawnEntity(full,actors()[0].location);
                check(extra.isValid && actors().length===2,"could not create a duplicate helper");
                // Trigger a normal refresh and verify the selected kind, pose and count.
                set(id,1);
                await expect(id,1);
                result.deduplicated++;
            }
            await clear(id);
            result.ids++;
            log("full size "+id+" 16 headings and cleanup OK");
        }

        for (const id of ["birch_sapling_6","vine_5"]) {
            set(id,0);
            await expect(id,0);
            await click(id,1,0,false,false,cells(id).length-1);
            await click(id,0,0,false,true);
            await clear(id);
        }

        // The ordinary wand must keep rotating the same object while it is tilted.
        // Restoring an upright painting returns to full_model. The diagonal fern
        // stays on wall_art until its horizontal angle also returns to a cardinal.
        for (const id of ["painting_3",wallFern]) {
            set(id,0);
            await expect(id,0);
            await click(id,1);
            await click(id,1,1,true);
            if (id==="painting_3") await recover(id,1,1);
            await click(id,2,1);
            await click(id,2,0,true,true);
            await click(id,1,0,false,true);
            await click(id,0,0,false,true);
            await clear(id);
        }
        await wait(12);
        check(!actors().length, "delayed display after cleanup "+describe());
        return result;
    } finally {
        if (p.isValid) p.disconnect();
    }
}

system.afterEvents.scriptEventReceive.subscribe(e=>{
    if (e.id==="seasons:fullsize" || e.id==="seasons:fulltest")
        run(e.id==="seasons:fulltest").then(result=>log("SUCCESS "+JSON.stringify(result)))
        .catch(error=>log("FAIL "+error+" "+error.stack));
});
