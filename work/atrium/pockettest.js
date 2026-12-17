// Disposable GameTest. Exercise the three pages of the pocket fair with the actual room tools.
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
        const base=world.getDefaultSpawnLocation(),bag=p.getComponent("minecraft:inventory").container;
        const slot=id=>Array.from({length:bag.size},(_,i)=>i).find(i=>bag.getItem(i)?.typeId===id);
        const feather=slot("minecraft:feather"),wand=slot("mzc:rotator");
        const keys=[],extras=[];
        const table=i=>d.getBlock({x:base.x+4*(i%5-2),y:base.y+1,z:base.z-15-7*Math.floor(i/5)});
        function approach(b){
            p.teleport({x:b.x+.5,y:base.y,z:b.z+2.45},{facingLocation:b.center()});
            return wait(3);
        }
        async function tap(b,item=8,sneak=false){
            p.selectedSlotIndex=item;
            p.isSneaking=sneak;
            await wait(1);
            if(item===8)p.interactWithBlock(b.location,Direction.South);
            else p.useItemInSlotOnBlock(item,b.location,Direction.South);
            await wait(2);
            if(item===8)p.stopInteracting();else p.stopUsingItem();
            p.isSneaking=false;
            await wait(3);
        }
        check(p.selectedSlotIndex===8&&feather<8&&wand<8,"tools");
        const animal=(b,type)=>d.getEntities({type:"mzc:"+type,location:b.center(),maxDistance:.75})[0];
        p.runCommand("scriptevent mzc:gallery pocket");
        await wait(12);
        check(table(2).typeId==="mzc:barrel_0","fair entrance");
        for(let page=0;page<3;page++){
            if(page){
                mark("next");
                await approach(table(2));
                await tap(table(2),feather);
                await wait(8);
                check(p.selectedSlotIndex===8&&!d.getEntities({type:"mzc:peek"}).length,"cleanup");
            }
            for(let i=0;i<(page===2?3:15);i++){
                const b=table(i),k=b.typeId.slice(4);
                check(b.typeId.startsWith("mzc:"),"missing "+page+"/"+i);
                (page?extras:keys).push(k);
                await approach(b);
                mark(k);
                if(k.startsWith("bone_")){
                    await tap(b);
                    const e=animal(b,"pup");
                    check(e&&e.getProperty("mzc:coat")===["bone_0","bone_1","bone_1a"].indexOf(k),k+" coat");
                    await tap(b);
                    check(e.getProperty("mzc:trick")===1,k+" trick");
                    await tap(b,8,true);
                    check(!e.isValid,k+" dismiss");
                }else if(k.startsWith("barrel_")){
                    await tap(b);
                    for(let round=0;round<(k==="barrel_0"?5:1);round++){
                        const e=animal(b,"peek");
                        check(e&&e.getProperty("mzc:otter")===Number(k.endsWith("d")),k+" model "+round);
                        p.lookAtLocation({x:e.location.x,y:b.y+.36,z:b.z+.5});
                        await wait(5);
                        await tap(b);
                        check(e.isValid&&e.getProperty("mzc:caught")===1,k+" caught "+round);
                        await wait(10);
                        check(!e.isValid,k+" expire");
                    }
                    if(k!=="barrel_0")await tap(b,8,true);
                    check(!animal(b,"peek"),k+" stop");
                }else if(k.startsWith("glass_bottle_")){
                    await tap(b);
                    if(k==="glass_bottle_0"){
                        for(let r=0;r<3;r++){await wait(14);await tap(b);}
                    }else await tap(b);
                }else{
                    check(k.startsWith("chest_"),k);
                    await tap(b);
                    await tap(b);
                    await tap(b,8,true);
                }
                check(b.typeId==="mzc:"+k&&!bag.getItem(8),k+" changed");
            }
        }
        mark("cleanup");
        p.runCommand("scriptevent mzc:gallery 游园");
        await wait(9);
        const bone=table(0),barrel=table(1);
        await approach(bone);
        await tap(bone);
        await approach(barrel);
        await tap(barrel);
        check(animal(bone,"pup")&&animal(barrel,"peek"),"start two");
        await tap(barrel,feather);
        await wait(8);
        check(!["peek","pup"].some(id=>d.getEntities({type:"mzc:"+id}).length),"orphaned helpers");
        mark("quiet");
        await wait(60);
        return {keys,extras};
    }finally{if(p.isValid)p.disconnect();}
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:pocket")run().then(r=>console.log("SEASONS SUCCESS "+JSON.stringify(r)))
        .catch(e=>console.log("SEASONS FAIL "+e+" "+e.stack));
});
