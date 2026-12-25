// This driver clicks real inventory slots. It never imports the decoration's
// handlers or writes the pose properties it checks.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {BlockPermutation, BlockTypes, Direction, EnchantmentTypes, GameMode, ItemStack, system, world} from "@minecraft/server";

const forms=["spruce_leaves_0","spruce_leaves_1","spruce_leaves_1a","birch_leaves_2",
             "birch_leaves_2a","oak_leaves_2","oak_leaves_2a"].map(id=>"mzc:"+id);
const red=1, spin="mzc:rotator", tilt="mzc:wall_rotator", cut="minecraft:shears";
const leaves="minecraft:oak_leaves", other="minecraft:spruce_leaves";
const trim="mzc:leaf_trim", art="mzc:wall_art", dirs=["north","east","south","west"];
const facing="minecraft:cardinal_direction", turn="mzc:turn";
const spot={x:8,y:66,z:8}, south={...spot,z:9}, side={...spot,x:6}, stand={x:8.5,y:64,z:11.5};
const oak=5, birch=3, pair={...spot,x:10}, upper={...pair,y:67};
const wait=n=>new Promise(done=>system.runTimeout(done,n));
const log=s=>console.log("SEASONS "+s);
const direction=yaw=>dirs[Math.floor((yaw+1)/4)%4];

async function run(phase){
    const first=phase==="rotate", dim=world.getDimension("overworld");
    const block=(at=spot)=>dim.getBlock(at);
    const actors=type=>dim.getEntities({type});
    const near=(type,at=spot)=>dim.getEntities({type,location:block(at).bottomCenter(),maxDistance:.45});
    const drops=()=>actors("minecraft:item").map(e=>e.getComponent("minecraft:item").itemStack);
    if(phase!=="reload"){
        for(let x=5;x<=11;x++)for(let z=5;z<=12;z++)
            dim.getBlock({x,y:63,z}).setType("minecraft:oak_planks");
    }
    const p=spawnSimulatedPlayer({...stand,dimension:dim},"Decorator",GameMode.Survival);
    let clicks=0;
    try{
        await wait(16);
        p.teleport(stand,{facingLocation:block().center()});
        const bag=p.getComponent("minecraft:inventory").container;
        bag.clearAll();
        const count=id=>Array.from({length:bag.size},(_,i)=>bag.getItem(i))
            .reduce((total,s)=>total+(s?.typeId===id?s.amount:0),0);
        const prop=(e,k)=>e?.getProperty("mzc:"+k);
        function check(ok,why,at=spot){
            if(ok)return;
            const b=block(at), desc=[trim,art].map(type=>near(type,at).map(e=>
                [type,prop(e,type===trim?"step":"pose"),prop(e,"roll"),prop(e,"hidden")]));
            throw Error([phase,clicks,why,b.typeId,JSON.stringify(b.permutation.getAllStates()),
                JSON.stringify(desc)].join(" "));
        }
        async function until(test,why,at=spot,ticks=50){
            for(let i=0;i<ticks;i+=2){
                if(test())return;
                await wait(2);
            }
            check(test(),why,at);
        }
        async function filled(form,yaw,roll,leaf=leaves,at=spot){
            await until(()=>{
                const b=block(at), list=near(trim,at), e=list[0];
                return b.typeId===leaf && b.permutation.getState("persistent_bit")===true &&
                    !near(art,at).length && list.length===1 && prop(e,"form")===form &&
                    prop(e,"step")===yaw && prop(e,"roll")===roll;
            },["filled",form,yaw,roll,leaf].join(" "),at);
        }
        async function bare(form,yaw,roll,at=spot,mask=0){
            await until(()=>{
                const b=block(at), q=b.permutation, list=near(art,at);
                if(b.typeId!==forms[form]||q.getState(facing)!==direction(yaw)||near(trim,at).length)return false;
                if(!roll&&!mask)return q.getState(turn)===yaw%4 && !list.length;
                return q.getState(turn)===4 && list.length===1 &&
                    prop(list[0],"pose")===yaw && prop(list[0],"roll")===roll &&
                    prop(list[0],"hidden")===mask;
            },["bare",form,yaw,roll,mask].join(" "),at,roll?50:30);
        }
        async function fixture(form,yaw=0,at=spot){
            block(at).setPermutation(BlockPermutation.resolve(forms[form],{[facing]:direction(yaw),[turn]:yaw%4}));
            await wait(5);
        }
        async function click(id,sneak=false,at=spot,n=1){
            bag.setItem(0,id instanceof ItemStack?id:new ItemStack(id,n));
            p.selectedSlotIndex=0;
            p.isSneaking=sneak;
            await wait(2);
            p.useItemInSlotOnBlock(0,at,Direction.South);
            await wait(2);
            p.stopUsingItem();
            p.isSneaking=false;
            // Let the simulated player release the previous input. Rapid
            // clicks on vanilla leaves can be treated as a held interaction.
            await wait(10);
            clicks++;
        }
        async function harvest(expected,tool){
            bag.setItem(0,tool);p.selectedSlotIndex=0;
            await wait(2);
            p.breakBlock(spot,Direction.South);
            await until(()=>block().isAir,"player failed to break leaves");
            p.stopBreakingBlock();
            await wait(5);
            const got=drops().flatMap(s=>Array(s.amount).fill(s.typeId)).sort();
            check(!near(trim).length&&JSON.stringify(got)===JSON.stringify(expected.sort()),
                "harvest expected "+expected+" got "+got);
            if(tool){
                const remaining=bag.getItem(0);
                check(remaining.typeId===tool.typeId && remaining.getComponent("durability").damage===1,
                    "native tool wear "+remaining.typeId);
            }
            for(const item of actors("minecraft:item"))item.remove();
        }
        const hidden=(at=spot,type=trim)=>prop(near(type,at)[0],"hidden");
        async function checkPair(){
            // At any horizontal angle only the upper petals and lower bead touch.
            await bare(oak,3,0,pair,8);
            await bare(red,0,0,upper,64);
            check(actors(art).length===2,"duplicate upright projections",pair);
        }
        async function cover(type,form){
            const mask=[1023,127,127,63,63,63,63][form];
            const b=block(), around=[b.south(),b.north(),b.east(),b.west(),b.above(),b.below()];
            check(around.every(neighbour=>neighbour.isAir),"test fixture is not isolated");
            for(const material of ["minecraft:stone",leaves]){
                const p=BlockPermutation.resolve(material);
                const solid=material===leaves?p.withState("persistent_bit",true):p;
                around[0].setPermutation(solid);
                if(form===red)await until(()=>hidden(spot,type)>0 && hidden(spot,type)<mask,"one neighbour "+material);
                for(const neighbour of around.slice(1))neighbour.setPermutation(solid);
                await until(()=>hidden(spot,type)===mask,"covered "+material+" expected mask "+mask);
                for(const neighbour of around)neighbour.setType("minecraft:air");
                await until(()=>hidden(spot,type)===0,"removed "+material);
            }
        }
        await wait(5);
        if(phase==="direct"){
            const friend=spawnSimulatedPlayer({...stand,x:9.5,dimension:dim},"Second",GameMode.Survival);
            try{
                block().setType(leaves);
                await wait(15);
                friend.teleport({...stand,x:9.5},{facingLocation:block().center()});
                const second=friend.getComponent("inventory").container;
                second.clearAll();
                for(const who of [p,friend]){
                    who.getComponent("inventory").container.setItem(0,new ItemStack(forms[oak],3));
                    who.selectedSlotIndex=0;
                }
                await wait(2);
                for(const who of [p,friend])who.useItemInSlotOnBlock(0,spot,Direction.South);
                await wait(10);
                for(const who of [p,friend])who.stopUsingItem();
                await filled(oak,0,0);
                check(count(forms[oak])+second.getItem(0).amount===5&&block(south).isAir,"concurrent players");
            }finally{if(friend.isValid)friend.disconnect();}
            bag.clearAll();
            await wait(12);
            // GameTest does not issue an empty-hand interact event on vanilla
            // leaves. Verify that optional gesture separately on a real client.
            await click(cut);await bare(oak,0,0);
            check(count(leaves)===1&&!drops().length,"survival shears retrieval");
            await click(leaves);await filled(oak,0,0);
            for(let i=1;i<bag.size;i++)bag.setItem(i,new ItemStack("minecraft:stone",64));
            await click(cut);await bare(oak,0,0);
            check(count("minecraft:stone")===(bag.size-1)*64&&drops().length===1&&
                drops()[0].typeId===leaves&&drops()[0].amount===1,"full inventory fallback");
            for(const item of actors("minecraft:item"))item.remove();
            bag.clearAll();
            block().setType(leaves);
            const named=new ItemStack(forms[oak],3);
            named.nameTag="Keep me";
            await click(named);
            check(bag.getItem(0)?.nameTag===named.nameTag&&count(forms[oak])===3&&!near(trim).length,
                "named decoration was consumed");
            log("concurrent placement, shears, full bag and named item protection OK");
            await click(forms[red]);await filled(red,0,0);
            world.gameRules.doTileDrops=false;
            try{await harvest([]);}finally{world.gameRules.doTileDrops=true;}
            p.setGameMode(GameMode.Creative);
            await wait(6);
            block().setType(other);
            await click(forms[red],false,spot,3);await filled(red,0,0,other);
            check(count(forms[red])===3,"creative decoration spent an item");
            await harvest([]);
            p.setGameMode(GameMode.Survival);
            await wait(6);
            log("creative and disabled tile drops OK");
            const species="oak spruce birch jungle acacia dark_oak mangrove cherry azalea azalea_flowered pale_oak"
                .split(" ").map(s=>"minecraft:"+(s==="azalea_flowered"?"azalea_leaves_flowered":s+"_leaves"));
            const hoe=type=>{
                const tool=new ItemStack("minecraft:diamond_hoe");
                tool.getComponent("enchantable").addEnchantment({
                    type:EnchantmentTypes.get(type),level:type==="fortune"?3:1
                });
                return tool;
            };
            for(const [i,leaf] of species.entries()){
                bag.clearAll();
                const form=i%7,id=forms[form];
                block().setType(leaf);
                // At this angle a bauble takes the last sub-angle while all
                // four flower wraps stay cardinal when applied directly.
                p.setRotation({x:-15,y:157.5});
                await click(id,false,spot,3);
                const initial=form<3?15:0;
                await filled(form,initial,0,leaf);
                check(count(id)===2&&block(south).isAir,"wrong direct cost or adjacent block");
                if(!i){
                    await click(forms[oak],false,spot,2);
                    await filled(form,initial,0,leaf);
                    check(count(forms[oak])===2&&block(south).isAir,"second overlay spent a decoration");
                }
                const tool=[undefined,new ItemStack(cut),hoe("silk_touch"),hoe("fortune")][i%4];
                await harvest([id,leaf],tool);
                log(leaf+" direct + break OK");
            }
            p.teleport(stand,{facingLocation:block().center()});
            await fixture(red,6);
            await click(leaves);await filled(red,6,0);
            await harvest([forms[red],leaves]);
            await fixture(oak,1);
            await click(other);await filled(oak,1,0,other);
            await harvest([forms[oak],other],new ItemStack(cut));
            log("both assembly orders, shears, bare hands, Fortune and Silk Touch OK");
            block().setType(other);
            await click(forms[red],true);
            check(block().typeId===other&&!near(trim).length&&block(south).typeId===forms[red],
                "sneaking did not place a separate decoration");
            block(south).setType("minecraft:air");
            await wait(8);
            await click(forms[oak]);await filled(oak,0,0,other);
            await click(spin);await filled(oak,1,0,other);
            await click(tilt);await filled(oak,1,1,other);
            log("sneak bypass and direct decoration adjusted using both wands OK");
        }else if(first){
            await filled(oak,1,1,other);
            await harvest([forms[oak],other]);
            log("direct placement survives restart with original leaf, angles and both drops OK");
            // Match the reported failure first, while in survival. Attach a
            // stack to an already tilted ornament, then turn it both ways.
            await fixture(red);
            await click(tilt);await bare(red,0,1);
            await click(leaves,false,spot,3);await filled(red,0,1);
            check(count(leaves)===2 && hidden()===0,"survival cost or unexpected occlusion");
            bag.moveItem(0,1,bag);
            await click(spin,true);await filled(red,15,1);
            await click(tilt);await filled(red,15,2);
            await click(cut);await bare(red,15,2);
            check(count(leaves)===3 && !drops().length,"shears did not return precisely one leaf");
            await click(tilt,true);await bare(red,15,1);
            await click(spin);await bare(red,0,1);
            await cover(art,red);
            await click(tilt,true);await bare(red,0,0);
            log("tilted first, survival cost, both tools and shears OK");

            p.setGameMode(GameMode.Creative);
            await wait(5);
            // A wall alone must leave the original, horizontally turned model active.
            const above=block().above(), back=block().north();
            back.setType("minecraft:smooth_sandstone");
            await fixture(oak,2);
            await wait(30);
            await bare(oak,2,0);
            back.setType("minecraft:air");
            await fixture(birch,5,above.location);
            await bare(oak,2,0,spot,8);
            await bare(birch,5,0,above.location,4);
            await click(spin);await bare(oak,3,0,spot,8);
            await click(leaves);await filled(oak,3,0);
            check(hidden()===8,"lost contact after filling");
            await bare(birch,5,0,above.location,4);
            await click(cut);await bare(oak,3,0,spot,8);
            above.setPermutation(BlockPermutation.resolve(other).withState("persistent_bit",true));
            await wait(30);
            await bare(oak,3,0,spot,8);
            check(!near(art,above.location).length,"removed flower left a projection");
            above.setType("minecraft:air");
            await bare(oak,3,0);
            log("upright pair, horizontal turn, filling, shearing and native restoration OK");
            for(const [form,id] of forms.entries()){
                bag.clearAll();
                const yaw=(form*3)%16, next=(yaw+1)%16;
                await fixture(form,yaw);await bare(form,yaw,0);
                await click(leaves);await filled(form,yaw,0);
                check(count(leaves)===1,"creative deposit spent a leaf");
                await cover(trim,form);
                await click(tilt,true);await filled(form,yaw,15);
                await click(spin);await filled(form,next,15);
                await click(cut);await bare(form,next,15);
                check(!count(leaves)&&!drops().length,"creative removal duplicated leaves");
                await click(other);await filled(form,next,15,other);
                await click(tilt);await filled(form,next,0,other);
                await click(cut);await bare(form,next,0);
                log(id+" fill first, tilt, yaw, detach, refill and reset OK");
            }
            await fixture(red);
            await click(leaves);await filled(red,0,0);
            for(let i=1;i<=16;i++){
                await click(tilt);await filled(red,0,i%16);
                check(hidden()===0,"isolated tilted trim lost a piece");
            }
            for(let i=1;i<=16;i++){
                await click(spin,true);await filled(red,16-i,0);
                check(hidden()===0,"isolated turning trim lost a piece");
            }
            log("both filled 16-step circles OK");

            // Only the Life pair includes the 3D pack's custom fence.
            const fences=["minecraft:oak_fence"];
            if(BlockTypes.get("mzc:je_oak_fence"))fences.push("mzc:je_oak_fence");
            for(const fence of fences){
                block(south).setType(fence);
                await wait(24);
                check(block(south).typeId===fence && hidden()===0,"narrow fence hid the ornament");
            }
            await fixture(red,0,south);
            await click(other,false,south);await filled(red,0,0,other,south);
            await until(()=>(hidden()&2)!==0,"south neighbour did not hide the large red ornament");
            for(let i=0;i<4;i++)await click(spin);
            await filled(red,4,0);
            await until(()=>hidden()>0 && !(hidden()&2),"rotating away from neighbour kept the large ball hidden");
            for(let i=0;i<4;i++)await click(spin,true);
            await filled(red,0,0);
            await until(()=>(hidden()&2)!==0,"rotating back did not hide the large ball");
            // Save a second, non-zero pose away from the adjacent pair.
            await fixture(0,6,side);
            await click(leaves,false,side);
            await click(tilt,true,side);await filled(0,6,15,leaves,side);
            check(actors(trim).length===3 && !actors(art).length,"duplicate projection before save");
            log("adjacent red ornaments hide their shared decoration OK");
            await fixture(oak,3,pair);
            await fixture(red,0,upper);
            await checkPair();
        }else{
            await filled(red,0,0);await filled(red,0,0,other,south);
            await filled(0,6,15,leaves,side);
            await until(()=>(hidden()&2)!==0,"contact mask after restart");
            await checkPair();
            block(upper).setType("minecraft:air");
            await bare(oak,3,0,pair);
            await until(()=>!actors(art).length,"upright pair did not clear after restart",pair,30);
            log("upright flower and bauble restored contact and horizontal angle after restart OK");
            p.setGameMode(GameMode.Creative);
            await wait(5);
            await click(cut,false,side);await bare(0,6,15,side);
            await click(tilt,false,side);await bare(0,6,0,side);
            bag.clearAll();
            p.breakBlock(south,Direction.South);
            await wait(5);
            p.stopBreakingBlock();
            await until(()=>block(south).isAir && !near(trim,south).length && hidden()===0,
                "south neighbour removal did not restore the hidden decoration");
            await click(cut);await bare(red,0,0);
            check(!actors(trim).length && !actors(art).length && !drops().length,"unexpected actors or drops");
            log("save, reload, neighbour break and visibility restoration OK");
        }
        return {phase,clicks,forms:forms.length,actors:actors(trim).length};
    }finally{
        if(p.isValid)p.disconnect();
    }
}

system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id!=="seasons:leaftest"||!["direct","rotate","reload"].includes(e.message))return;
    run(e.message).then(r=>log("SUCCESS "+JSON.stringify(r))).catch(err=>log("FAIL "+err+" "+err.stack));
});
