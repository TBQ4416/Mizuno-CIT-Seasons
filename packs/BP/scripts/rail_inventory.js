import {GameMode, ItemLockMode, ItemStack, system, world} from "@minecraft/server";

// The inventory model is independent of the placed model. Only these paired
// items are safe to put on the native block_placer path.
export function installModelInventory(models) {
    const hasFences = [...models.keys()].some(id=>id.endsWith("_fence"));
    const toModel = new Map();
    const toVanilla = new Map();
    const afterFence = new Map();
    for (const [source,{id,count}] of models) {
        if (id.endsWith("_fence") || id.endsWith("_fence_gate")) afterFence.set(id,source);
        else afterFence.set(source,id);
        toModel.set(source,id);
        toVanilla.set(id,source);
        // Middle-click or old creative stacks may contain a placed variant.
        // Normalise only generic stacks. Named/locked stacks retain their ID.
        for (let i=1;i<count;i++) {
            const alternate=id+"_"+i;
            toModel.set(alternate,id);
            afterFence.set(alternate,id);
            toVanilla.set(alternate,source);
        }
    }
    const inventory = entity=>entity.getComponent("minecraft:inventory")?.container;
    const rules = new Map();
    const usingStation = new Map();
    function rule(p) {
        if (!p?.isValid) return;
        if (p.hasTag("mzc_keep_vanilla") || usingStation.has(p.id)) return toVanilla;
        const mode = p.getGameMode();
        if (mode!==GameMode.Survival && mode!==GameMode.Creative) return;
        return hasFences && p.hasTag("mzc_fence_after") ? afterFence : toModel;
    }
    function plain(item) {
        return !item.nameTag && !item.getLore().length && !item.keepOnDeath &&
            item.lockMode===ItemLockMode.none && !item.getDynamicPropertyIds().length &&
            !item.getCanPlaceOn().length && !item.getCanDestroy().length &&
            item.isStackableWith(new ItemStack(item.typeId));
    }
    // A picked-up vanilla stack cannot merge with an existing native placer
    // until both IDs match. Only coalesce pickups, never manual slot splits.
    const pickupTick = new Map();
    world.beforeEvents.entityItemPickup.subscribe(({entity,item,cancel})=>{
        if (cancel || !item.isValid || !entity.isValid || entity.typeId!=="minecraft:player") return;
        const id = item.getComponent("minecraft:item")?.itemStack?.typeId;
        if (!toModel.has(id)) return;
        const key = entity.id+"/"+id;
        const tick = system.currentTick;
        pickupTick.set(key,tick);
        system.runTimeout(()=>{ if (pickupTick.get(key)===tick) pickupTick.delete(key); },2);
    },{itemFilter:{includeTypes:[...toModel.keys()]}});
    function mergePickup(bag,index,result) {
        for (let i=0;i<bag.size;i++) {
            if (i===index) continue;
            const slot = bag.getSlot(i);
            if (!slot.hasItem() || slot.typeId!==result.typeId || !slot.isStackableWith(result)) continue;
            const count = Math.min(result.amount,slot.maxAmount-slot.amount);
            if (!count) continue;
            const old = slot.amount;
            slot.amount = old+count;
            const leftover = result.amount-count;
            try { bag.setItem(index,leftover ? new ItemStack(result.typeId,leftover) : undefined); }
            catch (error) { slot.amount = old; throw error; }
            return true;
        }
        return false;
    }
    // Always use the live slot. A queued event can describe a stack that
    // has already moved, been split or been consumed by another callback.
    function convert(bag,index,map,pickupId) {
        if (!map || !bag?.isValid || index<0 || index>=bag.size) return;
        const entry = bag.getItem(index);
        const next = map.get(entry?.typeId);
        if (!next || !plain(entry)) return;
        const result = new ItemStack(next,entry.amount);
        if (result.amount!==entry.amount) return;
        if (pickupId===entry.typeId && mergePickup(bag,index,result)) return;
        bag.setItem(index,result);
    }
    function scan(bag,map) {
        if (!bag?.isValid || !map) return;
        for (let i=0;i<bag.size;i++) convert(bag,i,map);
    }
    function refresh(p) {
        if (!p?.isValid) return;
        const map = rule(p);
        rules.set(p.id,map);
        scan(inventory(p),map);
    }
    // Keep the previous single-stack comparison command. Do not immediately
    // flip that very same slot back in response to our own inventory event.
    const manual = new Map();
    if (hasFences) system.afterEvents.scriptEventReceive.subscribe(({id,message,sourceEntity:p})=>{
        if (id!=="mzc:fence" || message.trim()!=="swap" || !p?.isValid || p.typeId!=="minecraft:player") return;
        if (![GameMode.Survival,GameMode.Creative].includes(p.getGameMode())) return;
        const bag = inventory(p), index = p.selectedSlotIndex;
        const item = bag?.getItem(index);
        const next = toVanilla.get(item?.typeId) ?? toModel.get(item?.typeId);
        if (!next || !/_fence(_gate)?$/.test(toModel.get(item.typeId) ?? item.typeId) || !plain(item)) {
            p.onScreenDisplay.setActionBar("请手持普通栅栏或栅栏门");
            return;
        }
        const key = p.id+"/"+index;
        manual.set(key,next);
        system.runTimeout(()=>manual.delete(key),2);
        bag.setItem(index,new ItemStack(next,item.amount));
        p.onScreenDisplay.setActionBar(toVanilla.has(next) ? "本组已切换为直接放置" : "本组已恢复原版");
    }, {namespaces:["mzc"]});
    // The cursor is read-only. Convert when the stack lands in a real slot.
    world.afterEvents.playerInventoryItemChange.subscribe(({player,slot,itemStack})=>{
        if (!player.isValid || !itemStack) return;
        if (manual.get(player.id+"/"+slot)===itemStack.typeId) return;
        const map = rule(player);
        if (!map?.has(itemStack.typeId)) return;
        const key = player.id+"/"+itemStack.typeId;
        const picked = pickupTick.get(key)===system.currentTick;
        convert(inventory(player),slot,map,picked ? itemStack.typeId : undefined);
    },{includeItems:[...new Set([...toModel.keys(),...toVanilla.keys()])],ignoreQuantityChange:true});
    world.afterEvents.playerHotbarSelectedSlotChange.subscribe(({player,newSlotSelected})=>{
        if (player.isValid) convert(inventory(player),newSlotSelected,rule(player));
    });
    world.afterEvents.playerSpawn.subscribe(({player})=>{ usingStation.delete(player.id); refresh(player); });
    world.afterEvents.playerLeave.subscribe(({playerId})=>{ usingStation.delete(playerId); rules.delete(playerId); });
    // Only re-scan on load or when a player changes the conversion setting.
    system.runInterval(()=>{
        for (const p of world.getAllPlayers()) {
            const station=usingStation.get(p.id);
            // Closing a destroyed interface or leaving its dimension need not
            // send a close event. Never strand a player in workstation mode.
            if (station && (!station.isValid || !isStation(station) ||
                station.dimension.id!==p.dimension.id ||
                Math.hypot(station.x+.5-p.location.x,station.y+.5-p.location.y,station.z+.5-p.location.z)>10))
                usingStation.delete(p.id);
            if (!rules.has(p.id) || rules.get(p.id)!==rule(p)) refresh(p);
        }
    },5);

    // Shift-click can merge with a prepared stack while storage is open.
    // Restore ordinary stock on close. Do not touch furnace/fuel/output slots.
    const storage = new Set(["minecraft:chest","minecraft:trapped_chest","minecraft:barrel"]);
    const storageKey = b=>b.dimension.id+"/"+b.x+"/"+b.y+"/"+b.z;
    const opened = new Set();
    // Let native station UIs, including renaming and repair, see actual vanilla
    // stacks. Never rewrite the contents of the workstation itself.
    const stations = new Set(["minecraft:crafting_table",
        "minecraft:furnace","minecraft:lit_furnace","minecraft:smoker","minecraft:lit_smoker",
        "minecraft:blast_furnace","minecraft:lit_blast_furnace","minecraft:stonecutter_block",
        "minecraft:anvil","minecraft:chipped_anvil","minecraft:damaged_anvil",
        "minecraft:enchanting_table","minecraft:smithing_table","minecraft:crafter"]);
    // The optional 3D workbench should expose native ingredients from
    // both packs, without looking up an identifier owned by another BP.
    const isStation = block=>stations.has(block.typeId) || block.hasTag("mzc:workstation");
    world.afterEvents.blockContainerOpened.subscribe(({block,openSource})=>{
        const player = openSource?.entity;
        if (!block.isValid || !player?.isValid || player.typeId!=="minecraft:player") return;
        if (isStation(block)) {
            usingStation.set(player.id,block);
            refresh(player);
            return;
        }
        const map=rule(player);
        if (!storage.has(block.typeId) || !map || map===toVanilla) return;
        opened.add(storageKey(block));
        scan(inventory(block),map);
    });
    world.afterEvents.blockContainerClosed.subscribe(({block,closeSource})=>{
        const p=closeSource?.entity;
        if (p?.isValid && usingStation.has(p.id) &&
            (!block.isValid || !usingStation.get(p.id).isValid || storageKey(usingStation.get(p.id))===storageKey(block))) {
            usingStation.delete(p.id);
            refresh(p);
        }
        if (!block.isValid || !opened.delete(storageKey(block)) || !storage.has(block.typeId)) return;
        scan(inventory(block),toVanilla);
    });
}
