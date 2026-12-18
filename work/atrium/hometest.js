// Disposable BDS visitor for the three counters of the small gallery.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction,GameMode,system,world} from "@minecraft/server";
const wait=n=>new Promise(done=>system.runTimeout(done,n));
const mark=k=>console.log("MOMENT_AT "+k);
const check=(ok,what)=>{if(!ok)throw Error(what);};

async function run(){
    const d=world.getDimension("overworld");
    const p=spawnSimulatedPlayer({x:.5,y:-60,z:.5,dimension:d},"Visitor",GameMode.Creative);
    try{
        for(let i=0;i<50&&!p.hasTag("mzc_gallery_user");i++)await wait(4);
        await wait(10);
        const base=world.getDefaultSpawnLocation();
        const keys=["painting_2c","painting_3c","painting_3b","painting_5c","painting_8",
            "painting_decor_51a","painting_decor_10","painting_decor_51","painting_decor_51e","painting_decor_91",
            "oak_sign_bakery","green_carpet_0a","egg_3","spruce_sign_coffee","oak_sign_2"];
        const cell=i=>d.getBlock({x:base.x+4*(i%5-2),y:base.y+([0,4,12,14].includes(i)?1:2),
            z:base.z-16-7*Math.floor(i/5)+([12,14].includes(i)?1:0)});
        for(let i=0;i<15;i++)check(cell(i).typeId==="mzc:"+keys[i],i+" got "+cell(i).typeId);
        const actors=id=>d.getEntities({type:"mzc:"+id});
        async function tap(i,sneak=false,top=false){
            const b=top?cell(i).above():cell(i);
            p.teleport({x:b.x+.5,y:base.y,z:b.z+2.45},{facingLocation:b.center()});
            p.selectedSlotIndex=8;
            p.isSneaking=sneak;
            await wait(3);
            p.interactWithBlock(b.location,Direction.South);
            await wait(2);
            p.stopInteracting();
            p.isSneaking=false;
            await wait(4);
        }
        for(let i=0;i<5;i++){
            mark(keys[i]);
            await tap(i,false,i===0);
            const picture=actors("canvas");
            check(picture.length===1&&picture[0].getProperty("mzc:picture")===[1,3,0,2,4][i],"painting "+keys[i]);
            if(i===2)await wait(62);
            else await tap(i,true,i===4);
            check(!actors("canvas").length,"canvas did not stop");
            if(i===0||i===4){
                // Replay the two tall prints from the other half through natural expiry.
                await tap(i,false,i===4);
                await wait(30);
                const live=actors("canvas");
                check(live.length===1&&live[0].getProperty("mzc:picture")===(i===0?1:4),"replay "+keys[i]);
                await wait(32);
                check(!actors("canvas").length,"canvas after expiry "+keys[i]);
                check([cell(i),cell(i).above()].every(b=>b.typeId==="mzc:"+keys[i]),"lost print "+keys[i]);
            }
        }
        for(const i of [5,7,8]){
            mark(keys[i]);
            await tap(i);
            check(actors("drawer_slide").length,"no drawer "+keys[i]);
            check(!actors("drawer_store").length,"empty drawer kept storage");
        }
        for(const i of [9,10,12,13,14]){
            mark(keys[i]);
            await tap(i,false,i===12);
            if(i===10){await tap(i,true);await tap(i);}
        }
        mark(keys[11]);
        await tap(11);
        await wait(10);
        const wall=()=>actors("wall_art").find(e=>Math.abs(e.location.x-cell(11).x-.5)<.1);
        check(wall()?.getProperty("mzc:fold")===8,"not folded");
        await tap(11);
        await wait(15);
        check(cell(11).permutation.getState("mzc:turn")===0&&!wall(),"awning not restored");
        check(!actors("drawer_slide").length,"drawer motion orphaned");
        const bag=p.getComponent("minecraft:inventory").container;
        const wand=Array.from({length:9},(_,i)=>i).find(i=>bag.getItem(i)?.typeId==="mzc:wall_rotator");
        async function tilt(i,reverse=false){
            const b=cell(i);
            p.teleport({x:b.x+.5,y:base.y,z:b.z+2.45},{facingLocation:b.center()});
            p.selectedSlotIndex=wand;
            p.isSneaking=reverse;
            await wait(3);
            p.useItemInSlotOnBlock(wand,b.location,Direction.South);
            await wait(2);
            p.stopUsingItem();
            p.isSneaking=false;
            await wait(10);
            check(cell(i).permutation.getState("mzc:turn")===(reverse?0:4),"tilt "+keys[i]);
        }
        for(const i of [11,2,7,10,6]){
            mark("tilt");
            await tilt(i);
            mark("rolled_"+keys[i]);
            await tap(i);
            if(i===11){
                await wait(10);
                check(wall()?.getProperty("mzc:fold")===8,"fold while tilted");
                await tap(i);
                await wait(10);
                check(wall()?.getProperty("mzc:roll")===1&&wall()?.getProperty("mzc:fold")===0,"tilt lost");
            }
            if(i===2){
                check(actors("canvas").length,"rolled painting");
                await tap(i,true);
            }
            if(i===7)check(actors("drawer_slide").length,"rolled drawer");
            if(i===6)break;
            await tilt(i,true);
        }
        // A simulated player has no form client. Verify the interaction enters
        // the editor here, and exercise editing separately in homecheck.mjs.
        check(!actors("canvas").length,"rolled canvas left behind");
        return {keys,extras:[]};
    }finally{if(p.isValid)p.disconnect();}
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:home")run().then(r=>console.log("SEASONS SUCCESS "+JSON.stringify(r)))
        .catch(e=>console.log("SEASONS FAIL "+e+" "+e.stack));
});
