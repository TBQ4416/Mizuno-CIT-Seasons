import {system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";
import {wallPose} from "./wall.js";

// The block keeps its original material, rotation and collision. The actor adds
// only the painted strokes that differ from the original during these 60 ticks.
const actor="mzc:canvas", part="minecraft:multi_block_part", facing="minecraft:cardinal_direction";
const pictures=["painting_3b","painting_2c","painting_5c","painting_3c","painting_8"].map(k=>"mzc:"+k);
const scenes=[
    ["风车迎风","note.guitar",[[0,.75],[10,1],[22,1.12],[40,.89]]],
    ["白鹿望月","note.chime",[[0,.67],[14,1],[26,1.33],[38,1.5]]],
    ["暖窗落雪","note.harp",[[0,.75],[12,1.12],[22,1.5],[36,1.26]]],
    ["飞鸟过境","note.flute",[[0,1],[6,1.25],[18,1.5],[24,1.68],[36,1.25]]],
    ["身后幽影","note.bass",[[0,.89],[18,.75],[32,.5]]]
];
const tall=i=>i===1||i===4;
const empty=p=>!p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex);
const address=(d,l)=>[d.id,l.x,l.y,l.z].join("/");
const active=new Map(),taps=new Map();

function stop(job){
    if(!job||active.get(job.key)!==job)return;
    active.delete(job.key);
    if(job.e.isValid)job.e.remove();
}
function support(g){
    const {d,loc,i}=g;
    if(!d.isChunkLoaded(loc))return;
    const b=d.getBlock(loc);
    if(b?.typeId!==pictures[i])return;
    if(tall(i)){
        const top=b.above();
        if(b.permutation.getState(part)!==0||top?.typeId!==b.typeId||
            top.permutation.getState(part)!==1||top.permutation.getState(facing)!==b.permutation.getState(facing))return;
    }
    return b;
}
function project(g,tick){
    if(active.get(g.key)!==g)return;
    const e=g.e;
    try{
        const b=tick<60&&e.isValid&&support(g);
        if(!b)return stop(g);
        const {turn,roll}=wallPose(b);
        const axis=["north","east","south","west"].indexOf(b.permutation.getState(facing));
        const pose=(16+4*axis+[0,1,2,-1][turn])%16;
        if(pose!==g.pose){e.setProperty("mzc:pose",pose);g.pose=pose;}
        if(roll!==g.roll){e.setProperty("mzc:roll",roll);g.roll=roll;}
        const [,id,notes]=scenes[g.i];
        for(const [at,pitch] of notes){
            if(tick===at)b.dimension.playSound(id,b.center(),{volume:.23,pitch});
        }
        system.runTimeout(()=>project(g,tick+2),2);
    }catch{stop(g);}
}
function tap(event){
    const {block:b,player:p}=event;
    if(event.cancel||event.itemStack||!p)return;
    const i=pictures.indexOf(b.typeId);
    if(i<0)return;
    event.cancel=true;
    const d=b.dimension,loc={...b.location};
    if(tall(i))loc.y-=b.permutation.getState(part);
    const key=address(d,loc),now=system.currentTick,prev=taps.get(p.id);
    if(event.isFirstEvent===false||(prev?.key===key&&now-prev.tick<3))return;
    const token={key,tick:now},sneak=p.isSneaking;
    taps.set(p.id,token);
    system.run(()=>{
        const g={d,loc,i,key,owner:p.id};
        try{
            if(taps.get(g.owner)!==token||!p.isValid||p.dimension.id!==d.id||!empty(p)||
                !["creative","survival"].includes(String(p.getGameMode()).toLowerCase())||!support(g))return;
            const a=p.location,dy=Math.max(0,loc.y-a.y,a.y-loc.y-(tall(i)?2:1));
            if((a.x-loc.x-.5)**2+(a.z-loc.z-.5)**2+dy**2>64)return;
            const other=active.get(key);
            if(sneak){
                stop(other);
                if(other)feedback(p,"§7画面静了下来");
                return;
            }
            if(other)return;
            g.e=d.spawnEntity(actor,{x:loc.x+.5,y:loc.y,z:loc.z+.5},{initialRotation:0});
            active.set(key,g);
            g.e.setProperty("mzc:picture",i);
            project(g,0);
            if(active.has(key))feedback(p,"§6"+scenes[i][0]+" §7· 潜行点画收起");
        }catch{stop(g);}
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(tap);
world.afterEvents.playerLeave.subscribe(({playerId:id})=>{
    taps.delete(id);
    for(const job of active.values())if(job.owner===id)stop(job);
});
world.afterEvents.entityLoad.subscribe(({entity:e})=>{
    if(e.isValid&&e.typeId===actor&&![...active.values()].some(job=>job.e.id===e.id))e.remove();
});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    function clear({block:b,brokenBlockPermutation:prev}){
        const loc={...b.location};
        loc.y-=((prev??b.permutation).getState(part)??0);
        const key=address(b.dimension,loc);
        for(const [id,token] of taps)if(token.key===key)taps.delete(id);
        stop(active.get(key));
    }
    r.registerCustomComponent(actor,{
        onPlace:clear,onBreak:clear,
        onPlayerInteract({block,player}){
            if(player&&empty(player))tap({block,player});
        }
    });
});
