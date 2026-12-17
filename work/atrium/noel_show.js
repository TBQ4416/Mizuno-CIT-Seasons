// One physical stage for all spectators. No background loop, and no sound
// on entering the hall. Only a play sign or the local play button starts it.
import {world, system, BlockPermutation, MolangVariableMap} from "@minecraft/server";
import {SCORE} from "./scoreboard.js";
import {dance} from "./life.js";

const dirty="seasons:curtain_pending";
const locations=SCORE.cells.map(([x,y,z])=>({x,y,z}));
const audible=new Set();
let job, timer, materials;
const secondsPerTick=.05;
const note=(p,s)=>p.onScreenDisplay.setActionBar("§6雪幕剧场 §r· "+s);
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
const restoring=3;

function write(index,kind){
    const b=job.d.getBlock(locations[index]);
    if(!b)return false;
    if(b.typeId!==SCORE.blocks[kind])b.setPermutation(materials[kind]);
    return true;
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
    for(const p of audience())if(audible.has(p.id))p.stopMusic();
    audible.clear();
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
        if(gain(p)<=0){note(p,"已静音 · 仍可观看演出");continue;}
        p.stopMusic();
        p.playMusic("seasons.music.recital",{volume:gain(p),loop:false,fade:0});
        audible.add(p.id);
        note(p,"§fAll I Want for Christmas Is You §7· 冬夜器乐版");
    }
}
function flakes(viewers,elapsed){
    if(elapsed%6!==0)return;
    const v=new MolangVariableMap();
    v.setFloat("variable.vx",.036);
    v.setFloat("variable.vz",.022);
    const loc={x:Math.random()*23-11,y:81.5+Math.random(),z:-175+Math.random()*2};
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
        if(job.phase===1)beginSong();
        else silence();
    }catch(e){
        if(job?.phase===restoring){
            system.clearRun(timer);job=undefined;timer=undefined;
        }else if(job)reset();
        console.warn("[Snow theatre] "+String(e));
    }
}
export function enterHall(p){
    audible.delete(p.id);
    p.stopMusic();
    if(!job&&world.getDynamicProperty(dirty))startJob(restoring);
    note(p,job?"演出进行中 · 谢幕后可重新点播":"点座位前的播放牌或用指南针开演 · 约四分钟");
}
export function leaveHall(p){
    if(audible.delete(p.id))p.stopMusic();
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
    startJob(0);
    for(const q of audience())note(q,"§f请入座，演出即将开始。");
}
