import {system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";

// Poses are native block meshes. No display entities, inventories or loot.
const show="mzc:show", laptop="mzc:book_and_quill_4", scale="mzc:light_weighted_pressure_plate_0";
const active=new Map(), games=new Map();
const address=(d,l)=>[d.id,l.x,l.y,l.z].join("/");
const near=(p,d,l)=>p.isValid&&p.dimension.id===d.id&&
    (p.location.x-l.x-.5)**2+(p.location.y-l.y-.5)**2+(p.location.z-l.z-.5)**2<64;
const notes=[0,.75,.94494,1.12373], labels=["","左","中","右"];

function sound(b,id,pitch=1){
    b.dimension.playSound(id,b.center(),{volume:.48,pitch});
}
function set(b,i){
    const perm=b.permutation;
    if(perm.getState(show)!==i)b.setPermutation(perm.withState(show,i));
}
// Only the temporary poses tick. A chunk that unloaded halfway through a
// sequence can reset itself after the original timeout has expired.
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    function clear({block}){
        const key=address(block.dimension,block.location);
        games.delete(key);
        active.delete(key);
    }
    r.registerCustomComponent("mzc:tabletop",{
        onPlace:clear,onBreak:clear,
        onPlayerInteract({player,block,faceLocation}){
            if(player&&!player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({player,block,faceLocation});
        }
    });
    r.registerCustomComponent("mzc:show_reset",{
        onTick({block:b}){
            if(!active.has(address(b.dimension,b.location)))set(b,0);
        }
    });
});

function sequence(b,frames,beat,done){
    const d=b.dimension,l=b.location,id=b.typeId,key=address(d,l);
    if(active.has(key))return;
    const token={};
    active.set(key,token);
    function frame(i){
        if(active.get(key)!==token)return;
        try{
            const a=d.getBlock(l);
            if(a?.typeId!==id || (i&&a.permutation.getState(show)!==frames[i-1][0])){
                active.delete(key);
                games.delete(key);
                return;
            }
            if(i===frames.length){
                active.delete(key);
                set(a,0);
                done?.(a);
                return;
            }
            const [pose,ticks]=frames[i];
            set(a,pose);
            beat(a,i,pose);
            system.runTimeout(()=>frame(i+1),ticks);
        }catch{
            active.delete(key);
            games.delete(key);
        }
    }
    frame(0);
}

function yaw(b){
    const p=b.permutation;
    const axis=["north","east","south","west"].indexOf(p.getState("minecraft:cardinal_direction"));
    return (4*axis+[0,1,2,-1][p.getState("mzc:turn")])*Math.PI/8;
}
// Project the cursor into the model's own left/right axis. For the laptop,
// intersect the actual sloping screen before falling back to a keyboard hit.
function across(b,p,hit){
    const a=yaw(b),c=Math.cos(a),s=Math.sin(a);
    const local=(x,z)=>x*c+z*s;
    const eye=p.getHeadLocation();
    const x=eye.x-b.x-.5,z=eye.z-b.z-.5;
    let ray=p.getViewDirection();
    if(hit&&p.inputInfo?.lastInputModeUsed==="Touch"){
        const u=hit.x-.5-x,v=b.y+hit.y-eye.y,w=hit.z-.5-z;
        const length=Math.hypot(u,v,w);
        if(length)ray={x:u/length,y:v/length,z:w/length};
    }
    if(b.typeId===laptop){
        const slope=Math.tan(Math.PI/8);
        const t=(x*s-z*c-3/16-(eye.y-b.y-1/16)*slope)/(ray.z*c-ray.x*s+ray.y*slope);
        const y=eye.y-b.y+ray.y*t,u=local(x+t*ray.x,z+t*ray.z);
        if(t>0&&t<8&&y>.06&&y<.66&&Math.abs(u)<=.45)return u;
        const k=(b.y+1/16-eye.y)/ray.y;
        if(k>0&&k<8)return local(x+k*ray.x,z+k*ray.z);
    }else{
        const t=(x*s-z*c)/(ray.z*c-ray.x*s);
        if(t>0&&t<8)return local(x+t*ray.x,z+t*ray.z);
    }
    return hit ? local(hit.x-.5,hit.z-.5) : 0;
}

function balance(b,left){
    const [a,big,c,d]=left?[1,2,3,4]:[3,4,1,2];
    sequence(b,[[a,2],[big,5],[a,2],[c,3],[d,2],[c,2],[a,3]],(v,i)=>{
        if(i===0||i===3||i===6)sound(v,"note.bell",(left ? .72 : 1.08)+i*.055);
    });
}
function gift(b){
    const tune=b.typeId==="mzc:gold_block_0"?[0,4,7,12]:[12,7,9,4];
    sequence(b,[[1,3],[2,4],[1,3],[0,2],[1,3],[2,3],[1,3]],(a,i)=>{
        if(i%2===0)sound(a,"note.pling",.75*2**(tune[i/2]/12));
        if(i===1||i===5){
            const loc=a.center();
            loc.y+=.33;
            a.dimension.spawnParticle("mzc:gift_ribbons",loc);
        }
    });
}
function chest(b){
    sequence(b,[[1,2],[2,2],[3,2],[4,26],[3,3],[2,2],[1,2]],(v,i)=>{
        if(i===0)sound(v,"random.chestopen",1.28);
        if(i===3){
            sound(v,"random.orb",1.34);
            v.dimension.spawnParticle("mzc:gift_ribbons",v.center());
        }
        if(i===6)sound(v,"random.chestclosed",1.3);
    });
}

function tell(p,msg){
    if(p.isValid)feedback(p,msg);
}
function flash(b,n){
    if(n)sound(b,"note.harp",notes[n]);
}
function nextNote(g){
    const last=g.order[g.order.length-1];
    const keys=[1,2,3].filter(n=>n!==last);
    g.order.push(keys[Math.floor(Math.random()*keys.length)]);
}
function listen(b,p,key,g){
    const round=g.order.length-2;
    tell(p,"§6回声琴 · "+round+"/3 §f看亮灯，记住顺序");
    const frames=g.order.flatMap(n=>[[n,7],[0,4]]);
    sequence(b,frames,(v,i,n)=>{
        flash(v,n);
        if(n)tell(p,"§6回声琴 · "+round+"/3 §f记住 §e"+labels[n]+" §7("+ (i/2+1)+"/"+g.order.length+")");
    },()=>{
        if(games.get(key)!==g)return;
        g.index=0;
        tell(p,"§a轮到你了 §f按刚才的顺序点击左、中、右 · 潜行退出");
    });
}
function play(b,p,x,sneak){
    const key=address(b.dimension,b.location);
    let g=games.get(key);
    if(g&&g.owner!==p.id){tell(p,"§7这台回声琴有人在玩。");return;}
    if(sneak){
        games.delete(key);
        active.delete(key);
        set(b,0);
        tell(p,"§7已退出回声琴");
        return;
    }
    if(active.has(key))return;
    if(!g){
        g={owner:p.id,order:[],index:0};
        games.set(key,g);
        nextNote(g);nextNote(g);nextNote(g);
        listen(b,p,key,g);
    }else{
        const n=x<-2/16?1:x>2/16?3:2;
        if(n!==g.order[g.index]){
            games.delete(key);
            sound(b,"note.bass",.75);
            tell(p,"§7刚才是 §f"+g.order.map(v=>labels[v]).join(" · ")+" §7，空手再试一次");
            return;
        }
        g.index++;
        sequence(b,[[n,4]],v=>flash(v,n),v=>{
            if(games.get(key)!==g)return;
            if(g.index<g.order.length){
                tell(p,"§a♪ §f"+g.index+" / "+g.order.length+" §7· 继续");
            }else if(g.order.length<5){
                nextNote(g);
                sequence(v,[[0,12]],()=>{},w=>listen(w,p,key,g));
            }else{
                games.delete(key);
                tell(p,"§6♫ 三轮全对！§f 你的回声琴小夜曲");
                sequence(v,[1,2,3,2,3,1].map(i=>[i,4]),(w,i,n)=>{
                    flash(w,n);
                    if(i===4)w.dimension.spawnParticle("mzc:gift_ribbons",w.center());
                });
            }
        });
    }
    // Expire an abandoned round even if nobody interacts again.
    const ticket=g.ticket={};
    system.runTimeout(()=>{
        if(games.get(key)===g&&g.ticket===ticket)games.delete(key);
    },300);
}
world.afterEvents.playerLeave.subscribe(({playerId})=>{
    for(const [key,g] of games)if(g.owner===playerId){
        games.delete(key);
        active.delete(key);
    }
});

function interact(e){
    if(e.cancel||e.itemStack||!e.block.typeId.startsWith("mzc:"))return;
    const b=e.block,id=b.typeId,p=e.player,sneak=p.isSneaking;
    if(b.permutation.getState(show)===undefined||(sneak&&id!==laptop))return;
    e.cancel=true;
    if(e.isFirstEvent===false)return;
    const d=b.dimension,l=b.location,hit=e.faceLocation;
    const x=(id===laptop||id===scale)?across(b,p,hit):0;
    system.run(()=>{
        try{
            if(!near(p,d,l)||!["creative","survival"].includes(String(p.getGameMode()).toLowerCase()))return;
            const a=d.getBlock(l);
            if(a?.typeId!==id)return;
            if(id===laptop)play(a,p,x,sneak);
            else if(id===scale)balance(a,x<=0);
            else if(id==="mzc:chest_0")chest(a);
            else gift(a);
        }catch{tell(p,"§7请靠近展品后再试。");}
    });
}

world.beforeEvents.playerInteractWithBlock.subscribe(interact);
