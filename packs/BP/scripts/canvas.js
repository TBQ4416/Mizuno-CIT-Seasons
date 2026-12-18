import {system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";
import {wallPose} from "./wall.js";
import {prints} from "./canvas_data.js";

// The block keeps its original material, rotation and collision. For 60 ticks
// the actor draws extra details or covers the original moving subject in full.
const actor="mzc:canvas", part="minecraft:multi_block_part", facing="minecraft:cardinal_direction";
const ids=new Map(prints.map(({key},i)=>["mzc:"+key,i]));
const dirs=["north","east","south","west"];
const steps=[[0,-1],[1,0],[0,1],[-1,0]];
// A horizontal multi-block stores its run direction in cardinal_direction.
// Each visible panel shares one animation centred on the entire group.
function offset(pos,p,i,n){
    const [dx,dz]=prints[i].wide?steps[dirs.indexOf(p.getState(facing))]:[0,0];
    return {x:pos.x+dx*n,y:pos.y+(prints[i].wide?0:n),z:pos.z+dz*n};
}
function anchor(pos,p,i){
    return offset(pos,p,i,-(p.getState(part)??0));
}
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
    if(ids.get(b?.typeId)!==i)return;
    const p=b.permutation;
    for(let n=1;n<prints[i].parts;n++){
        const panel=d.getBlock(offset(loc,p,i,n));
        if(p.getState(part)!==0||panel?.typeId!==b.typeId||
           panel.permutation.getState(part)!==n||panel.permutation.getState(facing)!==p.getState(facing)||
           panel.permutation.getState("mzc:turn")!==p.getState("mzc:turn"))return;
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
        const {sound,notes,wide}=prints[g.i];
        const axis=dirs.indexOf(b.permutation.getState(facing))-(wide?1:0);
        const pose=(16+4*axis+[0,1,2,-1][turn])%16;
        if(pose!==g.pose){e.setProperty("mzc:pose",pose);g.pose=pose;}
        if(roll!==g.roll){e.setProperty("mzc:roll",roll);g.roll=roll;}
        for(const [at,pitch] of notes){
            if(tick===at)b.dimension.playSound(sound,b.center(),{volume:.23,pitch});
        }
        system.runTimeout(()=>project(g,tick+2),2);
    }catch{stop(g);}
}
function tap(event){
    const {block:b,player:p}=event;
    if(event.cancel||event.itemStack||!p)return;
    const i=ids.get(b.typeId);
    if(i===undefined)return;
    event.cancel=true;
    const d=b.dimension,loc=anchor(b.location,b.permutation,i);
    const key=address(d,loc),now=system.currentTick,prev=taps.get(p.id);
    if(event.isFirstEvent===false||(prev?.key===key&&now-prev.tick<3))return;
    const token={key,tick:now},sneak=p.isSneaking;
    taps.set(p.id,token);
    system.run(()=>{
        const g={d,loc,i,key,owner:p.id};
        try{
            if(taps.get(g.owner)!==token||!p.isValid||p.dimension.id!==d.id||!empty(p)||
                !["creative","survival"].includes(String(p.getGameMode()).toLowerCase())||!support(g))return;
            const {wide,parts,title}=prints[i];
            const mid=offset(loc,d.getBlock(loc).permutation,i,wide?(parts-1)/2:0);
            const a=p.location,dy=Math.max(0,loc.y-a.y,a.y-loc.y-(wide?1:parts));
            if((a.x-mid.x-.5)**2+(a.z-mid.z-.5)**2+dy**2>64)return;
            const other=active.get(key);
            if(sneak){
                stop(other);
                if(other)feedback(p,"§7画面静了下来");
                return;
            }
            if(other)return;
            g.e=d.spawnEntity(actor,{x:mid.x+.5,y:mid.y,z:mid.z+.5},{initialRotation:0});
            active.set(key,g);
            g.e.setProperty("mzc:picture",i);
            project(g,0);
            if(active.has(key))feedback(p,"§6"+title+" §7· 潜行点画收起");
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
        const permutation=prev??b.permutation;
        const i=ids.get(permutation.type?.id??b.typeId);
        if(i===undefined)return;
        const loc=anchor(b.location,permutation,i);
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
