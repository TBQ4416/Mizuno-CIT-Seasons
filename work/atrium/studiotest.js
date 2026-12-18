// Disposable GameTest. Exercise the two studio pages with the actual room tools.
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
        function stand(i){
            const a=table(i);
            return [a,a.above().north(),a.above()].find(b=>b.typeId.startsWith("mzc:"));
        }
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
            await wait(2);
        }
        check(p.selectedSlotIndex===8&&feather<8&&wand<8,"tools");
        const wall=slot("mzc:wall_rotator");
        const actor=(a,type)=>d.getEntities({type:"mzc:"+type,location:{
            x:a.x+.5,y:a.y+(type==="chalk"?0:.5),z:a.z+.5},maxDistance:.25})[0];
        const values=(e,props)=>props.map(id=>e.getProperty("mzc:"+id));
        const rows=e=>values(e,Array.from({length:6},(_,i)=>"row"+i));
        const sprouts=e=>values(e,["left","middle","right"]).reduce((a,b)=>a+b);
        const cleared=()=>["mzc:chalk","mzc:topiary"].every(type=>!d.getEntities({type}).length);
        p.runCommand("scriptevent mzc:gallery studio");
        await wait(10);
        check(stand(2)?.typeId==="mzc:painting_0"&&wall<8,"studio opener");
        let snapshot;
        for(let page=0;page<2;page++){
            if(page){
                mark("restore");
                p.runCommand("scriptevent mzc:gallery 创作");
                await wait(12);
                check(cleared(),"stale actors after search");
                const b=stand(2);
                await approach(b);
                await tap(b,8,true);
                check(String(rows(actor(b,"chalk")))===snapshot,"restoring sketch");
                await approach(table(0));
                await tap(table(0).below(),feather);
                await wait(10);
                check(cleared()&&p.selectedSlotIndex===8,"page change");
            }
            for(let i=0;i<(page?11:15);i++){
                const b=stand(i);
                check(b,"missing stand "+page+"/"+i);
                const k=b.typeId.slice(4);
                (page?extras:keys).push(k);
                await approach(b);
                if(k.startsWith("painting_")){
                    p.lookAtLocation({x:b.x+.56,y:b.y+.56,z:b.z+.072});
                    await wait(5);
                }
                mark(k);
                await tap(b);
                await tap(b);
                if(k.startsWith("painting_")){
                    const e=actor(b,"chalk"),style=e?.getProperty("mzc:style");
                    check(e&&style===["painting_0","painting_0d","painting_0b","painting_0a","painting_0c"].indexOf(k),k+" style");
                    const n=style<3?6:3;
                    const board=()=>rows(e).slice(0,n).flatMap(v=>Array.from({length:n},(_,x)=>Math.floor(v/5**x)%5));
                    const ink=board();
                    check(ink.filter(Boolean).length===[1,2,4,2,0][style],k+" board "+ink);
                    if(style===3){
                        // Play against the actual reply, wherever the cat decided to go.
                        const lines=[[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
                        const won=(g,mark)=>lines.some(line=>line.every(i=>g[i]===mark));
                        let g=ink;
                        check(g[4]===1&&g.includes(2),"first move "+g);
                        while(g.includes(0)&&!won(g,1)&&!won(g,2)){
                            const i=g.indexOf(0);
                            // Row zero is at the top of the painting. Aim a little above
                            // the cell centre to allow for the simulated player's eye offset.
                            const target={x:b.x+.5+(i%3-1)*.25,y:b.y+.55+(1-Math.floor(i/3))*.25,z:b.z+.072};
                            p.lookAtLocation(target);
                            await wait(6);
                            const hit=p.getBlockFromViewDirection({maxDistance:5,includePassableBlocks:true});
                            check(hit?.block.typeId===b.typeId,"missed board "+i);
                            p.interactWithBlock(b.location,hit.face);
                            await wait(2);
                            p.stopInteracting();
                            await wait(3);
                            const next=board();
                            check(next[i]===1&&g.every((v,j)=>!v||next[j]===v),"target "+i+" on "+g+" became "+next+" hit "+JSON.stringify(hit.faceLocation));
                            g[i]=1;
                            const replies=next.filter((v,j)=>v!==g[j]);
                            if(won(g,1)||!g.includes(0))check(!replies.length,"extra reply "+next);
                            else check(replies.length===1&&replies[0]===2,"cat reply "+next);
                            g=next;
                        }
                        await tap(b);
                        check(!board().some(Boolean),"new game");
                    }
                    if(style===0){
                        snapshot=String(rows(e));
                        await tap(b,wall);
                        await wait(9);
                        check(e.isValid&&e.getProperty("mzc:roll")===1&&String(rows(e))===snapshot,"board roll");
                        await tap(b,wall,true);
                        await wait(9);
                        check(e.getProperty("mzc:roll")===0,"board undo");
                    }
                    if(style===4){
                        await tap(b);
                        check(e.getProperty("mzc:level")===1,"next puzzle");
                    }
                }else if(k.startsWith("oak_sapling_")){
                    await tap(b);
                    const e=actor(b,"topiary");
                    check(e&&sprouts(e)===3,k+" growth");
                    await tap(b,8,true);
                    check(sprouts(e)===2,k+" trim");
                    const before=e.getProperty("mzc:pose");
                    await tap(b,wand);
                    await wait(12);
                    check(e.isValid&&sprouts(e)===2&&e.getProperty("mzc:pose")===(before+1)%16,k+" rotation");
                }else if(k.startsWith("book_")){
                    await tap(b);
                    await tap(b,8,true);
                }else{
                    await wait(4);
                    await tap(b);
                    await tap(b,8,true);
                    await wait(22);
                    await tap(b,8,true); // play again from the pack's per-player storage
                    await wait(22);
                }
                check(b.typeId==="mzc:"+k&&!bag.getItem(8),"changed "+k);
            }
        }
        return {keys,extras};
    }finally{if(p.isValid)p.disconnect();}
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:studio")run().then(r=>console.log("SEASONS SUCCESS "+JSON.stringify(r)))
        .catch(e=>console.log("SEASONS FAIL "+e+" "+e.stack));
});
