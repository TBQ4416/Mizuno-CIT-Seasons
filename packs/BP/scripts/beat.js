import {system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";

// A tap records pitch AND elapsed ticks. Each player keeps a separate take per
// instrument, so a gallery shelf change never turns someone else's music into a draft.
const voices=new Map([
    ["sugar_1",      ["木琴","xylophone",[0,4,7]]],
    ["sugar_1a",     ["风铃","chime",[0,7,12]]],
    ["sugar_1b",     ["吉他","guitar",[0,3,7]]],
    ["sugar_3",      ["架子鼓",["bd","snare","hat"],[3,5,7]]],
    ["sugar_5",      ["长笛","flute",[2,7,9]]],
    ["sugar_5a",     ["竖琴","harp",[0,4,9]]],
    ["bucket_0",     ["钢片琴","iron_xylophone",[0,5,12]]],
    ["milk_bucket_2",["钟琴","bell",[4,7,12]]]
]);
const limit=12, idle=100;
const active=new Map(),taps=new Map();
const address=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
const usable=(p,b)=>p.isValid && p.dimension.id===b.dimension.id &&
    (p.location.x-b.x-.5)**2+(p.location.y-b.y-.5)**2+(p.location.z-b.z-.5)**2<64 &&
    ["creative","survival"].includes(String(p.getGameMode()).toLowerCase());

// Signed horizontal distance from the aim ray to the centre. The three keys
// stay in the player's left-to-right order even when the jars are rotated.
function lane(p,b,hit){
    const eye=p.getHeadLocation(),x=eye.x-b.x-.5,z=eye.z-b.z-.5;
    const ray=hit && p.inputInfo?.lastInputModeUsed==="Touch"
        ? {x:hit.x-.5-x,z:hit.z-.5-z} : p.getViewDirection();
    const length=Math.hypot(ray.x,ray.z);
    let u=0;
    if(length>.001 && Math.hypot(x,z)>.15)u=(ray.x*z-ray.z*x)/length;
    else if(hit){
        const yaw=p.getRotation().y*Math.PI/180;
        u=-(hit.x-.5)*Math.cos(yaw)-(hit.z-.5)*Math.sin(yaw);
    }
    return u<-.1?0:u>.1?2:1;
}

function sound(b,voice,i){
    const [,instrument,tones]=voice;
    const name=typeof instrument==="string"?instrument:instrument[i];
    b.dimension.playSound("note."+name,b.center(),{volume:.42,pitch:.79*2**(tones[i]/12)});
}
function score(notes,index){
    return notes.map(([key],i)=>(i===index?"§e":"§7")+"左中右"[key]).join("");
}
function read(p,prop){
    const raw=p.getDynamicProperty(prop);
    if(typeof raw!=="string"||raw.length>128)return;
    try{
        const notes=JSON.parse(raw);
        if(Array.isArray(notes)&&notes.length>=2&&notes.length<=limit&&notes.every((note,i)=>
            Array.isArray(note)&&note.length===2&&[0,1,2].includes(note[0])&&
            Number.isInteger(note[1])&&(i===0?note[1]===0:note[1]>=2&&note[1]<idle)))return notes;
    }catch{}
}

function playback(p,b,key,voice,notes,saved){
    const d=b.dimension,loc=b.location,id=b.typeId;
    const run={key,playing:true};
    active.set(p.id,run);
    function play(i){
        if(active.get(p.id)!==run)return;
        try{
            const a=d.isChunkLoaded(loc)&&d.getBlock(loc);
            if(a?.typeId!==id||!usable(p,a))return active.delete(p.id);
            sound(a,voice,notes[i][0]);
            const end=i===notes.length-1;
            const prefix=i===0&&saved?"已保存 · ":"";
            feedback(p,"§b"+prefix+voice[0]+(end?"播完 ":"回放 ")+score(notes,i)+
                (end?" §7· 潜行点重听":" §7· 潜行点停止"));
            if(end)active.delete(p.id);
            else system.runTimeout(()=>play(i+1),notes[i+1][1]);
        }catch{active.delete(p.id);}
    }
    play(0);
}

function perform(p,b,key,kind,note,sneak,now){
    const voice=voices.get(kind),prop="mzc:beat_"+kind;
    let draft=active.get(p.id);
    if(draft?.playing){
        if(sneak){
            active.delete(p.id);
            feedback(p,"§7已停止回放 · 潜行点重听");
        }
        return;
    }
    if(draft&&now-draft.last>=idle)draft=undefined;
    if(sneak){
        // A stray hit followed by a request to replay never replaces a take.
        const save=draft?.notes.length>=2;
        const notes=save?draft.notes:read(p,prop);
        if(!notes)return feedback(p,"§7先空手敲 2 至 12 下，再潜行点保存回放");
        if(save)p.setDynamicProperty(prop,JSON.stringify(notes));
        return playback(p,b,key,voice,notes,save);
    }
    if(!draft){
        draft={key,notes:[]};
        active.set(p.id,draft);
    }
    const notes=draft.notes;
    if(notes.length===limit)return feedback(p,"§6录音已满 §f· 潜行点保存回放，停敲 5 秒放弃");
    notes.push([note,notes.length?now-draft.last:0]);
    draft.last=now;
    sound(b,voice,note);
    const hint=notes.length===1?"再敲一下 · 潜行点保存回放":"潜行点保存回放 · 停敲 5 秒放弃";
    feedback(p,"§6"+voice[0]+"录音 "+notes.length+"/12 "+score(notes,notes.length-1)+" §f"+hint);
    system.runTimeout(()=>{
        if(active.get(p.id)===draft&&draft.last===now)active.delete(p.id);
    },idle);
}

function interact(e){
    const b=e.block,p=e.player;
    if(!p)return;
    const id=b.typeId,key=address(b),kind=id.slice(4),now=system.currentTick;
    const current=active.get(p.id);
    if(current&&e.isFirstEvent!==false&&(current.key!==key||e.itemStack))active.delete(p.id);
    if(e.cancel||e.itemStack||!id.startsWith("mzc:")||!voices.has(kind))return;
    e.cancel=true;
    const prev=taps.get(p.id);
    if(e.isFirstEvent===false||(prev?.key===key&&now-prev.tick<2))return;
    const ticket={key,tick:now};
    taps.set(p.id,ticket);
    const d=b.dimension,loc=b.location,sneak=p.isSneaking;
    const note=sneak?0:lane(p,b,e.faceLocation);
    system.run(()=>{
        if(taps.get(p.id)!==ticket||!p.isValid||!d.isChunkLoaded(loc))return;
        const a=d.getBlock(loc);
        if(a?.typeId===id&&usable(p,a))perform(p,a,key,kind,note,sneak,now);
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(interact);
world.afterEvents.playerLeave.subscribe(({playerId})=>{
    active.delete(playerId);
    taps.delete(playerId);
});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    function clear({block}){
        const key=address(block);
        for(const [id,run] of active)if(run.key===key)active.delete(id);
        for(const [id,tap] of taps)if(tap.key===key)taps.delete(id);
    }
    r.registerCustomComponent("mzc:beat",{
        onBreak:clear,onPlace:clear,
        onPlayerInteract({block,player,faceLocation}){
            if(player&&!player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({block,player,faceLocation});
        }
    });
});
