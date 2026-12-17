import {MolangVariableMap,system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";

// All motion is cosmetic. The little stage faces the visitor who started it.
const titles={
    glowstone_dust_0:"萤火出游", redstone_0:"红石心跳", blaze_powder_0:"火鸟展翅",
    gunpowder_0:"花火", nether_wart_0:"暮色蝙蝠", nether_wart_1:"蘑菇冒头",
    cauldron_0:"一锅极光", totem_of_undying_0:"生命读数", pumpkin_0:"南瓜夜游", pumpkin_1:"捉迷藏",
    painting_decor_20:"落日缆车", painting_decor_20a:"月夜列车"
};
const shows=new Map();
const key=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
const shot="mzc:gunpowder_0";
function nearby(b,p) {
    return p.isValid && p.dimension.id===b.dimension.id &&
        (p.location.x-b.x-.5)**2+(p.location.y-b.y-.5)**2+(p.location.z-b.z-.5)**2<=64 &&
        ["survival","creative"].includes(String(p.getGameMode()).toLowerCase());
}
function stage(b,p) {
    const d=b.dimension, loc=b.location, pos=key(b), id=b.typeId;
    const angle=Math.atan2(p.location.x-loc.x-.5,p.location.z-loc.z-.5);
    const x=Math.sin(angle),z=Math.cos(angle);
    const show={
        owner:p.id,id,hits:0,last:-Infinity,
        close(){if(shows.get(pos)===show)shows.delete(pos);},
        after(delay,fn){
            system.runTimeout(()=>{
                if(shows.get(pos)!==show)return;
                try{
                    const live=d.isChunkLoaded(loc)&&d.getBlock(loc);
                    if(live?.typeId!==id||!nearby(live,p))return show.close();
                    fn();
                }catch{show.close();}
            },delay);
        },
        emit(name,col,u,y,radius,ticks,du=0,vy=0,ay=0){
            const vars=new MolangVariableMap();
            const values={col,radius,life:ticks/20,vx:z*du,vz:-x*du,vy,ay};
            for(const [k,v] of Object.entries(values))vars.setFloat("variable."+k,v);
            d.spawnParticle("mzc:lantern_"+name,{x:loc.x+.5+z*u,y:loc.y+y,z:loc.z+.5-x*u},vars);
        },
        sound(name,pitch=1,volume=.33){
            d.playSound(name,{x:loc.x+.5,y:loc.y+.5,z:loc.z+.5},{pitch,volume});
        }
    };
    shows.set(pos,show);
    return show;
}

// The velocity of each spark describes the pattern at the top of its arc.
// A repeat launches a fresh rocket while earlier sparks are still falling.
function launch(show,p,n){
    const {emit,after,sound}=show;
    const u=[0,-.21,.21,0][n], y=n===3?1.53:1.1;
    sound("firework.launch",1.13+n*.14,.16);
    emit("spark",n,u,.16,.103,10,0,(y-.16)*2);
    for(let j=1;j<5;j++)after(j*2,()=>emit("spark",0,u,.16+(y-.16)*j/5,.052,8,0,-.12));
    after(10,()=>{
        sound("firework.blast",1.36-n*.12,.15);
        const size=n===3?24:14;
        for(let i=0;i<size;i++){
            const a=2*Math.PI*i/size, r=n===3?1.35:n===2?.7+.3*Math.cos(5*a):.95;
            emit("spark",n===3?i%4:n,u,y,.082,16,r*Math.sin(a),.64+r*Math.cos(a),-2.45);
        }
        if(n===3)sound("firework.twinkle",1.3,.23);
    });
    if(n===2) {
        feedback(p,"§6✦ 压轴花火 §f· 四色流星雨");
        after(11,()=>launch(show,p,3));
    } else if(n<2)feedback(p,"§6花火 "+(n+1)+"/3 §f· 再点同一份火药");
}
function play(s,k,p){
    const {emit,sound,after}=s;
    const note=(i)=>sound("note.chime",.78*2**(i/12));
    if(k!=="totem_of_undying_0")feedback(p,"§6"+titles[k]);
    if(k.startsWith("painting_decor_20")){
        const night=k.endsWith("a");
        sound("camera.take_picture",1.2,.23);
        emit("reel",+night,0,1.12,.54,48);
        const tune=night?[0,3,7,10,7,3]:[7,9,12,16,14,12];
        tune.forEach((n,i)=>after(2+7*i,()=>sound(night?"note.guitar":"note.flute",.74*2**(n/12))));
        return after(48,s.close);
    }
    if(k==="totem_of_undying_0"){
        const hp=p.getComponent("minecraft:health");
        feedback(p,hp?"§c♥ §f生命值 "+Number(hp.currentValue.toFixed(1))+" / "+Number(hp.effectiveMax.toFixed(1)):"§6"+titles[k]);
        note(0);
        for(let i=0;i<10;i++)after(1+2*i,()=>{
            const a=i*Math.PI/9;
            for(const side of [-1,1])emit("spark",3,side*.47*Math.sin(a),.75-.47*Math.cos(a),.1,15,0,.19);
            if(i===9)note(12);
        });
    } else if(k==="redstone_0"){
        const pulse=()=>{
            sound("note.bd",.92,.55);
            emit("actor",0,0,.85,.36,14);
            after(4,()=>sound("note.bd",1.45,.32));
        };
        pulse();after(16,pulse);
    } else if(k==="cauldron_0"){
        emit("actor",4,0,1.43,.55,37);
        note(0);
        for(let i=0;i<6;i++)after(1+4*i,()=>{
            emit("spark",i%2?2:3,(i-2.5)*.16,1.04,.07,13,0,.64);
            note([4,7,11,14,11,7][i]);
        });
    } else if(k==="glowstone_dust_0"){
        note(7);
        for(let i=0;i<8;i++)after(1+3*i,()=>{
            const v=Math.sin(i*2.4);
            emit("actor",5,.18*v,.44,.128,22,.35*v,.83+.2*Math.cos(i),-.51);
            if(i===6)note(14);
        });
    } else if(k==="blaze_powder_0"){
        sound("firework.shoot",1.27,.22);
        emit("actor",1,-.26,.48,.37,33,.33,1.36,-1.05);
        for(let i=0;i<9;i++)after(1+3*i,()=>{
            const t=(1+3*i)/20;
            emit("spark",i%2,-.26+.33*t,.36+1.36*t-.525*t*t,.083,11,0,-.28);
            if(i===2||i===6)note(5+i);
        });
    } else if(k==="nether_wart_0"){
        sound("mob.bat.takeoff",1.3,.24);
        for(const i of [-1,0,1])after(6+5*i,()=>{
            emit("actor",2,0,.39,.215,23,.42*i,1.62-.25*i*i,-1.54);
        });
    } else if(k==="nether_wart_1"){
        for(const i of [0,1,2])after(1+6*i,()=>{
            emit("actor",3,0,.52,.22+.06*i,21,[.55,-.55,0][i],1.68+i*.37,-3.9);
            sound("random.pop",.77+.28*i);
        });
    } else {
        const white=k==="pumpkin_1";
        sound("note.bass",.7);
        for(const i of [0,1,2])after(1+i*7,()=>{
            const side=[-1,1,0][i];
            emit("actor",white?6:7,side*.32,.5,.19,20,-.1*side,i===2?2.36:1.68,-3.34);
            sound("note.bit",[.82,1.09,1.64][i]);
        });
    }
    after(36,s.close);
}
function interact(e){
    const b=e.block,p=e.player,id=b.typeId,k=id.slice(4);
    if(e.cancel||e.itemStack||p.isSneaking||!id.startsWith("mzc:")||!Object.hasOwn(titles,k))return;
    e.cancel=true;
    if(e.isFirstEvent===false||!nearby(b,p))return;
    const pos=key(b), now=system.currentTick;
    let s=shows.get(pos);
    if(s&&s.id!==id){s.close();s=undefined;}
    if(s&&(id!==shot||s.owner!==p.id||s.hits>=3||now-s.last<4))return;
    s??=stage(b,p);
    const n=++s.hits;
    s.last=now;
    s.after(1,()=>{
        if(id!==shot)return play(s,k,p);
        launch(s,p,n-1);
        s.after(n===3?38:60,()=>{if(s.hits===n)s.close();});
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(interact);
world.afterEvents.playerLeave.subscribe(({playerId})=>{
    for(const s of shows.values())if(s.owner===playerId)s.close();
});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    const clear=({block})=>shows.get(key(block))?.close();
    r.registerCustomComponent("mzc:lantern",{
        onPlace:clear,onBreak:clear,
        onPlayerInteract({block,player}){
            if(player&&!player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({block,player});
        }
    });
});
