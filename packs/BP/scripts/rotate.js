import {system, world, BlockPermutation} from "@minecraft/server";
import {syncFlowers} from "./vase.js";
import {rotateWall} from "./wall.js";

const tool = "mzc:rotator", facing = "minecraft:cardinal_direction", turn = "mzc:turn";
const wallTool = "mzc:wall_rotator";
const part = "minecraft:multi_block_part", panel = "mzc:panel", piece = "mzc:piece";
const dirs = ["north","east","south","west"];
const groups = {"azure_bluet_0_top":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"bed_0":{"cells":[[0,0,0],[0,0,-1]],"east":false,"shutter":false},"bed_1":{"cells":[[0,0,0],[0,0,-1]],"east":false,"shutter":false},"bed_2":{"cells":[[0,0,0],[0,0,-1]],"east":false,"shutter":false},"bed_3":{"cells":[[0,0,0],[0,0,-1]],"east":false,"shutter":false},"bed_4":{"cells":[[0,0,0],[0,0,-1]],"east":false,"shutter":false},"bed_5":{"cells":[[0,0,0],[0,0,-1]],"east":false,"shutter":false},"birch_leaves_0":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"birch_leaves_1":{"cells":[[0,0,0],[0,-1,0],[0,-2,0]],"east":false,"shutter":false},"birch_sapling_0":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"birch_sapling_1":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"birch_sapling_2":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"birch_sapling_3":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"birch_sapling_5":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"birch_sapling_6":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"birch_sapling_7":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"birch_sapling_8":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"birch_trapdoor_1":{"cells":[[-1,0,0],[1,0,0]],"east":false,"shutter":true},"blue_orchid_0_top":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"cornflower_0_top":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"dandelion_0_top":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"egg_3":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"fern_0_top":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"grass_0_top":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"jungle_leaves_0":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"jungle_leaves_1":{"cells":[[0,0,0],[0,-1,0],[0,-2,0]],"east":false,"shutter":false},"lantern_0":{"cells":[[0,0,0],[1,0,0]],"east":true,"shutter":false},"lantern_0_top":{"cells":[[0,0,0],[1,0,0]],"east":true,"shutter":false},"oak_leaves_0":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"oak_leaves_1":{"cells":[[0,0,0],[0,-1,0],[0,-2,0]],"east":false,"shutter":false},"oak_sapling_0_top":{"cells":[[0,0,0],[0,-1,0],[0,-2,0]],"east":false,"shutter":false},"oak_sapling_0_wall":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"oak_sapling_1_top":{"cells":[[0,0,0],[0,-1,0],[0,-2,0]],"east":false,"shutter":false},"oak_sapling_1_wall":{"cells":[[0,0,0],[0,-1,0],[0,-2,0]],"east":false,"shutter":false},"oak_sapling_2_top":{"cells":[[0,0,0],[0,-1,0],[0,-2,0]],"east":false,"shutter":false},"oak_sapling_2_wall":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"oak_sapling_3_top":{"cells":[[0,0,0],[0,-1,0],[0,-2,0]],"east":false,"shutter":false},"oak_trapdoor_1":{"cells":[[-1,0,0],[1,0,0]],"east":false,"shutter":true},"oxeye_daisy_0_top":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"painting_1":{"cells":[[0,0,0],[1,0,0]],"east":true,"shutter":false},"painting_1a":{"cells":[[0,0,0],[1,0,0]],"east":true,"shutter":false},"painting_1b":{"cells":[[0,0,0],[1,0,0]],"east":true,"shutter":false},"painting_1c":{"cells":[[0,0,0],[1,0,0]],"east":true,"shutter":false},"painting_1d":{"cells":[[0,0,0],[1,0,0]],"east":true,"shutter":false},"painting_2":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"painting_2a":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"painting_2b":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"painting_2c":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"painting_2d":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"painting_2e":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"painting_2f":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"painting_7":{"cells":[[-1,0,0],[0,0,0],[1,0,0]],"east":true,"shutter":false},"painting_7a":{"cells":[[-1,0,0],[0,0,0],[1,0,0]],"east":true,"shutter":false},"painting_8":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"poppy_0_top":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"raw_cod_1":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"raw_cod_1a":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"raw_porkchop_2":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"raw_porkchop_3":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"raw_salmon_2":{"cells":[[0,0,0],[0,-1,0],[0,-2,0]],"east":false,"shutter":false},"snow_block_1":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"snow_block_1a":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"spruce_trapdoor_1":{"cells":[[-1,0,0],[1,0,0]],"east":false,"shutter":true},"vine_1":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"vine_2":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"vine_4":{"cells":[[0,0,0],[0,-1,0]],"east":false,"shutter":false},"vine_5":{"cells":[[0,0,0],[0,-1,0],[0,-2,0]],"east":false,"shutter":false},"water_bucket_4":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"je_large_fern":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"je_large_fern_1":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"je_tall_grass":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"je_tall_grass_1":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"je_tall_seagrass":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false},"je_tall_seagrass_1":{"cells":[[0,0,0],[0,1,0]],"east":false,"shutter":false}};
const large = {"birch_sapling_4":[[0,0,0],[0,0,-1],[-1,0,0],[1,0,0],[0,0,1],[0,1,0]],"fern_1":[[0,0,0],[0,0,-1],[-1,0,0],[1,0,0],[0,0,1]],"fern_2":[[0,0,0],[0,0,-1],[-1,0,0],[1,0,0],[0,0,1]],"fern_3":[[0,0,0],[0,0,-1],[-1,0,0],[1,0,0],[0,0,1]],"fern_4":[[0,0,0],[0,0,-1],[-1,0,0],[1,0,0],[0,0,1],[0,1,0]],"painting_3":[[0,0,0],[1,0,0],[0,1,0],[1,1,0]],"painting_3a":[[0,0,0],[1,0,0],[0,1,0],[1,1,0]],"painting_3b":[[0,0,0],[1,0,0],[0,1,0],[1,1,0]],"painting_3c":[[0,0,0],[1,0,0],[0,1,0],[1,1,0]]};
const key = p => [p.x,p.y,p.z].join("/");
const plus = (p,v,s=1) => ({x:p.x+s*v[0],y:p.y+s*v[1],z:p.z+s*v[2]});
function rotate(vector,i) {
    let [x,y,z]=vector;
    for(let j=0;j<i;j++) [x,z]=[-z,x];
    return [x,y,z];
}
function equal(a,b) {
    if(!a || !b || a.type.id!==b.type.id) return false;
    const states=b.getAllStates();
    return Object.keys(states).every(k=>a.getState(k)===states[k]);
}
function plan(p,sign){
    const id=p.type.id.slice(4), index=dirs.indexOf(p.getState(facing));
    const stage=p.getState(turn);
    if(index<0 || !Number.isInteger(stage))return;
    let data=groups[id], cells=[[0,0,0]], field, start=0, offset=0, step=1;
    if(p.getState(piece)>0){
        cells=large[id]; field=piece; start=1;
        if(!id.startsWith("painting_"))step=4;
    }else if(data){
        cells=data.cells;field=data.shutter?panel:part;
        if(data.shutter)start=1;
        if(data.east)offset=1;
    }
    const which=field ? p.getState(field)-start : 0;
    if(!cells[which])return;
    const i=(index+4-offset)%4;
    const old=i*4+(stage===3?-1:stage);
    const next=(old+16+sign*step)%16, sub=next%4;
    const j=((next-sub)/4+(sub===3?1:0))%4;
    const nextDir=dirs[(j+offset)%4];
    return {which,cells,field,start,i,j,sub,nextDir,angle:next*22.5,step};
}
// All coordinates are relative to the same pivot. No command strings or drops.
const fixed = new Set(["bed_0","bed_1","bed_2","bed_3","bed_4","bed_5","birch_sapling_4","birch_trapdoor_1","fern_1","fern_2","fern_3","fern_4","lantern_0","lantern_0_top","oak_trapdoor_1","painting_1","painting_1a","painting_1b","painting_1c","painting_1d","painting_3","painting_3a","painting_3b","painting_3c","painting_7","painting_7a","spruce_trapdoor_1"]);
export function turnBlock(block,sign=1) {
    if(block.permutation.getState(turn)===4)return rotateWall(block,sign,true);
    if(fixed.has(block.typeId.slice(4)) && (!large[block.typeId.slice(4)] || block.permutation.getState(piece)>0))return {error:"横向占多格，不能旋转。请重新放置来调整方向。"};
    const dim=block.dimension, p=block.permutation;
    const data=plan(p,sign);
    if(!data)return {error:"此处无法旋转"};
    const {which,cells,field,start,i,j,sub,nextDir,angle,step}=data;
    const pivot=plus(block.location,rotate(cells[which],i),-1);
    const before=new Map(), after=new Map(), touched=new Map();
    function remember(at){
        const label=key(at);
        if(!touched.has(label)){
            const b=dim.getBlock(at);
            if(!b)throw Error("unloaded");
            touched.set(label,{b,old:b.permutation});
        }
        return touched.get(label);
    }
    for(let k=0;k<cells.length;k++){
        const at=plus(pivot,rotate(cells[k],i));
        const {old,b}=remember(at);
        const expected=field?p.withState(field,k+start):p;
        if(!equal(old,expected))return {error:"装饰不完整，请先补齐所有分件"};
        if(b.isWaterlogged)return {error:"请先排出装饰中的水"};
        before.set(key(at),old);
        const dest=plus(pivot,rotate(cells[k],j));
        after.set(key(dest),old.withState(facing,nextDir).withState(turn,sub));
        remember(dest);
    }
    for(const [label,{b}] of touched){
        if(!before.has(label) && !b.isAir)return {error:"旋转方向有方块挡住了，请先留出空位"};
    }
    const air=BlockPermutation.resolve("minecraft:air");
    try {
        // Removing a native part also removes its siblings. Vacate the old
        // footprint first, then restore every new part in the very same tick.
        for(const [label,{b}] of touched)if(!after.has(label) && !b.isAir)b.setPermutation(air);
        for(const [label,next] of after){
            const record=touched.get(label);
            record.b.setPermutation(next);
        }
        for(const [label,{b}] of touched)
            if(!equal(b.permutation,after.get(label)??air))throw Error("incomplete");
    } catch(err){
        for(const [label,{b}] of touched)if(!before.has(label) && b.typeId===p.type.id){
            try { b.setPermutation(air); } catch {}
        }
        for(const [label,old] of before)try{touched.get(label).b.setPermutation(old);}catch{}
        return {error:"未能转动，请确认周围有空位"};
    }
    if(p.getState("mzc:flowers"))syncFlowers(block);
    return {angle,step};
}

export function onInteract(e) {
    const held=e.itemStack?.typeId;
    if(e.cancel || (held!==tool && held!==wallTool) || !e.block.typeId.startsWith("mzc:") ||
        (held===tool&&e.block.permutation.getState(turn)===undefined))return;
    e.cancel=true;
    if(e.isFirstEvent===false)return;
    const player=e.player, dim=e.block.dimension, at=e.block.location;
    const original=e.block.permutation, sign=player.isSneaking?-1:1;
    system.run(()=>{
        try {
            if(!player.isValid || player.dimension.id!==dim.id)return;
            const mode=String(player.getGameMode()).toLowerCase();
            if(mode!=="creative" && mode!=="survival")return;
            const inv=player.getComponent("minecraft:inventory")?.container;
            if(inv?.getItem(player.selectedSlotIndex)?.typeId!==held)return;
            const b=dim.getBlock(at);
            if(!b || !equal(b.permutation,original))return;
            const r=held===wallTool?rotateWall(b,sign):turnBlock(b,sign);
            player.onScreenDisplay.setActionBar(r.error?"§e"+r.error:
                (held===wallTool?"§b壁挂 · ":"")+"§6"+(sign>0?"顺时针":"逆时针")+" §f"+r.angle+"°  §7·  "+(r.step*22.5)+"° / 次");
        } catch {
            try{player.onScreenDisplay.setActionBar("§e无法访问全部分件，请走近后再试。");}catch{}
        }
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(onInteract);

