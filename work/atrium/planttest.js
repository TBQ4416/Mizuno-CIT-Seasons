// Drive the native item interaction rather than calling the pack's event handlers.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {BlockPermutation, BlockVolume, Direction, GameMode, ItemStack, system, world} from "@minecraft/server";

const wait=n=>new Promise(resolve=>system.runTimeout(resolve,n));
const check=(value,message)=>{ if (!value) throw Error(message); };
const log=text=>console.log("SEASONS "+text);
const grass="minecraft:short_grass", fern="minecraft:fern", meal="minecraft:bone_meal";

async function run() {
    const dim=world.getDimension("overworld");
    const at=(x,z,y=64)=>dim.getBlock({x,y,z});
    const p=spawnSimulatedPlayer({x:4.5,y:64,z:4.5,dimension:dim},"Grower",GameMode.Survival);
    try {
        await wait(10);
        const bag=p.getComponent("minecraft:inventory").container;
        async function use(target,item,amount=3,face=Direction.Up,prepare=()=>{}) {
            bag.clearAll();
            const stack=new ItemStack(item,amount);
            if (item.startsWith("mzc:")) stack.nameTag="Keep variant";
            bag.setItem(0,stack);
            p.selectedSlotIndex=0;
            p.teleport({x:target.x+.5,y:64,z:target.z+2.5},{rotation:{x:28,y:180}});
            await wait(4);
            const held=bag.getItem(0).typeId;
            if (item===grass || item===fern) check(held.startsWith("mzc:je_"),"not a custom placer "+held);
            prepare();
            p.useItemInSlotOnBlock(0,target.location,face);
            await wait(8);
            p.stopUsingItem();
            return bag.getItem(0)?.amount ?? 0;
        }

        const basin=at(6,6);
        basin.below().setType("minecraft:dirt");
        for (const wall of [basin.west(),basin.east(),basin.north(),basin.south()])
            wall.setType("minecraft:stone");
        let wet=0;
        for (const item of [grass,fern]) {
            for (const side of [false,true]) {
                basin.setType("minecraft:water");
                const n=await use(side ? basin.west() : basin.below(),item,3,
                    side ? Direction.East : Direction.Up);
                check(n===3 && basin.typeId==="minecraft:water",item+" replaced source water");
                wet++;
            }
            // Maintain a current with one source at the head of a short channel.
            const cell=at(12,6);
            for(let x=11;x<=14;x++) {
                at(x,6,63).setType("minecraft:dirt");
                at(x,5).setType("minecraft:stone");
                at(x,7).setType("minecraft:stone");
            }
            at(10,6).setType("minecraft:stone");
            at(15,6).setType("minecraft:stone");
            at(11,6).setType("minecraft:water");
            const left=await use(cell.below(),item,3,Direction.Up,()=>{
                cell.setPermutation(BlockPermutation.resolve("minecraft:flowing_water",{liquid_depth:1}));
                check(cell.isLiquid && cell.permutation.getState("liquid_depth")>0,"current fixture "+cell.typeId);
            });
            check(left===3 && cell.isLiquid,item+" replaced flowing water");
            wet++;
            const dry=at(7,6,65);
            dry.below().setType("minecraft:dirt");
            const n=await use(dry.below(),item);
            check(n===2 && dry.typeId.startsWith("mzc:je_"),"dry bank blocked "+n+" "+dry.typeId);
            dry.setType("minecraft:air");
        }
        // Waterlogged vegetation exposes its own ID instead of minecraft:water.
        for (const item of [grass,fern]) {
            const left=await use(basin.below(),item,3,Direction.Up,()=>{
                basin.setType("minecraft:seagrass");
                basin.setWaterlogged(true);
            });
            check(left===3 && basin.isWaterlogged && basin.typeId==="minecraft:seagrass","seagrass displaced");
            wet++;
        }
        // A named alternative bypasses normalisation in the player's inventory.
        for (const variant of ["mzc:je_grass_2","mzc:je_fern_4"]) {
            basin.setType("minecraft:water");
            const n=await use(basin.below(),variant);
            check(n===3 && basin.typeId==="minecraft:water","named variant in water");
            wet++;
        }
        const plot=new BlockVolume({x:14,y:64,z:14},{x:34,y:66,z:34});
        const soil=new BlockVolume({x:14,y:63,z:14},{x:34,y:63,z:34});
        const center=at(24,24), ground=center.below();
        function clear() {
            dim.fillBlocks(plot,"minecraft:air");
            dim.fillBlocks(soil,"minecraft:grass_block");
        }
        const designs=new Set();
        let grown=0, native=0;
        const variants=["mzc:je_grass_2","mzc:je_grass_3","mzc:je_fern_2","mzc:je_fern_3","mzc:je_fern_4"];
        function survey() {
            const view=dim.getBlocks(plot,{excludeTypes:["minecraft:air"]});
            let models=0;
            for (const loc of view.getBlockLocationIterator()) {
                const b=dim.getBlock(loc);
                if (b.typeId.startsWith("mzc:")) {
                    check(variants.includes(b.typeId),"unexpected variant "+b.typeId);
                    designs.add(b.typeId);
                    models++;
                }
                if (b.typeId===grass || b.typeId===fern) native++;
                if (b.typeId==="minecraft:tall_grass" || b.typeId==="minecraft:large_fern") {
                    const upper=b.permutation.getState("upper_block_bit");
                    const mate=upper ? b.below() : b.above();
                    check(mate.typeId===b.typeId && mate.permutation.getState("upper_block_bit")!==upper,
                        "split double plant");
                }
            }
            return models;
        }
        for (let i=0;i<20;i++) {
            clear();
            const creative=i%2===1;
            p.setGameMode(creative ? GameMode.Creative : GameMode.Survival);
            if (i>=16) ground.setType(i<18?"minecraft:moss_block":"minecraft:pale_moss_block");
            const a=at(22,24),b=at(23,24),c=at(25,24);
            a.setType(grass);
            b.setType(fern);
            c.setType("minecraft:poppy");
            const count=await use(ground,meal,1);
            check(count===(creative?1:0),"wrong ground bone meal count "+i);
            // Vanilla may turn an existing short plant into its taller form.
            if(i<16) check([grass,"minecraft:tall_grass"].includes(a.typeId) &&
                [fern,"minecraft:large_fern"].includes(b.typeId) && c.typeId==="minecraft:poppy","old plants re-rolled");
            grown+=survey();
        }
        check(native>0 && grown>0,"expected both native and model vegetation");
        log("bone meal "+grown+" models, "+native+" vanilla observations, "+[...designs].join(","));
        clear();
        center.setType("minecraft:poppy");
        await use(center,meal);
        check(center.typeId==="minecraft:poppy" && survey()===0,"flower propagation changed species");
        clear();
        p.addTag("mzc_keep_vanilla");
        await use(ground,meal);
        check(survey()===0,"opt-out changed plants");
        p.removeTag("mzc_keep_vanilla");
        for(const [small,tall] of [["mzc:je_grass_3","minecraft:tall_grass"],["mzc:je_fern_4","minecraft:large_fern"]]) {
            clear();
            center.setType(small);
            center.above().setType("minecraft:stone");
            check(await use(center,meal)===3 && center.typeId===small,"obstructed growth");
            center.above().setType("minecraft:air");
            check(await use(center,meal)===3 && center.typeId===tall && center.above().typeId===tall,"double growth");
        }
        return {wet,bonemeal:20};
    } finally {
        if (p.isValid) p.disconnect();
    }
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:planttest") run().then(r=>log("SUCCESS "+JSON.stringify(r))).catch(err=>log("FAIL "+err+" "+err.stack));
});
