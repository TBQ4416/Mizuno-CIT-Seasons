// Test only the public actions: survival placement, wands, lamp switch and mining.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction, GameMode, ItemStack, system, world} from "@minecraft/server";

const names=["spruce_leaves_3","spruce_leaves_3a","painting_decor_16","painting_decor_16a",
             "lily_of_the_valley_0","glowstone_0"];
const spin="mzc:rotator", tilt="mzc:wall_rotator", boards="minecraft:oak_planks";
const wait=t=>new Promise(done=>system.runTimeout(done,t));
const log=s=>console.log("SEASONS "+s);
// Index 0 is a player looking south. Step 3 uses the NEXT cardinal's negative mesh.
const directions=["south","south","south","west","west","west","west","north",
                  "north","north","north","east","east","east","east","south"];

async function run(){
    const dim=world.getDimension("overworld");
    const at=y=>dim.getBlock({x:8,y,z:8});
    for(let x=4;x<=12;x++)for(let z=4;z<=12;z++)dim.getBlock({x,y:63,z}).setType(boards);
    const player=spawnSimulatedPlayer({x:8.5,y:64,z:11.5,dimension:dim},"Mounting",GameMode.Survival);
    const result={floor:0,ceiling:0,wall:0,drops:0,turns:0,lights:0};
    try{
        await wait(12);
        const bag=player.getComponent("minecraft:inventory").container;
        bag.clearAll();
        const wall=at(65);
        // Each side click deliberately aims closer to the adjacent cardinal.
        const sides=[
            [wall.north(),Direction.South,"north",112.5],
            [wall.east(), Direction.West, "east",-22.5],
            [wall.south(),Direction.North,"south",67.5],
            [wall.west(), Direction.East, "west",22.5],
        ];
        const actors=()=>dim.getEntities({location:wall.center(),maxDistance:4})
            .filter(e=>e.typeId.startsWith("mzc:"));
        const items=()=>dim.getEntities({type:"minecraft:item"});

        async function exercise(name,surface,support,face,facing,yaw,circle){
            const id="mzc:"+name, mounted=surface===2;
            const b=at(mounted?65:surface===1?66:64);
            const label=name+" "+face+" yaw "+yaw;
            const check=(ok,why)=>{
                if(!ok)throw Error(label+" "+why+" got "+b.typeId+" "+JSON.stringify(b.permutation.getAllStates()));
            };
            let step=mounted?0:(yaw/22.5+16)%16, lit=true;
            function expect(stage){
                const perm=b.permutation;
                const pose=mounted?2+Math.floor(step/4):surface;
                const dir=mounted?facing:directions[step];
                check(b.typeId===id && perm.getState("minecraft:cardinal_direction")===dir &&
                    perm.getState("mzc:surface")===pose && perm.getState("mzc:turn")===step%4,
                    stage+" expected "+[dir,pose,step%4]);
                if(name==="glowstone_0")check(perm.getState("mzc:lit")===lit,stage+" lit="+lit);
                check(support.typeId===boards,stage+" lost support");
                check(!actors().length,stage+" created a helper entity");
            }
            async function use(item,target,amount=1,sneak=false){
                bag.setItem(0,new ItemStack(item,amount));
                player.selectedSlotIndex=0;
                player.isSneaking=sneak;
                await wait(3);
                player.setRotation({x:mounted?0:surface===1?-25:30,y:yaw});
                player.useItemInSlotOnBlock(0,target.location,face);
                await wait(2);
                player.stopUsingItem();
                player.isSneaking=false;
                await wait(6);
                const held=bag.getItem(0);
                check(held?.typeId===item && held.amount===(item===id?amount-1:amount),
                      "wrong cost for "+item+" "+held?.amount);
            }
            async function turn(tool,reverse=false){
                await use(tool,b,1,reverse);
                step=(step+(reverse?15:1))%16;
                expect(tool+(reverse?" reverse":" forward"));
                result.turns++;
            }
            async function toggle(){
                // A non-placeable stick sends the same interaction as a tap on the lamp.
                await use("minecraft:stick",b);
                lit=!lit;
                expect("switch");
                result.lights++;
            }

            const a=yaw*Math.PI/180;
            player.teleport({x:8.5+3*Math.sin(a),y:64,z:8.5-3*Math.cos(a)});
            check(b.isAir && !items().length && !actors().length,"dirty fixture");
            support.setType(boards);
            await use(id,support,3);
            expect("placement");
            if(mounted)result.wall++;else if(surface===1)result.ceiling++;else result.floor++;

            if(name==="glowstone_0")await toggle();
            if(!mounted || facing==="north"){
                const first=step;
                if(mounted){
                    await turn(tilt,true); // 0 -> 15 crosses the surface-state boundary.
                    await turn(tilt);
                }
                await turn(spin);
                await turn(spin,true);
                if(circle)for(let i=0;i<16;i++)await turn(mounted?tilt:spin);
                check(step===first,"failed to return to starting angle");
            }
            if(name==="glowstone_0")await toggle();

            bag.setItem(0);
            await wait(3);
            player.breakBlock(b.location,face);
            for(let i=0;i<20&&!b.isAir;i++)await wait(2);
            player.stopBreakingBlock();
            await wait(5);
            const drops=items(), stack=drops[0]?.getComponent("minecraft:item").itemStack;
            check(b.isAir && support.typeId===boards && drops.length===1 && stack?.typeId===id &&
                  stack.amount===1 && !actors().length,"wrong survival drop or leftover display");
            drops[0].remove();
            result.drops++;
            if(surface!==0)support.setType("minecraft:air");
            await wait(2);
        }

        for(const [i,name] of names.entries()){
            await exercise(name,0,at(63),Direction.Up,null,[22.5,67.5,-22.5,45,90,-135][i],i===0);
            await exercise(name,1,at(67),Direction.Down,null,[-67.5,135,157.5,-45,0,112.5][i],i===3);
            for(const [support,face,facing,yaw] of sides)
                await exercise(name,2,support,face,facing,yaw,name==="glowstone_0"&&facing==="north");
            log(name+" all six faces and survival drops OK");
        }
        return result;
    }finally{
        if(player.isValid)player.disconnect();
    }
}

system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:surfacetest")run().then(v=>log("SUCCESS "+JSON.stringify(v)))
        .catch(err=>log("FAIL "+err+" "+err.stack));
});
