import { system } from "@minecraft/server";
import {feedback} from "./feedback.js";

// The cardinal state points into the wall. Local +X is the viewer's right.
const D = "minecraft:cardinal_direction", L = "mzc:panel";
const along = {north:[1,0], east:[0,1], south:[-1,0], west:[0,-1]};
const into = {south:"north", north:"south", west:"east", east:"west"};
function neighbor(b,dx,dz) {
    try {return b.dimension.getBlock({x:b.x+dx,y:b.y,z:b.z+dz});}
    catch {return undefined;}
}
function pair(block,d,opening) {
    const [x,z]=along[d];
    const dx=opening?-z:0, dz=opening?x:0;
    return [neighbor(block,dx-x,dz-z),neighbor(block,dx+x,dz+z)];
}
function free(p) {return p.every(b=>b?.isAir===true);}
function fits(p) {return p.every(b=>b && !b.isAir && !b.isLiquid && !b.typeId.startsWith("mzc:"));}
function aim(event) {
    const b=event.block, view=event.permutationToPlace.getState(D);
    const face=String(event.face).toLowerCase();
    const straight=into[face]||view;
    // Clicking the sill or the inside face of a jamb places both leaves on the OUTSIDE.
    if ((!into[face] || (along[view][0]===0)!==(along[straight][0]===0)) &&
         fits(pair(b,view,false))) {
        return {d:view,opening:true};
    }
    return {d:straight,opening:false};
}
function prepare(e) {
    const {d,opening}=aim(e);
    if (!e.block.isAir || !free(pair(e.block,d,opening))) {
        e.cancel=true;
        if (e.player) system.run(()=>{try {feedback(e.player,"§e请给窗洞左右两扇百叶窗各留一个空位。");}catch {}});
        return;
    }
    e.permutationToPlace=e.permutationToPlace.withState(D,d).withState(L,opening?3:0);
}
function install(e) {
    const b=e.block, p=b.permutation;
    const leaf=p.getState(L);
    if (leaf!==0 && leaf!==3) return;
    const cells=pair(b,p.getState(D),leaf===3);
    // Recheck both sides, including the case where two players placed concurrently.
    const done=[];
    try {
        if (free(cells)) {
            for(let i=0;i<2;i++){
                if(!cells[i].isAir) throw Error("occupied");
                cells[i].setPermutation(p.withState(L,i+1));
                done.push(cells[i]);
            }
        }
    } catch {
        for (const c of done) if (c.typeId===p.type.id) c.setType("minecraft:air");
    } finally {
        if (b.typeId===p.type.id && b.permutation.getState(L)===leaf)
            b.setPermutation(e.previousBlock);
    }
}
function detach(e) {
    const p=e.brokenBlockPermutation,l=p.getState(L);
    if (l!==1 && l!==2) return;
    const d=p.getState(D), [x,z]=along[d], k=l===1?2:-2;
    const other=neighbor(e.block,k*x,k*z);
    if (other?.typeId===p.type.id && other.permutation.getState(D)===d && other.permutation.getState(L)===3-l)
        other.setType("minecraft:air");
}
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    r.registerCustomComponent("mzc:shutters",{beforeOnPlayerPlace:prepare,onPlace:install,onPlayerBreak:detach});
});

