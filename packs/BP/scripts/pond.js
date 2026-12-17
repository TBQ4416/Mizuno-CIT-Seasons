import {system, world} from "@minecraft/server";

const rod="mzc:fishing_rod_1", pose="mzc:leap";
const pitchByFish=new Map([
    ["mzc:bucket_of_cod_0",.89],
    ["mzc:bucket_of_salmon_0",.75],
    ["mzc:bucket_of_pufferfish_0",1],
    ["mzc:bucket_of_tropical_fish_0",1.12],
    ["mzc:bucket_of_tropical_fish_1",1.34]
]);
const motion=new Map();
const address=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z);
const nearby=(p,b)=>p.isValid&&p.dimension.id===b.dimension.id&&distance(p.location,b.center())<7;
const allowed=p=>["creative","survival"].includes(String(p.getGameMode()).toLowerCase());
const empty=p=>!p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex);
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
    const pitch=fishing?1:pitchByFish.get(id);
    const poses=[1,2,3,2,1,0];
    function frame(i){
        if(motion.get(key)!==token)return;
        try{
            const a=d.getBlock(at);
            if(a?.typeId!==id)return void motion.delete(key);
            set(a,poses[i]);
            if(fishing){
                if(i===1)play(a,"entity.fishing_bobber.throw",1.15);
                if(i===2){
                    for(const dx of [-.12,0,.12]){
                        d.spawnParticle("mzc:pond_foam",{x:a.x+.5+dx,y:a.y+.3,z:a.z+.5});
                    }
                    play(a,"note.bell",1.5,.5);
                }
            }else{
                if(i===0||i===5)spray(a);
                if(i===1)play(a,"bubble.pop",pitch*1.2);
                if(i===5)play(a,"mob.fishing_bobber.splash",pitch,.32);
            }
            if(i===5)motion.delete(key);
            else system.runTimeout(()=>frame(i+1),i===2?6:2);
        }catch{motion.delete(key);}
    }
    frame(0);
}

function clear({block}){
    motion.delete(address(block));
}

function interact(e){
    if(e.cancel||e.itemStack||(e.block.typeId!==rod&&!pitchByFish.has(e.block.typeId)))return;
    e.cancel=true;
    if(e.isFirstEvent===false)return;
    const p=e.player, d=e.block.dimension, at=e.block.location, kind=e.block.typeId;
    system.run(()=>{
        if(!d.isChunkLoaded(at))return;
        const b=d.getBlock(at);
        if(b?.typeId===kind&&nearby(p,b)&&allowed(p)&&empty(p))animate(b);
    });
}

world.beforeEvents.playerInteractWithBlock.subscribe(interact);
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
