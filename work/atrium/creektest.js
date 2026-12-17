// Disposable GameTest driver. All interactions go through the visitor's actual hand.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction, GameMode, system, world} from "@minecraft/server";

const keys=[
  "blue_orchid_1","sunflower_0","water_bucket_3","pink_tulip_0a","dandelion_1",
  "bucket_of_tropical_fish_0","bucket_of_cod_0","fishing_rod_1","bucket_of_salmon_0","bucket_of_pufferfish_0",
  "paper_2","book_1","book_and_quill_1","book_and_quill_2","book_10"
];
const wait=n=>new Promise(done=>system.runTimeout(done,n));
const mark=key=>console.log("MOMENT_AT "+key);
const check=(ok,msg)=>{if(!ok)throw Error(msg);};
const state=(b,name)=>b.permutation.getState("mzc:"+name);

async function run(){
    const dim=world.getDimension("overworld");
    const p=spawnSimulatedPlayer({x:.5,y:-60,z:.5,dimension:dim},"Visitor",GameMode.Creative);
    try{
        for(let i=0;i<50&&!p.hasTag("mzc_gallery_user");i++)await wait(4);
        await wait(15);
        const base=world.getDefaultSpawnLocation();
        const bag=p.getComponent("minecraft:inventory").container;
        const slot=id=>Array.from({length:bag.size},(_,i)=>i).find(i=>bag.getItem(i)?.typeId===id);
        const next=slot("minecraft:feather"),prev=slot("minecraft:paper");
        const wand=slot("mzc:rotator"),compass=slot("minecraft:compass");
        check([next,prev,wand,compass].every(i=>i<8)&&p.selectedSlotIndex===8&&!bag.getItem(8),"starter tools");
        const at=i=>dim.getBlock({x:base.x+4*(i%5-2),y:base.y+1,z:base.z-15-7*Math.floor(i/5)});
        async function approach(i){
            const b=at(i);
            p.teleport({x:b.x+.5,y:base.y,z:b.z+2.35},{facingLocation:b.center()});
            await wait(4);
        }
        async function tap(b,hand=8,sneak=false){
            p.selectedSlotIndex=hand;
            p.isSneaking=sneak;
            await wait(1);
            if(hand===8)p.interactWithBlock(b.location,Direction.South);
            else p.useItemInSlotOnBlock(hand,b.location,Direction.South);
            await wait(2);
            if(hand===8)p.stopInteracting();
            else p.stopUsingItem();
            p.isSneaking=false;
            await wait(2);
        }
        const pose=i=>i<5?"garden_pose":i<10?"leap":"page";
        const flowers=[1,3];
        function inspect(){
            for(const [i,key] of keys.entries()){
                const b=at(i);
                check(b.typeId==="mzc:"+key&&state(b,"turn")===0,key+" wrong stand "+b.typeId);
                if(!flowers.includes(i))check(state(b,pose(i))===0,key+" stuck");
            }
        }
        // Check the actual states reached in-game. A registered block alone
        // does not guarantee that the client can draw its animated poses.
        async function watchFlight(b){
            const frames=new Set();
            for(let t=0;t<34;t++){
                frames.add(state(b,"garden_pose"));
                await wait(1);
            }
            check([0,1,2,3,4].every(n=>frames.has(n))&&state(b,"garden_pose")===0,
                  b.typeId+" flight "+[...frames]);
        }
        async function visit(i,duration,sneak=false){
            await approach(i);
            const b=at(i);
            mark(keys[i]);
            const flight=(i===0||i===4)?watchFlight(b):undefined;
            await tap(b,8,sneak);
            if(!flowers.includes(i))check(state(b,pose(i))>0,"pose not moving "+keys[i]);
            await wait(duration);
            if(flight)await flight;
            if(!flowers.includes(i))check(state(b,pose(i))===0,"pose not reset "+keys[i]);
            check(!bag.getItem(8),"unexpected item");
        }
        p.runCommand("scriptevent mzc:gallery studio");
        await wait(10);
        const canvas=at(2).above().north();
        check(canvas.typeId==="mzc:painting_0","studio opener");
        await tap(canvas,next);
        await wait(10);
        check(at(2).typeId==="mzc:spruce_sapling_1","fair display");
        await tap(at(2).below(),next);
        await wait(10);
        check(at(2).typeId==="mzc:crafting_table_5","travel display");
        await tap(at(2).below(),next);
        await wait(10);
        check(at(2).typeId==="mzc:cauldron_3","kitchen display");
        await tap(at(2).below(),next);
        await wait(10);
        inspect();
        // Aim at the thin book itself (its selection box is only two pixels high).
        const book=at(11), page={x:book.x+.5,y:book.y+.06,z:book.z+.5};
        const reading=()=>p.getBlockFromViewDirection({maxDistance:8,includePassableBlocks:true})?.block.typeId==="mzc:book_1";
        await approach(11);
        p.selectedSlotIndex=8;
        mark("beforeBook");
        p.lookAtLocation(page);
        await wait(14);
        check(reading(),"missed the open book "+JSON.stringify([p.getHeadLocation(),p.getRotation()]));
        mark("book_1");
        for(let n=0;n<4;n++){
            await tap(book);
            check(state(book,"page")>0,"book did not turn");
            await wait(12);
            check(state(book,"page")===0&&reading()&&!bag.getItem(8),"lost book while turning");
        }
        for(let n=0;n<18;n++){
            await wait(6);
            check(reading(),"lost book while reading");
        }
        mark("away");
        p.lookAtLocation({x:page.x,y:page.y+1.5,z:page.z});
        await wait(12);
        check(!reading(),"still looking at the book");
        mark("backToBook");
        p.lookAtLocation(page);
        await wait(14);
        check(reading(),"missed book after looking back");
        // Start with the former rewards. No casts, watering, letters or stamps yet.
        await visit(14,94);
        for(let n=0;n<4;n++)await visit(13,30);
        await visit(12,32);
        await visit(10,26);
        // Try a fish before and after the rod. Both must leap on the first tap.
        for(const i of [8,7,6,5,9])await visit(i,16);
        for(const i of [1,0,2,3,4]){
            if(i===2){
                await approach(i);
                await tap(at(i),wand);
                check(state(at(i),"turn")===1,"can yaw");
            }
            await visit(i,32);
            if(i===2){
                check(state(at(i),"turn")===1,"can yaw lost");
                await tap(at(i),wand,true);
            }
        }
        inspect();
        const extras=["allium_0","azure_bluet_0","blue_orchid_0","bucket_of_tropical_fish_1","cactus_2","cornflower_0","dandelion_0","dandelion_2","lilac_0","lily_of_the_valley_0","orange_tulip_0","orange_tulip_0a","oxeye_daisy_0","peony_0","pink_tulip_0","poppy_0","red_tulip_0","red_tulip_0a","rose_bush_0","white_tulip_0","white_tulip_0a","wither_rose_0"];
        await approach(0);
        for(const extra of extras){
            const b=at(0);
            b.setType("mzc:"+extra);
            await wait(2);
            mark(extra);
            const flight=extra==="dandelion_2"?watchFlight(b):undefined;
            await tap(b);
            if(flight)await flight;
            else await wait(extra.startsWith("bucket_of")?16:8);
            check(b.typeId==="mzc:"+extra,"changed "+extra);
        }
        mark("between");
        at(0).setType("mzc:"+keys[0]);
        await approach(14);
        await tap(at(14));
        await wait(9);
        await tap(at(14).below(),next);
        mark("quiet");
        await wait(40);
        check(at(2).typeId==="mzc:milk_bucket_3","tea page");
        await tap(at(14).below(),prev);
        await wait(10);
        inspect();
        for(const i of [0,6,12]){
            await approach(i);
            mark("interrupt");
            await tap(at(i));
            at(i).setType("minecraft:stone");
            mark("quiet");
            await wait(32);
            check(at(i).typeId==="minecraft:stone","replacement "+i);
        }
        return {keys,extras};
    }finally{
        if(p.isValid)p.disconnect();
    }
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:creek")run().then(r=>console.log("SEASONS SUCCESS "+JSON.stringify(r)))
        .catch(e=>console.log("SEASONS FAIL "+e+" "+e.stack));
});
