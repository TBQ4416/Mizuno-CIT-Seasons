// Exercise the two interaction paths against the real wall-pose function.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const read=file=>fs.readFileSync(new URL("../../packs/"+file,import.meta.url),"utf8");
const doc=file=>JSON.parse(read(file));
const ctx=vm.createContext({});
const hooks={},later=new Map(),values=new Map(),components={};
const hook=id=>({subscribe:fn=>hooks[id]=fn});
const world={
    beforeEvents:{playerInteractWithBlock:hook("tap")},
    afterEvents:{playerLeave:hook("leave"),entityLoad:hook("load")},
    getDynamicProperty:k=>values.get(k)
};
const system={
    currentTick:0,beforeEvents:{startup:hook("startup")},runInterval(){},
    run(fn){this.runTimeout(fn,1);},
    runTimeout(fn,delay){
        const t=this.currentTick+delay;
        if(!later.has(t))later.set(t,[]);
        later.get(t).push(fn);
    }
};
function tick(n){
    for(let i=0;i<n;i++){
        const t=++system.currentTick;
        for(const fn of later.get(t)??[])fn();
        later.delete(t);
    }
}

const api={system,world,forms:[],conceal(){},joined(){}};
const modules=new Map();
function link(name){
    if(modules.has(name))return modules.get(name);
    let mod;
    if(name==="@minecraft/server"||name==="./leaf_cover.js"){
        mod=new vm.SyntheticModule(Object.keys(api),function(){
            for(const [k,v] of Object.entries(api))this.setExport(k,v);
        },{context:ctx});
    }else{
        mod=new vm.SourceTextModule(read("BP/scripts/"+name.slice(2)),{context:ctx});
    }
    modules.set(name,mod);
    return mod;
}
const code=link("./canvas.js");
await code.link(link);
await code.evaluate();
hooks.startup({blockComponentRegistry:{registerCustomComponent(id,implementation){components[id]=implementation;}}});
const act=components["mzc:canvas"];
assert.ok(act);
const names=["painting_3b","painting_2c","painting_5c","painting_3c","painting_8"];
const titles=["风车迎风","白鹿望月","暖窗落雪","飞鸟过境","身后幽影"];
const models=doc("RP/models/entity/canvas.geo.json")["minecraft:geometry"];
const controller=doc("RP/render_controllers/canvas.json").render_controllers["controller.render.mzc.canvas"];
const rig=doc("RP/animations/canvas.animation.json").animations["animation.mzc.canvas"].bones;
const masks=controller.part_visibility;
assert.equal(masks.length,30);
assert.match(rig.hang.rotation[1],/22\.5 \* q.property\('mzc:pose'\)/);
assert.match(rig.paper.rotation[2],/-22\.5 \* q.property\('mzc:roll'\)/);
const props=doc("BP/entities/canvas.json")["minecraft:entity"].description.properties;
const state="minecraft:multi_block_part",facing="minecraft:cardinal_direction",turn="mzc:turn";
let mobile=[],hits=[],audio=[],hand,bottom,upper;
const dimension={
    id:"minecraft:overworld",loaded:true,isChunkLoaded(){return this.loaded;},
    getBlock({x,y,z}){if(x===0&&z===0)return y===0?bottom:y===1?upper:undefined;},
    spawnEntity(typeId,loc){
        assert.equal(typeId,"mzc:canvas");
        assert.equal(loc.x,.5);assert.equal(loc.z,.5);assert.equal(loc.y,0);
        const actor={id:"a"+mobile.length,typeId,isValid:true,
            setProperty(name,v){
                assert.ok(props[name]?.client_sync);
                const [a,b]=props[name].range;
                assert(Number.isInteger(v)&&v>=a&&v<=b);
                this[name]=v;
            },
            remove(){assert.ok(this.isValid);this.isValid=false;}
        };
        mobile.push(actor);
        return actor;
    },
    playSound(id,pos,opt){
        assert(pos.y===.5&&id.startsWith("note.")&&opt.pitch>0&&opt.volume<.4);
        audio.push(id);
    }
};
const p={id:"reader",dimension,isValid:true,isSneaking:false,location:{x:0,y:0,z:3},
    getComponent(){return {container:{getItem:()=>hand}};},
    getGameMode:()=>"survival",onScreenDisplay:{setActionBar:s=>hits.push(s)}};
const address="mzc:wall:minecraft:overworld:0,0,0";
function place(i,axis=0,step=0,roll=0){
    const typeId="mzc:"+names[i],tall=i===1||i===4;
    function half(y){
        const states={[turn]:roll?4:step,[facing]:["north","east","south","west"][axis],[state]:tall?y:undefined};
        return {typeId,dimension,location:{x:0,y,z:0},permutation:{getState:k=>states[k]},
            above:()=>upper,center:()=>({x:.5,y:y+.5,z:.5}),states};
    }
    bottom=half(0);
    upper=tall?half(1):null;
    values.clear();
    if(roll)values.set(address,[typeId,step,roll].join("/"));
    hits=[];mobile=[];audio=[];
    tick(3);
}
function tap(block=bottom,player=p){
    const e={block,player};
    hooks.tap(e);
    assert(e.cancel);
    act.onPlayerInteract({block,player});
    tick(1);
}
let trials=0;
for(let i=0;i<names.length;i++){
    const block=doc("BP/blocks/"+names[i]+".json")["minecraft:block"];
    assert.deepEqual(block.components["mzc:canvas"],{});
    const tall=i===1||i===4;
    const c=doc("RP/models/blocks/mzc/"+names[i]+".geo.json")["minecraft:geometry"][0].bones[0].cubes[0];
    const bones=models[i].bones;
    assert.deepEqual(bones[1].pivot,[0,tall?16:8,0]);
    for(let frame=0;frame<30;frame++){
        const b=bones[2+frame],ink=b.cubes[0],uv=ink.uv.south;
        assert.equal(masks[frame][b.name],"math.floor(q.life_time * 10.0) == "+frame);
        assert.deepEqual(ink.size.slice(0,2),[c.size[0],c.size[1]*(tall?2:1)]);
        assert.deepEqual(ink.origin.slice(0,2),c.origin.slice(0,2));
        assert(Math.abs(ink.origin[2]-c.origin[2]-c.size[2]-.060)<.001);
        assert(uv.uv.every((u,j)=>u>=2&&u+uv.uv_size[j]<=510));
    }
    for(let dir=0;dir<4;dir++)for(let t=0;t<4;t++)for(let roll=0;roll<16;roll++){
        place(i,dir,t,roll);
        tap(upper&&roll%2?upper:bottom);
        assert.equal(hits.length,1);
        assert(hits[0].includes(titles[i]));
        assert.equal(mobile.length,1);
        const [e]=mobile;
        assert.equal(e["mzc:pose"],(16+dir*4+[0,1,2,-1][t])%16);
        assert.equal(e["mzc:roll"],roll);
        assert.equal(e["mzc:picture"],i);
        tap();
        tick(4);
        tap(bottom,{...p,id:"second"});
        tick(53);
        assert.equal(mobile.length,1);
        assert.equal(audio.length,[4,4,4,5,3][i]);
        assert.equal(e.isValid,true);
        tick(1);
        assert.equal(e.isValid,false);
        trials++;
    }
}
for(const cancel of [
    ()=>act.onBreak({block:upper,brokenBlockPermutation:upper.permutation}),
    ()=>act.onPlace({block:bottom}),
    ()=>bottom.typeId="minecraft:air",()=>upper.typeId="minecraft:stone",
    ()=>dimension.loaded=false,()=>hooks.leave({playerId:p.id}),
    ()=>tap(upper,{...p,isSneaking:true})
]){
    place(1);tap(upper);tick(3);
    cancel();tick(60);
    dimension.loaded=true;
    assert.equal(audio.length,1);assert(!mobile[0].isValid);
}
place(4);tap();bottom.states[turn]=4;
values.set(address,bottom.typeId+"/3/11");
tick(2);
assert.equal(mobile[0]["mzc:pose"],15);
assert.equal(mobile[0]["mzc:roll"],11);
hooks.load({entity:mobile[0]});assert(mobile[0].isValid);
const orphan=dimension.spawnEntity("mzc:canvas",{x:.5,y:0,z:.5});
hooks.load({entity:orphan});assert(!orphan.isValid);
tick(60);
place(3);act.onPlayerInteract({block:bottom,player:p});tick(1);
assert.equal(mobile.length,1);
tick(60);
place(0);hand={typeId:"mzc:wall_rotator"};
const held={block:bottom,player:p,itemStack:hand};
hooks.tap(held);assert(!held.cancel);act.onPlayerInteract(held);tick(3);hand=undefined;
hooks.tap({block:bottom,player:p});act.onBreak({block:bottom,brokenBlockPermutation:bottom.permutation});tick(3);
tap(bottom,{...p,location:{x:0,y:0,z:20}});
tap(bottom,{...p,getGameMode:()=>"spectator"});
assert.equal(mobile.length,0);
assert.equal(later.size,0);
console.log("Canvas:",trials,"view combinations, 150 cels, both halves, duplicate events, props, rotation and cleanup OK");
