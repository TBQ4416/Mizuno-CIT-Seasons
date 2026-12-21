import {BlockPermutation, BlockVolume, Direction, GameMode, PlayerPermissionLevel, system, world} from "@minecraft/server";
import {refreshTerrain} from "./ctm.js";
import "./vertical.js";
import {models} from "./model_materials.js";

// Inventory items, pick-block and placement are owned by the common registry.
// This module only handles non-placement sources of paths and their hoe use.
const vanillaPath="minecraft:grass_path", customPath=models.get(vanillaPath).id;
const onlyPaths={includeTypes:[vanillaPath,customPath]};
function replace(block) {
    if (!block?.isValid || block.typeId!==vanillaPath || block.isWaterlogged) return; // mzc:exact-id
    block.setPermutation(BlockPermutation.resolve(customPath));
    refreshTerrain(block);
}

// Use the result of the vanilla shovel transaction, including durability,
// permissions, face and clearance checks. Never replay the interaction.
world.afterEvents.playerInteractWithBlock.subscribe(({block,player,beforeItemStack})=>{
    if (!beforeItemStack?.typeId.endsWith("_shovel") || !block.isValid || block.typeId!==vanillaPath) return; // mzc:exact-id
    if (player.isValid && !player.hasTag("mzc_keep_vanilla")) replace(block);
});

// A custom path is not a valid target for the engine's hoe item. Restore the
// vanilla farmland immediately after validated use; all crop growth, moisture
// and trampling are then handled by Bedrock.
function clear(block) {
    return block.y+1>=block.dimension.heightRange.max || block.above()?.isAir;
}
function canTill(player) {
    const mode=player.getGameMode(), level=player.playerPermissionLevel;
    return (mode===GameMode.Survival || mode===GameMode.Creative) &&
        (level===PlayerPermissionLevel.Member || level===PlayerPermissionLevel.Operator);
}
world.beforeEvents.playerInteractWithBlock.subscribe(e=>{
    if (e.cancel || e.blockFace===Direction.Down || !e.itemStack?.typeId.endsWith("_hoe")) return;
    const {block,player,itemStack}=e;
    if (block.typeId!==customPath || !clear(block) || !canTill(player)) return;
    const slot=player.selectedSlotIndex;
    e.cancel=true;
    system.run(()=>{
        if (!block.isValid || !player.isValid || player.selectedSlotIndex!==slot || !canTill(player) ||
            player.dimension.id!==block.dimension.id || block.typeId!==customPath || !clear(block)) return;
        const bag=player.getComponent("inventory")?.container;
        const hoe=bag?.getItem(slot);
        if (!hoe || hoe.typeId!==itemStack.typeId) return;
        const wear=hoe.getComponent("durability");
        if (!wear) return;
        const level=hoe.getComponent("enchantable")?.getEnchantment("unbreaking")?.level ?? 0;
        const damage=player.getGameMode()===GameMode.Survival &&
            Math.random()*100 < wear.getDamageChance(level);
        block.setType("minecraft:farmland");
        if (damage) {
            if (wear.damage+1>=wear.maxDurability) {
                bag.setItem(slot);
                player.playSound("random.break");
            } else {
                wear.damage++;
                bag.setItem(slot,hoe);
            }
        }
        // Cancelling the vanilla interaction suppresses its UseItem swing.
        // Play one additive stroke only after the action and cost commit.
        block.dimension.playSound("use.gravel",block.center(),{pitch:0.8});
        player.playAnimation("animation.mzc.ctm.till",{
            controller:"controller.animation.mzc.ctm.till",
            blendOutTime:0,
            // A native swing or a tool change ends the stroke permanently.
            stopExpression:"q.any_animation_finished || (v.attack_time ?? 0.0) > 0.0 || "+
                `!q.is_item_name_any('slot.weapon.mainhand', 0, '${hoe.typeId}')`
        });
    });
});

// Old villages and paths emitted after final_pass. The native filter inspects
// loaded cells only. Re-read each match before touching it: a hoe or another
// add-on may already have changed the same cell since the snapshot.
const visited=new Map();
const columns=[];
for (let dx=-2;dx<=2;dx++) for (let dz=-2;dz<=2;dz++) columns.push([16*dx,16*dz]);
columns.sort(([x,z],[u,v])=>x*x+z*z-u*u-v*v);
let cursor=0, scan;
function begin(player) {
    if (player.hasTag("mzc_keep_vanilla")) return;
    const {dimension:dim,location:p}=player;
    const {min,max}=dim.heightRange;
    const px=16*Math.floor(p.x/16), y=16*Math.floor(p.y/16), pz=16*Math.floor(p.z/16);
    const now=system.currentTick;
    // One loaded 16x32x16 column per pass, nearest first. Share the cache
    // across visitors and avoid re-queuing a village every time they turn.
    for (const [dx,dz] of columns) {
        const x=px+dx,z=pz+dz;
        const key=dim.id+"/"+x+"/"+y+"/"+z;
        if (now-(visited.get(key)??-Infinity)<1200) continue;
        const a={x,y:Math.max(min,y-8),z};
        const b={x:x+15,y:Math.min(max-1,y+23),z:z+15};
        if (a.y>b.y || !dim.isChunkLoaded(a)) continue;
        const cells=dim.getBlocks(new BlockVolume(a,b),onlyPaths,true);
        visited.delete(key);
        visited.set(key,now);
        if (visited.size>2048) visited.delete(visited.keys().next().value);
        scan={dim,iterator:cells.getBlockLocationIterator()};
        break;
    }
}
system.runInterval(()=>{
    if (!scan) {
        const players=world.getAllPlayers();
        if (!players.length) return;
        begin(players[cursor++%players.length]);
    }
    for (let i=0;scan && i<20;i++) {
        const {done,value}=scan.iterator.next();
        if (done) { scan=undefined; break; }
        if (!scan.dim.isChunkLoaded(value)) continue;
        const block=scan.dim.getBlock(value);
        if (block?.typeId===vanillaPath) replace(block); // mzc:exact-id
        else if (block?.typeId===customPath) refreshTerrain(block,false); // mzc:exact-id
    }
},2);
