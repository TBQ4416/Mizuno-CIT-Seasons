// Disposable GameTest. Reopen the same room without tapping or rebuilding it.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {Direction,GameMode,system,world} from "@minecraft/server";

const wait=n=>new Promise(done=>system.runTimeout(done,n));
const check=(ok,what)=>{if(!ok)throw Error(what);};
const chalk="mzc:chalk",topiary="mzc:topiary";

function stands(d){
    const base=world.getDefaultSpawnLocation();
    function find(row,id){
        const table=d.getBlock({x:base.x,y:base.y+1,z:base.z-15-7*row});
        const b=[table,table.above().north(),table.above()].find(b=>b.typeId===id);
        check(b,"Missing "+id+" on first page");
        return b;
    }
    return [find(0,"mzc:painting_0"),find(1,"mzc:oak_sapling_6")];
}

async function write(d){
    const p=spawnSimulatedPlayer({x:.5,y:-60,z:.5,dimension:d},"Visitor",GameMode.Creative);
    try{
        for(let i=0;i<50&&!p.hasTag("mzc_gallery_user");i++)await wait(4);
        await wait(12);
        check(p.hasTag("mzc_gallery_user"),"Room not ready");
        p.selectedSlotIndex=8;
        check(!p.getComponent("minecraft:inventory").container.getItem(8),"Need a free hand");
        p.runCommand("scriptevent mzc:gallery studio");
        await wait(10);
        const [board,pot]=stands(d);
        const floor=world.getDefaultSpawnLocation().y;
        async function tap(b,target){
            p.lookAtLocation(target);
            await wait(5);
            p.interactWithBlock(b.location,Direction.South);
            await wait(2);
            p.stopInteracting();
            await wait(5);
        }
        p.teleport({x:board.x+.5,y:floor,z:board.z+2.9},{facingLocation:board.center()});
        await wait(4);
        await tap(board,board.center()); // The first click opens a blank board.
        for(const dx of [-.16,.16])await tap(board,{...board.center(),x:board.x+.5+dx});
        p.teleport({x:pot.x+.5,y:floor,z:pot.z+2.45},{facingLocation:pot.center()});
        await wait(4);
        await tap(pot,pot.center());
        await tap(pot,pot.center());
    }finally{if(p.isValid)p.disconnect();}
}

function read(b,type,props){
    const entities=b.dimension.getEntities({type});
    check(entities.length===1,type+" actor count "+entities.length);
    const e=entities[0],at=b.center();
    if(type===chalk)at.y=b.y;
    check(["x","y","z"].every(axis=>Math.abs(e.location[axis]-at[axis])<.05),type+" displaced");
    const data={};
    for(const name of props){
        const value=e.getProperty("mzc:"+name);
        check(Number.isInteger(value),type+" missing "+name);
        data[name]=value;
    }
    return {id:b.typeId,location:b.location,states:b.permutation.getAllStates(),data};
}

async function run(phase){
    const d=world.getDimension("overworld");
    check(phase==="write"||phase==="reload","Unexpected phase");
    if(phase==="write")await write(d);
    await wait(14);
    const [board,pot]=stands(d);
    const rows=Array.from({length:6},(_,i)=>"row"+i);
    const branches=["left","middle","right"];
    const snapshot={
        chalk:read(board,chalk,["style","pose","roll","level",...rows]),
        topiary:read(pot,topiary,["shape","pose","compact",...branches])
    };
    const a=snapshot.chalk.data,b=snapshot.topiary.data;
    check(a.style===0&&rows.some(k=>a[k]>0),"No drawing "+JSON.stringify(a));
    check(b.shape===2&&b.left+b.middle+b.right>0,"No growth "+JSON.stringify(b));
    if(phase==="write")return {phase,snapshot};

    board.setType("minecraft:air");
    pot.setType("minecraft:air");
    await wait(22);
    check(board.isAir&&pot.isAir,"Base removal failed");
    const remaining=[chalk,topiary].map(type=>d.getEntities({type}).length);
    check(remaining.every(n=>n===0),"Orphaned actors "+remaining);
    return {phase,snapshot,remaining};
}

system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:studioreload")run(e.message)
        .then(r=>console.log("SEASONS SUCCESS "+JSON.stringify(r)))
        .catch(err=>console.log("SEASONS FAIL "+err+" "+err.stack));
});
