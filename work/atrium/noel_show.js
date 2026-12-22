// One physical stage for all spectators. No background loop, and no sound
// on entering the hall. Only a play sign or the local play button starts it.
import {world, system, BlockPermutation, MolangVariableMap} from "@minecraft/server";
import {SCORE} from "./scoreboard.js";
import {dance} from "./life.js";

const dirty="seasons:curtain_pending";
const locations=SCORE.cells.map(([x,y,z])=>({x,y,z}));
// Give each guest a separate, non-spatial performance on the record channel.
// The district music player may be paused or fading when a sign is clicked.
const track="seasons:ballroom";
const audible=new Map();
let job, timer, materials;
const secondsPerTick=.05;
const note=(p,s)=>p.onScreenDisplay.setActionBar("§6圣诞舞会 §r· "+s);
const gain=p=>Number(p.getDynamicProperty("seasons:volume")??55)/100;
export function inHall({x,y,z}){
    return x>=-22&&x<23&&z>=-188&&z< -142&&y>=62&&y<100;
}
export function onStage({x,y,z}){
    return x>=-16&&x<=16&&z>=-186&&z<=-173&&y>=69&&y<=87;
}
const inside=p=>p.dimension.id==="minecraft:overworld"&&inHall(p.location);
const audience=()=>world.getAllPlayers().filter(inside);
export const phase=()=>job?.phase??-1;
export const playedFrames=()=>job?.index??0;
const restoring=3;

function write(index,kind){
    const b=job.d.getBlock(locations[index]);
    if(!b)return false;
    if(b.typeId!==SCORE.blocks[kind])b.setPermutation(materials[kind]);
    return true;
}
// The ballroom itself stays walkable throughout. Only move a spectator
// who flew behind the rail into an area that is about to be rebuilt.
function clearSet(viewers){
    for(const p of viewers){
        const {x,y,z}=p.location;
        if(x< -16.3||x>17.3||z< -186.3||z> -171.7||y<67||y>88)continue;
        p.teleport({x:.5,y:71,z:-169.5},{facingLocation:{x:.5,y:76,z:-179}});
        note(p,"布景正在移动，已回到舞池。");
    }
}
function startJob(phase){
    if(!materials)materials=SCORE.blocks.map(k=>BlockPermutation.resolve(k));
    job={d:world.getDimension("overworld"),phase,index:0,started:system.currentTick};
    world.setDynamicProperty(dirty,true);
    timer=system.runInterval(advance,1);
}
function finish(){
    system.clearRun(timer);
    timer=undefined;
    job=undefined;
    audible.clear();
    world.setDynamicProperty(dirty,undefined);
}
function silence(){
    dance();
    for(const id of audible.keys())stopTrack(id);
}
function stopTrack(id){
    const sound=audible.get(id);
    if(!sound)return;
    audible.delete(id);
    try{sound.stop();}catch(e){console.warn("[Snow theatre] stop: "+String(e));}
}
function syncTrack(p,retry=true){
    if(!job||job.phase!==1||!p.isValid||!inside(p))return;
    const id=p.id;
    try{
        const volume=gain(p);
        if(volume<=0){stopTrack(id);return;}
        const current=audible.get(id);
        if(current){current.setVolume(volume);return;}
        const seconds=Math.max(0,(Date.now()-job.wall)/1000);
        if(seconds>=SCORE.durations[1]*secondsPerTick)return;
        const sound=p.playSound(track,{volume});
        if(!sound)throw Error("No sound instance");
        audible.set(id,sound);
        if(seconds>.1)sound.seekTo(seconds);
    }catch(e){
        stopTrack(id);
        // One guest's audio failure must not interrupt the rest of the room.
        if(retry){
            const show=job;
            system.runTimeout(()=>{
                if(job===show&&!audible.has(id))syncTrack(p,false);
            },4);
        }else{
            console.warn("[Snow theatre] playback: "+String(e));
            if(p.isValid)note(p,"舞曲未启动，请用指南针打开音乐音量重试。");
        }
    }
}
function reset(){
    silence();
    job.phase=restoring;
    job.index=0;
}
function beginSong(){
    job.wall=Date.now();
    dance(0);
    for(const p of audience()){
        if(gain(p)<=0){note(p,"舞曲已静音 · 用指南针调高音乐音量即可加入");continue;}
        syncTrack(p);
        note(p,"§fAll I Want for Christmas Is You §7· 走进舞池吧！");
    }
}
function flakes(viewers,elapsed){
    if(elapsed%6!==0)return;
    const v=new MolangVariableMap();
    v.setFloat("variable.vx",.036);
    v.setFloat("variable.vz",.022);
    const loc={x:Math.random()*22-10.5,y:79+Math.random(),z:-175+Math.random()*15};
    for(const p of viewers){
        if(p.getDynamicProperty("seasons:snow")===false)continue;
        try{p.spawnParticle("mzc:winter_snow",loc,v);}catch{}
    }
}
function advance(){
    if(!job)return;
    try{
        const viewers=audience();
        if(!viewers.length&&job.phase!==restoring)reset();
        if(job.phase===restoring){
            // If chunks have unloaded, retain the marker and repair when a
            // spectator returns. A saved half-open curtain never autoplays.
            if(!viewers.length){
                system.clearRun(timer);job=undefined;timer=undefined;
                return;
            }
            clearSet(viewers);
            const limit=Math.min(job.index+80,locations.length);
            while(job.index<limit){
                if(!write(job.index,SCORE.base[job.index]))return;
                job.index++;
            }
            if(job.index===locations.length)finish();
            return;
        }
        let elapsed=system.currentTick-job.started;
        if(job.phase===1){
            // Audio advances in real seconds even on a server running below 20 TPS.
            elapsed=Math.max(elapsed,Math.floor((Date.now()-job.wall)/(secondsPerTick*1000)));
            dance(elapsed);
            flakes(viewers,elapsed);
        }
        const frames=SCORE.runs[job.phase];
        if(job.index<frames.length&&frames[job.index][0]<=elapsed)clearSet(viewers);
        let budget=160;
        while(job.index<frames.length&&frames[job.index][0]<=elapsed&&budget>0){
            const changes=frames[job.index][1];
            for(let j=0;j<changes.length;j+=2){
                if(!write(changes[j],changes[j+1])){reset();return;}
            }
            budget-=changes.length/2;
            job.index++;
        }
        if(elapsed<SCORE.durations[job.phase]||job.index<frames.length)return;
        if(job.phase===2){
            finish();
            for(const p of viewers)note(p,"§f圣诞快乐！点播放牌可以再看一场。");
            return;
        }
        job.phase++;job.index=0;job.started=system.currentTick;
        silence();
    }catch(e){
        if(job?.phase===restoring){
            system.clearRun(timer);job=undefined;timer=undefined;
        }else if(job)reset();
        console.warn("[Snow theatre] "+String(e));
    }
}
export function enterHall(p){
    p.stopMusic();
    if(!job&&world.getDynamicProperty(dirty))startJob(restoring);
    if(job?.phase===1&&!audible.has(p.id))syncTrack(p);
    note(p,job?"舞会进行中 · 欢迎加入，谢幕后可重新点播":"点入口播放牌或用指南针开场 · 可自由走进舞池");
}
export function leaveHall(p){
    stopTrack(p.id);
}
export function theatreGain(p){
    syncTrack(p);
}
export function perform(p,stop=false){
    if(!p.isValid||!inside(p))return;
    if(job||world.getDynamicProperty(dirty)){
        if(!job)startJob(restoring);
        if(stop&&job.phase!==restoring){reset();note(p,"已停演，正在复位。");}
        else note(p,job.phase===restoring?"正在准备舞台…":"正在演出，空手潜行点播放牌可停演。");
        return;
    }
    if(stop){note(p,"站起后点播放牌开始。");return;}
    if(audience().some(v=>onStage(v.location))){note(p,"请先离开舞台布景区。");return;}
    startJob(1);
    beginSong();
}
