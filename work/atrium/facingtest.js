// Only disposable worlds get this driver. Place through the player's actual hotbar.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction, GameMode, ItemStack, system, world} from "@minecraft/server";

const wait = n => new Promise(done => system.runTimeout(done, n));
const log = s => console.log("SEASONS " + s);
function check(ok, why) { if (!ok) throw Error(why); }

function expect(cells, name, facing, turn, stage) {
    for (const [part, b] of cells.entries()) {
        const p = b.permutation;
        check(b.typeId === "mzc:" + name && p.getState("minecraft:cardinal_direction") === facing &&
            p.getState("mzc:turn") === turn && (cells.length === 1 || p.getState("minecraft:multi_block_part") === part),
            stage + " expected " + [name, facing, turn, part] + " got " + b.typeId + " " + JSON.stringify(p.getAllStates()));
    }
    return cells.length;
}

async function run(standalone) {
    const dimension = world.getDimension("overworld");
    const start = standalone ? {x:8.5,y:64,z:8.5} : {x:.5,y:-60,z:.5};
    if (standalone) {
        for (let x=5;x<=11;x++) for (let z=5;z<=11;z++)
            dimension.getBlock({x,y:63,z}).setType("minecraft:stone");
    }
    const player = spawnSimulatedPlayer({...start, dimension}, "FacingVisitor", GameMode.Creative);
    const result = {angles:0, sheep:0, edges:0, vertical:0, turns:0, hanging:0, walls:0, lantern:0, bed:0,
                    cardinal:0, pinned:0, draping:0, adjusted:0};
    try {
        if (!standalone) {
            for (let n=0; n<50 && !player.hasTag("mzc_gallery_user"); n++) await wait(4);
            check(player.hasTag("mzc_gallery_user"), "gallery did not initialize");
        }
        await wait(6);
        const base = world.getDefaultSpawnLocation();
        const tile = dimension.getBlock(standalone ? {x:8,y:64,z:8} : {x:base.x+9, y:base.y, z:base.z-1});
        const bag = player.getComponent("minecraft:inventory").container;
        check(tile.isAir && !tile.below().isAir, "blocked café floor");

        async function use(name, yaw, target=tile.below(), face=Direction.Up, sneak=false) {
            const a = yaw*Math.PI/180;
            player.teleport({x:tile.x+.5+2*Math.sin(a), y:tile.y, z:tile.z+.5-2*Math.cos(a)});
            bag.setItem(0, new ItemStack("mzc:" + name));
            player.selectedSlotIndex = 0;
            player.isSneaking = sneak;
            await wait(4);
            player.setRotation({x:face === Direction.Down ? -45 : 32, y:yaw});
            player.useItemInSlotOnBlock(0, target.location, face);
            await wait(2);
            player.stopUsingItem();
            player.isSneaking = false;
            await wait(5);
        }

        // The fourth sub-angle is -22.5° from the NEXT cardinal direction.
        const cardinals = ["south","south","south","west", "west","west","west","north",
                           "north","north","north","east", "east","east","east","south"];
        async function single(name, yaw, facing, turn) {
            await use(name, yaw);
            expect([tile], name, facing, turn, "yaw " + yaw);
            tile.setType("minecraft:air");
        }
        for (const [i, facing] of cardinals.entries()) {
            const yaw = (i > 8 ? i-16 : i)*22.5;
            await single("flower_pot_0", yaw, facing, i%4);
            result.angles++;
            await single("white_wool_0", yaw, facing, i%4);
            result.sheep++;
        }
        // An oblique view in the same native quadrant as 0° must select a different mesh.
        await single("white_wool_0", 43, "south", 2);
        result.sheep++;
        for (const [yaw, turn] of [[11,0], [11.25,1], [11.5,1], [-11,0], [-11.25,0], [-11.5,3]]) {
            await single("flower_pot_0", yaw, "south", turn);
            result.edges++;
        }

        // Floor clicks expose accidental 16-way placement even for wall decor:
        // a side click by itself would already be aligned to the support.
        const aligned = ["white_carpet_0", "orange_carpet_0a", "painting_decor_50", "painting_decor_32",
                         "painting_0", "painting_decor_41", "birch_leaves_2", "birch_leaves_2a",
                         "oak_leaves_2", "oak_leaves_2a"];
        for (const name of aligned) {
            for (const [yaw, facing] of [[43,"south"],[67.5,"west"],[-157.5,"north"],[-67.5,"east"]]) {
                await single(name, yaw, facing, 0);
                result.cardinal++;
            }
        }
        await use("painting_2c", 43);
        expect([tile, tile.above()], "painting_2c", "south", 0, "both painting panels");
        tile.setType("minecraft:air");
        result.cardinal++;

        const tree = [tile, tile.above()];
        await use("birch_sapling_0", 45);
        result.vertical = expect(tree, "birch_sapling_0", "south", 2, "tree");
        player.teleport({x:tile.x+.5, y:tile.y, z:tile.z+2.5}, {rotation:{x:0,y:180}});
        await wait(10);
        expect(tree, "birch_sapling_0", "south", 2, "after moving");
        await use("rotator", 180, tree[1]);
        expect(tree, "birch_sapling_0", "west", 3, "turn from top");
        result.turns++;
        await use("rotator", 180, tree[0], Direction.Up, true);
        expect(tree, "birch_sapling_0", "south", 2, "reverse from base");
        result.turns++;
        tile.setType("minecraft:air");

        const ceiling = tile.above(4);
        const hanging = [tile.above(3), tile.above(2), tile.above()];
        ceiling.setType("minecraft:oak_planks");
        hanging[2].setType("minecraft:stone");
        await use("oak_sapling_0", -67.5, ceiling, Direction.Down);
        check(hanging[0].isAir && hanging[1].isAir && hanging[2].typeId === "minecraft:stone",
            "a blocked hanger must leave all three cells untouched");
        hanging[2].setType("minecraft:air");
        await use("oak_sapling_0", -67.5, ceiling, Direction.Down);
        result.hanging = expect(hanging, "oak_sapling_0_top", "east", 1, "hanging");
        hanging[0].setType("minecraft:air");
        // Plain draping leaves share the wood name with the four floral wraps.
        // They must still follow the player's 22.5° steps, in every section.
        for (const name of ["birch_leaves_0", "birch_leaves_1", "oak_leaves_0", "oak_leaves_1"]) {
            await use(name, -67.5, ceiling, Direction.Down);
            const cells = hanging.slice(0, name.endsWith("_1") ? 3 : 2);
            result.draping += expect(cells, name, "east", 1, "draping leaves");
            cells[0].setType("minecraft:air");
            check(hanging.every(b=>b.isAir), "orphaned section of " + name);
        }
        ceiling.setType("minecraft:air");

        // Aim obliquely at each wall. The support overrides the player's yaw.
        const wall = tile.above();
        for (const [support, face, facing, yaw] of [
            [wall.north(), Direction.South, "north", 157.5],
            [wall.east(), Direction.West, "east", -112.5],
            [wall.south(), Direction.North, "south", -22.5],
            [wall.west(), Direction.East, "west", 67.5],
        ]) {
            support.setType("minecraft:oak_planks");
            await use("apple_0", yaw, support, face);
            result.walls += expect([wall], "apple_0_wall", facing, 0, "wall");
            wall.setType("minecraft:air");
            await use("painting_0", yaw, support, face);
            result.walls += expect([wall], "painting_0", facing, 0, "direct wall item");
            wall.setType("minecraft:air");
            support.setType("minecraft:air");
        }
        wall.north().setType("minecraft:oak_planks");
        const wallActors = () => dimension.getEntities({
            type:"mzc:wall_art", location:wall.bottomCenter(), maxDistance:.4
        });
        for (const name of aligned) {
            // At 112.5° the player faces west, but the support is north.
            await use(name, 112.5, wall.north(), Direction.South);
            result.pinned += expect([wall], name, "north", 0, "follow support");
            if (["white_carpet_0","painting_decor_50","painting_decor_32","painting_0","oak_leaves_2"].includes(name)) {
                // Refine by one horizontal step, then one wall step. Reversing
                // the wall step must preserve the first adjustment.
                await use("rotator", 180, wall);
                expect([wall], name, "north", 1, "horizontal adjustment");
                await use("wall_rotator", 180, wall);
                const native = name === "painting_decor_32";
                expect([wall], name, "north", native ? 1 : 4, "wall adjustment");
                const views = wallActors();
                if (native) {
                    check(!views.length && wall.permutation.getState("mzc:wall_roll") === 1, "shelf wall step");
                } else {
                    check(views.length === 1 && views[0].getProperty("mzc:pose") === 1 &&
                        views[0].getProperty("mzc:roll") === 1, "combined wall and yaw steps on " + name);
                }
                await use("wall_rotator", 180, wall, Direction.Up, true);
                expect([wall], name, "north", 1, "wall reset");
                check(!wallActors().length && (!native || wall.permutation.getState("mzc:wall_roll") === 0),
                    "wall adjustment did not clear on " + name);
                await use("rotator", 180, wall, Direction.Up, true);
                expect([wall], name, "north", 0, "horizontal reset");
                result.adjusted++;
            }
            wall.setType("minecraft:air");
        }
        await use("lantern_0", 157.5, wall.north(), Direction.South);
        result.lantern = expect([wall, wall.east()], "lantern_0", "east", 0, "two-block lantern");
        wall.setType("minecraft:air");
        wall.north().setType("minecraft:air");
        await use("bed_0", 22.5);
        result.bed = expect([tile, tile.south()], "bed_0", "south", 0, "fixed bed");
        return result;
    } finally {
        if (player.isValid) player.disconnect();
    }
}

system.afterEvents.scriptEventReceive.subscribe(e => {
    if (e.id !== "seasons:facing" && e.id !== "seasons:facingtest") return;
    run(e.id === "seasons:facingtest").then(r => log("SUCCESS " + JSON.stringify(r))).catch(e => log("FAIL " + e + " " + e.stack));
});
