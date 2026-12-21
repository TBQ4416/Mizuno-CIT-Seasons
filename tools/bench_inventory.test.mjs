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

for (const split of [false,true]) {
    test((split?"split":"Life")+" terrain items convert in either direction without consuming single slabs",async()=>{
        const {all,slots,tags,tick,ui,change}=await fixture(split);
        const terrain=all.filter(([,info])=>info.id.startsWith("mzc:ctm_"));
        assert.equal(terrain.length,12);
        for(const [i,[id,info]] of terrain.entries()){
            slots.set(i,new Stack(id,i+2));
            change(i);
            assert.equal(slots.get(i).typeId,info.id);
            assert.equal(slots.get(i).amount,i+2);
        }
        slots.set(20,new Stack("minecraft:quartz_slab",9));
        change(20);
        slots.set(21,Object.assign(new Stack("minecraft:grass_path",8),{nameTag:"Named"}));
        change(21);
        const bench=ui("minecraft:crafting_table");
        bench.open();tick();bench.close();
        for (const [i,[,info]] of terrain.entries()) assert.equal(slots.get(i).typeId,info.id);
        tags.add("mzc_keep_vanilla");tick();
        for(const [i,[id]] of terrain.entries()){
            assert.equal(slots.get(i).typeId,id);
            assert.equal(slots.get(i).amount,i+2);
        }
        tags.clear();tick();
        assert.equal(slots.get(20).typeId,"minecraft:quartz_slab");
        assert.equal(slots.get(21).typeId,"minecraft:grass_path");
        assert.equal(slots.get(21).nameTag,"Named");
        for (const [i,[,info]] of terrain.entries()) assert.equal(slots.get(i).typeId,info.id);
    });
}

test("a successful hoe action plays exactly one stroke and the till sound",async()=>{
    let interact;
    const jobs=[],events=[];
    const dim={id:"overworld",heightRange:{max:320},playSound:id=>events.push(id)};
    const path="mzc:ctm_grass_path";
    const block={dimension:dim,isValid:true,y:64,typeId:path,above:()=>({isAir:true}),
        center:()=>({}),setType(id){this.typeId=id;}};
    const wear={damage:1,maxDurability:10,getDamageChance:()=>100};
    const tool={typeId:"minecraft:iron_hoe",getComponent:c=>c==="durability"?wear:undefined};
    const bag={getItem:()=>tool,setItem:()=>{}};
    const player={dimension:dim,isValid:true,selectedSlotIndex:0,playerPermissionLevel:1,
        getGameMode:()=>"survival",getComponent:()=>({container:bag}),playAnimation:id=>events.push(id)};
    const api={
        "@minecraft/server":{BlockPermutation:{},BlockVolume:{},Direction:{Down:"down"},
            GameMode:{Survival:"survival",Creative:"creative"},PlayerPermissionLevel:{Member:1,Operator:2},
            system:{run:fn=>jobs.push(fn),runInterval(){}},world:{
                beforeEvents:{playerInteractWithBlock:{subscribe:fn=>interact=fn}},
                afterEvents:{playerInteractWithBlock:{subscribe(){}}}
            }},
        "./ctm.js":{refreshTerrain(){}}, "./vertical.js":{},
        "./model_materials.js":{models:new Map([["minecraft:grass_path",{id:path}]])}
    };
    const script=new vm.SourceTextModule(source("terrain_placement.js"));
    await script.link(name=>new vm.SyntheticModule(Object.keys(api[name]),function(){
        for(const [key,value] of Object.entries(api[name]))this.setExport(key,value);
    }));
    await script.evaluate();
    const click=(blockFace="up")=>interact({player,block,itemStack:tool,blockFace,cancel:false});
    const flush=()=>jobs.splice(0).forEach(fn=>fn());
    click("down");flush();
    click();player.selectedSlotIndex=2;flush();
    assert.deepEqual(events,[]);
    click();click();flush();
    assert.equal(block.typeId,"minecraft:farmland");
    assert.equal(wear.damage,2);
    assert.deepEqual(events,["use.gravel","animation.mzc.ctm.till"]);
});
