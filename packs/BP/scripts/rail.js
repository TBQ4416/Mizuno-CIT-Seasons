import {system} from "@minecraft/server";

const facing="minecraft:cardinal_direction", opened="mzc:gate_open", lowered="mzc:in_wall";
const acrossX=d=>d==="north"||d==="south";
const isWall=b=>b?.typeId.endsWith("_wall") &&
    (b.typeId.startsWith("minecraft:") || b.typeId.startsWith("mzc:je_"));
function wallState(b,dir){
    const sides=acrossX(dir)?[b.east(),b.west()]:[b.north(),b.south()];
    if(sides.some(isWall))return true;
    if(sides.some(n=>!n))return b.permutation.getState(lowered);
    return false;
}
function shape({block:b}){
    if(!b.isValid)return;
    const p=b.permutation;
    if(p.getState(lowered)===undefined)return;
    let wall;
    try{wall=wallState(b,p.getState(facing));}catch{return;}
    if(p.getState(lowered)!==wall)b.setPermutation(p.withState(lowered,wall));
}
function setGate(b,open,from){
    if(!b?.isValid)return;
    const p=b.permutation;
    if(p.getState(opened)===undefined||p.getState(opened)===open)return;
    let d=p.getState(facing);
    // Like a vanilla gate, swing away from the player, along the current axis.
    if(open&&from){
        const c=b.center();
        d=acrossX(d)?(from.z<c.z?"south":"north"):(from.x<c.x?"east":"west");
    }
    b.setPermutation(p.withState(facing,d).withState(opened,open));
    const wood=b.typeId.includes("cherry_")?"cherry_wood_":/_(crimson|warped)_/.test(b.typeId)?"nether_wood_":"";
    b.dimension.playSound((open?"open.":"close.")+wood+"fence_gate",b.center(),{volume:0.85,pitch:0.97+Math.random()*0.08});
}
export function useGate({block:b,player}){
    if(!player?.isValid)return;
    const held=player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex)?.typeId;
    if(held==="mzc:rotator" || held==="mzc:wall_rotator" || (player.hasTag("mzc_gallery_user")&&["minecraft:compass","minecraft:feather","minecraft:paper"].includes(held)))return;
    if(!player?.isValid||!b?.isValid)return;
    setGate(b,!b.permutation.getState(opened),player.location);
}
system.beforeEvents.startup.subscribe(({blockComponentRegistry})=>{
    blockComponentRegistry.registerCustomComponent("mzc:rail_grain",{
        onPlace({block}){
            if(!block?.isValid)return;
            const p=block.permutation;
            if(p.getState("mzc:grain")===undefined)return;
            const {x,y,z}=block.location;
            const h=(Math.imul(x,73856093)^Math.imul(y,19349663)^Math.imul(z,83492791))>>>0;
            const shade=(Math.imul(h^(h>>>15),0x2c1b3c6d)>>>0)%3;
            if(p.getState("mzc:grain")!==shade)block.setPermutation(p.withState("mzc:grain",shade));
        }
    });
    blockComponentRegistry.registerCustomComponent("mzc:rail_gate",{
        onPlace:shape,
        onNeighborChanged:shape,
        onPlayerInteract:useGate,
        onRedstoneUpdate({block,powerLevel,previousPowerLevel}){
            if((powerLevel>0)!==(previousPowerLevel>0))setGate(block,powerLevel>0);
        }
    });
});

