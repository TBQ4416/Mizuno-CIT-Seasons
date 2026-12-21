// Observe each tick: restoring the old tile after looking away is not enough.
// A custom path must keep its ID and both texture states until actual use.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction,EnchantmentTypes,GameMode,ItemStack,system,world} from "@minecraft/server";
const wait=n=>new Promise(done=>system.runTimeout(done,n));
const log=s=>console.log("SEASONS "+s);
const check=(ok,why)=>{if(!ok)throw Error(why);};
const path="mzc:ctm_grass_path";
const aim=(p,b,height=.92)=>p.lookAtLocation({x:b.x+.5,y:b.y+height,z:b.z+.5});
const inventory=p=>p.getComponent("inventory").container;
function equip(p,item="iron_hoe") {
    inventory(p).setItem(0,new ItemStack("minecraft:"+item));
    p.selectedSlotIndex=0;
}
function wear(p) {
    const item=inventory(p).getItem(0);
    return item.getComponent("durability").damage;
}
function tile(b){
    return [b.typeId,b.permutation.getState("mzc:path_a"),b.permutation.getState("mzc:path_b")].join("/");
}
async function run(){
    const dimension=world.getDimension("overworld");
    dimension.runCommand("fill 7 63 7 18 63 18 stone");
    const b=dimension.getBlock({x:12,y:64,z:12});
    b.setType(path);
    b.east().setType(path);
    const spawn=(name,z)=>spawnSimulatedPlayer({dimension,x:12.5,y:64,z},name,GameMode.Survival);
    const p=spawn("Till",14.5);
    const swings=[];
    const listen=e=>{
        if(e.player.id===p.id && e.heldItemStack?.typeId.endsWith("_hoe")) swings.push(e.swingSource);
    };
    world.afterEvents.playerSwingStart.subscribe(listen);
    let other;
    const pair=()=>tile(b)+","+tile(b.east());
    async function steady(n){
        const before=pair();
        check(b.typeId===path && b.east().typeId===path,"expected custom road");
        for(let i=0;i<n;i++){
            await wait(1);
            check(pair()===before,"looking changed a block or texture: "+before+" -> "+pair());
        }
    }
    async function till(face,creative=false,tool="iron_hoe",enchanted=false,source=path) {
        const native=source==="minecraft:grass_block";
        const held=new ItemStack("minecraft:"+tool);
        if (enchanted) held.getComponent("enchantable").addEnchantment({
            type:EnchantmentTypes.get("efficiency"),level:3
        });
        inventory(p).setItem(0,held);
        p.selectedSlotIndex=0;
        aim(p,b,face===Direction.Up ? .92 : .45);
        if(native) await wait(10);
        else await steady(10);
        const ray=p.getBlockFromViewDirection({maxDistance:5,includePassableBlocks:true});
        check(ray?.block.typeId===source && ray.face===face,"not targeting "+source+" face "+face);
        check(inventory(p).getItem(0).typeId===held.typeId,"held ID changed before use");
        const start=swings.length;
        p.useItemInSlotOnBlock(0,b.location,face);
        await wait(6);
        p.stopUsingItem();
        const events=swings.slice(start);
        check(native ? events.length===1 && events[0]==="UseItem" : events.length===0,
              source+" "+tool+" unexpected swing input "+JSON.stringify(events));
        check(b.typeId==="minecraft:farmland","farmland was overwritten");
        check(wear(p)===(creative?0:1),"incorrect durability");
        const result=inventory(p).getItem(0);
        check(result.typeId===held.typeId,"held ID changed after use");
        const level=result.getComponent("enchantable").getEnchantment("efficiency")?.level;
        check(level===(enchanted?3:undefined),"enchantment changed");
        check(b.east().typeId===path,"changed next tile");
        p.selectedSlotIndex=1;
        await wait(3);
    }
    try{
        await wait(12);
        check(b.permutation.getState("mzc:path_a")===1,"expected east join");
        aim(p,b);
        await steady(8);
        equip(p);
        await steady(10);
        aim(p,b.east());
        await steady(12);
        aim(p,b);
        other=spawn("Second",10.5);
        equip(other,"diamond_hoe");
        aim(other,b);
        await steady(15);
        p.selectedSlotIndex=1;
        await steady(4);
        other.disconnect();
        await steady(5);
        check(wear(p)===0 && !swings.length,"looking used the hoe");
        b.west().setType("minecraft:observer");
        equip(p);
        aim(p,b);
        await steady(8);
        b.west().setType("minecraft:air");
        b.above().setType("minecraft:red_carpet");
        await steady(5);
        b.above().setType("minecraft:air");
        await steady(8);
        b.setType("minecraft:stone");
        p.selectedSlotIndex=1;
        await wait(4);
        check(b.typeId==="minecraft:stone","overwrote another player's edit");
        // The animation controller must not manufacture a swing for a failed use.
        equip(p);
        p.useItemInSlotOnBlock(0,b.location,Direction.Up);
        await wait(7);
        p.stopUsingItem();
        check(!swings.length && wear(p)===0 && b.typeId==="minecraft:stone","invalid till was accepted");
        for(const material of ["wooden","stone","copper","iron","golden","diamond","netherite"]){
            for (const enchanted of [false,true]){
                for(const source of ["minecraft:grass_block",path]){
                    b.setType(source);
                    await wait(6);
                    await till(Direction.Up,false,material+"_hoe",enchanted,source);
                }
            }
        }
        for(const source of ["minecraft:grass_block",path]){
            b.setType(source);
            await wait(6);
            await till(Direction.South,false,"iron_hoe",false,source);
        }
        p.setGameMode(GameMode.Creative);
        for(const source of ["minecraft:grass_block",path]){
            b.setType(source);
            await wait(6);
            await till(Direction.Up,true,"iron_hoe",false,source);
        }
        check(swings.length===16,"one UseItem per successful vanilla till expected");
        // A server-side event count cannot verify first-person rendering.
        return {uses:32,nativeSwings:swings.length,viewers:2,stable:true};
    }finally{
        world.afterEvents.playerSwingStart.unsubscribe(listen);
        if(other?.isValid)other.disconnect();
        if(p.isValid)p.disconnect();
    }
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:hoetest")run().then(r=>log("SUCCESS "+JSON.stringify(r))).catch(err=>log("FAIL "+err+" "+err.stack));
});
