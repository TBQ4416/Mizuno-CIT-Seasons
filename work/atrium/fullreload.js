import {BlockPermutation, ItemStack, system, world} from "@minecraft/server";

const wait = n=>new Promise(done=>system.runTimeout(done,n));
const state = "mzc:turn", dir = "minecraft:cardinal_direction", full = "mzc:full_model";
const rows = [["mzc:fern_1",1,5],["mzc:painting_3",2,6],["mzc:vine_5",3,3]];

async function run(phase) {
    const d=world.getDimension("overworld");
    const at=(x,y=64)=>d.getBlock({x,y,z:6});
    const original=phase==="original";
    if (original) at(2).setType("minecraft:chest");
    const chest=at(2).getComponent("minecraft:inventory").container;
    if (original) {
        rows.forEach(([id,t],i)=>{
            const perm=BlockPermutation.resolve(id,{[dir]:"east",[state]:t});
            if (i===2) for(let j=0;j<3;j++)
                at(5+i*3,64-j).setPermutation(perm.withState("minecraft:multi_block_part",j));
            else at(5+i*3).setPermutation(perm);
            const item=new ItemStack(id,i+2);
            item.nameTag="saved-"+i;
            chest.setItem(i,item);
        });
    }
    const visitor=original ? undefined : spawnSimulatedPlayer({x:8.5,y:64,z:8.5,dimension:d},"ReturningVisitor");
    await wait(original?8:85);
    visitor?.disconnect();
    for(const [i,[id,t,pose]] of rows.entries()){
        const b=at(5+i*3), p=b.permutation, stack=chest.getItem(i);
        if (b.typeId!==id || p.getState(state)!==t || p.getState(dir)!=="east")
            throw Error(id+" changed "+JSON.stringify(p.getAllStates()));
        if (stack?.typeId!==id || stack.amount!==i+2 || stack.nameTag!=="saved-"+i)
            throw Error("changed stack "+i);
        if (!original) {
            const es=d.getEntities({type:full,location:b.center(),maxDistance:.8});
            if (!p.getState("mzc:full") || es.length!==1 || es[0].getProperty("mzc:pose")!==pose)
                throw Error(id+" display count "+es.length+" "+JSON.stringify(p.getAllStates()));
        }
    }
    return {phase,stacks:rows.length,displays:original?0:d.getEntities({type:full}).length};
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id!=="seasons:fullreload")return;
    run(e.message).then(r=>console.log("SEASONS SUCCESS "+JSON.stringify(r)))
        .catch(err=>console.log("SEASONS FAIL "+err+" "+err.stack));
});
