import {BlockPermutation, GameMode, system, world} from "@minecraft/server";

// Non-player destruction uses the pack's ordinary loot tables and native blast
// decay. Player-only corrections require the original tool before durability loss.
export function installModelLoot(originals) {
    const pending = new Map();
    function key({block,player}) {
        return player.id+"/"+block.dimension.id+"/"+block.x+"/"+block.y+"/"+block.z;
    }
    function dropsAt(block) {
        return block.dimension.getEntitiesAtBlockLocation(block.location)
            .filter(e=>e.isValid && e.typeId==="minecraft:item");
    }
    const silk = tool=>tool?.getComponent("minecraft:enchantable")?.hasEnchantment("silk_touch");
    const needsTool = id=>id==="minecraft:hardened_clay" ||
        id.endsWith("_terracotta") || id==="minecraft:nether_brick_fence" || id.endsWith("_wall") ||
        id.endsWith("sandstone") || id==="minecraft:chiseled_stone_bricks" ||
        (id.endsWith("_double_slab") && id!=="minecraft:birch_double_slab");
    const plant = id=>id==="minecraft:fern" || id==="minecraft:short_grass";

    world.beforeEvents.playerBreakBlock.subscribe(e=>{
        if (e.cancel || e.player.getGameMode()===GameMode.Creative || !world.gameRules.doTileDrops) return;
        const source=originals.get(e.block.typeId);
        if (!source || (!needsTool(source) && !plant(source) && !silk(e.itemStack))) return;
        const k=key(e);
        const previous=new Set(dropsAt(e.block).map(drop=>drop.id));
        pending.set(k,previous);
        // A later listener can still cancel the break.
        system.runTimeout(()=>{ if (pending.get(k)===previous) pending.delete(k); },2);
    },{blockTypes:[...originals.keys()]});

    world.afterEvents.playerBreakBlock.subscribe(e=>{
        if (!pending.size) return;
        const k=key(e), previous=pending.get(k);
        if (!previous) return;
        pending.delete(k);
        const id=e.brokenBlockPermutation.type.id, source=originals.get(id);
        if (!source || !world.gameRules.doTileDrops || e.player.getGameMode()===GameMode.Creative) return;
        const tool=e.itemStackBeforeBreak;
        const {block}=e;
        const expected=world.getLootTableManager()
            .generateLootFromBlockPermutation(BlockPermutation.resolve(source),tool) ?? [];
        // Only touch the new block drop. A named or previously dropped item
        // in this cell must never be consumed as part of the correction.
        const tableItem=plant(source) ? "minecraft:wheat_seeds" :
            source==="minecraft:bookshelf" ? "minecraft:book" :
            source==="minecraft:grass_path" ? "minecraft:dirt" : source.replace(/_double_slab$/, "_slab");
        const found=[];
        for (const drop of dropsAt(block)) {
            if (previous.has(drop.id)) continue;
            const stack=drop.getComponent("minecraft:item").itemStack;
            if ((stack.typeId===id || stack.typeId===tableItem) && !stack.nameTag) found.push({drop,stack});
        }
        if (found.length===expected.length && found.every(({stack},i)=>
            stack.typeId===expected[i].typeId && stack.amount===expected[i].amount)) return;
        const where=found[0]?.drop.location ?? block.center();
        for (const {drop} of found) drop.remove();
        for (const item of expected) block.dimension.spawnItem(item,where);
    });
}
