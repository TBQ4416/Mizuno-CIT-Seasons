// Test driver only. Interact with the shipped guide via the player's hotbar.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction, GameMode, ItemStack, system, world} from "@minecraft/server";
import {CAT, VASES, WALL} from "./catalog.js";
const wait=n=>new Promise(resolve=>system.runTimeout(resolve,n));
const assert=(ok,msg)=>{if(!ok)throw Error(msg);};
const log=s=>console.log("SEASONS "+s);
const shelves=["painting_decor_32","painting_decor_32a","painting_decor_32b"];
const front=["torch_5_wall","spruce_leaves_2a","painting_2c","poppy_0_wall","red_tulip_0_wall"];
const foliage=["oak_leaves_2","oak_leaves_2a","birch_leaves_2","birch_leaves_2a","vine_0","vine_1","vine_2","vine_3"];

async function run(){
    const dim=world.getDimension("overworld");
    const player=spawnSimulatedPlayer({x:.5,y:-60,z:.5,dimension:dim},"TestVisitor",GameMode.Creative);
    try{
        for(let n=0;n<50&&!player.hasTag("mzc_gallery_user");n++)await wait(4);
        await wait(6);
        log("spawn "+JSON.stringify([player.location,world.seed===undefined?"":String(world.seed)]));
        assert(player.hasTag("mzc_gallery_user"),"guide did not initialize");
        const bag=player.getComponent("minecraft:inventory").container;
        const slot=id=>Array.from({length:bag.size},(_,i)=>i).find(i=>bag.getItem(i)?.typeId===id);
        const wand=slot("mzc:wall_rotator"),next=slot("minecraft:feather"),prev=slot("minecraft:paper");
        const flower=slot("minecraft:poppy");
        assert(player.selectedSlotIndex===8&&flower<9&&slot("minecraft:red_tulip")<9&&slot("minecraft:cornflower")<9&&
            wand<9&&slot("mzc:rotator")<9&&slot("minecraft:compass")<9&&
            next<9&&prev<9&& !bag.getItem(8),"starter inventory");
        const base=world.getDefaultSpawnLocation();
        const at=(x,y,z)=>dim.getBlock({x:base.x+x,y:base.y+y,z:base.z-6+z});
        const target=()=>at(0,1,-10);
        const helpers=()=>dim.getEntities({type:"mzc:wall_art"});
        const chest=at(8,0,-6).getComponent("minecraft:inventory").container;
        assert(chest.getItem(25)?.typeId==="mzc:wall_rotator","supply chest");
        assert(at(7,1,2).typeId==="mzc:skeleton_skull_0","cafe light");
        assert(at(0,2,-10).typeId==="mzc:painting_3b","windmill entrance");
        await click(next,at(0,2,-10));
        assert(at(0,1,-9).typeId==="mzc:barrel_0","pocket fair opening");
        await click(next,at(0,1,-9));
        assert(at(0,1,-9).typeId==="mzc:bone_0","dog bone");
        await click(next,at(0,1,-9));
        assert(at(0,1,-9).typeId==="mzc:glass_bottle_12","last bottles");
        await click(next,at(0,1,-9));
        // Simulated players can reset pitch to 0 after teleport. Cast the
        // entrance ray from the real eye position at the guide's tested angle.
        const pitch=-12.5*Math.PI/180;
        const canvas=dim.getBlockFromRay(player.getHeadLocation(),{x:0,y:-Math.sin(pitch),z:-Math.cos(pitch)},
            {maxDistance:5.5,includePassableBlocks:true});
        assert(canvas?.block.typeId==="mzc:painting_0","studio aim "+canvas?.block.typeId);
        assert(at(0,1,-16).typeId==="mzc:oak_sapling_6"&&at(0,1,-23).typeId==="mzc:book_3","studio display");
        await click(next,at(0,2,-10));
        const first=player.getBlockFromViewDirection({maxDistance:5.5,includePassableBlocks:true});
        assert(first?.block.typeId==="mzc:spruce_sapling_1","white tree aim "+first?.block.typeId);
        assert(at(0,1,-16).typeId==="mzc:water_bottle_2"&&at(0,1,-23).typeId==="mzc:gunpowder_0","fair display");
        for(const [x,id] of [[-4,"mzc:snow_block_1"],[4,"mzc:snow_block_1a"]]){
            for(const part of [0,1]){
                const b=at(x,1+part,-9);
                assert(b.typeId===id&&b.permutation.getState("minecraft:multi_block_part")===part,id+" part "+part);
            }
        }
        await click(next,at(0,0,-9));
        assert(at(-4,2,-9).isAir&&at(4,2,-9).isAir,"snowmen left behind");
        const travel=player.getBlockFromViewDirection({maxDistance:5.5,includePassableBlocks:true});
        assert(travel?.block.typeId==="mzc:crafting_table_5","toolbox aim "+travel?.block.typeId);
        assert(at(0,1,-16).typeId==="mzc:leather_1"&&at(0,1,-23).typeId==="mzc:chest_10","travel display");
        await click(next,at(0,0,-9));
        const kitchen=player.getBlockFromViewDirection({maxDistance:5.5,includePassableBlocks:true});
        assert(kitchen?.block.typeId==="mzc:cauldron_3","pot aim "+kitchen?.block.typeId);
        await click(next,at(0,0,-9));
        assert(at(0,1,-9).typeId==="mzc:water_bucket_3","watering can");
        await click(next,at(0,0,-9));
        assert(at(0,1,-9).typeId==="mzc:milk_bucket_3","tea set");
        await click(next,at(0,0,-9));
        const hit=player.getBlockFromViewDirection({maxDistance:5.5,includePassableBlocks:true});
        const pot=at(0,1,-9);
        log("start "+JSON.stringify([base,hit?.block.typeId,pot.typeId,player.getRotation()]));
        assert(hit?.block.typeId==="mzc:terracotta_0","spawn aim");
        assert(VASES.length===12,"vase list");
        const rowX=[-8,-4,0,4,8, -8,-4,4,8, -4,0,4];
        for(const [i,k] of VASES.entries()){
            const b=at(rowX[i],1,i<5?-9:i<9?-16:-23);
            assert(b.typeId==="mzc:"+k,"vase "+k);
        }
        async function click(i,b=target(),crouch=false){
            player.selectedSlotIndex=i;
            player.isSneaking=crouch;
            await wait(1);
            player.useItemInSlotOnBlock(i,b.location,Direction.South);
            await wait(2);
            player.stopUsingItem();
            player.isSneaking=false;
            await wait(10);
        }
        await click(flower,pot);
        const blooms=()=>dim.getEntities({type:"mzc:vase_flower"});
        const flowers=blooms().length;
        assert(flowers===1,"poppy in centre pot");
        // Check the first display from the same low front angle as a visitor.
        const start=player.location,rotation=player.getRotation(),pair=at(-8,1,-9);
        const nearPair=()=>blooms().filter(e=>e.location.x===pair.x+.5&&e.location.z===pair.z+.5);
        player.teleport({x:pair.x+.16,y:pair.y-1,z:pair.z+1.89});
        await wait(6);
        async function point(x,hand){
            player.selectedSlotIndex=hand;
            player.lookAtLocation({x:pair.x+x,y:pair.y+.44,z:pair.z+.75});
            await wait(6);
            const ray=player.getBlockFromViewDirection({maxDistance:4,includePassableBlocks:true});
            assert(ray?.block.typeId==="mzc:flower_pot_1"&&Math.abs(ray.faceLocation.x-x)<.02,
                "double pot aim "+x+" "+JSON.stringify(ray?.faceLocation));
            if(hand===8)player.interactWithBlock(pair.location,ray.face);
            else player.useItemInSlotOnBlock(hand,pair.location,ray.face,ray.faceLocation);
            await wait(2);
            if(hand===8)player.stopInteracting();
            else player.stopUsingItem();
            await wait(6);
        }
        const inPot=shape=>nearPair().find(e=>e.getProperty("mzc:shape")===shape)
            ?.getComponent("minecraft:inventory").container.getItem(0)?.typeId;
        await point(.204,slot("minecraft:red_tulip"));
        assert(inPot(3)==="minecraft:red_tulip"&&!inPot(4)&&pair.permutation.getState("mzc:flowers")===1,"left tulip");
        await point(.71,slot("minecraft:cornflower"));
        assert(inPot(3)==="minecraft:red_tulip"&&inPot(4)==="minecraft:cornflower","right cornflower");
        await point(.204,flower);
        assert(inPot(3)==="minecraft:poppy"&&inPot(4)==="minecraft:cornflower","left swap");
        await point(.71,8);
        assert(inPot(3)==="minecraft:poppy"&&!inPot(4),"right removal");
        await point(.204,8);
        assert(!nearPair().length&&!pair.permutation.getState("mzc:flowers"),"left removal");
        log("double pot: left tulip, right cornflower, left swap and separate removals OK");
        player.teleport(start,{rotation});
        await wait(4);
        await click(next,at(0,0,-9));
        assert(!blooms().length,"flowers cleared with display");
        const wallHit=player.getBlockFromViewDirection({maxDistance:5.5,includePassableBlocks:true});
        assert(wallHit?.block.typeId==="mzc:painting_2c","wall aim");
        assert(front.every((k,i)=>WALL[i]===k),"first page light, painting and plants");
        assert(shelves.every((k,i)=>WALL[10+i]===k),"first page shelf order");
        const pages=Math.ceil(WALL.length/15);
        const atAnchor=(e,b)=>{
            const p=e.location;
            return p.x===b.x+.5&&p.y===b.y&&p.z===b.z+.5;
        };
        const tested=new Set();
        async function checkFoliage(k,anchor){
            const double=k==="vine_1"||k==="vine_2";
            const cells=double?[anchor,anchor.below()]:[anchor];
            assert(cells.length===CAT[k].count&&!tested.has(k),k+" unexpected display");
            function check(turn){
                for(const [part,b] of cells.entries()){
                    const p=b.permutation;
                    assert(b.typeId==="mzc:"+k&&p.getState("mzc:turn")===turn&&
                        p.getState("minecraft:cardinal_direction")==="north"&&
                        (!double||p.getState("minecraft:multi_block_part")===part)&&
                        b.north().typeId==="minecraft:smooth_sandstone",k+" turn "+turn+" part "+part);
                }
                const list=helpers();
                if(!turn){
                    assert(!list.length,k+" leftover wall projection");
                    return;
                }
                const e=list[0];
                assert(list.length===1&&atAnchor(e,anchor)&&e.getProperty("mzc:pose")===0&&
                    e.getProperty("mzc:roll")===1,k+" incorrect tilt");
                if(k.includes("_leaves_"))assert(!(e.getProperty("mzc:hidden")&32),k+" hidden front");
            }
            check(0);
            // Start from the lower part of long vines, then undo from the upper part.
            const hit=cells[cells.length-1];
            player.teleport({x:anchor.x+.5,y:base.y,z:anchor.z+3.5},{facingLocation:hit.center()});
            await wait(4);
            await click(wand,hit);
            check(4);
            await click(wand,anchor,true);
            check(0);
            tested.add(k);
        }
        function inspectPage(n,probes=[]){
            const keys=WALL.slice(n*15,(n+1)*15);
            const label="page "+(n+1);
            assert(helpers().length===0,label+" upright wall projection");
            for(const [i,k] of keys.entries()){
                const m=CAT[k],x=(i%5-2)*4,z=-11-Math.floor(i/5)*7+(m.depth?2:1);
                const y=m.count===1?2:m.direction==="down"?3:1;
                const anchor=at(x,y,z);
                if(foliage.includes(k))probes.push([k,anchor]);
                if(shelves.includes(k))assert(anchor.permutation.getState("mzc:wall_roll")===0,label+" tilted shelf "+k);
                if(k==="torch_5_wall")assert(anchor.permutation.getState("mzc:lit")===true,label+" unlit candelabrum");
                for(let j=0;j<m.count;j++){
                    const b=at(x,y+j*(m.direction==="down"?-1:1),z);
                    assert(b.typeId==="mzc:"+k,label+" expected "+k+" got "+b.typeId);
                    assert(b.permutation.getState("mzc:turn")===0,label+" wrong turn for "+k+" part "+j);
                }
            }
            return keys.length;
        }
        let count=0;
        for(let n=0;n<pages;n++){
            const probes=[];
            count+=inspectPage(n,probes);
            if(probes.length){
                const location=player.location,rotation=player.getRotation();
                for(const [k,b] of probes)await checkFoliage(k,b);
                player.teleport(location,{rotation});
                await wait(4);
                inspectPage(n);
                log("foliage upright, one step and reset OK "+probes.map(([k])=>k).join(","));
            }
            if(n===0||n===pages-1)log("checked page "+(n+1)+" art="+helpers().length);
            if(n===0){
                // Test both removal paths: return to zero, then tilt again and change page.
                for(const step of [1,0,1]){
                    await click(wand,target(),step===0);
                    if(!step){
                        inspectPage(n);
                        continue;
                    }
                    const found=helpers();
                    assert(found.length===1&&atAnchor(found[0],target())&&found[0].getProperty("mzc:roll")===step&&
                        target().permutation.getState("mzc:turn")===4,"tilted painting projection");
                }
            }
            await click(next,at(0,0,-9));
            assert(helpers().length===0,"leftover wall art from page "+(n+1));
        }
        assert(tested.size===foliage.length,"missing foliage tests "+[...tested]);
        assert(at(-8,2,-10).typeId==="mzc:item_frame_0","interaction page");
        await click(prev,at(0,0,-9));
        inspectPage(pages-1);
        // Look up each standard plant or painting by its unique display name.
        const single=["birch_sapling_4","fern_1","fern_2","fern_3","fern_4","painting_3","painting_3a","painting_3b","painting_3c"];
        for(const k of single){
            player.runCommand("scriptevent mzc:gallery "+CAT[k].zh);
            await wait(10);
            const wall=k.startsWith("painting_"),b=wall?at(-8,2,-10):at(-8,1,-9);
            const tool=wall?wand:slot("mzc:rotator");
            function check(turn){
                assert(b.typeId==="mzc:"+k&&b.permutation.getState("mzc:turn")===turn,k+" turn "+turn+" got "+b.typeId);
                for(let x=-9;x<=-7;x++)for(let y=1;y<=3;y++)for(let z=-10;z<=-8;z++){
                    const cell=at(x,y,z);
                    if(cell.x!==b.x||cell.y!==b.y||cell.z!==b.z)assert(cell.isAir,k+" unexpected neighbour "+cell.typeId);
                }
                const art=helpers();
                if(wall&&turn)assert(art.length===1&&atAnchor(art[0],b)&&art[0].getProperty("mzc:roll")===1,k+" tilt");
                else assert(!art.length,k+" stray projection");
            }
            check(0);
            player.teleport({x:b.x+.5,y:base.y,z:b.z+3.5},{facingLocation:b.center()});
            await wait(4);
            await click(tool,b);
            check(wall?4:1);
            await click(tool,b,true);
            check(0);
        }
        // Use the actual bundled pack with the room's compass and click handlers active.
        // The guide's scripted placements must stay vanilla, even though the visitor's
        // newly placed glass connects automatically on the café floor.
        assert(at(-8,0,-4).typeId==="minecraft:bookshelf" &&
               at(0,-1,4).typeId==="minecraft:lime_terracotta","scripted room blocks converted");
        bag.setItem(8,new ItemStack("minecraft:cyan_stained_glass",4));
        player.selectedSlotIndex=8;
        async function glass(x,expected){
            const tile=at(x,0,4);
            assert(tile.isAir,"blocked glass test position");
            player.teleport({x:tile.x+.5,y:tile.y,z:tile.z+2.5},{facingLocation:tile.center()});
            await wait(4);
            player.useItemInSlotOnBlock(8,tile.below().location,Direction.Up);
            await wait(2);
            player.stopUsingItem();
            await wait(10);
            assert(tile.typeId===expected && bag.getItem(8)?.amount===4,"glass placement "+x+" "+tile.typeId);
            return tile;
        }
        const left=await glass(-1,"mzc:glass_cyan"),right=await glass(0,"mzc:glass_cyan");
        for(const tile of [left,right])assert(Object.values(tile.permutation.getAllStates()).some(v=>v>0),"glass seam");
        player.runCommand("tag @s add mzc_keep_vanilla");
        const original=await glass(1,"minecraft:cyan_stained_glass");
        player.runCommand("tag @s remove mzc_keep_vanilla");
        await glass(2,"mzc:glass_cyan");
        assert(original.typeId==="minecraft:cyan_stained_glass"&&left.typeId==="mzc:glass_cyan","retroactive glass conversion");
        log("café glass, personal opt-out and re-enable OK");
        return {vases:VASES.length,flowers,pages,walls:count,foliage:tested.size,single:single.length,slot:wand+1,art:helpers().length};
    }finally{
        if(player.isValid)player.disconnect();
    }
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:smallroom")run().then(r=>log("SUCCESS "+JSON.stringify(r))).catch(e=>log("FAIL "+e+" "+e.stack));
});
