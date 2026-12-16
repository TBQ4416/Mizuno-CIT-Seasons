// Only the extracted 1.2.9 fixture imports the legacy helper. The new
// world runs an independent observer so its released scripts are unchanged.
import {BlockPermutation, system, world} from "@minecraft/server";
const facing="minecraft:cardinal_direction",turn="mzc:turn",roll="mzc:wall_roll";
const wait=n=>new Promise(resolve=>system.runTimeout(()=>resolve(undefined),n));
const cases=[
    ["painting_decor_32","north",1,1],
    ["painting_decor_32a","west",2,0],
    ["painting_decor_32b","east",3,-1],
    ["painting_0","south",1,-1]
];
async function verify(old,rotate){
    const d=world.getDimension("overworld");
    const casesAt=cases.map(([name,dir,t,sign],i)=>{
        const at={x:4+2*i,y:65,z:8};
        const id="mzc:"+name;
        if(old){
            const b=d.getBlock(at);
            b.setPermutation(BlockPermutation.resolve(id,{[facing]:dir,[turn]:t}));
            if(sign&&rotate(b,sign).error)throw Error("legacy setup "+id);
        }
        return {at,id,dir,t,r:(16+sign)%16};
    });
    await wait(old?25:75);
    for(const {at,id,dir,t,r} of casesAt){
        const b=d.getBlock(at),p=b.permutation;
        const actors=d.getEntities({type:"mzc:wall_art",location:b.bottomCenter(),maxDistance:.35});
        const projected=old?r!==0:id==="mzc:painting_0";
        const ok=b.typeId===id&&p.getState(facing)===dir&&p.getState(turn)===(projected?4:t)&&
            (projected?actors.length===1&&actors[0].getProperty("mzc:roll")===r:
                !actors.length&&(old||p.getState(roll)===r));
        if(!ok)throw Error(id+" "+JSON.stringify(p.getAllStates())+" art="+actors.length);
    }
    return {old,cases:casesAt.length,actors:d.getEntities({type:"mzc:wall_art"}).length};
}
export function monitor(old,rotate){
    system.afterEvents.scriptEventReceive.subscribe(e=>{
        if(e.id!=="seasons:upgrade")return;
        verify(old,rotate).then(r=>console.log("SEASONS SUCCESS "+JSON.stringify(r)))
            .catch(err=>console.error("SEASONS FAIL "+err+" "+err.stack));
    });
}
