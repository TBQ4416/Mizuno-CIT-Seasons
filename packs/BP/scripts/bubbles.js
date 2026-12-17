import {MolangVariableMap,system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";

// Bottle mouth or goblet rim in model pixels, then the atlas slot.
const bottles=new Map([
    ["0",[0,10,0,0,"星星"]],["1",[3.5,9,.5,1,"弯月"]],["1a",[-3.5,9,0,2,"太阳"]],
    ["2",[-3.5,11,0,3,"橡果"]],["2a",[-3.5,11,0,4,"樱桃"]],["3",[0,10,0,5,"雏菊"]],
    ["4",[0,11,0,6,"小猫"]],["5",[0,18,-.25,7,"兔兔"]],["6",[-3.5,11,0,8,"小熊"]],
    ["7",[2.75,14,0,9,"金鱼"]],["8",[5,7.5,0,10,"贝壳"]],["9",[-3.5,16,.5,11,"鲸鱼"]],
    ["10",[-.5,16,2.5,12,"爱心"]],["11",[3.5,13,-.5,13,"宝石"]],["12",[-1,13,-5,14,"音符"]]
].map(([suffix,data])=>["mzc:glass_bottle_"+suffix,data]));
const games=new Map(),taps=new Map();
const keyOf=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
const gold=t=>t>=14&&t<=30;
const play=(b,id,pitch)=>b.dimension.playSound(id,b.center(),{volume:.37,pitch});
function mouth(b,[x,y,z]){
    const dir=["north","east","south","west"].indexOf(b.permutation.getState("minecraft:cardinal_direction"));
    const yaw=(dir*4+[0,1,2,-1][b.permutation.getState("mzc:turn")])*Math.PI/8;
    const c=Math.cos(yaw),s=Math.sin(yaw);
    return {x:b.x+.5-(x*c+z*s)/16,y:b.y+y/16,z:b.z+.5+(z*c-x*s)/16};
}

// The three rounds grow one, two and three bubbles. Paths stay in the
// viewer's initial plane so horizontal motion is visible at every heading.
function position(sprite,round,j,t){
    const side=j-(round-1)/2,u=t/20,spread=Math.min(1,u*2);
    const size=[0,.31,.23,.186][round]*Math.min(1,.28+u*1.4);
    const wave=Math.sin(u*4+(sprite%3)*2+j);
    const h=.12+Math.min(1,u)*.51+.045*wave+u*.085;
    const lane=side*spread*(round===3?.37:.5);
    switch(Math.floor(sprite/3)){
        case 0:return [lane+.16*wave*spread,h+.06*Math.sin(u*6),size];
        case 1:return [lane+.12*Math.sin(u*6)*spread,h+.13*Math.abs(Math.sin(u*5+j)),size];
        case 2:return [lane+.08*wave*spread,h+.16*Math.abs(Math.sin(u*4+j)),size*(1+.06*wave)];
        case 3:return [lane+.2*Math.sin(u*3)*spread,h+.10*Math.cos(u*6+j),size];
        default:return [lane+.15*Math.cos(u*5)*spread,h+.10*Math.sin(u*5+j),size];
    }
}
function emit(b,g,kind,u,h,index,radius,dx=0,dy=0){
    const origin=mouth(b,g.spec);
    const params=new MolangVariableMap();
    const vars={col:index%8,row:Math.floor(index/8),radius,vx:dx*g.z,vy:dy,vz:-dx*g.x};
    for(const [k,v] of Object.entries(vars))params.setFloat("variable."+k,v);
    b.dimension.spawnParticle("mzc:bubbles_"+kind,{
        x:origin.x+g.z*u,y:origin.y+h,z:origin.z-g.x*u
    },params);
}
function show(b,g,t){
    const sprite=g.spec[3];
    for(let j=0;j<g.round;j++){
        const [x,y,r]=position(sprite,g.round,j,t);
        const [x2,y2]=position(sprite,g.round,j,t+2);
        emit(b,g,"float",x,y,sprite+(gold(t)?16:0),r,(x2-x)*10,(y2-y)*10);
    }
}
function burst(b,g,t,hit){
    const sprite=g.spec[3];
    for(let j=0;j<g.round;j++){
        const [x,y,r]=position(sprite,g.round,j,t);
        for(let i=0;i<6;i++){
            const a=i*Math.PI/3+.45*j,c=Math.cos(a),s=Math.sin(a);
            emit(b,g,"burst",x+c*r*.8,y+s*r*.8,48+(i+sprite)%5,.07,c*.65,.53+s*.68);
        }
        if(hit)emit(b,g,"burst",x,y,32+sprite,g.round===3?.24:.14,(j-(g.round-1)/2)*.31,1.14);
    }
    play(b,"bubble.pop",hit?1.05+g.round*.22:.76);
    if(hit)play(b,g.round===3?"note.bell":"note.harp",[0,1,1.26,1.5][g.round]);
}
function valid(b,p){
    return p.isValid&&p.dimension.id===b.dimension.id&&
        (p.location.x-b.x-.5)**2+(p.location.y-b.y-.5)**2+(p.location.z-b.z-.5)**2<64&&
        ["creative","survival"].includes(String(p.getGameMode()).toLowerCase());
}
function start(b,p,key,g){
    const d=b.dimension,loc=b.location,id=b.typeId;
    const step=()=>{
        if(games.get(key)!==g)return;
        try{
            const a=d.isChunkLoaded(loc)&&d.getBlock(loc);
            if(a?.typeId!==id||!valid(a,p))return games.delete(key);
            const t=system.currentTick-g.start;
            if(t>=44){
                // A tap just before expiry is queued for this same tick.
                // Resolve it first so a late pop cannot restart the game.
                const last=taps.get(p.id);
                if(t===44&&last?.key===key&&last.tick===system.currentTick-1){
                    system.runTimeout(step,1);
                    return;
                }
                games.delete(key);
                burst(a,g,t,false);
                feedback(p,"§7泡泡飘走了 · 空手再试一次");
                return;
            }
            if(gold(t)&&!g.ready){
                g.ready=true;
                feedback(p,"§6★ 金边亮了！ §f再点瓶子 §7· 第 "+g.round+"/3 轮");
                play(a,"note.pling",1.28);
            }else if(t>30&&g.ready){
                g.ready=false;
                feedback(p,"§7金边淡了 · 再点戳破");
            }
            show(a,g,t);
            system.runTimeout(step,2);
        }catch{games.delete(key);}
    };
    games.set(key,g);
    step();
}
function press(b,p,key,sneak,now){
    const g=games.get(key);
    if(g&&g.owner!==p.id)return feedback(p,"§7这瓶泡泡有人在玩");
    if(g)games.delete(key);
    if(sneak){
        if(g)feedback(p,"§7泡泡收好啦");
        return;
    }
    const spec=bottles.get(b.typeId);
    if(g){
        const t=now-g.start,hit=gold(t);
        burst(b,g,t,hit);
        if(!hit)return feedback(p,"§b啵！ §f"+(t<14?"早了一点":"晚了一点")+" · 等金边亮起再点");
        if(g.round===3)return feedback(p,"§6★ "+spec[4]+"满天飞！ §f三轮连中，戳破了六颗泡泡");
        feedback(p,"§b"+spec[4]+"泡泡分裂成 "+(g.round+1)+" 颗 §f· 金边亮起再点");
    }else{
        play(b,"bubble.up",1.05);
        feedback(p,"§b"+spec[4]+"泡泡 §f· 等金边亮起再点瓶子 §7· 潜行退出");
    }
    const a=Math.atan2(p.location.x-b.x-.5,p.location.z-b.z-.5);
    start(b,p,key,{spec,owner:p.id,round:g?g.round+1:1,start:system.currentTick,x:Math.sin(a),z:Math.cos(a)});
}
function tap(e){
    const b=e.block,p=e.player;
    if(!p)return;
    if(e.isFirstEvent===false){
        if(!e.itemStack&&bottles.has(b.typeId))e.cancel=true;
        return;
    }
    if(!games.size&&!bottles.has(b.typeId))return;
    const key=keyOf(b),id=b.typeId;
    // End a challenge before another decoration's own feedback appears.
    for(const [k,g] of games)if(g.owner===p.id&&(k!==key||e.itemStack))games.delete(k);
    if(e.itemStack||e.cancel||!bottles.has(id))return;
    e.cancel=true;
    const now=system.currentTick,last=taps.get(p.id);
    if(last?.key===key&&now-last.tick<3)return;
    const token={key,tick:now};
    taps.set(p.id,token);
    const sneak=p.isSneaking,d=b.dimension,loc=b.location;
    system.run(()=>{
        if(taps.get(p.id)!==token||!d.isChunkLoaded(loc))return;
        const a=d.getBlock(loc);
        if(a?.typeId===id&&valid(a,p))press(a,p,key,sneak,now);
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(tap);
world.afterEvents.playerLeave.subscribe(({playerId})=>{
    taps.delete(playerId);
    for(const [key,g] of games)if(g.owner===playerId)games.delete(key);
});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    function clear({block}){
        const key=keyOf(block);
        games.delete(key);
        for(const [pid,token] of taps)if(token.key===key)taps.delete(pid);
    }
    r.registerCustomComponent("mzc:bubbles",{
        onBreak:clear,onPlace:clear,
        onPlayerInteract({player,block}){
            if(player&&!player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                tap({block,player});
        }
    });
});
