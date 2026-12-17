import {MolangVariableMap, system, world} from "@minecraft/server";

const pan="mzc:cauldron_2", scale="mzc:heavy_weighted_pressure_plate_0";
const dishes = new Map();
for (const [suffix,voice,key,height,span] of [
    ["0","note.bass",0,7,6], ["1","note.banjo",2,7,6],
    ["2","note.xylophone",4,4,8], ["2a","note.xylophone",7,4,8],
    ["3","note.chime",0,10,6], ["3a","note.chime",5,10,6],
    ["4","note.iron_xylophone",0,13,6], ["4a","note.iron_xylophone",2,13,6],
    ["4b","note.iron_xylophone",4,13,6],
    ["5","note.bell",0,4,8], ["5a","note.bell",2,4,8],
    ["5b","note.bell",5,4,8], ["5c","note.bell",7,4,8]
]) dishes.set("mzc:bowl_"+suffix,{voice,key,height,span});
const props=new Set([pan,scale,...dishes.keys(),"mzc:barrel_2","mzc:milk_bucket_4","mzc:milk_bucket_7",
    "mzc:honey_bottle_1","mzc:cauldron_5","mzc:cauldron_6"]);
const sessions=new Map(), lastTap=new Map(), times=[10,30,60,180], flights=[36,31,26];
const address=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
const close=(p,b)=>p.isValid && p.dimension.id===b.dimension.id &&
    (p.location.x-b.x-.5)**2+(p.location.y-b.y-.5)**2+(p.location.z-b.z-.5)**2<=64;
const tell=(p,text)=>p.onScreenDisplay.setActionBar(text);
const sound=(b,id,pitch=1,volume=.42)=>b.dimension.playSound(id,b.center(),{pitch,volume});
const label=s=>s<60?s+" 秒":s/60+" 分钟";
const pad=i=>String(i).padStart(2,"0");

// No inventory, persistent entity or ticking block. Each callback belongs to
// one run at one location. Replacing the block invalidates the pending run.
function start(b,p){
    const key=address(b), at=b.location, d=b.dimension, id=b.typeId;
    const run={
        owner:p.id,
        end(){if(sessions.get(key)===run)sessions.delete(key);},
        after(t,fn){
            system.runTimeout(()=>{
                if(sessions.get(key)!==run)return;
                try{
                    const a=d.getBlock(at);
                    if(a?.typeId!==id || !p.isValid || (id===pan&&!close(p,a)))return run.end();
                    fn(a);
                }catch{run.end();}
            },t);
        }
    };
    sessions.set(key,run);
    return run;
}

function yaw(b){
    const perm=b.permutation;
    const face=["north","east","south","west"].indexOf(perm.getState("minecraft:cardinal_direction"));
    return (face*4+[0,1,2,-1][perm.getState("mzc:turn")])*Math.PI/8;
}
function point(b,x,y,z){
    const r=yaw(b), c=Math.cos(r), s=Math.sin(r);
    return {x:b.x+.5-(x*c+z*s)/16, y:b.y+y/16, z:b.z+.5+(-x*s+z*c)/16};
}
function sprite(b,id,where,params){
    const v=new MolangVariableMap();
    for(const [name,value] of Object.entries(params))v.setFloat("variable."+name,value);
    b.dimension.spawnParticle("mzc:kitchen_"+id,where,v);
}

function toss(b,p,run,round){
    const duration=flights[round], cue=Math.ceil(.8*duration);
    run.launch=system.currentTick;
    run.round=round;
    run.caught=false;
    sprite(b,"egg",point(b,0,5,0),{duration:duration/20});
    sound(b,"random.fizz",1.22+round*.14,.23);
    const title="§6煎蛋 "+(round+1)+"/3  ";
    tell(p,title+"§f等蛋落下来，看到绿色再点锅");
    run.after(cue,a=>{
        if(run.caught)return;
        tell(p,title+"§a§l接！§r §f现在点锅");
        sound(a,"note.pling",1.22+round*.18);
        for(let n=0;n<6;n++){
            const r=n*Math.PI/3;
            a.dimension.spawnParticle("mzc:tea_bubble",point(a,3*Math.cos(r),5,3*Math.sin(r)));
        }
    });
    run.after(duration+6,a=>{
        if(!run.caught){
            run.end();
            sound(a,"note.bass",.68);
            tell(p,"§7慢了一点，空手再点就能重来");
        }
    });
}
function flip(b,p,sneak,run){
    if(sneak){
        run?.end();
        tell(p,"§7已退出接煎蛋");
    }else if(!run){
        toss(b,p,start(b,p),0);
    }else if(!run.caught){
        const round=run.round, duration=flights[round], elapsed=system.currentTick-run.launch;
        if(elapsed<Math.ceil(.8*duration)){
            run.end();
            sound(b,"note.bass",.9);
            tell(p,"§7早了一点，下次等绿色「接！」再点锅");
            return;
        }
        if(elapsed>=duration+6)return;
        run.caught=true;
        sound(b,"note.bell",.92*2**([0,4,7][round]/12));
        if(round===flights.length-1){
            tell(p,"§6★★★ §f三次全接住了！煎蛋出锅");
            b.dimension.spawnParticle("mzc:gift_ribbons",point(b,0,6,0));
            run.after(5,a=>sound(a,"note.bell",1.84));
            run.after(9,()=>run.end());
        }else{
            tell(p,"§a接住了！ §f准备下一次");
            run.after(duration+12-elapsed,a=>toss(a,p,run,round+1));
        }
    }
}

function timer(b,p,sneak,run){
    if(sneak){
        run?.end();
        tell(p,"§7厨房计时已取消");
        return;
    }
    const now=system.currentTick;
    if(run && now-run.since>=60){
        tell(p,"§e还剩 "+Math.max(1,Math.ceil((run.until-now)/20))+" 秒 §7· 潜行点秤取消");
        return;
    }
    const i=run ? (run.index+1)%times.length : 0, seconds=times[i];
    const clock=start(b,p);
    Object.assign(clock,{index:i,since:now,until:now+20*seconds});
    sound(b,"note.xylophone",.7+.21*i);
    tell(p,"§6计时 "+label(seconds)+" §f· 3 秒内再点换时长 · 潜行取消");
    for(let n=3;n>0;n--)clock.after((seconds-n)*20,a=>{
        sound(a,"note.hat",.9,.35);
        if(close(p,a))tell(p,"§e厨房计时  "+n);
    });
    clock.after(seconds*20,a=>{
        p.sendMessage("§6♪ §f厨房计时到，已过 "+label(seconds)+"。");
        p.playSound("note.bell",{pitch:1.3,volume:.52});
        a.dimension.spawnParticle("mzc:post_spark",point(a,0,16,0));
        clock.after(5,()=>{p.playSound("note.bell",{pitch:1.64,volume:.52});clock.end();});
    });
}

// Local left, middle and right are three pitches on any single dish.
// Save intervals, not just the pitches, and limit both phrase size and time.
function strike(b,side){
    const {voice,key,height,span}=dishes.get(b.typeId);
    sound(b,voice,.68*2**((key+[0,4,7][side+1])/12),.56);
    sprite(b,"note",point(b,-side*span*.62,height,0),{side});
}
function music(b,p,hit,sneak,run){
    if(sneak){
        if(!run){tell(p,"§e先空手敲餐具的左、中、右，再潜行回放");return;}
        if(run.playing)return;
        const phrase=run.notes;
        const song=start(b,p);
        song.notes=phrase;
        song.playing=true;
        tell(p,"§6♫ §f回放 "+phrase.length+" 音");
        let t=1;
        for(const [i,n] of phrase.entries()){
            if(i)t+=n.gap;
            song.after(t,a=>strike(a,n.side));
        }
        song.after(t+3,()=>{song.playing=false;});
        song.after(t+600,song.end);
        return;
    }
    const r=yaw(b), span=dishes.get(b.typeId).span;
    const x=hit ? 16*((hit.x-.5)*Math.cos(r)+(hit.z-.5)*Math.sin(r)) : 0;
    const side=x<-span/3?-1:x>span/3?1:0;
    const now=system.currentTick;
    const notes=run&&!run.playing&&now-run.last<=50?run.notes:[];
    const track=start(b,p);
    track.notes=notes.slice(-11);
    track.notes.push({side,gap:notes.length?now-run.last:0});
    track.last=now;
    strike(b,side);
    tell(p,"§6"+"♪".repeat(track.notes.length)+" §f· 潜行点餐具回放");
    track.after(600,track.end);
}

function scene(b,p){
    const id=b.typeId, run=start(b,p);
    if(id==="mzc:honey_bottle_1"){
        sound(b,"mob.bee.pollinate",1.2,.32);
        for(const phase of [0,180]){
            sprite(b,"bee",point(b,2+5.6*Math.cos(phase*Math.PI/180),9,-1),{phase});
        }
        run.after(39,a=>a.dimension.spawnParticle("minecraft:heart_particle",point(a,2,10,-1)));
        run.after(41,run.end);
    }else if(id==="mzc:milk_bucket_4"){
        const minutes=Math.floor(((world.getTimeOfDay()+6000)%24000)*.06);
        const h=Math.floor(minutes/60);
        tell(p,"§6茶歇  §f"+pad(h)+"∶"+pad(minutes%60)+"  §e"+(h<5||h>=19?"月下安眠茶":h<12?"晨光红茶":h<16?"午后柠檬茶":"晚霞花茶"));
        sound(b,"note.chime",h<12?1.42:.94);
        for(let i=0;i<4;i++)run.after(1+6*i,a=>a.dimension.spawnParticle("mzc:tea_steam",point(a,2,4,2)));
        run.after(24,run.end);
    }else if(id==="mzc:milk_bucket_7"){
        sound(b,"bubble.up",1.33);
        for(let i=0;i<22;i++)run.after(i+1,a=>{
            const r=i*Math.PI/10;
            a.dimension.spawnParticle("mzc:tea_steam",point(a,-6.5+2*Math.cos(r),11+i*.23,2*Math.sin(r)));
            if(i%7===0)sound(a,"note.flute",.73*2**([0,4,7,12][i/7]/12),.24);
        });
        run.after(24,run.end);
    }else if(id==="mzc:barrel_2"){
        sound(b,"cauldron.fillwater",1.16);
        for(let i=0;i<28;i++)run.after(i+1,a=>{
            a.dimension.spawnParticle("mzc:kitchen_water",point(a,0,2.5,9.5));
            if(i%4===3)a.dimension.spawnParticle("mzc:tea_bubble",point(a,0,.2,9.5));
        });
        run.after(29,a=>{sound(a,"bubble.pop",1.42);run.end();});
    }else{
        const deep=id==="mzc:cauldron_6";
        sound(b,"bucket.empty_water",deep ? .89 : 1.24,.32);
        for(let i=0;i<16;i++)run.after(i*2+1,a=>{
            const phase=i*(deep?45:137.5), rad=phase*Math.PI/180, radius=deep?4-i*.22:2.8;
            sprite(a,"foam",point(a,radius*Math.cos(rad),deep?8:3,1+radius*Math.sin(rad)),{phase});
            if(i%4===0)sound(a,"bubble.pop",.75+i*.07,.32);
        });
        run.after(33,run.end);
    }
}

function interact(e){
    if(e.cancel||e.itemStack)return;
    const b=e.block, id=b.typeId;
    if(!props.has(id))return;
    const p=e.player, sneak=p.isSneaking, loc=b.location, d=b.dimension, hit=e.faceLocation;
    if(sneak && !dishes.has(id) && id!==pan && id!==scale)return;
    e.cancel=true;
    // Some inputs report the same tap through both event routes.
    const last=lastTap.get(p.id), key=address(b);
    if(e.isFirstEvent===false || (last?.key===key&&system.currentTick-last.tick<2))return;
    lastTap.set(p.id,{key,tick:system.currentTick});
    system.run(()=>{
        if(!p.isValid||!d.isChunkLoaded(loc)||!["survival","creative"].includes(String(p.getGameMode()).toLowerCase()))return;
        const a=d.getBlock(loc);
        if(a?.typeId!==id||!close(p,a))return;
        const run=sessions.get(address(a));
        if(run && run.owner!==p.id && (id===scale||id===pan)){
            tell(p,"§7这件厨具有其他人在用");
            return;
        }
        if(id===pan)flip(a,p,sneak,run);
        else if(id===scale)timer(a,p,sneak,run);
        else if(dishes.has(id))music(a,p,hit,sneak,run?.owner===p.id?run:undefined);
        else if(!run)scene(a,p);
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(interact);
world.afterEvents.playerLeave.subscribe(({playerId})=>{
    lastTap.delete(playerId);
    for(const run of sessions.values())if(run.owner===playerId)run.end();
});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    const clear=({block})=>sessions.delete(address(block));
    r.registerCustomComponent("mzc:kitchen",{
        onPlace:clear,onBreak:clear,
        onPlayerInteract({player,block,faceLocation}){
            if(player&&!player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({player,block,faceLocation});
        }
    });
});
