import {surfacePoint} from "./surface.js";
import {MolangVariableMap, system, world} from "@minecraft/server";
import {feedback} from "./feedback.js";

const tools=new Set(["cartography_table_0","cartography_table_0a","leather_1","shield_0",
    "painting_decor_16","painting_decor_16a","book_7","book_8","book_9","book_11","book_12","book_13"]);
// First tile and star count in the shared parchment sheet.
const charts=[["北斗七星",0,7],["仙后座",7,5],["猎户座",12,7]];
const moon=["满月","亏凸月","半月","残月","新月","蛾眉月","半月","盈凸月"];
const gold=[.96,.78,.24], red=[.85,.22,.14], silver=[.89,.87,.81];
const blue=[.46,.65,.65], mint=[.73,.84,.77], violet=[.72,.54,.7];
const address=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
const empty=p=>!p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex);
const near=(p,b)=>p.isValid&&p.dimension.id===b.dimension.id&&
    Math.hypot(p.location.x-b.x-.5,p.location.y-b.y-.5,p.location.z-b.z-.5)<=8;
const heading=(dx,dz)=>["北","东北","东","东南","南","西南","西","西北"][(8+Math.round(Math.atan2(dx,-dz)*4/Math.PI))%8];
const coord=v=>[v.x,v.y,v.z].join(" ");
const active=new Map(), visitors=new Map();

function symbol(b,at,n){
    const vars=new MolangVariableMap();
    vars.setFloat("variable.u",16*(n%4));
    vars.setFloat("variable.v",16*Math.floor(n/4));
    b.dimension.spawnParticle("mzc:route_symbol",at,vars);
}
function bead(b,at,color,radius=.024){
    const vars=new MolangVariableMap();
    vars.setFloat("variable.red",color[0]);
    vars.setFloat("variable.green",color[1]);
    vars.setFloat("variable.blue",color[2]);
    vars.setFloat("variable.radius",radius);
    b.dimension.spawnParticle("mzc:route_bead",at,vars);
}
function offset(b,x,y,z){
    return {x:b.x+.5+x/16,y:b.y+y/16,z:b.z+.5+z/16};
}
function local(b,x,y,z){
    const perm=b.permutation;
    const face=["north","east","south","west"].indexOf(perm.getState("minecraft:cardinal_direction"));
    const a=(4*face+[0,1,2,-1][perm.getState("mzc:turn")])*Math.PI/8;
    return offset(b,x*Math.cos(a)-z*Math.sin(a),y,x*Math.sin(a)+z*Math.cos(a));
}

// Arrange the paper illustrations in a vertical plane facing the reader.
// Only the two map needles use fixed world bearings.
function scene(b,p){
    const key=address(b), d=b.dimension, at=b.location, id=b.typeId;
    const viewer=Math.atan2(p.location.x-b.x-.5,p.location.z-b.z-.5);
    const run={
        owner:p.id,
        panel:(x,y)=>offset(b,x*Math.cos(viewer),y,-x*Math.sin(viewer)),
        sound:(name,pitch=1,volume=.36)=>d.playSound(name,b.center(),{pitch,volume}),
        star:where=>d.spawnParticle("mzc:route_star",where),
        stop(){if(active.get(key)===run)active.delete(key);},
        after(t,fn){
            system.runTimeout(()=>{
                if(active.get(key)!==run)return;
                try{
                    if(!p.isValid||!d.isChunkLoaded(at)||d.getBlock(at)?.typeId!==id||!near(p,b))return run.stop();
                    fn();
                }catch{run.stop();}
            },t);
        }
    };
    active.set(key,run);
    system.runTimeout(run.stop,id==="mzc:book_13"?34:20);
    return run;
}

function compass(b,p,r,feet,golden){
    r.sound("block.cartography_table.use");
    let x=0,z=-1;
    if(golden){
        const spawn=world.getDefaultSpawnLocation();
        const home="§6主世界出生点 §f"+spawn.x+"  "+spawn.z;
        x=spawn.x-feet.x; z=spawn.z-feet.z;
        const length=Math.hypot(x,z);
        if(b.dimension.id!=="minecraft:overworld"||!length){
            feedback(p,home+(b.dimension.id==="minecraft:overworld"?"  §a水平距离 0 格":"  §7仅显示主世界坐标"));
            bead(b,offset(b,0,4,0),gold,.05);
            for(let i=0;i<8;i++)r.after(1+i*2,()=>r.star(offset(b,5*Math.cos(i*Math.PI/4),4,5*Math.sin(i*Math.PI/4))));
            return;
        }
        feedback(p,home+"  §e"+heading(x,z)+" · 水平约 "+Math.round(length)+" 格");
        x/=length; z/=length;
    }else{
        const yaw=p.getRotation().y*Math.PI/180;
        feedback(p,"§c红针指北  §f面朝 "+heading(-Math.sin(yaw),Math.cos(yaw)));
    }
    const ink=golden?gold:red;
    const dot=(along,across,color)=>bead(b,offset(b,x*along-z*across,4,z*along+x*across),color,.033);
    b.dimension.spawnParticle("mzc:route_hub",offset(b,0,4.2,0));
    for(let i=1;i<=6;i++)r.after(i*2,()=>{
        dot(i,0,ink); dot(-i,0,silver);
        if(i>=4&&i<6){dot(i,i-6,ink);dot(i,6-i,ink);}
        if(i===6)r.sound("note.chime",1.37);
    });
}

function backpack(b,p,r,data,feet,sneak){
    const marker=data.marker;
    r.sound("armor.equip_leather",sneak ? .8 : 1.23);
    symbol(b,local(b,0,13,-4),8);
    if(sneak){
        delete data.marker;
        feedback(p,"§7已清除背包路标");
    }else if(!marker){
        data.marker={...feet,dim:b.dimension.id};
        feedback(p,"§6已记下脚下坐标  §f"+coord(feet)+"  §7· 潜行清除");
    }else if(marker.dim!==b.dimension.id){
        feedback(p,"§e路标在其他维度  §f"+coord(marker)+"  §7· 潜行清除");
    }else{
        const dx=marker.x-feet.x,dz=marker.z-feet.z,dy=marker.y-feet.y;
        const to=dx||dz?heading(dx,dz)+"约 "+Math.round(Math.hypot(dx,dz))+" 格":"水平距离 0 格";
        feedback(p,"§6路标 §f"+coord(marker)+"  §e"+to+(dy?(dy>0?" · 高 ":" · 低 ")+Math.abs(dy)+" 格":""));
    }
    for(let i=0;i<5;i++)r.after(3*i+1,()=>r.star(local(b,-4+i*2,11+Math.sin(i*Math.PI/4)*4,-4)));
}

function seaside(b,p,r,fish){
    feedback(p,fish?"§b一尾小鱼跃过了救生圈！":"§b一圈涟漪，两声浪花。");
    const point=(x,y,z)=>b.permutation.getState("mzc:surface")>0
        ? surfacePoint(b,x,y+.6,z) : offset(b,x,y,z);
    const splash=()=>{
        b.dimension.spawnParticle("mzc:route_splash",point(0,4,0));
        r.sound("mob.fishing_bobber.splash",fish?1.35:.92,.26);
    };
    splash();
    if(fish)b.dimension.spawnParticle("mzc:route_fish",point(0,4,0));
    r.after(16,splash);
    for(let i=0;i<3;i++)r.after(1+i*6,()=>{
        const radius=2+i*2.25;
        for(let j=0;j<8;j++){
            const a=j*Math.PI/4+i*.22;
            bead(b,point(radius*Math.cos(a),4,radius*Math.sin(a)),i===1?mint:blue);
        }
    });
}
function scroll(b,p,r,data,k,feet,sneak){
    const {x,z}=feet;
    r.sound("item.book.page_turn",.95);
    if(k==="book_7"){
        feedback(p,"§6脚下 §f"+coord(feet)+"   §b区块 §f"+Math.floor(x/16)+"  "+Math.floor(z/16));
        for(let i=0;i<4;i++)r.after(1+3*i,()=>{
            const sx=i<2?-1:1,sz=i%2?1:-1;
            r.star(offset(b,sx*5,5,sz*5));
            bead(b,offset(b,i%2?sx*5:0,5,i%2?0:(i-1)*5),blue);
        });
    }else if(k==="book_8"){
        const dim=b.dimension.id;
        feedback(p,dim==="minecraft:overworld"?"§5下界参考 X Z   §f"+Math.floor(x/8)+"  "+Math.floor(z/8):
            dim==="minecraft:nether"?"§a主世界参考 X Z   §f"+x*8+"  "+z*8:"§7末地没有对应的下界坐标");
        for(let i=0;i<9;i++)r.after(i*2+1,()=>{
            const a=i*Math.PI/4;
            for(const side of [-1,1])bead(b,r.panel(side*4*Math.sin(a),5+i),side===1?mint:violet,.037);
        });
    }else if(k==="book_9"){
        symbol(b,r.panel(0,11),11);
        if(sneak){
            delete data.start;
            feedback(p,"§7秒表已归零");
        }else if(data.start===undefined){
            data.start=system.currentTick;
            feedback(p,"§6秒表开始  §f再点停止 · 潜行归零");
        }else{
            feedback(p,"§6用时  §f"+((system.currentTick-data.start)/20).toFixed(2)+" 游戏秒");
            delete data.start;
        }
        for(let i=0;i<4;i++)r.after(1+i*4,()=>r.sound("note.hat",1+i*.1,.25));
    }else if(k==="book_11"){
        const phase=world.getMoonPhase();
        feedback(p,"§b主世界月相  §f"+moon[phase]+(phase?"  §7· 再过 "+(8-phase)+" 天满月":"  §e· 今夜月圆"));
        symbol(b,r.panel(0,8),phase);
        for(let i=0;i<3;i++)r.after(1+6*i,()=>{
            r.star(r.panel([-4,4,2][i],10+i*2));
            r.sound("note.chime",[.83,1.25,1.66][i],.25);
        });
    }else if(k==="book_12"){
        const minutes=(360+Math.floor(world.getTimeOfDay()*60/1000))%1440;
        const pad=n=>String(n).padStart(2,"0"), day=minutes>=360&&minutes<1080;
        feedback(p,"§6主世界时刻  §f"+pad(Math.floor(minutes/60))+"∶"+pad(minutes%60));
        for(let i=0;i<=8;i++)r.after(1+2*i,()=>{
            const a=i*Math.PI/8;
            bead(b,r.panel(-6*Math.cos(a),6+6*Math.sin(a)),day?gold:blue);
        });
        r.after(9,()=>symbol(b,r.panel(0,11),day?12:world.getMoonPhase()));
    }else{
        const index=data.chart??0, [name,first,count]=charts[index];
        data.chart=(index+1)%charts.length;
        feedback(p,"§b旅人星图  §f"+name+"   §7"+(index+1)+"/"+charts.length);
        // Stars and ink share the sheet's camera-facing plane. Keep the
        // original two-tick reveal and stop refreshing on the next tap.
        for(let i=0;i<count+10;i++)r.after(1+i*2,()=>{
            const tile=first+Math.min(i,count-1),vars=new MolangVariableMap();
            vars.setFloat("variable.u",64*(tile%4));
            vars.setFloat("variable.v",48*Math.floor(tile/4));
            b.dimension.spawnParticle("mzc:route_chart",r.panel(0,22.5),vars);
            if(i<count&&i%2===0)r.sound("note.chime",.75*2**(i/6),.28);
        });
    }
}

function show(b,p,data,sneak){
    const k=b.typeId.slice(4),r=scene(b,p),v=p.location;
    const feet={x:Math.floor(v.x),y:Math.floor(v.y),z:Math.floor(v.z)};
    if(k.startsWith("cartography_table_"))compass(b,p,r,feet,k.endsWith("a"));
    else if(k==="leather_1")backpack(b,p,r,data,feet,sneak);
    else if(k.startsWith("painting_decor_"))seaside(b,p,r,k.endsWith("a"));
    else if(k==="shield_0"){
        feedback(p,"§6铛！ §f盾面迸出一簇星火。");
        r.sound("item.shield.block",1.19);
        r.star(local(b,0,11,2));
        for(let i=1;i<=3;i++)r.after(i*2,()=>{
            for(let j=0;j<6;j++){
                const a=j*Math.PI/3;
                bead(b,local(b,2*i*Math.cos(a),11+2*i*Math.sin(a),2+i),i===1?red:gold);
            }
        });
    }else scroll(b,p,r,data,k,feet,sneak);
}

function interact(e){
    if(e.cancel||e.itemStack||e.isFirstEvent===false)return;
    const b=e.block,id=b.typeId;
    if(!id.startsWith("mzc:")||!tools.has(id.slice(4)))return;
    const p=e.player,sneak=p.isSneaking;
    if(sneak&&id!=="mzc:leather_1"&&id!=="mzc:book_9")return;
    e.cancel=true;
    const data=visitors.get(p.id)??{}, key=address(b);
    if(data.key===key&&system.currentTick-data.tick<4)return;
    data.key=key;
    data.tick=system.currentTick;
    visitors.set(p.id,data);
    const d=b.dimension,loc=b.location;
    system.run(()=>{
        if(!p.isValid||!d.isChunkLoaded(loc)||!empty(p))return;
        if(!["survival","creative"].includes(String(p.getGameMode()).toLowerCase()))return;
        const current=d.getBlock(loc);
        if(current?.typeId===id&&near(p,current))show(current,p,data,sneak);
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(interact);
world.afterEvents.playerLeave.subscribe(({playerId})=>{
    visitors.delete(playerId);
    for(const run of active.values())if(run.owner===playerId)run.stop();
});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    const clear=({block})=>active.delete(address(block));
    r.registerCustomComponent("mzc:wayfinder",{
        onPlace:clear,onBreak:clear,
        onPlayerInteract({player,block}){
            if(player&&empty(player))interact({player,block});
        }
    });
});
