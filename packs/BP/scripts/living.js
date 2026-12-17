import { world, system, BlockPermutation } from "@minecraft/server";
import {feedback} from "./feedback.js";
const foods={"je_cake":[7,false,2],"je_cake_1":[7,false,2],"je_cake_2":[7,false,2],"bread_0":[5,false,1],"bread_1":[4,true,1],"bread_2":[2,true,2],"bread_3":[2,true,2],"bread_4":[3,true,1],"bread_5":[4,true,1],"cookie_1":[6,true,1],"cake_0":[3,true,2],"cake_0a":[3,true,2],"cake_0b":[3,true,2],"cake_1":[7,false,2],"cake_2":[4,true,2],"pumpkin_pie_0":[4,true,2],"baked_potato_0":[2,true,2],"beetroot_soup_0":[3,true,2],"rabbit_stew_0":[3,true,2],"mushroom_stew_0":[3,true,2],"cooked_chicken_0":[4,true,2],"cooked_cod_0":[3,false,2],"cooked_mutton_0":[3,true,2],"cooked_porkchop_0":[4,true,2],"cooked_rabbit_0":[3,true,2],"cooked_salmon_0":[3,true,2],"steak_0":[3,true,2],"egg_4":[2,true,2],"egg_4a":[2,true,1],"egg_5":[3,true,2],"egg_5a":[3,true,2]};
const lamps={"skeleton_skull_0":14,"lantern_0":13,"lantern_0_top":13,"glowstone_0":15,"torch_0":13,"torch_0_wall":13,"torch_0a":13,"torch_0a_wall":13,"torch_1":13,"torch_1_wall":13,"torch_2":13,"torch_2_wall":13,"torch_3":13,"torch_3_wall":13,"torch_3a":13,"torch_3a_wall":13,"torch_3b":13,"torch_3b_wall":13,"torch_4":13,"torch_4_wall":13,"torch_4a":13,"torch_4a_wall":13,"torch_4b":13,"torch_4b_wall":13,"torch_5":13,"torch_5_wall":13,"torch_5a":13,"torch_5a_wall":13,"torch_6":13,"torch_6_wall":13,"torch_7":13,"torch_7_wall":13,"torch_8":15,"torch_8_wall":15,"torch_9":11,"torch_9_wall":11,"lantern_1":13,"lantern_1a":13,"lantern_1b":13,"lantern_2":13,"lantern_2a":13,"lantern_2b":13,"lantern_3":13,"lantern_3a":13,"lantern_3b":13,"painting_decor_41":11};
const dirs={north:[0,-1],east:[1,0],south:[0,1],west:[-1,0]};
const facing="minecraft:cardinal_direction", part="minecraft:multi_block_part", vertical="minecraft:vertical_half";
const toast=new Set(["bread_6","bread_6a"]);
const locks=new Set(), active=new Set();
function tell(player,message){try{feedback(player,message);}catch{}}
function play(b,id,pitch=1){try{b.dimension.playSound(id,b.center(),{volume:0.75,pitch});}catch{}}
function same(p,q){return p.type.id===q.type.id && Object.entries(p.getAllStates()).every(([k,v])=>q.getState(k)===v);}
function light(b,player) {
    const p=b.permutation, lit=!p.getState("mzc:lit");
    const i=p.getState(part);
    let mate;
    if(i!==undefined){
        const [dx,dz]=dirs[p.getState(facing)],s=i===0?1:-1,at=b.location;
        mate=b.dimension.getBlock({x:at.x+s*dx,y:at.y,z:at.z+s*dz});
        if(!mate||mate.typeId!==b.typeId||mate.permutation.getState(part)!==1-i||mate.permutation.getState(facing)!==p.getState(facing)){
            tell(player,"§e请先补齐灯串。");return;
        }
    }
    b.setPermutation(p.withState("mzc:lit",lit));
    if(mate)mate.setPermutation(mate.permutation.withState("mzc:lit",lit));
    play(b,lit?"fire.ignite":"random.fizz",lit?1.24:1.8);
}
function spend(player,id,creative,apply){
    if(creative){apply();return true;}
    const bag=player.getComponent("minecraft:inventory")?.container,slot=player.selectedSlotIndex;
    const stack=bag?.getItem(slot);
    if(stack?.typeId!==id || stack.amount<1)return false;
    const old=stack.clone();
    if(stack.amount>1){stack.amount--;bag.setItem(slot,stack);}else bag.setItem(slot);
    try{apply();return true;}catch(err){bag.setItem(slot,old);throw err;}
}
function eat(b,player,creative,held){
    const [total,tray,points]=foods[b.typeId.slice(4)],p=b.permutation, bites=p.getState("mzc:bites");
    if(bites>=total){
        if(held===b.typeId&&spend(player,held,creative,()=>b.setPermutation(p.withState("mzc:bites",0))))play(b,"random.pop");
        else tell(player,"§7手持同款料理点击空盘即可补餐。");
        return;
    }
    const hunger=player.getComponent("minecraft:player.hunger");
    if(!creative&&(!hunger||hunger.currentValue>=20)){tell(player,"§7吃饱了，留到下一餐吧。");return;}
    const left=total-bites-1;
    if(!left&&!tray)b.setType("minecraft:air");
    else b.setPermutation(p.withState("mzc:bites",bites+1));
    if(!creative){
        const next=Math.min(20,hunger.currentValue+points);
        hunger.setCurrentValue(next);
        const sat=player.getComponent("minecraft:player.saturation");
        if(sat)sat.setCurrentValue(Math.min(next,sat.currentValue+points*.2));
    }
    play(b,"random.eat",.9+Math.random()*.25);
    tell(player,left?"§6剩余 "+left+" / "+total+" 份":tray?"§7用同款料理可以补满空盘。":"§6最后一口！");
}
function pop(b){
    const dim=b.dimension,p=b.location,id=b.typeId,key=[dim.id,p.x,p.y,p.z].join("/");
    if(active.has(key))return;
    active.add(key);
    const frames=[1,2,3,4,5,0],delay=[2,27,1,2,2];
    function frame(i){
        try{
            const next=dim.getBlock(p);
            if(next?.typeId!==id || (i>0&&next.permutation.getState("mzc:toast")!==frames[i-1]))return active.delete(key);
            next.setPermutation(next.permutation.withState("mzc:toast",frames[i]));
            if(i===0)play(next,"random.click",.76);
            if(i===2)play(next,"random.pop",1.29);
            if(i===5){play(next,"random.orb",1.72);active.delete(key);}
            else system.runTimeout(()=>frame(i+1),delay[i]);
        }catch{active.delete(key);}
    }
    frame(0);
}
function use(b,player,creative,held){
    const p=b.permutation,n=b.typeId.slice(4);
    if(lamps[n])light(b,player);
    else if(foods[n])eat(b,player,creative,held);
    else if(toast.has(n))pop(b);
}
world.beforeEvents.playerInteractWithBlock.subscribe(e=>{
    const b=e.block,held=e.itemStack?.typeId,player=e.player;
    if(e.cancel||!b.typeId.startsWith("mzc:")||held==="mzc:rotator"||player.isSneaking)return;
    if(["minecraft:compass","minecraft:paper","minecraft:feather"].includes(held)&&player.hasTag("mzc_gallery_user"))return;
    const n=b.typeId.slice(4),was=b.permutation;
    if(!lamps[n]&&!foods[n]&&!toast.has(n))return;
    const pos=b.location,dim=b.dimension,id=player.id;
    e.cancel=true;
    if(e.isFirstEvent===false||locks.has(id))return;
    locks.add(id);system.runTimeout(()=>locks.delete(id),3);
    system.run(()=>{
        try{
            if(!player.isValid||player.dimension.id!==dim.id)return;
            const mode=String(player.getGameMode()).toLowerCase();
            if(!["survival","creative"].includes(mode))return;
            const block=dim.getBlock(pos),a=player.location;
            if(!block||!same(was,block.permutation)||(a.x-pos.x-.5)**2+(a.y-pos.y-.5)**2+(a.z-pos.z-.5)**2>64)return;
            use(block,player,mode==="creative",held);
        }catch{tell(player,"§e装饰已变动，请重新点击。");}
    });
});
