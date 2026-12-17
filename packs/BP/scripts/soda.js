import {MolangVariableMap,system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";

// The emission anchors are the bottle necks and rims in the unrotated mesh,
// in model pixels. The glass shell and the visible block stay untouched.
const drinks = new Map([
    ["sugar_6",            [0,13,0,"咖啡拉花"]],
    ["sugar_7",            [0,15,0,"翻滚吧，方糖"]],
    ["milk_bucket_1",      [0,14,0,"奶泡里探出一只小猫"]],
    ["water_bottle_0",     [0,10,0,"泉水叮咚"]],
    ["water_bottle_1",     [-2.5,16,-2.5,"紫葡萄圆舞曲",5]],
    ["water_bottle_1a",    [-2.5,16,-2.5,"青葡萄小调",6]],
    ["water_bottle_1b",    [-2.5,16,-2.5,"琥珀风铃",7]],
    ["water_bottle_2",     [0,18,0,"接冰块"]],
    ["water_bottle_3",     [.5,9,.5,"泡沫漫过杯沿"]],
    ["water_bottle_3a",    [.5,8,.5,"木杯小鼓"]],
    ["water_bottle_4",     [2,8,2,"菠萝跳跳冰",4]],
    ["water_bottle_5",     [-3,13,-3,"双杯合奏"]],
    ["water_bottle_6",     [2,8,1.5,"青柠苏打",1]],
    ["water_bottle_7",     [2.5,10,2.5,"鲜橙苏打",0]],
    ["water_bottle_7a",    [2.5,10,2.5,"蜜桃苏打",2]],
    ["water_bottle_7b",    [2.5,10,2.5,"蓝莓苏打",3]]
]);
const music = {
    water_bottle_0: ["note.flute", [0,7,4,12,9,7]],
    water_bottle_1: ["note.harp", [0,4,7,12,7,4]],
    water_bottle_1a:["note.flute", [7,9,12,9,7,2]],
    water_bottle_1b:["note.chime", [12,7,11,4,7,0]],
    water_bottle_3a:["note.xylophone", [0,0,7,4,7,12]],
    water_bottle_5: ["note.bell", [0,7,4,9,7,12]]
};
const bucket="water_bottle_2";
const latte=["爱心","猫爪","小蕨叶"];
const runs=new Map(), taps=new Map(), cups=new Map();
const keyOf=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
const canUse=(p,b)=>p.isValid && p.dimension.id===b.dimension.id &&
    (p.location.x-b.x-.5)**2+(p.location.y-b.y-.5)**2+(p.location.z-b.z-.5)**2<64 &&
    ["creative","survival"].includes(String(p.getGameMode()).toLowerCase());
const play=(b,id,pitch=1)=>b.dimension.playSound(id,b.center(),{volume:.34,pitch});

function point(b,x,y,z) {
    const dir=["north","east","south","west"].indexOf(b.permutation.getState("minecraft:cardinal_direction"));
    const yaw=(dir*4+[0,1,2,-1][b.permutation.getState("mzc:turn")])*Math.PI/8;
    const s=Math.sin(yaw), c=Math.cos(yaw);
    return {x:b.x+.5-(x*c+z*s)/16,y:b.y+y/16,z:b.z+.5+(z*c-x*s)/16};
}

function display(b,run,origin) {
    // In the viewer's initial horizontal plane, move the ice in front of
    // the target. Looking up or down cannot invert the direction of play.
    function emit(name,u,h,vars={},depth=0) {
        const params=new MolangVariableMap();
        for(const [name,value] of Object.entries(vars))params.setFloat("variable."+name,value);
        b.dimension.spawnParticle("mzc:soda_"+name,{
            x:origin.x+u*run.z+depth*run.x, y:origin.y+h,
            z:origin.z-u*run.x+depth*run.z
        },params);
    }
    const speed=v=>({vx:v*run.z,vz:-v*run.x});
    const icon=(col,u,h,radius,v=0,spin=0)=>emit("icon",u,h,{col,radius,...speed(v),spin});
    return {emit,speed,icon};
}

function pour(b,p,run,i) {
    const k=run.kind;
    const [x,y,z,name,fruit]=drinks.get(k);
    const otherCup=k==="water_bottle_5"&&i%2;
    const at=otherCup?point(b,3.5,5,3.5):point(b,x,y,z);
    const {emit,speed,icon}=display(b,run,at);
    const side=i%2?1:-1;
    if(!i){
        if(k==="sugar_6"){
            const row=cups.get(p.id)??0;
            cups.set(p.id,(row+1)%latte.length);
            emit("latte",0,.4,{row});
            feedback(p,"§6"+name+" §f· "+latte[row]);
        }else feedback(p,"§b"+name+" §f♪");
        if(!music[k])play(b,"bottle.fill",.91);
    }
    if(music[k]){
        const [voice,notes]=music[k];
        play(b,voice,.81*2**(notes[i]/12));
        icon(k==="water_bottle_0"&&i%2?3:6,side*.06,.07,.135,side*.23);
        if(fruit!==undefined && i%3===0)
            emit("fruit",0,.1,{col:fruit,...speed(0),spin:side*85});
    }else if(fruit!==undefined){
        if(i===0||i===3)emit("fruit",0,.05,{col:fruit,...speed(side*.29),spin:side*330});
        icon(3,side*.035,.03,.09+i%3*.025,-side*.13);
        if(i%2===1)play(b,"bubble.pop",.78+i*.19);
    }else if(k==="sugar_6"){
        if(i===4 || i===5){
            icon(7,side*.24,.49,.16,side*.06);
            play(b,"note.harp",i===4?1:1.5);
        }
    }else if(k==="sugar_7"){
        if(i%2===0){
            icon(2,0,.05,.18,(i-2)*.2,360*(i-2));
            play(b,"note.xylophone",.8+i*.16);
        }
    }else{
        // A tuft of foam rises out of a mug. In the milk bottle a cat
        // peeks out from between two small clouds.
        const cat=k==="milk_bucket_1";
        if(cat&&i===2){
            icon(5,0,.07,.25);
            play(b,"note.harp",1.34);
        }
        icon(4,side*.07,.02,cat ? .12 : .21,side*(cat ? .36 : .19));
        if(i%2)play(b,"bubble.up",.85+i*.21);
    }
}

// The ice waits 12 ticks and then makes two passes, each lasting 44 ticks.
// Test the time of the actual tap rather than a deferred callback. The
// same formula drives presentation and scoring, even if a tick runs late.
const offset=t=>22-Math.abs(Math.max(12,t)-56);
const inside=t=>Math.abs(offset(t))<=7;
function ice(b,p,run,t) {
    const {speed,emit}=display(b,run,b.center());
    const x=offset(t)*.025, dx=(offset(t+2)-offset(t))*.25;
    if(t%10===0)emit("goal",0,.88);
    emit("ice",x,.88,speed(dx),.06);
    if(t===0){
        feedback(p,"§b接冰块 §f· 冰块滑进金框再点冰桶 §7· 潜行退出");
        play(b,"note.chime");
    }else if(inside(t)&&!inside(t-2)){
        feedback(p,"§e★ 现在点冰桶！");
        play(b,"note.pling",1.27);
    }else if(!inside(t)&&inside(t-2)){
        feedback(p,t<56?"§b冰块还会滑回来 §f· 看准金框":"§7错过啦，冰块就要融化了");
    }
}

function result(b,p,run,t) {
    const win=inside(t);
    const {icon}=display(b,run,b.center());
    play(b,win?"note.bell":"bubble.pop",win?1.44:.68);
    for(let i=-2;i<=2;i++)icon(win?7:3,0,.74-Math.abs(i)*.08,.19,i*.34);
    feedback(p,win?"§6★ 接住了！ §f冰镇果饮做好了":"§7冰块滑出了金框 · 空手再试一次");
}

function interact(e) {
    const b=e.block,p=e.player,id=b.typeId,kind=id.slice(4);
    if(!p||!id.startsWith("mzc:"))return;
    const key=keyOf(b);
    // Do not overwrite feedback from the next exhibit with a timed prompt.
    // Other components may already have claimed that tap.
    if(e.isFirstEvent!==false&&!e.itemStack){
        for(const [at,game] of runs)
            if(game.kind===bucket && game.owner===p.id && at!==key)runs.delete(at);
    }
    if(e.cancel||e.itemStack||!drinks.has(kind))return;
    const sneak=p.isSneaking, game=kind===bucket;
    if(sneak&&!game)return;
    e.cancel=true;
    const now=system.currentTick, previous=taps.get(p.id);
    if(e.isFirstEvent===false||(previous?.key===key && now-previous.tick<2))return;
    taps.set(p.id,{key,tick:now});
    const d=b.dimension,loc=b.location;
    let run=runs.get(key);
    if(run){
        if(!game||run.kind!==kind)return;
        system.run(()=>{
            if(runs.get(key)!==run||!d.isChunkLoaded(loc))return;
            const a=d.getBlock(loc);
            if(a?.typeId!==id||!canUse(p,a))return;
            if(run.owner!==p.id)return feedback(p,"§7这只冰桶有人在玩");
            runs.delete(key);
            if(sneak)feedback(p,"§7已退出接冰块");
            else result(a,p,run,now-run.start);
        });
        return;
    }
    if(sneak)return;
    const angle=Math.atan2(p.location.x-b.x-.5,p.location.z-b.z-.5);
    run={kind,owner:p.id,x:Math.sin(angle),z:Math.cos(angle)};
    // Both the block hook and before-event can fire on the same tick.
    runs.set(key,run);
    function step(i) {
        if(runs.get(key)!==run)return;
        try{
            if(!d.isChunkLoaded(loc))return runs.delete(key);
            const a=d.getBlock(loc);
            if(a?.typeId!==id||!canUse(p,a))return runs.delete(key);
            if(!i)run.start=system.currentTick;
            if(game){
                const t=system.currentTick-run.start;
                if(t>=100){
                    runs.delete(key);
                    feedback(p,"§7冰块融化了 · 空手点冰桶重玩");
                    return;
                }
                ice(a,p,run,t);
            }else{
                if(i>=6)return runs.delete(key);
                pour(a,p,run,i);
            }
            system.runTimeout(()=>step(i+1),game?2:4);
        }catch{runs.delete(key);}
    }
    system.run(()=>step(0));
}

world.beforeEvents.playerInteractWithBlock.subscribe(interact);
world.afterEvents.playerLeave.subscribe(({playerId})=>{
    taps.delete(playerId);
    cups.delete(playerId);
    for(const [key,run] of runs)if(run.owner===playerId)runs.delete(key);
});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    const clear=({block})=>runs.delete(keyOf(block));
    r.registerCustomComponent("mzc:soda",{
        onBreak:clear,onPlace:clear,
        onPlayerInteract({player,block}){
            if(player&&!player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({player,block});
        }
    });
});
