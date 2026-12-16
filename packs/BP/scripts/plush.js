import {system,world} from "@minecraft/server";

const motion="mzc:bounce", voices={"rabbit":[["mob.rabbit.hurt"],["minecraft:carrot","minecraft:golden_carrot","minecraft:dandelion"],1.1,1.13],"lamb":[["mob.sheep.say","mob.sheep.say","mob.sheep.step"],["minecraft:wheat"],1.48,1],"sheep":[["mob.sheep.say","mob.sheep.say","mob.sheep.step"],["minecraft:wheat"],1.11,1],"creeper":[["mob.creeper.say","mob.creeper.say","mob.creeper.fuse"],["minecraft:music_disc_cat","minecraft:gunpowder"],1.34,1.4],"duck":[["mob.chicken.say","mob.chicken.plop"],["minecraft:wheat_seeds"],1.36,0.63],"snow":[["mob.snowgolem.hurt"],["minecraft:snowball"],1.2,1],"pig":[["mob.pig.say","mob.pig.eat"],["minecraft:carrot","minecraft:potato","minecraft:beetroot"],1.16,0.7]}, cast={"mzc:white_wool_0":"sheep","mzc:orange_wool_0":"sheep","mzc:magenta_wool_0":"sheep","mzc:light_blue_wool_0":"sheep","mzc:yellow_wool_0":"sheep","mzc:lime_wool_0":"sheep","mzc:pink_wool_0":"sheep","mzc:gray_wool_0":"sheep","mzc:light_gray_wool_0":"sheep","mzc:cyan_wool_0":"sheep","mzc:purple_wool_0":"sheep","mzc:blue_wool_0":"sheep","mzc:brown_wool_0":"sheep","mzc:green_wool_0":"sheep","mzc:red_wool_0":"sheep","mzc:black_wool_0":"sheep","mzc:white_wool_0a":"lamb","mzc:rabbit_hide_1":"rabbit","mzc:rabbit_hide_1a":"rabbit","mzc:rabbit_hide_1b":"rabbit","mzc:rabbit_hide_1c":"rabbit","mzc:rabbit_hide_1d":"rabbit","mzc:rabbit_hide_1e":"rabbit","mzc:creeper_head_0":"creeper","mzc:creeper_head_1":"creeper","mzc:creeper_head_2":"creeper","mzc:egg_1":"duck","mzc:egg_2":"duck","mzc:raw_porkchop_4":"pig","mzc:snow_block_0":"snow"};
const pitches=[0,2,4,7,9,12,9,7];
const guide=new Set(["minecraft:feather","minecraft:compass","minecraft:paper"]);
function sound(b,id,volume,pitch){
    try{b.dimension.playSound(id,b.center(),{volume,pitch});}catch{}
}
// The block itself owns the current pose. Never schedule ticks on resting toys.
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    r.registerCustomComponent("mzc:rebound",{
        onTick({block:b}){
            const p=b.permutation,j=p.getState(motion);
            if(j)b.setPermutation(p.withState(motion,j===15?0:j+1));
        }
    });
});
function play(b,kind,mode,note=0){
    const p=b.permutation;
    if(p.getState(motion)!==0)return false;
    const [calls,favorite,base,top]=voices[kind];
    b.setPermutation(p.withState(motion,1));
    if(mode==="soft")return true;
    if(mode==="band"){
        sound(b,"note.harp",.66,.72*2**(pitches[note]/12));
        return true;
    }
    // Only short, nonfatal vanilla calls. The sound event picks the sample.
    const call=calls[Math.floor(Math.random()*calls.length)];
    sound(b,call,kind==="rabbit"?.92:.50,base*(.92+.17*Math.random()));
    if(mode!=="treat")return true;
    const d=b.dimension,l=b.location,id=b.typeId;
    system.runTimeout(()=>{
        try{
            const a=d.getBlock(l);
            if(a?.typeId!==id||!a.permutation.getState(motion))return;
            d.spawnParticle("minecraft:heart_particle",{x:l.x+.5,y:l.y+top+.33,z:l.z+.5});
        }catch{}
    },6);
    system.runTimeout(()=>{
        try{
            const a=d.getBlock(l);
            if(a?.typeId===id&&a.permutation.getState(motion)===0){
                a.setPermutation(a.permutation.withState(motion,1));
                sound(a,"note.chime",.36,1.42);
            }
        }catch{}
    },19);
    return true;
}
// A bounded scan on a deliberate note-block tap. Offset order breaks ties so
// the same arrangement always plays in the same order, even across chunks.
function chorus(b){
    const d=b.dimension,l=b.location;
    const list=[];
    for(let z=-4;z<=4;z++)for(let x=-4;x<=4;x++){
        if(!x&&!z||x*x+z*z>16)continue;
        try{
            const at={x:l.x+x,y:l.y,z:l.z+z},v=d.getBlock(at)?.typeId;
            if(cast[v])list.push([x*x+z*z,at,v]);
        }catch{}
    }
    list.sort((a,b)=>a[0]-b[0]).slice(0,7).forEach(([,at,type],j)=>{
        system.runTimeout(()=>{
            try{
                const a=d.getBlock(at);
                if(a?.typeId===type)play(a,cast[type],"band",j+1);
            }catch{}
        },4*(j+1));
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(e=>{
    if(e.cancel)return;
    const b=e.block,id=b.typeId,kind=cast[id];
    if(!kind)return;
    const p=e.player,h=e.itemStack?.typeId,sneak=p.isSneaking;
    if(h==="mzc:rotator"||sneak&&h||guide.has(h)&&p.hasTag("mzc_gallery_user"))return;
    e.cancel=true;
    if(e.isFirstEvent===false)return;
    const mode=sneak?"soft":h==="minecraft:noteblock"||h==="minecraft:note_block"?"band":
        voices[kind][1].includes(h)?"treat":"tap";
    const d=b.dimension,l=b.location;
    system.run(()=>{
        try{
            if(!p.isValid||p.dimension.id!==d.id||!["creative","survival"].includes(String(p.getGameMode()).toLowerCase()))return;
            const a=d.getBlock(l),v=p.location;
            if(a?.typeId===id&&(v.x-l.x-.5)**2+(v.y-l.y-.5)**2+(v.z-l.z-.5)**2<=64){
                if(play(a,kind,mode)&&mode==="band")chorus(a);
            }
        }catch{}
    });
});
