// Only instantiate nearby characters. All spectators share the same route
// clock and performers. The server never saves a second cast on reload.
import {system,world} from "@minecraft/server";
import {LOCALS,ROLES,WALK,DANCERS,BALLROOM,formation,danceMode} from "./streets.js";

const overworld="minecraft:overworld";
const stationary=LOCALS.map(([kind,skin,x,y,z,yaw])=>({kind,skin,pos:{x,y,z},yaw}));
const stage=DANCERS.map(([x,y,z,yaw],i)=>({kind:"resident",skin:18+i,pos:{x,y,z},yaw}));
const partners=BALLROOM.map((_,i)=>({kind:"resident",skin:58+i,partner:true}));
const pathLength=(a,b)=>Math.hypot(a[0]-b[0],a[2]-b[2]);
const walkers=WALK.flatMap((path,i)=>{
    const ends=[0];
    for(let j=1;j<path.length;j++)ends.push(ends[j-1]+pathLength(path[j-1],path[j]));
    const length=ends.at(-1), walk=Math.round(length*20/1.5), rest=58+i%5*11;
    // In the greenhouse the two lanes narrow at a bend. Stagger that pair
    // so they pass by the windows on the straight instead.
    const stagger=i===2 ? .38 : .425;
    return [0,1].map(side=>({
        kind:"resident",skin:22+i*2+side,path,ends,length,walk,rest,side,
        offset:((i*.381966+side*stagger)%1)*2*(walk+rest)
    }));
});
function pose(a,tick){
    const half=a.walk+a.rest,t=(tick+a.offset)%(2*half);
    const reverse=t>=half;
    const k=Math.min(1,(t%half)/a.walk);
    const s=a.length*(reverse?1-k:k);
    let j=1;
    while(j<a.path.length-1&&a.ends[j]<s)j++;
    const [x,y,z]=a.path[j-1],[u,v,w]=a.path[j];
    const len=a.ends[j]-a.ends[j-1], f=(s-a.ends[j-1])/len;
    // Separate lanes, blending to the centre only at turning points.
    const lane=(a.side ? .48 : -.48)*Math.min(1,j>1?s-a.ends[j-1]:1,j<a.path.length-1?a.ends[j]-s:1);
    const dir=reverse?-1:1;
    a.pos={x:x+(u-x)*f+(w-z)*lane/len,y:y+(v-y)*f,z:z+(w-z)*f-(u-x)*lane/len};
    a.yaw=Math.atan2((x-u)*dir,(w-z)*dir)*180/Math.PI;
    a.mode=k<1?1:0;
}
function dismiss(a){
    if(a.mob?.isValid)a.mob.remove();
    a.mob=undefined;
}
function present(d,a,mode){
    if(!a.mob?.isValid){
        if(!d.getBlock(a.pos))return;
        const id="seasons:"+a.kind;
        a.mob=d.spawnEntity(id,a.pos,{initialRotation:a.yaw,spawnEvent:"seasons:variant_"+a.skin});
        a.mark=-1;
    }else if(a.path||a.partner){
        a.mob.teleport(a.pos,{rotation:{x:0,y:a.yaw}});
    }
    if(a.kind==="resident"&&a.mark!==mode){
        a.mob.triggerEvent("seasons:mark_variant_"+mode);
        a.mark=mode;
    }
}
let lastWarning=-1000;
function report(err){
    if(system.currentTick-lastWarning<200)return;
    lastWarning=system.currentTick;
    console.warn("[Snow town] "+String(err));
}
function update(d,a,nearby){
    try{
        if(nearby(a))present(d,a,a.mode??0);
        else dismiss(a);
    }catch(e){
        // A teleport may put the visitor at the edge of a loading chunk.
        if(!String(e).includes("UnloadedChunk"))report(e);
    }
}
function refresh(){
    const players=world.getAllPlayers().filter(p=>p.dimension.id===overworld).map(p=>p.location);
    const d=world.getDimension(overworld),tick=system.currentTick;
    const nearby=a=>players.some(p=>(a.pos.x-p.x)**2+(a.pos.z-p.z)**2<(a.mob?.isValid?62:54)**2);
    for(const a of stationary)update(d,a,nearby);
    for(const a of walkers){
        pose(a,tick);
        update(d,a,nearby);
    }
}
system.runInterval(()=>{
    if(system.currentTick%10===0){refresh();return;}
    const d=world.getDimension(overworld);
    for(const a of walkers)if(a.mob?.isValid){
        pose(a,system.currentTick);
        try{present(d,a,a.mode);}catch(e){report(e);}
    }
},1);
let lastPose=-1;
export function dance(elapsed=-1){
    if(elapsed<0||elapsed>=2880){
        lastPose=-1;
        for(const a of [...stage,...partners]){
            try{dismiss(a);}catch(e){report(e);}
        }
        return;
    }
    const mode=danceMode(elapsed), stageMode=mode===3?0:mode===4?1:mode;
    const d=world.getDimension(overworld);
    for(const a of stage){
        try{
            if(!a.mob?.isValid||a.mark!==stageMode)present(d,a,stageMode);
        }catch(e){report(e);}
    }
    // One shared calculation per music tick, never per viewer. Hold still
    // for the closing bow; the clients finish that animation locally.
    const tick=Math.min(elapsed,2752);
    if(tick===lastPose&&partners.every(a=>a.mob?.isValid&&a.mark===mode))return;
    lastPose=tick;
    const poses=formation(tick);
    for(let i=0;i<partners.length;i++){
        const a=partners[i],[x,y,z,yaw]=poses[i];
        a.pos={x,y,z};
        a.yaw=yaw;
        try{present(d,a,mode);}catch(e){report(e);}
    }
}

// A short local greeting, never a chat broadcast or an automatic popup.
const sounds={cat:"mob.cat.meow",rabbit:"mob.rabbit.idle",wolf:"mob.wolf.bark",fox:"mob.fox.ambient"};
world.beforeEvents.playerInteractWithEntity.subscribe(e=>{
    if(e.itemStack)return;
    const a=stationary.find(s=>s.mob?.id===e.target.id);
    if(!a)return;
    e.cancel=true;
    const p=e.player;
    system.run(()=>{
        if(!p.isValid)return;
        if(a.kind==="resident"){
            const [role,line]=ROLES[a.skin];
            p.onScreenDisplay.setActionBar("§6"+role+" §r· "+line);
        }else p.playSound(sounds[a.kind],{volume:.45,location:a.pos});
    });
});
