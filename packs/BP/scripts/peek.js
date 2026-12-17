import {system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";

// Each game borrows one barrel. There is at most one visitor on its rim.
// Positions are relative to the person who started the round, even on a diagonal.
const actor="mzc:peek", rounds=5;
const games=new Map(),owners=new Map(),taps=new Map();
const address=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
const types=/^mzc:barrel_([01])([abcd]?)$/;
const directions=["左","中","右"];
const empty=p=>!p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex);
function axis(p,b){
    const eye=p.getHeadLocation();
    return (16+Math.round(Math.atan2(b.x+.5-eye.x,eye.z-b.z-.5)*8/Math.PI))%16;
}
function aim(p,b,hit){
    const eye=p.getHeadLocation(),x=eye.x-b.x-.5,z=eye.z-b.z-.5;
    const ray=hit&&p.inputInfo?.lastInputModeUsed==="Touch"?
        {x:hit.x-.5-x,z:hit.z-.5-z}:p.getViewDirection();
    const length=Math.hypot(ray.x,ray.z);
    const h=length>.001&&Math.hypot(x,z)>.1?(ray.x*z-ray.z*x)/length:(hit?.x??.5)-.5;
    return h<-.15?0:h>.15?2:1;
}
function valid(g){
    const {p,d,loc,type}=g;
    if(!p.isValid||p.dimension.id!==d.id||!d.isChunkLoaded(loc)||
       !["creative","survival"].includes(String(p.getGameMode()).toLowerCase()))return false;
    const at=p.location;
    return (at.x-loc.x-.5)**2+(at.z-loc.z-.5)**2+(at.y-loc.y-.5)**2<64&&d.getBlock(loc)?.typeId===type;
}
function hide(g){
    if(g.e?.isValid)g.e.remove();
    g.e=undefined;
}
function stop(g){
    if(!g||games.get(g.key)!==g)return;
    games.delete(g.key);
    owners.delete(g.owner);
    hide(g);
}
function later(g,ticks,fn){
    const round=g.round;
    system.runTimeout(()=>{
        if(games.get(g.key)!==g||round!==g.round)return;
        try{
            if(!valid(g))return stop(g);
            fn();
        }catch{stop(g);}
    },ticks);
}
function cue(g,sound,pitch){
    g.d.playSound(sound,g.loc,{pitch,volume:.44});
}
function pop(g){
    const b=g.d.getBlock(g.loc);
    if(!b.above()?.isAir){
        feedback(g.p,"§7桶口上方需要留一格空气");
        return stop(g);
    }
    const pose=axis(g.p,b),angle=pose*Math.PI/8;
    // Always teach the centre first. Never repeat the last position.
    g.lane=g.round===0?1:(g.lane+1+Math.floor(Math.random()*2))%3;
    const delta=(g.lane-1)*.296875;
    const spot={x:b.x+.5+Math.cos(angle)*delta,y:b.y+(g.fast ? .5 : 1),z:b.z+.5+Math.sin(angle)*delta};
    const e=g.e=g.d.spawnEntity(actor,spot,{initialRotation:0});
    e.setProperty("mzc:pose",pose);
    e.setProperty("mzc:otter",Number(g.otter));
    g.live=true;
    cue(g,"random.pop",.9+.16*g.lane);
    feedback(g.p,"§6"+(g.otter?"小海獭":"花栗鼠")+" "+(g.round+1)+"/5 §f· 点桶"+directions[g.lane]+"部 §e"+
        ["【● · ·】","【· ● ·】","【· · ●】"][g.lane]+" §7· 潜行退出");
    later(g,g.fast?33:56,()=>resolve(g,-1));
}
function resolve(g,choice){
    if(!g.live)return;
    const hit=choice===g.lane;
    g.live=false;
    g.round++;
    if(hit){
        g.score++;
        if(g.e?.isValid)g.e.setProperty("mzc:caught",1);
    }
    cue(g,hit?"note.pling":"note.bass",hit ? .92+.15*g.score:.72);
    let msg=hit?"§a抓到啦！":choice<0?"§7溜走了":"§e扑空了";
    const complete=g.round===rounds;
    if(complete){
        const name="mzc:peek_"+g.type.slice(4);
        const best=g.p.getDynamicProperty(name)??0;
        if(g.score>best)g.p.setDynamicProperty(name,g.score);
        msg=(g.score===5?"§6全中！ ":msg+" ")+"§f"+g.score+"/5 · 同款最高 "+Math.max(best,g.score)+" §7· 再点重来";
    }else msg+=" §f· 已抓到 "+g.score+" 只";
    feedback(g.p,msg);
    later(g,hit?6:2,()=>hide(g));
    if(complete)later(g,7,()=>stop(g));
    else later(g,11,()=>pop(g));
}
function play(g,lane,sneak,fast,otter){
    const active=games.get(g.key);
    if(active&&active.owner!==g.owner)return feedback(g.p,"§7这桶正有人玩，稍等一下");
    if(sneak){
        stop(active);
        return feedback(g.p,active?"§7已退出捉迷藏":"§7空手点桶开始，看到小动物就点它下方的桶");
    }
    if(active){
        if(active.live)resolve(active,lane);
        return;
    }
    stop(owners.get(g.owner));
    Object.assign(g,{fast,otter,round:0,score:0});
    games.set(g.key,g);
    owners.set(g.owner,g);
    try{pop(g);}catch{stop(g);feedback(g.p,"§7小动物没能探头，请稍后重试");}
}
function tap(ev){
    const {block:b,player:p}=ev;
    if(!p)return;
    const old=owners.get(p.id);
    // Yield the action bar as soon as the owner uses something else.
    if(old&&ev.isFirstEvent!==false&&(old.key!==address(b)||ev.itemStack)){
        games.delete(old.key);
        owners.delete(old.owner);
        system.run(()=>hide(old));
    }
    if(ev.cancel||ev.itemStack)return;
    const match=types.exec(b.typeId);
    if(!match)return;
    ev.cancel=true;
    const key=address(b),owner=p.id,now=system.currentTick;
    const last=taps.get(owner);
    if(ev.isFirstEvent===false||(last?.key===key&&now-last.tick<3))return;
    const token={key,tick:now};
    taps.set(owner,token);
    const g={key,owner,p,d:b.dimension,loc:b.location,type:b.typeId};
    const sneak=p.isSneaking,lane=aim(p,b,ev.faceLocation);
    system.run(()=>{
        if(taps.get(owner)!==token||!valid(g)||!empty(p))return;
        play(g,lane,sneak,match[1]==="1",match[2]==="d");
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(tap);
world.afterEvents.playerLeave.subscribe(({playerId:id})=>{
    taps.delete(id);
    stop(owners.get(id));
});
world.afterEvents.entityLoad.subscribe(({entity:e})=>{
    if(e.isValid&&e.typeId===actor&&![...games.values()].some(g=>g.e?.id===e.id))e.remove();
});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    const clear=({block})=>stop(games.get(address(block)));
    r.registerCustomComponent(actor,{
        onPlace:clear,onBreak:clear,
        onPlayerInteract({block,player,faceLocation}){
            if(player&&empty(player))tap({block,player,faceLocation});
        }
    });
});
