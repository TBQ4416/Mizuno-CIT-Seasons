// Disposable GameTest driver. All interactions go through the visitor's actual hand.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction, GameMode, system, world} from "@minecraft/server";

const keys=[
    "cauldron_1","cauldron_4","milk_bucket_3","milk_bucket_5","cauldron_4b",
    "potion_0","splash_potion_0","cauldron_0a","lingering_potion_0","enchanted_book_1",
    "gold_block_0","light_weighted_pressure_plate_0","book_and_quill_4","chest_0","gold_block_1"
];
const glass=[3,5,6,8];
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
        const shells=i=>dim.getEntities({type:"mzc:glass_shell",location:at(i).bottomCenter(),maxDistance:.3});
        function inspect(){
            for(const [i,key] of keys.entries()){
                const b=at(i);
                check(b.typeId==="mzc:"+key&&state(b,"turn")===0,"wrong stand "+i+": "+b.typeId);
                if(i>=10)check(state(b,"show")===0,key+" stuck");
                if(glass.includes(i))check(shells(i).length===1&&state(b,"glazed"),key+" missing or duplicate glass");
            }
        }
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
        check(at(2).typeId==="mzc:water_bucket_3","creek shelf");
        await tap(at(2).below(),next);
        await wait(15);
        inspect();
        // Keep one exhibition piece per row at 22.5° through its effect, then turn it back.
        // Try both drinks before any kettle, and the cauldron before any bottle.
        const tilted=[1,5,10];
        const flashes=[];
        for(const i of [2,3,0,1,4,7,5,6,8,9,10,11,12,13,14]){
            await approach(i);
            if(tilted.includes(i)){
                await tap(at(i),wand);
                check(state(at(i),"turn")===1,"rotation "+keys[i]);
            }
            mark(keys[i]);
            await tap(at(i));
            if(i<10){
                await wait(i<5?56:32);
                if(i===7){
                    // No other stand or item is involved in any of the seven effects.
                    for(let n=1;n<=7;n++){
                        mark("spell"+n);
                        await tap(at(i));
                        await wait(26);
                    }
                }
            }else if(i===12){
                let last=0;
                for(let tick=0;tick<40;tick++){
                    const lamp=state(at(i),"show");
                    if(lamp&&lamp!==last)flashes.push(lamp);
                    last=lamp;
                    await wait(1);
                }
                check(flashes.length===3&&flashes.every(j=>j>=1&&j<=3)&&!last,"memory sequence "+flashes);
                await tap(at(i),8,true);
            }else{
                check(state(at(i),"show")>0,"animation never started "+keys[i]);
                if(i===10)await tap(at(i)); // Rapid double click must still settle.
                await wait(50);
            }
            mark("between");
            check(at(i).typeId==="mzc:"+keys[i]&&!bag.getItem(8),"changed block or hand "+keys[i]);
            if(i>=10)check(state(at(i),"show")===0,"animation never ended "+keys[i]);
            if(tilted.includes(i)){
                check(state(at(i),"turn")===1,"animation lost pose "+keys[i]);
                await tap(at(i),wand,true);
            }
        }
        inspect();
        await approach(13);
        await tap(at(13));
        check(state(at(13),"show")>0,"chest retry");
        at(13).setType("minecraft:stone");
        mark("quiet");
        await wait(52);
        check(at(13).typeId==="minecraft:stone","old frames overwrote replacement");
        // Switch exhibits during an active particle sequence, then during an animated gift.
        for(const i of [1,14]){
            await approach(i);
            mark("interrupt");
            await tap(at(i));
            await tap(at(i).below(),next);
            mark("quiet");
            await wait(60);
            check(at(2).typeId==="mzc:terracotta_0","next shelf");
            check(glass.every(j=>!shells(j).length),"old glass after navigation");
            await tap(at(i).below(),prev);
            await wait(15);
            inspect();
        }
        // Simulate a saved frame after its in-memory animation owner is gone.
        const chest=at(13);
        chest.setPermutation(chest.permutation.withState("mzc:show",2));
        await wait(26);
        check(state(at(13),"show")===0,"detached frame did not self-reset");
        // Exercise the four colour variants that don't fit on the first page.
        const extras=["cauldron_1a","cauldron_4a","cauldron_4c","cauldron_4d"];
        await approach(0);
        const original=at(0).permutation;
        for(const extra of extras){
            at(0).setType("mzc:"+extra);
            mark(extra);
            await tap(at(0));
            await wait(43);
            check(at(0).typeId==="mzc:"+extra,"changed "+extra);
        }
        at(0).setPermutation(original);
        mark("between");
        inspect();
        await approach(1);
        await tap(at(1),compass,true);
        check(slot("mzc:cauldron_4")!==undefined,"sample");
        return {keys,extras,flashes,rotated:tilted.length,switches:4};
    }finally{
        if(p.isValid)p.disconnect();
    }
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:moments")run().then(r=>console.log("SEASONS SUCCESS "+JSON.stringify(r)))
        .catch(e=>console.log("SEASONS FAIL "+e+" "+e.stack));
});
