import {system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";
import {wallPose} from "./wall.js";

// The original painting stays in the world, including its wall rotation.
// An activated board has one persistent display. Each row is a base-5 integer.
const actor="mzc:chalk";
const pictures=["painting_0","painting_0d","painting_0b","painting_0a","painting_0c"].map(k=>"mzc:"+k);
const styles=["黑板","左右镜像","四向窗花","井字棋","十字熄灯"];
const colors=["擦除","§f月白","§c珊瑚","§a松绿","§6麦黄"];
const active=new Map(), pending=new Map(), lastTap=new Map();
const key=(d,l)=>[d.id,l.x,l.y,l.z].join("/");
const center=b=>({x:b.x+.5,y:b.y,z:b.z+.5});
const empty=p=>!p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex);
const chime=(b,id,pitch)=>b.dimension.playSound(id,b.center(),{pitch,volume:.33});

function angles(b){
    const {turn,roll}=wallPose(b);
    const axis=["north","east","south","west"].indexOf(b.permutation.getState("minecraft:cardinal_direction"));
    return {pose:(axis*4+[0,1,2,-1][turn]+16)%16,roll};
}
function align(e,b){
    const {pose,roll}=angles(b);
    if(e.getProperty("mzc:pose")!==pose)e.setProperty("mzc:pose",pose);
    if(e.getProperty("mzc:roll")!==roll)e.setProperty("mzc:roll",roll);
}
// Project onto the ink, not the axis-aligned outline of the backing block.
// An off-centre touch supplies its own ray through the reported face position.
function cell(b,p,hit,n){
    const {pose,roll}=angles(b), yaw=pose*Math.PI/8, tilt=roll*Math.PI/8;
    const c=Math.cos(yaw),s=Math.sin(yaw),u=Math.cos(tilt),v=Math.sin(tilt);
    const eye=p.getHeadLocation();
    const x=eye.x-b.x-.5,y=eye.y-b.y-.5,z=eye.z-b.z-.5;
    const r=hit&&p.inputInfo?.lastInputModeUsed==="Touch"
        ? {x:hit.x-.5-x,y:hit.y-.5-y,z:hit.z-.5-z}:p.getViewDirection();
    const t=(-6.845/16+s*x-c*z)/(c*r.z-s*r.x);
    if(!Number.isFinite(t)||t<=0)return;
    const h=(c*(x+t*r.x)+s*(z+t*r.z))*16;
    const w=(y+t*r.y)*16;
    const px=h*u-w*v, py=-h*v-w*u;
    if(Math.max(Math.abs(px),Math.abs(py))>8.15)return;
    if(Math.max(Math.abs(px),Math.abs(py))>=6)return {rim:true};
    return {x:Math.floor((px+6)*n/12),y:Math.floor((py+6)*n/12)};
}

const lines=[[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
function winner(grid){
    for(const [a,b,c] of lines)if(grid[a]&&grid[a]===grid[b]&&grid[b]===grid[c])return grid[a];
    return grid.includes(0)?0:3;
}
function thirdSquare(grid,mark){
    for(const line of lines){
        if(line.filter(i=>grid[i]===mark).length!==2)continue;
        const free=line.find(i=>!grid[i]);
        if(free!==undefined)return free;
    }
}
function cat(grid){
    const win=thirdSquare(grid,2);
    if(win!==undefined)return win;
    // Sometimes miss a block. Exclude it from the other choices so the
    // chance of a lapse stays the same even with only two squares left.
    const block=thirdSquare(grid,1);
    const spots=[];
    for(let i=0;i<9;i++)if(!grid[i]&&i!==block)spots.push(i);
    if(block!==undefined&&(!spots.length||Math.random()<.7))return block;
    return spots[Math.floor(Math.random()*spots.length)];
}
function move(grid,index){
    if(grid[index])return "§7这里有棋子了，换个空格";
    grid[index]=1;
    if(!winner(grid))grid[cat(grid)]=2;
    const result=winner(grid);
    return result?"§6"+["","你赢了！","猫咪赢了","平局"][result]+" §f· 再点开新局":
        "§c× 你 §a○ 画中猫 §f· 轮到你了";
}
function flip(grid,index){
    for(let i=0;i<9;i++){
        const dist=Math.abs(i%3-index%3)+Math.abs(Math.floor(i/3)-Math.floor(index/3));
        if(dist<=1)grid[i]=grid[i]?0:3;
    }
}
// Each initial configuration is made by applying legal moves to an unlit board.
const puzzles=[[4],[0,8],[1,5,6],[0,2,6,8],[0,3,4,5,8],[0,1,2,3,5,7]];
function setup(grid,level){
    grid.fill(0);
    for(const i of puzzles[level])flip(grid,i);
    return "§6熄灯 "+(level+1)+"/6 §f· 点一格切换自己和上下左右";
}
function draw(grid,style,index,erase){
    const x=index%6,y=Math.floor(index/6);
    const color=erase?0:(grid[index]+1)%5;
    for(const j of style===2?[y,5-y]:[y]){
        grid[j*6+x]=color;
        if(style)grid[j*6+5-x]=color;
    }
    return "§e"+styles[style]+" §f· "+colors[color]+" §7· 再点换色，潜行擦除，潜行点框收起";
}
function rows(grid,n){
    return Array.from({length:n},(_,y)=>grid.slice(y*n,(y+1)*n).reduceRight((sum,c)=>sum*5+c,0));
}
function pixels(values,n){
    return Array.from({length:n*n},(_,i)=>Math.floor(values[Math.floor(i/n)]/5**(i%n))%5);
}

function play(b,p,style,target,sneak){
    const d=b.dimension, loc=b.location;
    const n=style<3?6:3;
    const saved="mzc:sketch_"+style;
    let e=d.getEntities({type:actor,location:center(b),maxDistance:.2})[0];
    if(e&&e.getProperty("mzc:style")!==style){e.remove();e=undefined;}
    let grid=Array(n*n).fill(0), level=0, text;
    if(e){
        if(sneak&&(style>=3||target?.rim)){
            e.remove();
            chime(b,"random.wood_click",.82);
            return feedback(p,style<3?"§7已收起 · 潜行点原画恢复自己的画作":"§7已收起棋盘");
        }
        if(!target||target.rim)return feedback(p,"§7请点框内格子 · 潜行点边框收起");
        grid=pixels(Array.from({length:n},(_,i)=>e.getProperty("mzc:row"+i)),n);
        level=e.getProperty("mzc:level");
        const index=target.y*n+target.x;
        if(style<3){
            text=draw(grid,style,index,sneak);
            p.setDynamicProperty(saved,grid.join(""));
        }else if(style===3){
            if(winner(grid)){
                grid.fill(0);
                text="§6新一局 §f· 你先下，先连三格就赢";
            }else text=move(grid,index);
        }else if(grid.some(Boolean)){
            flip(grid,index);
            text=grid.some(Boolean)?"§6第 "+(level+1)+" 关 §f· 还亮着 "+grid.filter(Boolean).length+" 格":
                level===5?"§6六关全通！ §f再点从头挑战":"§6灯全熄了！ §f再点下一关";
        }else{
            level=(level+1)%puzzles.length;
            text=setup(grid,level);
        }
    }else{
        if(style<3){
            if(sneak){
                const prev=p.getDynamicProperty(saved);
                if(typeof prev!=="string"||!/^[0-4]{36}$/.test(prev))return feedback(p,"§7还没有画作 · 空手点一下开始画");
                grid=prev.split("").map(Number);
                text="§a已恢复「"+styles[style]+"」上次的画作";
            }else text="§6"+styles[style]+" §f· 点格上色，再点换色，潜行擦除，潜行点框收起";
        }else if(sneak)return;
        else if(style===3)text="§c× 你先下 §a○ 猫咪应战 §f· 连三格获胜，潜行退出";
        else text=setup(grid,0);
        e=d.spawnEntity(actor,center(b),{initialRotation:0});
        e.setProperty("mzc:style",style);
    }
    align(e,b);
    e.setProperty("mzc:level",level);
    rows(grid,n).forEach((value,i)=>e.setProperty("mzc:row"+i,value));
    active.set(e.id,{d,loc,e});
    chime(b,style<3?"brush.generic":style===3?"random.wood_click":"note.bit",sneak ? .86 : 1.22);
    feedback(p,text);
}

function interact(ev){
    if(ev.cancel||ev.itemStack)return;
    const b=ev.block, p=ev.player, style=pictures.indexOf(b.typeId);
    if(style<0||!p)return;
    ev.cancel=true;
    const d=b.dimension,loc=b.location,k=key(d,loc),tick=system.currentTick;
    const prev=lastTap.get(p.id);
    if(ev.isFirstEvent===false||pending.has(k)||(prev?.key===k&&tick-prev.tick<3))return;
    lastTap.set(p.id,{key:k,tick});
    // Sample the ray on the input tick. Looking at the next square in the
    // deferred write must not move a brush stroke to a different square.
    const target=cell(b,p,ev.faceLocation,style<3?6:3), sneak=p.isSneaking;
    const task={};
    pending.set(k,task);
    system.run(()=>{
        if(pending.get(k)!==task)return;
        pending.delete(k);
        try{
            const a=d.isChunkLoaded(loc)&&d.getBlock(loc);
            if(a?.typeId!==pictures[style]||!p.isValid||p.dimension.id!==d.id||!empty(p)||
                !["creative","survival"].includes(String(p.getGameMode()).toLowerCase()))return;
            if((p.location.x-a.x-.5)**2+(p.location.y-a.y-.5)**2+(p.location.z-a.z-.5)**2>64)return;
            play(a,p,style,target,sneak);
        }catch{
            if(p.isValid)feedback(p,"§7画板暂时没能打开，请走近重试");
        }
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(interact);
world.afterEvents.playerLeave.subscribe(({playerId})=>lastTap.delete(playerId));

function track({entity:e}){
    if(e.isValid&&e.typeId===actor){
        const {x,y,z}=e.location;
        active.set(e.id,{d:e.dimension,loc:{x:Math.floor(x),y:Math.round(y),z:Math.floor(z)},e});
    }
}
world.afterEvents.entityLoad.subscribe(track);
world.afterEvents.entitySpawn.subscribe(track);
world.afterEvents.entityRemove.subscribe(({removedEntityId:id})=>active.delete(id));
// Wall roll can change without a block state change. Follow the wall display
// and retire detached boards even after command replacement or chunk reload.
let cursor;
system.runInterval(()=>{
    if(!active.size)return;
    cursor??=active.entries();
    for(let i=0;i<32;i++){
        const next=cursor.next();
        if(next.done){cursor=undefined;break;}
        const [id,{d,loc,e}]=next.value;
        if(!e.isValid){active.delete(id);continue;}
        try{
            if(!d.isChunkLoaded(loc))continue;
            const b=d.getBlock(loc);
            if(!b)continue;
            if(b.typeId!==pictures[e.getProperty("mzc:style")])e.remove();
            else align(e,b);
        }catch{if(!e.isValid)active.delete(id);}
    }
},3);
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    function clear({block:b}){
        pending.delete(key(b.dimension,b.location));
        for(const e of b.dimension.getEntities({type:actor,location:center(b),maxDistance:.2}))e.remove();
    }
    r.registerCustomComponent(actor,{
        onBreak:clear,onPlace:clear,
        onPlayerInteract({block,player,faceLocation}){
            if(player&&empty(player))interact({block,player,faceLocation});
        }
    });
});
