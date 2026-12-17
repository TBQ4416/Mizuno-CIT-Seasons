import {system, world} from "@minecraft/server";
import {stamp} from "./post.js";

const rod="mzc:fishing_rod_1", pose="mzc:leap";
const fish=new Map([
    ["mzc:bucket_of_cod_0",["鳕鱼",.89]],
    ["mzc:bucket_of_salmon_0",["鲑鱼",.75]],
    ["mzc:bucket_of_pufferfish_0",["河豚",1]],
    ["mzc:bucket_of_tropical_fish_0",["橙色热带鱼",1.12]],
    ["mzc:bucket_of_tropical_fish_1",["青色热带鱼",1.34]]
]);
const motion=new Map(), lines=new Map(), taps=new Map();
const address=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z);
const nearby=(p,b)=>p.isValid&&p.dimension.id===b.dimension.id&&distance(p.location,b.center())<7;
const allowed=p=>["creative","survival"].includes(String(p.getGameMode()).toLowerCase());
const empty=p=>!p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex);
const tell=(p,msg)=>p.onScreenDisplay.setActionBar(msg);
const play=(b,id,pitch=1,volume=.42)=>b.dimension.playSound(id,b.center(),{pitch,volume});
const spray=b=>b.dimension.spawnParticle("mzc:pond_splash",{x:b.x+.5,y:b.y+.71,z:b.z+.5});

function set(b,n){
    const perm=b.permutation;
    if(perm.getState(pose)!==n)b.setPermutation(perm.withState(pose,n));
}

// Baked poses preserve the original four yaw meshes and the block's facing.
// Breaks invalidate pending callbacks, even for an identical block at that spot.
function animate(b){
    const key=address(b), d=b.dimension, at=b.location, id=b.typeId, token={};
    if(motion.has(key))return;
    motion.set(key,token);
    const fishing=id===rod;
    const pitch=fishing?1:fish.get(id)[1];
    const poses=[1,2,3,2,1,0];
    function frame(i){
        if(motion.get(key)!==token)return;
        try{
            const a=d.getBlock(at);
            if(a?.typeId!==id)return void motion.delete(key);
            set(a,poses[i]);
            if(fishing){
                if(i===2)play(a,"entity.fishing_bobber.throw",1.15);
            }else{
                if(i===0||i===5)spray(a);
                if(i===1)play(a,"bubble.pop",pitch*1.2);
                if(i===5)play(a,"mob.fishing_bobber.splash",pitch,.32);
            }
            if(i===5)motion.delete(key);
            else system.runTimeout(()=>frame(i+1),i===2?4:2);
        }catch{motion.delete(key);}
    }
    frame(0);
}

function clear({block}){
    const key=address(block);
    motion.delete(key);
    for(const [id,g] of lines)if(g.rod===key||g.bucket===key)lines.delete(id);
}

function cast(p,b,g){
    const id=p.id, d=b.dimension, at=b.location, type=b.typeId;
    const delay=30+Math.floor(Math.random()*31);
    g.bucket=address(b);
    tell(p,"§b水面泛起了泡泡… §f铃响再点同一个鱼桶");
    play(b,"bubble.up",.95);
    function ripple(t){
        if(lines.get(id)!==g)return;
        try{
            const a=d.getBlock(at);
            if(a?.typeId!==type||!nearby(p,a)||!allowed(p)||d.getBlock(g.at)?.typeId!==rod){
                lines.delete(id);
                return;
            }
            if(t===delay){
                g.bite=system.currentTick;
                play(a,"note.bell",1.5,.68);
                spray(a);
                tell(p,"§e咬钩了！ §f快点鱼桶收线！");
            }
            if(t>=delay+40){
                lines.delete(id);
                tell(p,"§7慢了一点，小鱼溜走了。再点鱼竿试试。");
                animate(a);
                return;
            }
            // The bubbles trace a tightening spiral up to the bite.
            const r=.24-.1*Math.min(1,t/delay);
            d.spawnParticle("mzc:pond_foam",{x:at.x+.5+r*Math.cos(t*.26),
                y:at.y+.61,z:at.z+.5+r*Math.sin(t*.26)});
            const dt=t<delay?Math.min(4,delay-t):4;
            system.runTimeout(()=>ripple(t+dt),dt);
        }catch{lines.delete(id);}
    }
    ripple(0);
}

function tap(p,b,sneak){
    const id=p.id, g=lines.get(id), key=address(b);
    if(sneak){
        if(g){lines.delete(id);tell(p,"§7已收起钓竿");}
        return;
    }
    if(b.typeId===rod){
        const ready={rod:key,at:b.location,dim:b.dimension.id};
        lines.set(id,ready);
        system.runTimeout(()=>{
            if(lines.get(id)===ready&&!ready.bucket)lines.delete(id);
        },300);
        animate(b);
        tell(p,"§6钓竿就绪 §f15 秒内空手点附近的鱼桶 · 潜行点按退出");
        return;
    }
    if(!g){animate(b);return;}
    if(g.dim!==b.dimension.id||distance(g.at,b.location)>9||b.dimension.getBlock(g.at)?.typeId!==rod){
        lines.delete(id);
        tell(p,"§7请在钓竿旁 9 格内抛线。");
        animate(b);
        return;
    }
    if(!g.bucket){
        if([...lines.values()].some(line=>line.bucket===key)){
            tell(p,"§7这桶正在垂钓，试试旁边的鱼桶吧。");
            return;
        }
        cast(p,b,g);
        return;
    }
    if(key!==g.bucket){tell(p,"§7请点刚才抛线的鱼桶。");return;}
    lines.delete(id);
    if(g.bite===undefined||system.currentTick-g.bite>=40){
        play(b,"bubble.pop",.72);
        tell(p,"§7鱼儿躲开了。再点钓竿，听到铃声再收线。");
        return;
    }
    const [species,pitch]=fish.get(b.typeId);
    const perfect=system.currentTick-g.bite<=12;
    animate(b);
    play(b,"random.orb",pitch);
    tell(p,(perfect?"§6漂亮的一竿！":"§a钓到了！")+" §f"+species+"跃出水面，又游回去了。");
    stamp(p,"fish");
}

function interact(e){
    if(e.cancel||e.itemStack||(e.block.typeId!==rod&&!fish.has(e.block.typeId)))return;
    e.cancel=true;
    if(e.isFirstEvent===false)return;
    const p=e.player, d=e.block.dimension, at=e.block.location, kind=e.block.typeId, sneak=p.isSneaking;
    // Empty hands can report via either event path. Count a tap once.
    if(system.currentTick-(taps.get(p.id)??-10)<5)return;
    taps.set(p.id,system.currentTick);
    system.run(()=>{
        try{
            const b=d.getBlock(at);
            if(b?.typeId===kind&&nearby(p,b)&&allowed(p)&&empty(p))tap(p,b,sneak);
        }catch{lines.delete(p.id);}
    });
}

world.beforeEvents.playerInteractWithBlock.subscribe(interact);
world.afterEvents.playerLeave.subscribe(({playerId})=>{lines.delete(playerId);taps.delete(playerId);});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    r.registerCustomComponent("mzc:pond",{
        onPlace:clear,onBreak:clear,
        onPlayerInteract({player,block}){
            if(player&&empty(player))interact({player,block});
        }
    });
    r.registerCustomComponent("mzc:pond_reset",{
        onTick({block}){if(!motion.has(address(block)))set(block,0);}
    });
});
