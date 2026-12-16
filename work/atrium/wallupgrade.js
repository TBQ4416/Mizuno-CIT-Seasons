// Only the extracted fixtures import the legacy helper. The new
// world runs an independent observer so its released scripts are unchanged.
import {BlockPermutation, system, world} from "@minecraft/server";
import {views} from "./wall_data.js";
const facing="minecraft:cardinal_direction",turn="mzc:turn",roll="mzc:wall_roll";
const wait=n=>new Promise(resolve=>system.runTimeout(()=>resolve(undefined),n));
const shelves=[
    ["painting_decor_32","north",1,1],
    ["painting_decor_32a","west",2,0],
    ["painting_decor_32b","east",3,-1],
    ["painting_0","south",1,-1]
];
// In 1.2.10 upright player placements used turn 4. Zero sub-angles have
// no dynamic property, whereas nonzero ones store the horizontal pose.
const upright=[
    ["torch_5_wall","north",0,0],
    ["spruce_leaves_2a","west",1,0],
    ["poppy_0_wall","east",3,0],
    ["red_tulip_0_wall","south",0,0],
    ["torch_5_wall","east",2,-1]
];
async function verify(old,version,rotate){
    const d=world.getDimension("overworld");
    const is10=version==="1.2.10",cases=is10?upright:shelves;
    const casesAt=cases.map(([name,dir,t,sign],i)=>{
        const at={x:4+2*i,y:65,z:8};
        const id="mzc:"+name;
        if(old){
            const b=d.getBlock(at);
            b.setPermutation(BlockPermutation.resolve(id,{[facing]:dir,[turn]:t}));
            if((sign||is10)&&rotate(b,sign).error)throw Error("legacy setup "+id);
        }
        return {at,id,name,dir,t,r:(16+sign)%16};
    });
    await wait(old?25:75);
    for(const {at,id,name,dir,t,r} of casesAt){
        const b=d.getBlock(at),p=b.permutation;
        const actors=d.getEntities({type:"mzc:wall_art",location:b.bottomCenter(),maxDistance:.35});
        const shelf=name.startsWith("painting_decor_32");
        const projected=old?is10||r!==0:!shelf&&r!==0;
        const yaw=(["north","east","south","west"].indexOf(dir)*4+(t===3?-1:t)+16)%16;
        const candle=name==="torch_5_wall",view=views[name].frames[candle?1:0];
        const poseOK=projected?
            actors.length===1&&actors[0].getProperty("mzc:roll")===r&&
            actors[0].getProperty("mzc:pose")===yaw&&actors[0].getProperty("mzc:view")===view:
            !actors.length&&(old||!shelf||p.getState(roll)===r);
        const ok=poseOK&&b.typeId===id&&p.getState(facing)===dir&&p.getState(turn)===(projected?4:t)&&
            (!candle||p.getState("mzc:lit")===true);
        if(!ok)throw Error(id+" "+JSON.stringify(p.getAllStates())+" art="+actors.length);
    }
    return {old,cases:casesAt.length,actors:d.getEntities({type:"mzc:wall_art"}).length};
}
export function monitor(old,version,rotate){
    system.afterEvents.scriptEventReceive.subscribe(e=>{
        if(e.id!=="seasons:upgrade")return;
        verify(old,version,rotate).then(r=>console.log("SEASONS SUCCESS "+JSON.stringify(r)))
            .catch(err=>console.error("SEASONS FAIL "+err+" "+err.stack));
    });
}
