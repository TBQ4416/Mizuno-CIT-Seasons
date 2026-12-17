import {MolangVariableMap, system, world} from "@minecraft/server";
import {feedback} from "./feedback.js";
import {wallPose} from "./wall.js";

const vane="mzc:egg_3", bat="mzc:painting_decor_91", board="mzc:oak_sign_2";
const shops=/^mzc:(?:oak|spruce|birch|jungle|acacia|dark_oak)_sign_[a-z]+(?:_[a-z]+)*$/;
const sign=id=>id===board||shops.test(id);
const running=new Map();
const anchor=(b,p=b.permutation)=>({x:b.x,y:b.y-(p.getState("minecraft:multi_block_part")||0),z:b.z});
const keyOf=(d,l)=>"mzc:shop:"+d.id+":"+l.x+","+l.y+","+l.z;
const weatherKey="mzc:shop_last_weather";
const skies={Clear:0,Rain:1,Thunder:2};

// Some stable builds expose only the change event. Persist its last report,
// and show just the day/night clock until a weather reading is available.
world.afterEvents.weatherChange.subscribe(({dimension,newWeather})=>{
    if((dimension==="minecraft:overworld"||dimension==="overworld")&&skies[newWeather]!==undefined)
        world.setDynamicProperty(weatherKey,newWeather);
});
function forecast(){
    const overworld=world.getDimension("overworld");
    const weather=overworld.getWeather?.()??world.getDynamicProperty(weatherKey);
    const ticks=world.getTimeOfDay(),night=ticks>=13000&&ticks<23000;
    const hour=(Math.floor(ticks/1000)+6)%24;
    const time=String(hour).padStart(2,"0")+"∶"+String(Math.floor(ticks%1000*.06)).padStart(2,"0");
    const index=skies[weather];
    const status=["晴朗","降雨","雷雨"][index]??(night?"夜间":"白昼");
    const icon=index===undefined?4:(night&&index===0?3:index);
    return {icon,text:"§6主世界 §f"+time+"  ·  "+status};
}

function splash(b,name,at,icon,radius,tilt=0,width=1){
    const args=new MolangVariableMap();
    for(const [k,v] of Object.entries({icon,radius,tilt,width}))args.setFloat("variable."+k,v);
    b.dimension.spawnParticle("mzc:shop_"+name,at,args);
}
function sound(b,id,pitch){
    b.dimension.playSound(id,b.center(),{pitch,volume:.31});
}
function start(b,p,scene){
    if(b.typeId===vane){
        const report=forecast();
        scene.icon=report.icon;
        feedback(p,report.text);
        sound(b,"note.flute",1);
    }else if(b.typeId===bat){
        feedback(p,"§6入夜了 §f· 小蝙蝠绕了一圈");
        sound(b,"mob.bat.takeoff",1.1);
    }else{
        // Only open signs leave a record. Check the full identifier as well
        // as the address so a different replacement never inherits the state.
        const wasOpen=world.getDynamicProperty(scene.key)===b.typeId;
        const open=scene.read?wasOpen:!wasOpen;
        if(!scene.read)world.setDynamicProperty(scene.key,open?b.typeId:undefined);
        scene.icon=open?0:1;
        feedback(p,(open?"§a营业中":"§6已打烊")+(scene.read?"  §7· 空手切换":"  §7· 潜行空手查看"));
        sound(b,"note.bass",open?1.28:.91);
    }
}

// All motifs use short-lived billboards. Recompute the wall anchor on
// every beat so a rotated silhouette still receives its flock on return.
function animate(b,scene,i){
    const at=(x,y,z)=>({x:b.x+.5+x,y:b.y+y,z:b.z+.5+z});
    const {dx,dz}=scene;
    if(b.typeId===bat){
        const {turn,roll}=wallPose(b);
        const cardinal=["north","east","south","west"].indexOf(b.permutation.getState("minecraft:cardinal_direction"));
        const yaw=(4*cardinal+[0,1,2,-1][turn])*Math.PI/8;
        const tilt=roll*Math.PI/8;
        for(let j=0;j<4;j++){
            const t=(i-j)/16;
            if(t<0||t>1)continue;
            const h=Math.sin(Math.PI*t),side=j%2?1:-1;
            const reach=.14*side,turns=(1.8+j*.12)*Math.PI*t;
            const x=(1-h)*reach*Math.cos(tilt)+side*h*(.64+.20*Math.cos(turns));
            const y=.5-(1-h)*reach*Math.sin(tilt)+h*(.65+.38*Math.sin(turns+j*1.93));
            const z=-.36+h*(.66+j*.08);
            const aim=at(x*Math.cos(yaw)-z*Math.sin(yaw),y,x*Math.sin(yaw)+z*Math.cos(yaw));
            splash(b,"bat",aim,(i+j)%3,.045+.16*h,side*18*Math.sin(turns));
        }
        if(i===15)sound(b,"mob.bat.idle",1.18);
        return;
    }
    const age=i/10, swing=Math.sin(age*10)*Math.exp(-age*2.1);
    const fade=Math.min(1,(20-i)/3);
    if(b.typeId===vane){
        const side=.6+.07*swing;
        const icon=at(dx*.38+dz*side,1.84+.09*Math.sin(age*3),dz*.38-dx*side);
        splash(b,"sky",icon,scene.icon,.37*fade,20*swing);
        if(i===3||i===6)sound(b,"note.flute",i===3?1.26:1.5);
        for(let j=0;j<3;j++){
            const a=age*4.5+j*2*Math.PI/3;
            splash(b,"leaf",at(.45*Math.cos(a),.7+.45*age+.18*Math.sin(a*2),.45*Math.sin(a)),
                j,.08*fade,45*age+90*j);
        }
    }else{
        // The little hanging plaque pivots on its brass loop and settles.
        const theta=scene.read?0:Math.PI*Math.min(1,age/.4);
        const reach=.55, y=b.typeId===board ? .81 : .87;
        const origin=at(dx*reach+dz*swing*.10,y+.085*Math.sin(age*3),dz*reach-dx*swing*.10);
        const face=theta<Math.PI/2&&!scene.read?1-scene.icon:scene.icon;
        splash(b,"plaque",origin,face,.56*fade,14*swing,Math.max(.09,Math.abs(Math.cos(theta))));
        if(i===3&&!scene.read)sound(b,"note.hat",.82);
    }
}

function interact(e){
    if(e.cancel||e.itemStack)return;
    const b=e.block,id=b.typeId,p=e.player,d=b.dimension;
    if(!sign(id)&&(id!==bat&&id!==vane||p.isSneaking))return;
    e.cancel=true;
    if(e.isFirstEvent===false)return;
    const pos=anchor(b),key=keyOf(d,pos);
    const prev=running.get(key);
    if(prev&&system.currentTick-prev.tick<6)return;
    const x=p.location.x-pos.x-.5,z=p.location.z-pos.z-.5,r=Math.hypot(x,z);
    const scene={key,owner:p.id,read:p.isSneaking,tick:system.currentTick,
        dx:r>.01?x/r:0,dz:r>.01?z/r:1};
    running.set(key,scene);
    function step(i){
        if(running.get(key)!==scene)return;
        try{
            if(!p.isValid||p.dimension.id!==d.id||!d.isChunkLoaded(pos))return running.delete(key);
            const a=d.getBlock(pos),v=p.location;
            if(a?.typeId!==id||!["creative","survival"].includes(String(p.getGameMode()).toLowerCase())||
              (v.x-pos.x-.5)**2+(v.y-pos.y-.5)**2+(v.z-pos.z-.5)**2>64)return running.delete(key);
            if(!i)start(a,p,scene);
            animate(a,scene,i);
            if(i===19)running.delete(key);
            else system.runTimeout(()=>step(i+1),2);
        }catch(err){
            running.delete(key);
            if(!/unloaded|out of world/i.test(String(err)))console.warn("[Mizuno] Shop: "+err);
        }
    }
    system.run(()=>step(0));
}
world.beforeEvents.playerInteractWithBlock.subscribe(interact);
world.afterEvents.playerLeave.subscribe(({playerId})=>{
    for(const [key,scene] of running)if(scene.owner===playerId)running.delete(key);
});
function clear(b,old){
    const key=keyOf(b.dimension,anchor(b,old));
    running.delete(key);
    if(world.getDynamicProperty(key)!==undefined)world.setDynamicProperty(key,undefined);
}
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    r.registerCustomComponent("mzc:shop",{
        onPlace({block,previousBlock}){
            if(previousBlock?.type?.id!==block.typeId)clear(block);
        },
        onBreak({block,brokenBlockPermutation}){
            if(block.typeId!==brokenBlockPermutation?.type?.id)clear(block,brokenBlockPermutation);
        },
        onPlayerInteract({block,player}){
            if(player&&!player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({block,player});
        }
    });
});
