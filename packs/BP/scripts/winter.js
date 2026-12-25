import {surfacePoint} from "./surface.js";
import {MolangVariableMap, system, world} from "@minecraft/server";
import {feedback} from "./feedback.js";
import {wallPose} from "./wall.js";

const garlands = {
    spruce_leaves_2:  ["金铃",3,"note.bell", [0,4,7,12,9,7]],
    spruce_leaves_2a: ["红果",4,"note.harp", [7,9,12,9,4,7]],
    spruce_leaves_2b: ["冰晶",2,"note.chime",[12,11,7,4,2,0]]
};
const captions = {
    snow_block_1:"红围巾扔来一颗雪球！", snow_block_1a:"绿围巾的雪球二连发！",
    spruce_sapling_0:"一盏、两盏……树顶的星星也亮了", spruce_sapling_1:"水晶球里的小屋正等你回家",
    spruce_leaves_3:"蝴蝶结下藏着一份礼物", spruce_leaves_3a:"一群萤火虫从松针间飞了出来",
    snowball_0:"窗前落了一阵小雪", candy_cane:"红白糖果转起圈来", candy_cane_0:"薄荷糖喷泉",
    cookie_2:"姜饼人的踢踏舞", cookie_3:"嘶……噗！炸出了一蓬姜饼屑"
};
const gifts=["小金铃","红灯笼","小狐狸","绿绒球","糖心","星星"];
const wishes=["铃声报喜，远客将至","灯火常明，归途有光","踏雪寻梅，偶遇小狐",
    "春芽早发，新绿满园","心有所念，终有回音","星光引路，旅途顺风"];
const props = new Set([...Object.keys(garlands),...Object.keys(captions),"bamboo_0","painting_decor_90"]);
const running = new Map();
const isSnowman = id=>id==="mzc:snow_block_1"||id==="mzc:snow_block_1a";
function base(b,permutation=b.permutation) {
    const {x,y,z}=b.location;
    return {x,y:y-(permutation.getState("minecraft:multi_block_part")||0),z};
}
const keyOf=(d,pos)=>[d.id,pos.x,pos.y,pos.z].join("/");

function effects(b) {
    // Clockwise in the viewer's plane about the mounting centre, then yaw.
    const {turn,roll}=wallPose(b);
    const axis=["north","east","south","west"].indexOf(b.permutation.getState("minecraft:cardinal_direction"));
    const yaw=(axis*4+[0,1,2,-1][turn])*Math.PI/8;
    const c=Math.cos(yaw), s=Math.sin(yaw), u=Math.cos(roll*Math.PI/8), v=Math.sin(roll*Math.PI/8);
    const point=(x,y,z)=>{
        if(b.permutation.getState("mzc:surface")>0)return surfacePoint(b,x,y+2,z);
        const h=x*u+(y-8)*v;
        return {x:b.x+.5+(h*c-z*s)/16,y:b.y+.5+((y-8)*u-x*v)/16,z:b.z+.5+(h*s+z*c)/16};
    };
    function emit(name,pos,params={}) {
        const vars=new MolangVariableMap();
        for(const [k,value] of Object.entries(params))vars.setFloat("variable."+k,value);
        b.dimension.spawnParticle("mzc:winter_"+name,pos,vars);
    }
    function burst(pos,col,n) {
        for(let j=0;j<n;j++){
            const angle=j*2*Math.PI/n;
            emit("burst",pos,{col,vx:Math.cos(angle)*.89,vz:Math.sin(angle)*.89,vy:1.3+(j%3)*.55});
        }
    }
    function sound(name,pitch,volume=.33) {
        b.dimension.playSound(name,b.center(),{pitch,volume});
    }
    return {point,emit,burst,sound};
}

// A cosmetic half-second arc stops short of the player. The endpoints are
// sampled at launch so a player can sidestep the puff of snow.
function snowball(b,p,shot,i,{point,emit,burst,sound}) {
    const target=p.getHeadLocation();
    if(i%2===0) {
        const dx=target.x-b.x-.5, dz=target.z-b.z-.5;
        const distance=Math.max(.01,Math.hypot(dx,dz));
        const from=point(0,18,0), side=i===0?1:-1;
        from.x+=(dx*.61+side*dz*.26)/distance;
        from.z+=(dz*.61-side*dx*.26)/distance;
        const travel=Math.max(.75,distance-.94);
        const to={x:b.x+.5+dx*travel/distance,y:target.y-.3,z:b.z+.5+dz*travel/distance};
        shot.hit=to;
        emit("ball",from,{vx:2*(to.x-from.x),vy:2*(to.y-from.y)+2,vz:2*(to.z-from.z)});
        sound("mob.snowgolem.shoot",i===0?1.12:1.39);
    } else {
        burst(shot.hit,2,9);
        sound("hit.snow",1.28);
    }
}

function play(b,p,kind,show,i) {
    const fx=effects(b), {point,emit,burst,sound}=fx;
    const tune=garlands[kind], pick=show.pick;
    if(!i){
        const message=tune?tune[0]+"小调":kind==="bamboo_0"?"新年签 · "+wishes[pick]:
            kind==="painting_decor_90"?"圣诞袜里藏着"+gifts[pick]+"！":captions[kind];
        feedback(p,"§e❄ §f"+message);
    }
    const note=.77*2**([0,4,7,9,7,12][i]/12);
    if(isSnowman(b.typeId)){
        snowball(b,p,show,i,fx);
    }else if(tune){
        emit("light",point(-6+i*2.4,[14,12,11,11,12,14][i],1),{col:tune[1]});
        sound(tune[2],.83*2**(tune[3][i]/12));
    }else if(kind==="spruce_sapling_1"||kind==="snowball_0"){
        const tree=kind==="spruce_sapling_1";
        if(tree&&!i)emit("globe",point(0,23,0));
        for(const side of [-1,1])emit("snow",point(side*(tree?8:3+Math.sin(i)*3),tree?24:16,1),
            {vx:side*.16,vz:.06});
        if(i%2===0)sound("note.chime",note);
    }else if(kind==="spruce_sapling_0"||kind==="spruce_leaves_3a"){
        const tree=kind==="spruce_sapling_0", a=i*2.4, radius=tree?6-i:6;
        if(tree&&i===5)emit("gift",point(0,18,0),{col:5});
        else for(const side of [-1,1]){
            emit("light",point(side*Math.cos(a)*radius,(tree?6:8)+i*2,side*Math.sin(a)*radius),
                {col:tree?3+(i+(side+1)/2)%3:3});
        }
        sound(tree?"note.bell":"note.flute",note,.24);
    }else if(kind==="bamboo_0"||kind==="painting_decor_90"||kind==="spruce_leaves_3"){
        const bamboo=kind==="bamboo_0", box=kind==="spruce_leaves_3";
        const start=bamboo?point(0,20,9):box?point(0,10,0):point(0,11,0);
        if(!i)emit("gift",start,{col:box?6:pick});
        if(i===2)burst(start,3,7);
        if(box&&i===4)emit("gift",point(0,18,0),{col:pick});
        if(i%2===0)sound(bamboo?"note.xylophone":"note.bell",note);
    }else if(kind==="cookie_2"){
        if(!i)emit("dance",point(0,9,5));
        sound(i%2?"note.xylophone":"note.hat",note);
        emit("light",point(i%2?5:-5,4,5),{col:3});
    }else if(kind==="cookie_3"){
        const origin=point(0,8,0);
        if(!i)sound("mob.creeper.fuse",1.95,.15);
        if(i<4)emit("light",point(0,6+i*2,0),{col:i%2?4:3});
        if(i===4){
            sound("random.pop",.89);
            burst(origin,7,13);
        }
    }else if(kind==="candy_cane"){
        for(const side of [-1,1])emit("light",point(side*6*Math.cos(i),3+i*2,side*4*Math.sin(i)),
            {col:side>0?4:2});
        sound("note.pling",note,.24);
    }else {
        if(i%2===0){
            burst(point(0,9,0),6,5);
            sound("random.pop",note);
        }
    }
}

function interact(e) {
    if(e.cancel||e.itemStack||e.player.isSneaking)return;
    const b=e.block, id=b.typeId, kind=id.slice(4);
    if(!id.startsWith("mzc:")||!props.has(kind))return;
    e.cancel=true;
    const p=e.player,d=b.dimension,pos=base(b),key=keyOf(d,pos);
    if(e.isFirstEvent===false||running.has(key))return;
    const show={owner:p.id,pick:Math.floor(Math.random()*gifts.length)};
    running.set(key,show);
    const times=isSnowman(id)?(kind==="snow_block_1"?[0,10]:[0,10,12,22]):[0,4,8,12,16,20];
    function beat(i){
        if(running.get(key)!==show)return;
        try{
            if(i===times.length||!p.isValid||p.dimension.id!==d.id||!d.isChunkLoaded(pos))
                return running.delete(key);
            const a=d.getBlock(pos);
            if(a?.typeId!==id||!["creative","survival"].includes(String(p.getGameMode()).toLowerCase())||
                (p.location.x-a.x-.5)**2+(p.location.y-a.y-.5)**2+(p.location.z-a.z-.5)**2>64)
                return running.delete(key);
            play(a,p,kind,show,i);
            system.runTimeout(()=>beat(i+1),(times[i+1]??(kind==="cookie_2"||kind==="spruce_sapling_1"?40:28))-times[i]);
        }catch{
            running.delete(key);
        }
    }
    system.run(()=>beat(0));
}
world.beforeEvents.playerInteractWithBlock.subscribe(interact);
world.afterEvents.playerLeave.subscribe(({playerId})=>{
    for(const [k,show] of running)if(show.owner===playerId)running.delete(k);
});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    const clear=({block,brokenBlockPermutation})=>
        running.delete(keyOf(block.dimension,base(block,brokenBlockPermutation)));
    r.registerCustomComponent("mzc:winter",{
        onPlace:clear,onBreak:clear,
        onPlayerInteract({block,player}){
            if(player&&!player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({block,player});
        }
    });
});
