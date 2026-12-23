import { system, world, BlockPermutation } from "@minecraft/server";
import {feedback} from "./feedback.js";
import {facePlayer} from "./heading.js";
import {views} from "./wall_data.js";
import {forms as models} from "./full_data.js";
import {mountSurface} from "./surface.js";
import {covered} from "./view_cells.js";

world.afterEvents.playerPlaceBlock.subscribe(covered);

// Source states already account for the models facing +Z instead of -Z.
// The two-block string is the exception: its cardinal state indicates the
// line of parts, not its front. Its first part extends to the viewer's right.
const mounts={"lantern_0":{"ceiling":"lantern_0_top","wall":"lantern_0"},"torch_0":{"wall":"torch_0_wall"},"torch_0a":{"wall":"torch_0a_wall"},"torch_1":{"wall":"torch_1_wall"},"torch_2":{"wall":"torch_2_wall"},"torch_3":{"wall":"torch_3_wall"},"torch_3a":{"wall":"torch_3a_wall"},"torch_3b":{"wall":"torch_3b_wall"},"torch_4":{"wall":"torch_4_wall"},"torch_4a":{"wall":"torch_4a_wall"},"torch_4b":{"wall":"torch_4b_wall"},"torch_5":{"wall":"torch_5_wall"},"torch_5a":{"wall":"torch_5a_wall"},"torch_6":{"wall":"torch_6_wall"},"torch_7":{"wall":"torch_7_wall"},"torch_8":{"wall":"torch_8_wall"},"torch_9":{"wall":"torch_9_wall"},"painting_decor_14":{"ceiling":"painting_decor_14_top","wall":"painting_decor_14"},"painting_decor_14a":{"ceiling":"painting_decor_14a_top","wall":"painting_decor_14a"},"painting_decor_14b":{"ceiling":"painting_decor_14b_top","wall":"painting_decor_14b"},"painting_decor_14c":{"ceiling":"painting_decor_14c_top","wall":"painting_decor_14c"},"painting_decor_14d":{"ceiling":"painting_decor_14d_top","wall":"painting_decor_14d"},"painting_decor_14e":{"ceiling":"painting_decor_14e_top","wall":"painting_decor_14e"},"painting_decor_14f":{"ceiling":"painting_decor_14f_top","wall":"painting_decor_14f"},"azure_bluet_0":{"wall":"azure_bluet_0_wall","ceiling":"azure_bluet_0_top"},"blue_orchid_0":{"wall":"blue_orchid_0_wall","ceiling":"blue_orchid_0_top"},"cornflower_0":{"wall":"cornflower_0_wall","ceiling":"cornflower_0_top"},"dandelion_0":{"wall":"dandelion_0_wall","ceiling":"dandelion_0_top"},"oxeye_daisy_0":{"wall":"oxeye_daisy_0_wall","ceiling":"oxeye_daisy_0_top"},"poppy_0":{"wall":"poppy_0_wall","ceiling":"poppy_0_top"},"red_tulip_0":{"wall":"red_tulip_0_wall"},"red_tulip_0a":{"wall":"red_tulip_0a_wall"},"orange_tulip_0":{"wall":"orange_tulip_0_wall"},"orange_tulip_0a":{"wall":"orange_tulip_0a_wall"},"pink_tulip_0":{"wall":"pink_tulip_0_wall"},"pink_tulip_0a":{"wall":"pink_tulip_0a_wall"},"white_tulip_0":{"wall":"white_tulip_0_wall"},"white_tulip_0a":{"wall":"white_tulip_0a_wall"},"oak_sapling_0":{"wall":"oak_sapling_0_wall","ceiling":"oak_sapling_0_top"},"oak_sapling_1":{"wall":"oak_sapling_1_wall","ceiling":"oak_sapling_1_top"},"oak_sapling_2":{"wall":"oak_sapling_2_wall","ceiling":"oak_sapling_2_top"},"oak_sapling_3":{"wall":"oak_sapling_3_wall","ceiling":"oak_sapling_3_top"},"grass_0":{"wall":"grass_0_wall","ceiling":"grass_0_top"},"fern_0":{"wall":"fern_0_wall","ceiling":"fern_0_top"},"apple_0":{"wall":"apple_0_wall","ceiling":"apple_0_top"},"apple_1":{"ceiling":"apple_1_top"},"golden_apple_0":{"wall":"golden_apple_0_wall","ceiling":"golden_apple_0_top"},"golden_apple_1":{"ceiling":"golden_apple_1_top"},"beetroot_1":{"ceiling":"beetroot_1_top"},"potato_1":{"ceiling":"potato_1_top"},"carrot_1":{"ceiling":"carrot_1_top"},"sweet_berries_1":{"ceiling":"sweet_berries_1_top"},"glow_berries_1":{"ceiling":"glow_berries_1_top"},"enchanted_golden_apple_0":{"wall":"enchanted_golden_apple_0_wall","ceiling":"enchanted_golden_apple_0_top"},"raw_chicken_0":{"ceiling":"raw_chicken_0_top"},"bowl_4":{"wall":"bowl_4_wall"},"bowl_4a":{"wall":"bowl_4a_wall"},"bowl_4b":{"wall":"bowl_4b_wall"},"leather_0":{"wall":"leather_0_wall"},"leather_0a":{"wall":"leather_0a_wall"},"rabbit_hide_0":{"wall":"rabbit_hide_0_wall"},"rabbit_hide_0a":{"wall":"rabbit_hide_0a_wall"}};
const assemblies={"lantern_0":["east",2],"lantern_0_top":["east",2],"azure_bluet_0_top":["down",2],"blue_orchid_0_top":["down",2],"cornflower_0_top":["down",2],"dandelion_0_top":["down",2],"oxeye_daisy_0_top":["down",2],"poppy_0_top":["down",2],"oak_sapling_0_wall":["down",2],"oak_sapling_0_top":["down",3],"oak_sapling_1_wall":["down",3],"oak_sapling_1_top":["down",3],"oak_sapling_2_wall":["down",2],"oak_sapling_2_top":["down",3],"oak_sapling_3_top":["down",3],"grass_0_top":["down",2],"fern_0_top":["down",2]};
const D="minecraft:cardinal_direction", partKey="minecraft:multi_block_part";
const inward={north:"south",east:"west",south:"north",west:"east"};
const rightOf={north:"east",east:"south",south:"west",west:"north"};
const steps={north:[0,0,-1],east:[1,0,0],south:[0,0,1],west:[-1,0,0],down:[0,-1,0]};

function selectMount(permutation,face,player) {
    const source=permutation.type.id.slice(4);
    const family=mounts[source];
    const wall=inward[face];
    const wanted=(face==="down" && family?.ceiling) || (wall && family?.wall) || source;
    // Old variant stacks remain usable as explicit styles.
    const onWall=wall && (family?.wall===wanted || views[wanted]);
    let next=wanted===source ? permutation : BlockPermutation.resolve("mzc:"+wanted);
    if (wanted!==source) {
        const lit=permutation.getState("mzc:lit");
        if (typeof lit==="boolean" && typeof next.getState("mzc:lit")==="boolean") next=next.withState("mzc:lit",lit);
    }
    if(next.getState("mzc:surface")!==undefined){
        next=mountSurface(next,face,wall);
        return wall||!player ? next : facePlayer(next,player.getRotation().y);
    }
    const horizontal=assemblies[wanted]?.[0]==="east";
    if (onWall) return next.withState(D,horizontal ? rightOf[wall] : wall);
    if (horizontal || !player) return next.withState(D,permutation.getState(D));
    return facePlayer(next,player.getRotation().y);
}

function extraCells(origin,perm) {
    const spec=assemblies[perm.type.id.slice(4)];
    if (!spec) return [];
    const [direction,count]=spec;
    const [dx,dy,dz]=steps[direction==="east" ? perm.getState(D) : direction];
    const coordinates=[];
    for (let i=1;i<count;i++) coordinates.push({x:origin.x+i*dx,y:origin.y+i*dy,z:origin.z+i*dz});
    return coordinates;
}
function deny(e) {
    e.cancel=true;
    const player=e.player;
    if (player) system.run(()=>{try{feedback(player,"§e装饰需要额外空间，请先腾出相邻的格子。");}catch{}});
}
// Normally the engine creates every part. If the player held a single
// block and the redirected hanging variant has more parts, reconcile
// an anchor-only placement. Never overwrite a non-air neighbour.
function finishHanger(dim,pos,wanted,extra) {
    try {
        const b=dim.getBlock(pos);
        if (!b || b.typeId!==wanted.type.id) return;
        const p=b.permutation;
        const turn=wanted.getState("mzc:turn");
        if (p.getState(partKey)!==0 || p.getState(D)!==wanted.getState(D) || p.getState("mzc:turn")!==turn) return;
        const cells=extra.map(pt=>dim.getBlock(pt));
        const missing=[];
        for(let i=0;i<cells.length;i++){
            const q=cells[i];
            if(!q)return;
            if(q.isAir)missing.push(i);
            else if(q.typeId!==b.typeId || q.permutation.getState(partKey)!==i+1 ||
                q.permutation.getState(D)!==p.getState(D) || q.permutation.getState("mzc:turn")!==turn)return;
        }
        for(const i of missing) {
            if(!cells[i].isAir)return;
            cells[i].setPermutation(p.withState(partKey,i+1));
        }
    } catch {} // The player may leave or unload the chunk between ticks.
}
function mountPlace(e) {
    if(e.cancel)return;
    const original=e.permutationToPlace;
    let next=selectMount(original,String(e.face).toLowerCase(),e.player);
    // Commit the final mesh with the placement. Never spawn in a cancellable
    // before-event. onPlace installs the actor or restores the native fallback.
    const model=models[next.type.id];
    if(model && (model.always || next.getState("mzc:turn")!==0))next=next.withState("mzc:full",true);
    if(next.getState("mzc:glazed")===false)next=next.withState("mzc:glazed",true);
    e.permutationToPlace=next;
    if(!assemblies[next.type.id.slice(4)])return;
    const dim=e.block.dimension, pos=e.block.location;
    const extra=extraCells(pos,next);
    try {
        if(extra.some(p=>dim.getBlock(p)?.isAir!==true)){deny(e);return;}
    } catch {deny(e);return;}
    if(extra.length && original.getState(partKey)===undefined)
        system.run(()=>finishHanger(dim,pos,next,extra));
}
system.beforeEvents.startup.subscribe(({blockComponentRegistry})=>{
    blockComponentRegistry.registerCustomComponent("mzc:mount",{beforeOnPlayerPlace:mountPlace});
});

