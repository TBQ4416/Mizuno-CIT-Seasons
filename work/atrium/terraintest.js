import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction, GameMode, ItemStack, system, world} from "@minecraft/server";
const wait=n=>new Promise(done=>system.runTimeout(done,n));
const log=s=>console.log("SEASONS "+s);
const check=(ok,why)=>{if (!ok) throw Error(why);};
const path="mzc:ctm_grass_path";
async function run(){
    const dimension=world.getDimension("overworld");
    const at=(x,z)=>dimension.getBlock({x,y:64,z});
    const b=at(12,12);
    dimension.runCommand("fill 4 63 4 26 63 26 grass_block");
    // A pre-existing path must change on approach, old grass and fern must not.
    for (let x=6;x<10;x++) at(x,9).setType("minecraft:grass_path");
    at(6,8).setType("minecraft:short_grass");
    at(7,8).setType("minecraft:fern");
    const p=spawnSimulatedPlayer({dimension,x:12.5,y:64,z:14.5},"Roads",GameMode.Survival);
    try {
        const bag=p.getComponent("inventory").container;
        p.setRotation({x:20,y:180});
        async function use(item,base,face=Direction.Up,amount=1) {
            bag.clearAll();
            bag.setItem(0,new ItemStack("minecraft:"+item,amount));
            p.selectedSlotIndex=0;
            await wait(8);
            if (item==="grass_path") check(bag.getItem(0)?.typeId===path,"path must convert in inventory");
            p.useItemInSlotOnBlock(0,base.location,face);
            if (item==="grass_path") check(b.typeId===path,"no intermediate vanilla path");
            await wait(6);
            p.stopUsingItem();
            return bag.getItem(0);
        }
        await wait(16);
        check(at(6,9).typeId===path && at(9,9).typeId===path,"approach");
        check(at(6,8).typeId==="minecraft:short_grass" && at(7,8).typeId==="minecraft:fern","no plant scan");
        check(at(6,9).permutation.getState("mzc:path_a")===1,"east path join");
        at(7,9).setType("minecraft:air");
        await wait(4);
        const isolated=at(6,9).permutation;
        check([0,47,48].includes(isolated.getState("mzc:path_a")+8*isolated.getState("mzc:path_b")),"removed join");
        b.setType("minecraft:grass_path");
        dimension.placeFeature("mzc:ctm_path_column",b.above().location,false);
        check(b.typeId===path,"worldgen feature");
        b.setType("minecraft:grass_block");
        dimension.placeFeature("mzc:ctm_path_column",b.above().location,false);
        check(b.typeId==="minecraft:grass_block","feature changed grass");
        const shovel=await use("iron_shovel",b);
        check(b.typeId===path && shovel.getComponent("durability").damage===1,"shovel");
        for (const [face,cover] of [[Direction.Down,"air"],[Direction.Up,"red_carpet"],[Direction.Up,"water"]]){
            b.above().setType("minecraft:"+cover);
            const hoe=await use("iron_hoe",b,face);
            check(b.typeId===path && hoe.getComponent("durability").damage===0,"blocked hoe "+cover);
            b.above().setType("minecraft:air");
        }
        const hoe=await use("iron_hoe",b,Direction.South);
        check(b.typeId==="minecraft:farmland" && hoe.getComponent("durability").damage===1,"side till");
        b.setType("minecraft:air");
        await use("grass_path",b.below());
        check(b.typeId===path,"path placement");
        b.above().setType("minecraft:glass");
        await wait(4);
        check(b.typeId==="minecraft:dirt","covered path");
        b.above().setType("minecraft:air");
        p.setGameMode(GameMode.Creative);
        b.setType(path);
        const creative=await use("iron_hoe",b);
        check(b.typeId==="minecraft:farmland" && !creative.getComponent("durability").damage,"creative till");
        p.setGameMode(GameMode.Survival);
        const slabs=["quartz","brick","birch","nether_brick","red_nether_brick","mossy_stone_brick"];
        for (const name of slabs) {
            const item=name+"_slab", id="mzc:ctm_"+name+"_double_slab";
            b.setType("minecraft:air");
            const first=await use(item,b.below(),Direction.Up,2);
            check(b.typeId==="minecraft:"+item && first.amount===1,"single "+name);
            const left=await use(item,b);
            check(b.typeId===id && !left,"double "+name);
            const n=name==="quartz"?b.east():b.above();
            n.setType(id);
            await wait(6);
            check(name==="quartz"?Object.values(b.permutation.getAllStates()).some(Boolean):
                b.permutation.getState("mzc:vertical_join")===1,"slab join "+name);
            n.setType("minecraft:air");
        }
        const columns=["sandstone","red_sandstone","chiseled_sandstone","chiseled_red_sandstone","chiseled_stone_bricks"];
        for (const name of columns) {
            b.setType("minecraft:air");
            await use(name,b.below());
            check(b.typeId==="mzc:ctm_"+name,"conversion "+name);
            b.above().setType(b.typeId);
            b.above(2).setType(b.typeId);
            await wait(4);
            for(const [cell,join] of [[b,1],[b.above(),3],[b.above(2),2]]) {
                check(cell.permutation.getState("mzc:vertical_join")===join,"column "+name+" "+join);
            }
            b.above().setType("minecraft:air");
            b.above(2).setType("minecraft:air");
            await wait(3);
            check(b.permutation.getState("mzc:vertical_join")===0,"column break "+name);
        }
        b.setType("minecraft:water");
        await use("brick_wall",b.below());
        check(b.typeId==="mzc:je_brick_wall" && b.isWaterlogged,"waterlogged wall");
        const arms=[b.north(),b.east(),b.south(),b.west()];
        for(let i=0;i<16;i++){
            arms.forEach((arm,j)=>arm.setType(i&(1<<j)?"mzc:je_cobblestone_wall":"minecraft:air"));
            await wait(5);
            check(b.permutation.getState("mzc:wall_mask")===i && b.isWaterlogged,"wall mask "+i);
        }
        b.above().setType(b.typeId);
        await wait(4);
        check(b.permutation.getState("mzc:wall_profile")===2,"stacked wall");
        b.east().setType("minecraft:oak_fence");
        await wait(5);
        check(!b.east().permutation.getState("minecraft:connection_west") &&
              b.permutation.getState("mzc:wall_mask")===13,"fence separation");
        b.east().setType("minecraft:cobblestone_wall");
        await wait(6);
        check(b.east().permutation.getState("wall_connection_type_west")!=="none" &&
              b.permutation.getState("mzc:wall_mask")===15,"reciprocal wall");
        for(const id of ["mzc:terracotta","mzc:terracotta_blue","mzc:glass_blue"]){
            b.east().setType(id);
            await wait(5);
            check(b.permutation.getState("mzc:wall_mask")===15,"wall did not join "+id);
        }
        b.east().setType("minecraft:air");
        await wait(5);
        check(b.permutation.getState("mzc:wall_mask")===13,"wall did not disconnect");
        return {slabs:slabs.length,columns:columns.length,wallMasks:16,paths:true};
    } finally {if (p.isValid) p.disconnect();}
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if (e.id==="seasons:terraintest") run().then(r=>log("SUCCESS "+JSON.stringify(r))).catch(err=>log("FAIL "+err+" "+err.stack));
});
