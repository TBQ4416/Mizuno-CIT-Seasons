// Installed only by walltest.py. Interactions go through a real inventory slot
// and before-event dispatch, never through the implementation's rotate helper.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {BlockPermutation, Direction, GameMode, ItemStack, system, world} from "@minecraft/server";
import {views} from "./wall_data.js";

const tool="mzc:wall_rotator", art="mzc:wall_art", paint="mzc:painting_0";
const facing="minecraft:cardinal_direction", turn="mzc:turn", roll="mzc:roll";
const nativeRoll="mzc:wall_roll", shelves=["","a","b"].map(s=>"mzc:painting_decor_32"+s);
const spot={x:8,y:65,z:8}, center={x:8.5,y:65,z:8.5};
const wait=n=>new Promise(done=>system.runTimeout(()=>done(undefined),n));
const check=(ok,why)=>{if(!ok)throw Error(why);};
const log=s=>console.log("SEASONS "+s);
const walls=[
    {name:"north",dx:0,dz:-1,face:Direction.South},
    {name:"east",dx:1,dz:0,face:Direction.West},
    {name:"south",dx:0,dz:1,face:Direction.North},
    {name:"west",dx:-1,dz:0,face:Direction.East}
];

async function run(phase){
    const dim=world.getDimension("overworld");
    const block=()=>dim.getBlock(spot);
    const actors=()=>dim.getEntities({type:art,location:center,maxDistance:0.48});
    const desc=()=>JSON.stringify([block().typeId,block().permutation.getAllStates(),
        actors().map(e=>[e.getProperty(roll),e.location])]);
    const standing=({dx,dz})=>({x:center.x-dx*3,y:64,z:center.z-dz*3});
    const first=phase==="rotate";
    if(first){
        for(let x=4;x<=12;x++)for(let z=4;z<=12;z++)
            dim.getBlock({x,y:63,z}).setType("minecraft:oak_planks");
        block().below().setType("minecraft:oak_planks");
    }
    const p=spawnSimulatedPlayer({...standing(walls[0]),dimension:dim},"WallTester",GameMode.Creative);
    let clicks=0;
    try{
        await wait(16);
        const bag=p.getComponent("minecraft:inventory").container;
        const slot=1;
        bag.setItem(slot,new ItemStack(tool));
        p.selectedSlotIndex=slot;
        let wall=walls[0],projection;
        p.teleport(standing(wall),{facingLocation:center});
        await wait(5);
        const support=({dx,dz})=>dim.getBlock({x:spot.x+dx,y:spot.y,z:spot.z+dz});
        async function fixture(id,next=walls[0],extra={}){
            projection=undefined;
            support(wall).setType("minecraft:air");
            wall=next;
            support(wall).setType("minecraft:oak_planks");
            p.teleport(standing(wall),{facingLocation:center});
            block().setPermutation(BlockPermutation.resolve(id,{[facing]:wall.name,...extra}));
            await wait(6);
        }
        async function click(sneak=false,held=tool,at=spot,settle=10){
            if(bag.getItem(slot)?.typeId!==held)bag.setItem(slot,new ItemStack(held));
            p.isSneaking=sneak;
            await wait(1);
            p.useItemInSlotOnBlock(slot,at,wall.face);
            await wait(2);
            p.stopUsingItem();
            p.isSneaking=false;
            await wait(settle);
            clicks++;
        }
        // A projection is valid only while the decoration is tilted. At zero
        // the original horizontal sub-angle must be back on the real block.
        async function expect(step,id=paint,sub=0){
            if(step===0){
                await expectNative(id,views[id.slice(4)]?.native?0:undefined,sub);
                check(!dim.getEntities({type:art}).length,"stray upright projection "+desc());
                projection=undefined;
                return;
            }
            for(let tries=0;tries<40;tries++){
                const b=block(),states=b.permutation.getAllStates(),found=actors();
                if(b.typeId===id && states[facing]===wall.name && states[turn]===4 &&
                   found.length===1 && found[0].getProperty(roll)===step){
                    projection??=found[0].id;
                    check(found[0].id===projection,"replaced wall art at step "+step+" "+desc());
                    return;
                }
                await wait(2);
            }
            throw Error([phase,wall.name,id,"expected step",step,"click",clicks,desc()].join(" "));
        }
        async function expectNative(id,tilt,sub=0){
            for(let tries=0;tries<40;tries++){
                const b=block(),states=b.permutation.getAllStates();
                if(b.typeId===id && states[facing]===wall.name && states[turn]===sub &&
                   states[nativeRoll]===tilt && actors().length===0)return;
                await wait(2);
            }
            throw Error([phase,wall.name,id,"native tilt",tilt,"yaw",sub,"click",clicks,desc()].join(" "));
        }
        if(first){
            // Use a real placement first. Direct setPermutation below simulates
            // pre-existing terrain, which should stay native until clicked.
            support(wall).setType("minecraft:oak_planks");
            await click(false,paint,support(wall).location);
            await expect(0);
            await click();await expect(1);
            await click(true);await expect(0);
            await fixture(paint);
            await expectNative(paint);
            await click();await expect(1);
            await click(true);await expect(0);
            await click(true);await expect(15);
            await click();await expect(0);
            for(let i=1;i<=16;i++){await click();await expect(i%16);}
            log("wall painting 16 steps and both wraps OK");
            for(const side of walls.slice(1)){
                await fixture(paint,side);
                await click();await expect(1);
                await click(true);await expect(0);
            }
            // Pasted anchors can lack the owning pack's world property.
            block().setType("minecraft:air");
            await wait(10);
            check(!actors().length,"old fixture left a projection");
            await fixture(paint,walls[0],{[turn]:4});
            await expect(0);
            await fixture(shelves[0],walls[0],{[turn]:4});
            await expectNative(shelves[0],0);
            for(const [i,id] of shelves.entries()){
                await fixture(id,walls[i]);
                await expectNative(id,0);
                let tilt=0,sub=0;
                for(const sign of [1,-1]){
                    for(let step=1;step<=16;step++){
                        await click(sign<0,tool,spot,7);
                        tilt=(tilt+sign+16)%16;
                        await expectNative(id,tilt,sub);
                        if(step===5){
                            await click(sign<0,"mzc:rotator",spot,7);
                            sub+=sign;
                            await expectNative(id,tilt,sub);
                        }
                    }
                }
                log(id+" native 16 steps both ways, independent yaw OK");
            }
            // An alternate merged wall model should keep its lamp switch.
            const lamp="mzc:torch_0_wall";
            await fixture(lamp,walls[0],{"mzc:lit":false});
            await click();await expect(1,lamp);
            check(block().permutation.getAllStates()["mzc:lit"]===false,"wall tool lit the lamp");
            const unlit=actors()[0].getProperty("mzc:view");
            await click(false,"minecraft:stick");
            check(block().permutation.getAllStates()["mzc:lit"]&&actors()[0].getProperty("mzc:view")!==unlit,"lit appearance");
            await click(false,"minecraft:stick");
            await click(true);await expect(0,lamp);
            check(block().permutation.getAllStates()["mzc:lit"]===false,"reverse lit the lamp");
            // The upright candle uses the block flipbook. While tilted only its
            // lit entity view should select the animated flame pass.
            const candle="mzc:torch_5_wall",style=views.torch_5_wall;
            check(style.state==="mzc:lit"&&style.frames.length===2&&style.frames[0]!==style.frames[1],
                "missing candelabra views");
            async function expectCandle(step,lit){
                await expect(step,candle);
                check(block().permutation.getState("mzc:lit")===lit,"candelabra switch "+desc());
                if(step===0)return;
                const e=actors()[0],pos=e.location,view=e.getProperty("mzc:view");
                check(view===style.frames[Number(lit)],
                    "candelabra lit="+lit+" view="+view+" "+desc());
                check(pos.x===center.x&&pos.y===center.y&&pos.z===center.z&&
                    e.getProperty("mzc:pose")===0&&dim.getEntities({type:art}).length===1,
                    "displaced or duplicate candelabra "+desc());
            }
            block().setType("minecraft:air");await wait(10);
            check(!actors().length,"old lamp projection survived removal");
            projection=undefined;
            await click(false,"mzc:torch_5",support(wall).location);await expectCandle(0,true);
            await click();await expectCandle(1,true);
            await click(false,"minecraft:stick");await expectCandle(1,false);
            await click(false,"minecraft:stick");await expectCandle(1,true);
            await click(true);await expectCandle(0,true);
            await click(false,"minecraft:stick");await expectCandle(0,false);
            await click(false,"minecraft:stick");await expectCandle(0,true);
            log(candle+" lit and unlit views, fixed anchor and return to zero OK");
            for(const name of ["spruce_leaves_2a","poppy_0_wall","red_tulip_0_wall"]){
                const id="mzc:"+name;
                block().setType("minecraft:air");await wait(6);
                await click(false,id.replace(/_wall$/,""),support(wall).location);
                await expect(0,id);
                const upright=block().permutation.getAllStates();
                const matches=()=>block().typeId===id&&Object.entries(upright).every(
                    ([key,value])=>block().permutation.getState(key)===value);
                // Either native rotations or temporary projections can represent tilt.
                await click();
                check(block().typeId===id&&!matches(),id+" did not tilt "+desc());
                await click(true);await expect(0,id);
                check(matches(),id+" did not restore upright states "+desc());
                log(id+" native placement and return to zero OK");
            }
            await fixture("mzc:acacia_sign_bar");
            await click(true);await expect(15,"mzc:acacia_sign_bar");
            check(actors()[0].getProperty("mzc:reverse")===1,"reversed wall model");
            await click();await expect(0,"mzc:acacia_sign_bar");
            await fixture(paint,walls[0],{[turn]:3});
            await click();await expect(1);
            check(actors()[0].getProperty("mzc:pose")===15,"original yaw lost");
            await click(true);await expect(0,paint,3);
            await click();await expect(1);
            await click(false,"mzc:rotator");
            check(actors()[0].getProperty("mzc:pose")===0,"yaw did not advance");
            await click(true);await expect(0);
            const tall="mzc:painting_2";
            await fixture(tall);
            const top=block().above();
            if(top.isAir)top.setPermutation(block().permutation.withState("minecraft:multi_block_part",1));
            await click(false,tool,top.location);await expect(1,tall);
            check(top.permutation.getState(turn)===4,"upper part not rolled");
            await click(true);await expect(0,tall);
            check(top.typeId===tall&&top.permutation.getState(turn)===0,"upper part not native at zero");
            block().setType("minecraft:air");await wait(4);
            await fixture("mzc:item_frame_0");
            await click(false,"minecraft:apple");
            const holders=()=>dim.getEntities({type:"mzc:frame_holder",location:center,maxDistance:1.4});
            check(holders().length===1,"item not attached");
            await click();await expect(1,"mzc:item_frame_0");await wait(12);
            check(holders()[0].getProperty("mzc:wall_roll")===1,"held picture orientation");
            await click(true);await expect(0,"mzc:item_frame_0");
            await wait(6);
            check(holders()[0].getProperty("mzc:wall_roll")===0,"held picture did not return to zero");
            await fixture("mzc:clock_0");
            await click();await expect(1,"mzc:clock_0");
            await click(true,"minecraft:clock");await wait(7);
            const dial=block().permutation.getAllStates();
            check(actors()[0].getProperty("mzc:time")===12*Number(dial["mzc:clock_hour"])+Number(dial["mzc:clock_minute"]),"clock hands");
            await click(true);await expect(0,"mzc:clock_0");
            log("lit texture, reversed model, yaw, two-part art, item frame and dial OK");
            // A floor decoration must neither rotate nor start its animation.
            const floor="mzc:book_and_quill_3";
            await fixture(floor);
            await click();await expectNative(floor);
            check(block().permutation.getAllStates()["mzc:motion"]===0,"typewriter activated");
            await click(true);await expectNative(floor);
            log("wall directions, lamp state and floor exclusion OK");
            await fixture(paint);
            for(let i=1;i<=3;i++){await click();await expect(i);}
            check(dim.getEntities({type:art}).length===1,"duplicate art before save");
        }else{
            await expect(3);
            await click(true);await expect(2);
            await click(true);await expect(1);
            await click(true);await expect(0);
            // Breaking a tilted decoration must retire the projection as well.
            await click();await expect(1);
            bag.setItem(slot,undefined);
            await wait(5);
            p.breakBlock(spot,Direction.South);
            await wait(6);p.stopBreakingBlock();
            for(let n=0;n<50&&actors().length;n++)await wait(2);
            check(block().isAir && !dim.getEntities({type:art}).length,"break cleanup "+desc());
            check(support(wall).typeId==="minecraft:oak_planks","support removed");
            log("wall save, reload, reverse and removal OK");
        }
        return {phase,clicks,actors:dim.getEntities({type:art}).length};
    }finally{
        if(p.isValid)p.disconnect();
    }
}

system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id!=="seasons:walltest"||!["rotate","reload"].includes(e.message))return;
    run(e.message).then(r=>log("SUCCESS "+JSON.stringify(r))).catch(err=>log("FAIL "+err+" "+err.stack));
});
