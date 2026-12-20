import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import test from "node:test";
import vm from "node:vm";

const scripts = new URL("../packs/BP/scripts/", import.meta.url);
const source = name => readFileSync(new URL(name, scripts), "utf8");

class Stack {
    constructor(typeId,amount) { Object.assign(this,{typeId,amount,lockMode:"none"}); }
    getLore() { return []; }
    getCanPlaceOn() { return []; }
    getCanDestroy() { return []; }
    getDynamicPropertyIds() { return []; }
    isStackableWith(other) { return this.typeId===other.typeId; }
}

async function fixture(split) {
    const hooks = {}, ticks = [], tags = new Set();
    const signals = new Proxy({}, {get:(_,name)=>({
        subscribe: fn => (hooks[name] ??= []).push(fn)
    })});
    const slots = new Map(), writes = [];
    const bag = {size:36, isValid:true, getItem:i=>slots.get(i), setItem(i,s) {
        writes.push([i,s.typeId,s.amount]);
        slots.set(i,s);
    }};
    const player = {id:"test",typeId:"minecraft:player",isValid:true,hasTag:t=>tags.has(t),
        getGameMode:()=>"creative", getComponent:()=>({container:bag}),
        dimension:{id:"overworld"}, location:{x:0,y:0,z:0}};
    const api = {ItemStack:Stack, ItemLockMode:{none:"none"}, GameMode:{Creative:"creative"},
        world:{afterEvents:signals,beforeEvents:signals,getAllPlayers:()=>[player]},
        system:{currentTick:1,afterEvents:signals,runInterval:fn=>ticks.push(fn)}};
    const server = new vm.SyntheticModule(Object.keys(api), function(){
        for(const [name,value] of Object.entries(api)) this.setExport(name,value);
    });
    const inventory = new vm.SourceTextModule(source("rail_inventory.js"));
    const registry = new vm.SourceTextModule(source("model_materials.js"));
    await inventory.link(()=>server);
    await registry.link(()=>server);
    await inventory.evaluate();
    await registry.evaluate();
    const all = [...registry.namespace.models];
    const install = inventory.namespace.installModelInventory;
    if (split) {
        for (const je of [false,true]) install(new Map(all.filter(([,v])=>v.id.startsWith("mzc:je_")===je)));
    } else install(new Map(all));
    const emit = (name,event)=>hooks[name].forEach(fn=>fn(event));
    const tick = ()=>ticks.forEach(fn=>fn());
    function ui(typeId) {
        const block = {typeId,isValid:true,dimension:player.dimension,x:1,y:0,z:0,
            hasTag:t=>t==="mzc:workstation" && typeId==="mzc:je_crafting_table"};
        return {
            open:()=>emit("blockContainerOpened",{block,openSource:{entity:player}}),
            close:()=>emit("blockContainerClosed",{block,closeSource:{entity:player}})
        };
    }
    tick();
    return {all,slots,writes,tick,ui,tags,change:slot=>
        emit("playerInventoryItemChange",{player,slot,itemStack:slots.get(slot)})};
}

for (const split of [false,true]) {
    for (const type of ["minecraft:crafting_table","mzc:je_crafting_table"]) {
        test(`${split?"CTM + 3D":"Life"} ${type} preserves every inventory stack`,async()=>{
            const {all,slots,writes,tick,ui,change}=await fixture(split);
            const bench=ui(type);
            for(let start=0;start<all.length;start+=36){
                slots.clear();
                all.slice(start,start+36).forEach(([,v],i)=>slots.set(i,new Stack(v.id,i+1)));
                bench.open();
                tick();
                assert.equal(writes.length,0,"opening the crafting grid rewrote slots");
                bench.close();
                tick();
                assert.equal(writes.length,0,"closing the crafting grid rewrote slots");
            }
            // A genuine new stack should still be prepared while the screen is open.
            bench.open();
            slots.set(2,new Stack("minecraft:birch_fence_gate",64));
            change(2);
            bench.close();
            assert.deepEqual(writes,[[2,"mzc:je_birch_fence_gate",64]]);
        });
    }
}

test("other stations and the player's vanilla preference still work",async()=>{
    const {slots,tags,tick,ui,writes}=await fixture(true);
    slots.set(9,new Stack("mzc:glass_blue",23));
    for(const type of ["minecraft:furnace","minecraft:anvil"]){
        const station=ui(type);
        station.open();
        tick();
        assert.equal(slots.get(9).typeId,"minecraft:blue_stained_glass");
        station.close();
        assert.equal(slots.get(9).typeId,"mzc:glass_blue");
    }
    tags.add("mzc_keep_vanilla");
    tick();
    writes.length=0;
    const table=ui("mzc:je_crafting_table");
    table.open();
    table.close();
    tick();
    assert.deepEqual(writes,[]);
    assert.equal(slots.get(9).typeId,"minecraft:blue_stained_glass");
});
