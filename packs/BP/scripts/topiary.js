import {system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";

// The pot stays the original block. Its one persistent, non-colliding actor
// holds three independent growth stages, including after a save/reload.
const id="mzc:topiary";
const types=["4","5","6","7","8"].map(n=>"mzc:oak_sapling_"+n);
const names=["红果","雪铃","粉石莲","金麦穗","金盏花"];
const sides=["mzc:left","mzc:middle","mzc:right"];
const labels=["收枝","嫩芽","花苞","盛放"];
const dirs=["north","east","south","west"];
const anchor="mzc:topiary_anchor",loaded=new Map(),locks=new Set();
const address=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
const bag=p=>p.getComponent("minecraft:inventory")?.container;
function pose(b){
    const v=dirs.indexOf(b.permutation.getState("minecraft:cardinal_direction"));
    const turn=b.permutation.getState("mzc:turn");
    return (4*v+16+(turn===3?-1:turn))%16;
}

// Three equally wide tap zones across the pot. Order the branches in the
// visitor's view so the same side works after turning or walking behind it.
function choose(b,p,hit){
    const eye=p.getHeadLocation(),dx=eye.x-b.x-.5,dz=eye.z-b.z-.5,r=Math.hypot(dx,dz);
    const dir=hit&&p.inputInfo?.lastInputModeUsed==="Touch" ?
        {x:hit.x-.5-dx,z:hit.z-.5-dz} : p.getViewDirection();
    const angle=pose(b)*Math.PI/8;
    const c=Math.cos(angle),s=Math.sin(angle);
    const x=r>.2?dz/r:c, z=r>.2?-dx/r:s;
    const branches=[0,1,2].map(i=>{
        const a=(i-1)*3.95, v=i===1?-.95:1.58;
        return {i,screen:x*(a*c-v*s)+z*(a*s+v*c)};
    }).sort((a,b)=>a.screen-b.screen);
    const dot=dir.z*x-dir.x*z;
    const t=r>.2&&dot<-.01?-r/dot:0;
    const lateral=t>0?t*(dir.x*x+dir.z*z):hit?(hit.x-.5)*x+(hit.z-.5)*z:0;
    const zone=lateral<-.12?0:lateral>.12?2:1;
    return {lane:branches[zone].i,zone,order:branches.map(v=>v.i)};
}

function drop(e){
    if(!e.isValid)return;
    loaded.delete(e.id);
    e.remove();
}
function remember(e,b){
    loaded.set(e.id,{e,at:b.location,base:b.typeId,since:system.currentTick});
}
function update(e,b){
    const n=pose(b);
    if(e.getProperty("mzc:pose")!==n)e.setProperty("mzc:pose",n);
    // Lower tall shoots beneath a newly placed shelf. Undo when it is moved.
    const short=b.above()?.isAir?0:1;
    if(e.getProperty("mzc:compact")!==short)e.setProperty("mzc:compact",short);
}
function lookup(b,clear=false){
    let actor;
    for(const e of b.dimension.getEntities({type:id,location:b.center(),maxDistance:.35})){
        if(clear||actor||types[e.getProperty("mzc:shape")]!==b.typeId)drop(e);
        else actor=e;
    }
    return actor;
}
function adjust(b,p,species,selection,trim){
    const {lane,order,zone}=selection;
    let e=lookup(b);
    const levels=sides.map(s=>e?.getProperty(s)??0);
    const label="§6"+names[species]+" · "+["左","中","右"][zone]+"枝 ";
    if(trim&&!levels[lane])return feedback(p,label+"§7还没长出来，空手轻点培育");
    if(!trim&&levels[lane]===3)return feedback(p,label+"§a长成了 §f· 换一枝或潜行修剪");
    levels[lane]+=trim?-1:1;
    if(!levels.some(Boolean)){
        drop(e);
    }else{
        const fresh=!e;
        if(fresh)e=b.dimension.spawnEntity(id,b.center(),{initialRotation:0});
        try{
            if(fresh){
                e.setDynamicProperty(anchor,JSON.stringify({at:b.location,base:b.typeId}));
                e.setProperty("mzc:shape",species);
            }
            remember(e,b);
            update(e,b);
            e.setProperty(sides[lane],levels[lane]);
        }catch(err){
            if(fresh)drop(e);
            throw err;
        }
    }
    const n=levels[lane];
    const level=n===3&&species===0?"挂果":n===3&&species===3?"抽穗":labels[n];
    const meter=order.map(i=>["·","Ⅰ","Ⅱ","Ⅲ"][levels[i]]).join("  ");
    feedback(p,label+"§a"+level+" §f"+meter+" §7· 空手培育，潜行修剪");
    b.dimension.playSound(trim?"mob.sheep.shear":"item.bone_meal.use",b.center(),
                          {volume:.36,pitch:.89+.15*n});
    if(n===3)b.dimension.playSound("note.harp",b.center(),{volume:.28,pitch:[1,1.26,1.5][zone]});
}

function tap(event){
    const {block:b,player:p}=event;
    const species=types.indexOf(b.typeId);
    if(species<0||!p||event.cancel||event.itemStack)return;
    event.cancel=true;
    const key=address(b);
    if(event.isFirstEvent===false||locks.has(key))return;
    const d=b.dimension,pos=b.location,trim=p.isSneaking,slot=p.selectedSlotIndex;
    const angle=pose(b),selection=choose(b,p,event.faceLocation);
    locks.add(key);
    system.runTimeout(()=>locks.delete(key),3);
    system.run(()=>{
        try{
            if(!p.isValid||p.dimension.id!==d.id||!d.isChunkLoaded(pos)||p.selectedSlotIndex!==slot||
               bag(p)?.getItem(slot)||!["survival","creative"].includes(String(p.getGameMode()).toLowerCase()))return;
            const a=d.getBlock(pos),loc=p.location;
            if(a?.typeId!==types[species]||pose(a)!==angle||
               (loc.x-pos.x-.5)**2+(loc.y-pos.y-.5)**2+(loc.z-pos.z-.5)**2>64)return;
            adjust(a,p,species,selection,trim);
        }catch(err){
            if(p.isValid)feedback(p,"§7枝条还没准备好，请稍后再试。");
        }
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(tap);
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    r.registerCustomComponent(id,{
        onPlayerInteract({block,player,faceLocation}){
            if(player&&!bag(player)?.getItem(player.selectedSlotIndex))tap({block,player,faceLocation});
        },
        onBreak({block,brokenBlockPermutation}){
            if(block.typeId!==brokenBlockPermutation.type.id)lookup(block,true);
        },
        onBlockStateChange({block}){
            const e=lookup(block);
            if(e)update(e,block);
        }
    });
});

world.afterEvents.entityLoad.subscribe(({entity:e})=>{
    if(e.typeId!==id)return;
    const raw=e.getDynamicProperty(anchor);
    if(!raw)return;
    loaded.set(e.id,{e,...JSON.parse(raw),since:system.currentTick});
});
world.afterEvents.entityRemove.subscribe(({removedEntityId})=>loaded.delete(removedEntityId));
// A small rotating worklist catches command replacements, unloads and blocks
// placed above the pot. Never scan blocks or chunks to discover empty pots.
let cursor;
system.runInterval(()=>{
    if(!loaded.size){cursor=undefined;return;}
    if(!cursor)cursor=loaded.entries();
    for(let i=0;i<24;i++){
        const it=cursor.next();
        if(it.done){cursor=undefined;break;}
        const [key,{e,at,base,since}]=it.value;
        try{
            if(!e.isValid){loaded.delete(key);continue;}
            if(system.currentTick-since<4||!e.dimension.isChunkLoaded(at))continue;
            const b=e.dimension.getBlock(at);
            if(!b)continue;
            if(b.typeId!==base)drop(e);
            else update(e,b);
        }catch{if(!e.isValid)loaded.delete(key);}
    }
},5);
