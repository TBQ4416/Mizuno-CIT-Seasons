import {system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";

const id="mzc:pup",hosts=["mzc:bone_0","mzc:bone_1","mzc:bone_1a"];
const names=["奶糖","可可","芝麻"],tricks=["歪头听你说话","叼起小骨头","转个圈给你看"];
const active=new Map(),busy=new Set();
const key=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
const item=p=>p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex);
function pose(b){
    const face=["north","east","south","west"].indexOf(b.permutation.getState("minecraft:cardinal_direction"));
    return (16+face*4+[0,1,2,-1][b.permutation.getState("mzc:turn")])%16;
}
function dismiss(k){
    const pet=active.get(k);
    active.delete(k);
    if(pet?.e.isValid)pet.e.remove();
}
function play(b,p,coat,close){
    const k=key(b),now=system.currentTick;
    let pet=active.get(k);
    if(pet&&(!pet.e.isValid||pet.coat!==coat)){
        dismiss(k);
        pet=undefined;
    }
    const name="§6"+names[coat]+" §f";
    if(close){
        if(!pet)return feedback(p,"§7空手轻点，叫来"+names[coat]);
        dismiss(k);
        b.dimension.playSound("random.wood_click",b.center(),{volume:.22,pitch:1.35});
        return feedback(p,name+"回窝了");
    }
    if(!pet){
        const e=b.dimension.spawnEntity(id,b.center(),{initialRotation:0});
        pet={e,coat,loc:b.location,last:now,until:0};
        active.set(k,pet);
        e.setProperty("mzc:coat",coat);
        e.setProperty("mzc:pose",pose(b));
        b.dimension.playSound("mob.wolf.bark",b.center(),{volume:.31,pitch:1.36+.12*coat});
        return feedback(p,name+"摇起尾巴 §7· 再点看它"+tricks[coat]+"，潜行收起");
    }
    pet.last=now;
    if(pet.until)return;
    pet.until=now+40;
    pet.e.setProperty("mzc:trick",1);
    b.dimension.playSound(["mob.wolf.panting","random.pop","mob.wolf.bark"][coat],b.center(),
        {volume:.33,pitch:1.52});
    feedback(p,name+tricks[coat]+" §7· 潜行收起");
}
function tap(ev){
    const {block:b,player:p}=ev,coat=hosts.indexOf(b.typeId);
    if(coat<0||!p||ev.cancel||ev.itemStack)return;
    ev.cancel=true;
    const k=key(b);
    if(ev.isFirstEvent===false||busy.has(k))return;
    const loc=b.location,d=b.dimension,close=p.isSneaking,slot=p.selectedSlotIndex;
    busy.add(k);
    system.runTimeout(()=>busy.delete(k),3);
    system.run(()=>{
        try{
            if(!p.isValid||p.dimension.id!==d.id||!d.isChunkLoaded(loc)||item(p)||p.selectedSlotIndex!==slot||
               !["creative","survival"].includes(String(p.getGameMode()).toLowerCase()))return;
            const a=d.getBlock(loc);
            if(a?.typeId!==hosts[coat]||(p.location.x-a.x-.5)**2+(p.location.y-a.y-.5)**2+
                (p.location.z-a.z-.5)**2>64)return;
            play(a,p,coat,close);
        }catch{
            dismiss(k);
            if(p.isValid)feedback(p,"§7小狗暂时没来，请稍后再试");
        }
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(tap);
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    r.registerCustomComponent(id,{
        onPlayerInteract({block,player,faceLocation}){
            if(player&&!item(player))tap({block,player,faceLocation});
        },
        onBreak({block}){dismiss(key(block));},
        onPlace({block}){dismiss(key(block));}
    });
});
// The actor is a short-lived visual effect, never a pet mob in the save.
// If the chunk unloaded or the world was closed, discard the old actor on load.
world.afterEvents.entityLoad.subscribe(({entity:e})=>{
    if(!e.isValid||e.typeId!==id)return;
    const {x,y,z}=e.location;
    if(active.get([e.dimension.id,Math.floor(x),Math.floor(y),Math.floor(z)].join("/"))?.e.id!==e.id)e.remove();
});
system.runInterval(()=>{
    const now=system.currentTick;
    for(const [k,pet] of active){
        const {e,loc}=pet;
        try{
            if(!e.isValid||now-pet.last>=240||!e.dimension.isChunkLoaded(loc)){dismiss(k);continue;}
            const b=e.dimension.getBlock(loc);
            if(b?.typeId!==hosts[pet.coat]){dismiss(k);continue;}
            const angle=pose(b);
            if(e.getProperty("mzc:pose")!==angle)e.setProperty("mzc:pose",angle);
            if(pet.until&&now>=pet.until){
                e.setProperty("mzc:trick",0);
                pet.until=0;
            }
        }catch{dismiss(k);}
    }
},3);
