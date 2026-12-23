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
const prints=Array.from(modules.get("./canvas_data.js").namespace.prints);
const names=prints.map(scene=>scene.key);
const titles=prints.map(scene=>scene.title);
const originals=["painting_3b","painting_2c","painting_5c","painting_3c","painting_8"];
assert.deepEqual(names.slice(0,5),originals);
assert.deepEqual(titles.slice(0,5),["风车迎风","白鹿望月","暖窗落雪","飞鸟过境","身后幽影"]);
const listed=fs.readdirSync(new URL("../../packs/BP/blocks/",import.meta.url))
    .filter(name=>/^painting_[1-8][a-z]?\.json$/.test(name)).map(name=>name.slice(0,-5));
assert.equal(prints.length,42);
assert.deepEqual([...names].sort(),listed.sort());
const models=doc("RP/models/entity/canvas.geo.json")["minecraft:geometry"];
const controller=doc("RP/render_controllers/canvas.json").render_controllers["controller.render.mzc.canvas"];
const client=doc("RP/entity/canvas.entity.json")["minecraft:client_entity"].description;
const geometries=controller.arrays.geometries["Array.pictures"];
assert.equal(models.length,prints.length);
assert.equal(geometries.length,prints.length);
const rig=doc("RP/animations/canvas.animation.json").animations["animation.mzc.canvas"].bones;
const masks=controller.part_visibility;
assert.equal(masks.length,30);
assert.match(rig.hang.rotation[1],/22\.5 \* q.property\('mzc:pose'\)/);
assert.match(rig.paper.rotation[2],/-22\.5 \* q.property\('mzc:roll'\)/);
const props=doc("BP/entities/canvas.json")["minecraft:entity"].description.properties;
assert.deepEqual(props["mzc:picture"].range,[0,prints.length-1]);
const state="minecraft:multi_block_part",facing="minecraft:cardinal_direction",turn="mzc:turn";
let mobile=[],hits=[],audio=[],hand,bottom,upper,panels,mid;
const dimension={
    id:"minecraft:overworld",loaded:true,isChunkLoaded(){return this.loaded;},
    getBlock({x,y,z}){
        return panels.find(({location:p})=>p.x===x&&p.y===y&&p.z===z);
    },
    spawnEntity(typeId,loc){
        assert.equal(typeId,"mzc:canvas");
        assert.equal(loc.x,mid.x);assert.equal(loc.z,mid.z);assert.equal(loc.y,0);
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
        audio.push([id,system.currentTick,opt.pitch]);
    }
};
const p={id:"reader",dimension,isValid:true,isSneaking:false,location:{x:0,y:0,z:3},
    getComponent(){return {container:{getItem:()=>hand}};},
    getGameMode:()=>"survival",onScreenDisplay:{setActionBar:s=>hits.push(s)}};
const address="mzc:wall:minecraft:overworld:0,0,0";
function place(i,axis=0,step=0,roll=0){
    const typeId="mzc:"+names[i],{parts,wide}=prints[i];
    function panel(_,j){
        const x=wide?[0,j,0,-j][axis]:0,z=wide?[-j,0,j,0][axis]:0,y=wide?0:j;
        const states={[turn]:roll?4:step,[facing]:["north","east","south","west"][axis],[state]:parts>1?j:undefined};
        return {typeId,dimension,location:{x,y,z},permutation:{type:{id:typeId},getState:k=>states[k]},
            center:()=>({x:x+.5,y:y+.5,z:z+.5}),states};
    }
    panels=Array.from({length:parts},panel);
    [bottom,upper]=panels;
    const end=panels.at(-1).location;
    mid={x:.5+end.x/2,z:.5+end.z/2};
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
let trials=0,wideTaps=0;
const uvOrigins=new Set();
for(let i=0;i<names.length;i++){
    const {parts,wide,sound,notes}=prints[i];
    const block=doc("BP/blocks/"+names[i]+".json")["minecraft:block"];
    assert.deepEqual(block.components["mzc:canvas"],{});
    const multi=block.description.traits["minecraft:multi_block"];
    assert.equal(parts,multi?.parts??1);
    assert.equal(wide,multi?.direction==="east");
    const tall=multi?.direction==="up";
    const originalSize=/^painting_3[abc]?$/.test(names[i]);
    assert.equal(!!block.description.states["mzc:full"],originalSize);
    const cubes=Array.from({length:wide?parts:1},(_,j)=>{
        const path=names[i]+(j?"_part"+(j+1):"");
        return doc("RP/models/blocks/mzc/"+path+".geo.json")["minecraft:geometry"][0].bones[0].cubes[0];
    });
    const {bones,description}=models[i];
    assert.equal(client.geometry[geometries[i].split(".")[1]],description.identifier);
    assert.deepEqual([description.texture_width,description.texture_height],[2048,1024]);
    assert.deepEqual(bones[1].pivot,[0,tall?16:8,0]);
    for(let frame=0;frame<30;frame++){
        const b=bones[2+frame];
        assert.equal(masks[frame][b.name],"math.floor(q.life_time * 10.0) == "+frame);
        assert.equal(b.cubes.length,cubes.length);
        for(const [j,c] of cubes.entries()){
            const ink=b.cubes[j],uv=ink.uv.south;
            const dx=wide?((parts-1)/2-j)*16:0;
            const scale=originalSize?32/30:1;
            assert.deepEqual(ink.size.slice(0,2),[c.size[0]*scale,c.size[1]*scale*(tall?2:1)]);
            assert.deepEqual(ink.origin.slice(0,2),[(c.origin[0]+dx)*scale,c.origin[1]*scale]);
            assert(Math.abs(ink.origin[2]-(c.origin[2]+c.size[2])*scale-.060)<.001);
            assert(uv.uv.every((u,k)=>u>=2&&u+uv.uv_size[k]<=[2046,1022][k]),names[i]+" frame "+frame);
            const [w,h]=c.uv.south.uv_size;
            assert.deepEqual(uv.uv_size,[2*w,(tall?4:2)*h],names[i]);
            // The triptych stores the third panel below the first on its source sheet.
            if(j>0)for(let k=0;k<2;k++){
                const offset=c.uv.south.uv[k]-cubes[0].uv.south.uv[k];
                assert.equal(uv.uv[k]-b.cubes[0].uv.south.uv[k],2*offset,names[i]+" panel "+j);
            }
            const origin=uv.uv.join("/");
            assert(!uvOrigins.has(origin),"shared cel "+origin);
            uvOrigins.add(origin);
        }
    }
    for(let dir=0;dir<4;dir++)for(let t=0;t<(wide?1:4);t++)for(let roll=0;roll<(wide?1:16);roll++){
      for(let clicked=0;clicked<(wide?parts:1);clicked++){
        place(i,dir,t,roll);
        tap(panels[tall?roll%2:clicked]);
        const start=system.currentTick;
        assert.equal(hits.length,1);
        assert(hits[0].includes(titles[i]));
        assert.equal(mobile.length,1);
        const [e]=mobile;
        assert.equal(e["mzc:pose"],wide?[12,0,4,8][dir]:(16+dir*4+[0,1,2,-1][t])%16);
        assert.equal(e["mzc:roll"],roll);
        assert.equal(e["mzc:picture"],i);
        tap();
        tick(4);
        tap(panels.at(-1),{...p,id:"second"});
        tick(53);
        assert.equal(mobile.length,1);
        assert.deepEqual(audio,Array.from(notes,([at,pitch])=>[sound,start+at,pitch]),names[i]);
        assert.equal(e.isValid,true);
        tick(1);
        assert.equal(e.isValid,false);
        trials++;
        if(wide)wideTaps++;
      }
    }
    if(wide)for(let j=0;j<parts;j++){
        place(i,3);tap(panels.at(-1));
        const b=panels[j];
        b.typeId="minecraft:air";
        act.onBreak({block:b,brokenBlockPermutation:b.permutation});
        assert(!mobile[0].isValid,"break panel "+j);
        tick(3);
        place(i,0);tap(bottom);tick(3);
        tap(panels[j],{...p,isSneaking:true});
        assert(!mobile[0].isValid,"stop panel "+j);
        tick(3);
        place(i,2);
        panels[j].states[state]=parts;
        tap(panels[(j+1)%parts]);
        assert.equal(mobile.length,0,"invalid panel "+j);
        place(i,1);tap(bottom);
        panels[j].states[facing]="north";
        tick(2);
        assert(!mobile[0].isValid,"misaligned panel "+j);
    }
}
assert.equal(wideTaps,64);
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
place(4);tap();bottom.states[turn]=upper.states[turn]=4;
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
console.log("Canvas:",names.length,"paintings,",trials,"view/tap combinations including",wideTaps,
    "horizontal panel taps,",names.length*30,"cels, duplicate events, sound, rotation and cleanup OK");
