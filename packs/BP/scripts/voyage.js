import {MolangVariableMap,system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";

const chest="mzc:chest_10", slots=["左","中","右"];
const story=[
    "海岛手记 1/4 · 退潮后，小满在沙滩上捡到一扇蓝门。",
    "海岛手记 2/4 · 她推开门，门那边的海水一直涨到天上。",
    "海岛手记 3/4 · 一尾小鲸游过星星，把迷路的渔船领回港。",
    "海岛手记 4/4 · 天亮了。门成了一叶小舟，桨边挂着一颗星。"
];
const tickets=["松林夜车 · 靠窗座，终点有雪","海角渡轮 · 日落时分开船","风车山 · 凭此券换一场顺风","花溪慢车 · 下一站，樱花小径"];
const cards=["潮汐岛来信 · 灯塔换了新灯泡，海鸥今晚睡得有些迟。","白沙湾来信 · 浪花把你写在沙上的名字，寄到了我脚边。","礁石镇来信 · 今天的邮差是一只衔着贝壳的水獭。"];
const sounds={
    book_0:["晚灯","note.harp",[0,4,7,11,7,4,2,0]],
    book_0a:["归帆","note.flute",[7,9,12,14,12,7,4,7]]
};
const types=new Set(["chest_10","book_0","book_0a","book_1a","book_2","book_2a","paper_0","paper_1","paper_3","paper_4","paper_5","enchanted_book_0","enchanted_book_2"].map(k=>"mzc:"+k));
const runs=new Map(), readers=new Map(), taps=new Map();
const key=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
const near=(p,b)=>p.isValid&&p.dimension.id===b.dimension.id&&
    (p.location.x-b.x-.5)**2+(p.location.y-b.y-.5)**2+(p.location.z-b.z-.5)**2<64;
const play=(b,id,pitch=1)=>b.dimension.playSound(id,b.center(),{pitch,volume:.4});
const pick=n=>Math.floor(Math.random()*n);
const colors=[[1,.80,.38],[.36,.91,1],[1,.52,.66]];
function next(p,k,lines){
    const pages=readers.get(p.id)??{};
    const i=pages[k]??(k==="paper_4"?pick(lines.length):0);
    pages[k]=(i+1+(k==="paper_4"?pick(lines.length-1):0))%lines.length;
    readers.set(p.id,pages);
    return lines[i];
}

// The presentation faces the person who started it, even on a diagonal shelf.
// Hold that frame fixed while the player moves the crosshair to choose a lane.
function start(b,p){
    const id=b.typeId, d=b.dimension, loc=b.location, k=key(b), eye=p.getHeadLocation();
    const angle=Math.atan2(eye.x-b.x-.5,eye.z-b.z-.5);
    const x=Math.sin(angle), z=Math.cos(angle);
    const run={
        owner:p.id, x,z,
        end(){if(runs.get(k)===run)runs.delete(k);},
        after(t,step){
            system.runTimeout(()=>{
                if(runs.get(k)!==run)return;
                try{
                    const a=d.getBlock(loc);
                    if(a?.typeId!==id||!near(p,a))return run.end();
                    step(a);
                }catch{run.end();}
            },t);
        },
        emit(name,u,y,params={},front=0){
            const v=new MolangVariableMap();
            for(const [name,val] of Object.entries(params))v.setFloat("variable."+name,val);
            d.spawnParticle("mzc:voyage_"+name,{x:loc.x+.5+z*u+x*front,y:loc.y+y,z:loc.z+.5-x*u+z*front},v);
        },
        star(u,y,i){
            const [r,g,b]=colors[i%3];
            run.emit("star",u,y,{r,g,b},.12);
        }
    };
    runs.set(k,run);
    return run;
}

const spacing=.335, front=.48;
function gem(run,slot,life,y=1.13){
    run.emit("gem",(slot-1)*spacing,y,{life},front);
}
// For a swap, both shells land in exactly the opposite lane. Their parabolic
// arcs pass above and below each other without trading depth or overlapping.
function shells(run,ticks,swap,skip){
    const life=ticks/20;
    for(let i=0;i<3;i++){
        if(i===skip)continue;
        const dir=swap===i?1:swap===i-1?-1:0;
        const speed=dir*spacing/life, vy=dir*.84/life;
        run.emit("shell",(i-1)*spacing,1.13,{life,vx:speed*run.z,vz:-speed*run.x,vy,ay:-2*vy/life},front);
    }
}
function lane(run,b,p,hit){
    const eye=p.getHeadLocation();
    const x=eye.x-b.x-.5,z=eye.z-b.z-.5;
    const ray=hit&&p.inputInfo?.lastInputModeUsed==="Touch"
        ? {x:hit.x-.5-x,z:hit.z-.5-z}:p.getViewDirection();
    const t=(front-x*run.x-z*run.z)/(ray.x*run.x+ray.z*run.z);
    const u=t>0&&Number.isFinite(t)?(x+t*ray.x)*run.z-(z+t*ray.z)*run.x:
        hit?(hit.x-.5)*run.z-(hit.z-.5)*run.x:0;
    return u<-spacing/2?0:u>spacing/2?2:1;
}
function begin(b,p,run){
    run.slot=pick(3);
    gem(run,run.slot,1);
    shells(run,20,undefined,run.slot);
    feedback(p,"§b蓝宝石在「"+slots[run.slot]+"」 §f看金贝壳交换两次");
    play(b,"note.bell",1.24);
    // Swap adjacent pairs in random order, so every gem moves at least once.
    const first=pick(2);
    run.after(20,()=>shells(run,6));
    for(const [i,pair] of [first,1-first].entries()){
        run.after(26+i*20,a=>{
            if(run.slot===pair)run.slot++;
            else if(run.slot===pair+1)run.slot--;
            shells(run,16,pair);
            feedback(p,"§6第 "+(i+1)+" 次交换 §f"+slots[pair]+" ↔ "+slots[pair+1]);
            play(a,"note.xylophone",.86+i*.25);
        });
    }
    run.after(42,()=>shells(run,4));
    function wait(a,n){
        if(n===20){
            run.end();
            feedback(p,"§7贝壳合上了，空手点宝箱重玩");
            return;
        }
        run.ready=true;
        if(!n)play(a,"note.pling",1.35);
        if(n%5===0)feedback(p,"§b宝石在哪？ §f点箱子的左、中或右 §7· 潜行退出");
        shells(run,10);
        run.after(10,v=>wait(v,n+1));
    }
    run.after(62,a=>wait(a,0));
}
function choose(b,p,run,guess){
    const win=guess===run.slot;
    run.end();
    gem(run,run.slot,1.55,1.36);
    play(b,win?"note.chime":"note.bass",win?1.38:.85);
    if(win)b.dimension.spawnParticle("mzc:gift_ribbons",b.center());
    feedback(p,win?"§6★ 猜中了！ §f蓝宝石在"+["左边","中间","右边"][guess]:
        "§7你猜了"+slots[guess]+"，蓝宝石在 §b"+slots[run.slot]+" §7· 再来一次？");
}

function scene(b,p,run){
    const k=b.typeId.slice(4);
    if(k==="book_2"||k==="book_2a"){
        const rolls=k==="book_2"?[pick(6)+1]:[pick(6)+1,pick(6)+1];
        play(b,"random.click",.8);
        for(const [i,n] of rolls.entries()){
            run.emit("die",rolls.length===1?0:(i-.5)*.32,.76,{face:n-1});
        }
        run.after(14,a=>{
            play(a,"note.xylophone",.75+rolls[0]*.13);
            feedback(p,"§6桌游骰子  §f"+(rolls.length===1?rolls[0]:rolls.join(" + ")+" = "+(rolls[0]+rolls[1]))+" 点");
        });
        run.after(25,run.end);
    }else if(sounds[k]){
        const [title,voice,notes]=sounds[k];
        feedback(p,"§6♫ §f《"+title+"》");
        notes.forEach((n,i)=>run.after(1+4*i,a=>{
            play(a,voice,.73*2**(n/12));
            run.star((i-3.5)*.13,.42+n*.045,i);
        }));
        run.after(32,run.end);
    }else if(k.startsWith("enchanted_book_")){
        const shower=k==="enchanted_book_2";
        play(b,"note.chime",.75);
        for(let i=0;i<15;i++)run.after(1+2*i,a=>{
            if(i%5===0)play(a,"note.bell",1.1+i*.07);
            if(shower){
                for(let j=0;j<3;j++){
                    const t=i-j*3;
                    if(t>=0&&t<=8)run.star(j*.46+.09-.088*t,1.74-.118*t,j);
                }
            }else{
                const u=.31*Math.sin(i*.61);
                run.star(u,.31+i*.073,0);
                run.star(-u,.31+i*.073,1);
            }
        });
        run.after(31,run.end);
    }else{
        play(b,"item.book.page_turn",1.08);
        if(k==="book_1a"){
            feedback(p,"§b"+next(p,k,story));
            run.emit("boat",-.12,.29);
            for(let i=0;i<7;i++)run.after(1+i*3,()=>run.star(.12*i-.36,.3+.032*Math.sin(i*2),1));
        }else if(k==="paper_5"){
            b.dimension.spawnParticle("mzc:gift_ribbons",b.center());
            play(b,"note.pling",1.16);
            for(let i=0;i<6;i++)run.after(2*i+1,()=>b.dimension.spawnParticle("mzc:post_letter",b.center()));
        }else{
            if(k==="paper_4")feedback(p,"§6旅行签  §f"+next(p,k,tickets));
            if(k==="paper_3")feedback(p,"§b"+next(p,k,cards));
            const plane=k==="paper_0";
            const count=k==="paper_1"?5:k==="paper_3"?2:1;
            for(let i=0;i<count;i++)run.after(1+4*i,a=>{
                const dx=(i-(count-1)/2)*.29, f=plane ? .94 : .26;
                run.emit(plane?"plane":"bird",dx*.32,.26,{vx:dx*run.z+f*run.x,vz:-dx*run.x+f*run.z});
                play(a,"note.flute",.93+i*.16);
            });
        }
        run.after(21,run.end);
    }
}

function interact(e){
    const {block:b,player:p}=e;
    if(!p||e.cancel||e.itemStack||!types.has(b.typeId))return;
    const id=b.typeId, k=key(b), sneak=p.isSneaking;
    if(sneak&&id!==chest)return;
    e.cancel=true;
    const previous=taps.get(p.id);
    if(e.isFirstEvent===false||(previous?.k===k&&system.currentTick-previous.tick<2))return;
    taps.set(p.id,{k,tick:system.currentTick});
    const d=b.dimension,loc=b.location,game=runs.get(k);
    const guess=game?.ready&&id===chest?lane(game,b,p,e.faceLocation):undefined;
    system.run(()=>{
        if(!p.isValid||!d.isChunkLoaded(loc)||!["survival","creative"].includes(String(p.getGameMode()).toLowerCase()))return;
        const a=d.getBlock(loc);
        if(a?.typeId!==id||!near(p,a))return;
        const current=runs.get(k);
        if(id!==chest){
            if(!current)scene(a,p,start(a,p));
        }else if(current&&current.owner!==p.id){
            feedback(p,"§7这只宝箱有人在玩");
        }else if(sneak){
            current?.end();
            feedback(p,"§7已退出猜宝石");
        }else if(!current){
            begin(a,p,start(a,p));
        }else if(current===game&&guess!==undefined){
            choose(a,p,current,guess);
        }
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(interact);
world.afterEvents.playerLeave.subscribe(({playerId})=>{
    taps.delete(playerId);
    readers.delete(playerId);
    for(const run of runs.values())if(run.owner===playerId)run.end();
});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    const clear=({block})=>runs.delete(key(block));
    r.registerCustomComponent("mzc:voyage",{
        onBreak:clear,onPlace:clear,
        onPlayerInteract({block,player,faceLocation}){
            if(player&&!player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({block,player,faceLocation});
        }
    });
});
