import {MolangVariableMap,system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";

const boxes=new Set(["mzc:chest_1","mzc:chest_2","mzc:chest_2a","mzc:chest_3","mzc:chest_4"]);
const visitors=new Map();
const inventory=p=>p.getComponent("minecraft:inventory")?.container;
const empty=p=>!inventory(p)?.getItem(p.selectedSlotIndex);
const allowed=p=>["survival","creative"].includes(String(p.getGameMode()).toLowerCase());
const key=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
const feet=p=>[Math.floor(p.location.x),Math.floor(p.location.z)];
const sound=(b,id,pitch=1)=>b.dimension.playSound(id,b.center(),{pitch,volume:.32});

// Both endpoints belong to the floor. A single row has no interior.
function floor(start,end){
    const [w,l]=start.map((x,i)=>Math.abs(x-end[i])+1);
    const area=w*l,edge=area-Math.max(0,w-2)*Math.max(0,l-2);
    return "§e"+w+"×"+l+" §f铺满 "+area+" 块  §6只铺外圈 "+edge+" 块";
}
function measure(b,p,data,sneak,start){
    sound(b,"random.wood_click",sneak ? .85 : 1.18);
    if(data.run){
        data.last=floor(data.run.start,start);
        delete data.run;
        return feedback(p,data.last);
    }
    if(sneak)return feedback(p,data.last??"§7空手点一下，从脚下开始量");
    const d=b.dimension,loc=b.location,run={start,key:key(b)};
    data.run=run;
    let old;
    function read(n){
        if(data.run!==run)return;
        try{
            if(!p.isValid||p.dimension.id!==d.id||!allowed(p)||!empty(p)||!d.isChunkLoaded(loc)||
               d.getBlock(loc)?.typeId!=="mzc:chest_1")return delete data.run;
            const result=floor(run.start,feet(p));
            if(p.isSneaking||n>=300){
                data.last=result;
                delete data.run;
                return feedback(p,"§a已量好  "+result);
            }
            if(result!==old||n%6===0)feedback(p,result+" §7· 走到对角潜行结束");
            old=result;
            system.runTimeout(()=>read(n+1),6);
        }catch{delete data.run;}
    }
    read(0);
}

// One camera-facing sheet per box. Allow three seconds to study the grain,
// but replace the old drawing on the next four-tick refresh when paging.
const sheets=new Map();
function panel(b,p,y,radius,tile){
    const address=key(b),dim=b.dimension,loc=b.location,type=b.typeId;
    const end=system.currentTick+60;
    const sheet=new MolangVariableMap();
    sheet.setFloat("variable.col",tile%4);
    sheet.setFloat("variable.row",Math.floor(tile/4));
    sheet.setFloat("variable.radius",radius);
    sheets.set(address,sheet);
    function refresh(){
        if(sheets.get(address)!==sheet)return;
        try{
            if(system.currentTick<end&&p.isValid&&p.dimension.id===dim.id&&
               dim.isChunkLoaded(loc)&&dim.getBlock(loc)?.typeId===type&&
               Math.hypot(p.location.x-loc.x-.5,p.location.y-loc.y,p.location.z-loc.z-.5)<=8){
                dim.spawnParticle("mzc:keepsake",{x:loc.x+.5,y:loc.y+y,z:loc.z+.5},sheet);
                system.runTimeout(refresh,4);
                return;
            }
        }catch{}
        sheets.delete(address);
    }
    refresh();
}
// The ring is precisely those floor cells exposed on a cardinal side.
function blueprint(r){
    const inside=(x,z)=>x*x+z*z<=(r+.5)**2;
    let area=0;
    const edge=[];
    for(let z=-r;z<=r;z++)for(let x=-r;x<=r;x++){
        if(!inside(x,z))continue;
        area++;
        if(!inside(Math.abs(x)+1,z)||!inside(x,Math.abs(z)+1))edge.push([x,z]);
    }
    return {edge,area};
}
const rings=[2,3,4,5,6,7].map(blueprint);
function cycle(data,k,sneak,n){
    return data[k]=((data[k]??(sneak?0:-1))+(sneak?-1:1)+n)%n;
}
function circle(b,p,data,sneak){
    const i=cycle(data,"ring",sneak,rings.length),d=5+i*2,{edge,area}=rings[i];
    panel(b,p,1.32,.59,8+i);
    sound(b,"note.xylophone",.8+i*.14);
    feedback(p,"§6直径 "+d+" 格  §f圆环 "+edge.length+" 块 · 实心 "+area+" 块  §7红点为圆心");
}
function stock(b,p,sneak){
    const bag=inventory(p),decor=new Set();
    let occupied=0,amount=0,slots=0;
    for(let i=0;i<bag.size;i++){
        const item=bag.getItem(i);
        if(!item)continue;
        occupied++;
        if(!item.typeId.startsWith("mzc:")||item.typeId.endsWith("rotator"))continue;
        decor.add(item.typeId);
        amount+=item.amount;
        slots++;
    }
    sound(b,"random.wood_click",sneak?1.4:1.12);
    feedback(p,sneak?"§6装饰清单  §f"+decor.size+" 种 · 共 "+amount+" 件 · 占 "+slots+" 格":
        "§6背包  §f已用 "+occupied+"/"+bag.size+" 格 · 空 "+(bag.size-occupied)+" 格  §7潜行点查装饰");
}
function delta(b,p,hit){
    const pos=p.getHeadLocation(),x=pos.x-b.x-.5,z=pos.z-b.z-.5;
    const ray=hit&&p.inputInfo?.lastInputModeUsed==="Touch"?
        {x:hit.x-.5-x,z:hit.z-.5-z}:p.getViewDirection();
    return ray.x*z-ray.z*x<-.0001?-1:1;
}
function tally(b,p,sneak,step){
    const prop="mzc:pocket_tally";
    const total=sneak?0:Math.max(0,Math.min(999999,(p.getDynamicProperty(prop)??0)+step));
    p.setDynamicProperty(prop,total);
    sound(b,"note.bit",sneak ? .55 : step>0 ? 1.3 : .85);
    feedback(p,"§6个人计数  §f"+total+"   §7左减 · 右加 · 潜行归零");
}
const palettes=[
    ["海盐小屋","白桦木板","海晶石","白色陶瓦"],
    ["南瓜灯市","云杉木板","南瓜","黄色陶瓦"],
    ["樱花茶屋","樱花木板","方解石","深色橡木板"],
    ["林间书亭","橡木木板","苔藓块","泥砖"],
    ["暮色钟楼","深板岩","铜块","紫水晶块"],
    ["雪山驿站","雪块","浮冰","云杉木板"],
    ["沙海商队","砂岩","红砂岩","青金石块"],
    ["青瓦庭院","石砖","暗海晶石","红树木板"]
];
function palette(b,p,data,sneak){
    const i=cycle(data,"color",sneak,palettes.length);
    const [name,...samples]=palettes[i];
    panel(b,p,1.26,.51,i);
    sound(b,"note.harp",.91+.1*i);
    feedback(p,"§6"+name+" "+(i+1)+"/"+palettes.length+"  §f"+samples.join(" · ")+"  §7潜行上翻");
}

function tap(ev){
    const {block:b,player:p}=ev;
    if(!p)return;
    let data=visitors.get(p.id);
    if(data?.run&&(ev.itemStack||b.typeId!=="mzc:chest_1"||key(b)!==data.run.key))delete data.run;
    if(ev.cancel||ev.itemStack||!boxes.has(b.typeId))return;
    ev.cancel=true;
    if(ev.isFirstEvent===false)return;
    if(!data){data={};visitors.set(p.id,data);}
    const now=system.currentTick,address=key(b);
    if(data.key===address&&now-data.tick<3)return;
    sheets.delete(address);
    data.tick=now;
    data.key=address;
    const d=b.dimension,loc=b.location,id=b.typeId,sneak=p.isSneaking;
    const start=id==="mzc:chest_1"?feet(p):undefined;
    const step=id==="mzc:chest_3"?delta(b,p,ev.faceLocation):0;
    system.run(()=>{
        if(!p.isValid||data.key!==address||data.tick!==now||p.dimension.id!==d.id||
            !d.isChunkLoaded(loc)||!allowed(p)||!empty(p))return;
        const a=d.getBlock(loc);
        if(a?.typeId!==id||Math.hypot(p.location.x-a.x-.5,p.location.y-a.y-.5,p.location.z-a.z-.5)>8)return;
        switch(id){
            case "mzc:chest_1":return measure(a,p,data,sneak,start);
            case "mzc:chest_2":return circle(a,p,data,sneak);
            case "mzc:chest_2a":return stock(a,p,sneak);
            case "mzc:chest_3":return tally(a,p,sneak,step);
            case "mzc:chest_4":return palette(a,p,data,sneak);
        }
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(tap);
world.afterEvents.playerLeave.subscribe(({playerId})=>{
    const data=visitors.get(playerId);
    if(data)delete data.run;
    visitors.delete(playerId);
});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    r.registerCustomComponent("mzc:keepsake",{
        onPlayerInteract({block,player,faceLocation}){
            if(player&&empty(player))tap({block,player,faceLocation});
        }
    });
});
