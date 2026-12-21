import {beamGlass} from "./native_links.js";
import { system, world, BlockVolume, LiquidType, Direction } from "@minecraft/server";

// Direct neighbours are ordered Up, Down, North, South, West, East.
// The six direct bits select an offset and up to four diagonals that can
// actually affect an exposed face. Rays behind glass of the same ID are
// handled by the resource pack's same_block face culling.
const faces = [[0,1,0],[0,-1,0],[0,0,-1],[0,0,1],[-1,0,0],[1,0,0]];
/** @type {Array<[number,number[][]]>} */
const plans = [[0,[]],[1,[]],[2,[]],[3,[]],[4,[]],[5,[[0,1,-1]]],[7,[[0,-1,-1]]],[9,[[0,1,-1],[0,-1,-1]]],[13,[]],[14,[[0,1,1]]],[16,[[0,-1,1]]],[18,[[0,1,1],[0,-1,1]]],[22,[]],[23,[[0,1,-1],[0,1,1]]],[27,[[0,-1,-1],[0,-1,1]]],[31,[[0,1,-1],[0,1,1],[0,-1,-1],[0,-1,1]]],[47,[]],[48,[[-1,1,0]]],[50,[[-1,-1,0]]],[52,[[-1,1,0],[-1,-1,0]]],[56,[[-1,0,-1]]],[58,[[0,1,-1],[-1,1,0],[-1,0,-1]]],[66,[[0,-1,-1],[-1,-1,0],[-1,0,-1]]],[74,[[0,1,-1],[-1,1,0],[0,-1,-1],[-1,-1,0]]],[90,[[-1,0,1]]],[92,[[0,1,1],[-1,1,0],[-1,0,1]]],[100,[[0,-1,1],[-1,-1,0],[-1,0,1]]],[108,[[0,1,1],[-1,1,0],[0,-1,1],[-1,-1,0]]],[124,[[-1,0,-1],[-1,0,1]]],[128,[[0,1,-1],[0,1,1],[-1,0,-1],[-1,0,1]]],[144,[[0,-1,-1],[0,-1,1],[-1,0,-1],[-1,0,1]]],[160,[[0,1,-1],[0,1,1],[0,-1,-1],[0,-1,1]]],[176,[]],[177,[[1,1,0]]],[179,[[1,-1,0]]],[181,[[1,1,0],[1,-1,0]]],[185,[[1,0,-1]]],[187,[[0,1,-1],[1,1,0],[1,0,-1]]],[195,[[0,-1,-1],[1,-1,0],[1,0,-1]]],[203,[[0,1,-1],[1,1,0],[0,-1,-1],[1,-1,0]]],[219,[[1,0,1]]],[221,[[0,1,1],[1,1,0],[1,0,1]]],[229,[[0,-1,1],[1,-1,0],[1,0,1]]],[237,[[0,1,1],[1,1,0],[0,-1,1],[1,-1,0]]],[253,[[1,0,-1],[1,0,1]]],[257,[[0,1,-1],[0,1,1],[1,0,-1],[1,0,1]]],[273,[[0,-1,-1],[0,-1,1],[1,0,-1],[1,0,1]]],[289,[[0,1,-1],[0,1,1],[0,-1,-1],[0,-1,1]]],[305,[]],[306,[[-1,1,0],[1,1,0]]],[310,[[-1,-1,0],[1,-1,0]]],[314,[[-1,1,0],[1,1,0],[-1,-1,0],[1,-1,0]]],[330,[[-1,0,-1],[1,0,-1]]],[334,[[-1,1,0],[1,1,0],[-1,0,-1],[1,0,-1]]],[350,[[-1,-1,0],[1,-1,0],[-1,0,-1],[1,0,-1]]],[366,[[-1,1,0],[1,1,0],[-1,-1,0],[1,-1,0]]],[382,[[-1,0,1],[1,0,1]]],[386,[[-1,1,0],[1,1,0],[-1,0,1],[1,0,1]]],[402,[[-1,-1,0],[1,-1,0],[-1,0,1],[1,0,1]]],[418,[[-1,1,0],[1,1,0],[-1,-1,0],[1,-1,0]]],[434,[[-1,0,-1],[1,0,-1],[-1,0,1],[1,0,1]]],[450,[[-1,0,-1],[1,0,-1],[-1,0,1],[1,0,1]]],[466,[[-1,0,-1],[1,0,-1],[-1,0,1],[1,0,1]]],[482,[]]];
const ids = new Set(["mzc:glass_blue","mzc:glass_brown","mzc:glass_cyan","mzc:glass_gray","mzc:glass_light_blue","mzc:glass_light_gray","mzc:glass_lime","mzc:glass_magenta","mzc:glass_orange","mzc:glass_pink","mzc:glass_purple","mzc:glass_red","mzc:glass_yellow"]);
const fullTiles=new Set(["mzc:glass_cyan","mzc:terracotta","mzc:terracotta_blue","mzc:terracotta_brown","mzc:terracotta_cyan","mzc:terracotta_gray","mzc:terracotta_light_blue","mzc:terracotta_light_gray","mzc:terracotta_lime","mzc:terracotta_magenta","mzc:terracotta_orange","mzc:terracotta_pink","mzc:terracotta_purple","mzc:terracotta_red","mzc:terracotta_yellow","mzc:terracotta_white","mzc:terracotta_green","mzc:terracotta_black"]);
const pathId="mzc:ctm_grass_path";
// isSolid alone misses slabs, glass, signs, walls and fences. Match the
// vanilla obstruction behaviour, including passable gates and ground covers.
const passThrough=new Set(["minecraft:glow_lichen","minecraft:scaffolding","minecraft:ladder",
    "minecraft:sculk_vein","minecraft:resin_clump","minecraft:light_block"]);
function covered(block) {
    if (block.y+1>=block.dimension.heightRange.max) return false;
    const above=block.above();
    if (!above || above.isAir || above.isLiquid) return false;
    const id=above.typeId;
    if (id.endsWith("fence_gate") || id.endsWith("candle") || passThrough.has(id)) return false;
    return above.isSolid || id.endsWith("azalea") || above.isLiquidBlocking(LiquidType.Water);
}
const fixedEnds=new Set(["brown","light_gray","lime","magenta","pink"].map(c=>"mzc:glass_"+c));
fullTiles.add("mzc:ctm_quartz_double_slab");
ids.add(pathId);
for(const tile of fullTiles) ids.add(tile);
const verticalState = "mzc:glass_join";
const states = ["mzc:ctm_a","mzc:ctm_b","mzc:ctm_c"];

// The vertical flower pattern and the horizontal fanlight are independent.
const caps = {"0":0,"4":36,"13":12,"22":24,"47":3,"56":17,"57":39,"90":5,"91":15,"124":19,"125":41,"126":43,"127":27,"176":1,"185":16,"186":37,"219":4,"220":13,"253":6,"254":30,"255":28,"256":25,"305":2,"330":18,"331":42,"332":40,"333":38,"382":7,"383":29,"384":31,"385":14,"434":46,"435":20,"436":8,"437":11,"438":21,"439":10,"440":34,"441":32,"442":9,"443":35,"444":23,"445":33,"446":22,"447":44,"448":45,"449":26};
const capStates = [verticalState, "mzc:cap_a", "mzc:cap_b"];
// Match Java's second pass only after determining the actual shape.
// Slots 47..60 hold the two extra choices per shape (weights 2:1:1).
const mottled=[0,2,14,24,25,27,38];
function pathTile(tile,{x,y,z}) {
    const group=mottled.indexOf(tile);
    if (group===-1) return tile;
    const h=Math.imul(x,73856093)^Math.imul(y,19349663)^Math.imul(z,83492791);
    const roll=Math.imul(h^(h>>>15),0x2c1b3c6d)>>>30;
    return roll<2 ? tile : 47+2*group+roll-2;
}
function getIndex(full, same) {
    let mask=0;
    for (let i=0;i<6;i++) if (same(faces[i])) mask |= 1<<i;
    const vertical=mask & 3;
    // Both caps are hidden in the middle of a solid stack.
    if (!full && vertical===3) return vertical;
    const [base,diagonal]=plans[full ? mask : mask & 60];
    let value=base;
    for (let i=0;i<diagonal.length;i++) if (same(diagonal[i])) value+=1<<i;
    return full ? value : vertical + (caps[value]<<2);
}

const todo = new Map();
const later = new Map();
const offsets = faces.slice();
for (let i=0;i<6;i++) for (let j=i+1;j<6;j++) {
    if ((i>>1) !== (j>>1)) offsets.push(faces[i].map((v,k) => v+faces[j][k]));
}
/** @param {number[]} delta */
const shift = (p,delta) => ({x:p.x+delta[0],y:p.y+delta[1],z:p.z+delta[2]});
let busy = false;
function schedule() {
    if (busy || !todo.size) return;
    busy = true;
    system.run(flush);
}
function queue(dim,p) {
    const key = dim.id+"/"+p.x+"/"+p.y+"/"+p.z;
    if (!todo.has(key)) todo.set(key, {dim,p});
    later.delete(key);
    schedule();
}
function touch(dim,p,full) {
    queue(dim,p);
    const count = offsets.length;
    for (let i=0;i<count;i++) if (full || i<6 || offsets[i][1]===0) queue(dim,shift(p,offsets[i]));
}
// Use the same lookup on initial placement and when a neighbour changes.
function connected(dim,p,perm) {
    const {min,max}=dim.heightRange;
    const id=perm.type.id;
    const full = fullTiles.has(id);
    const fixed = fixedEnds.has(id), path = id===pathId;
    let complete = true;
    const index = getIndex(full, delta => {
        if ((fixed && !delta[1]) || (path && delta[1])) return false;
        const next = shift(p,delta);
        if (next.y<min || next.y>=max) return false;
        const other = dim.getBlock(next);
        if (!other) complete = false;
        return other?.typeId===id || (path && other?.typeId==="minecraft:grass_path");
    });
    // Do not erase an existing seam correction just because a neighbouring
    // chunk isn't loaded. Retry after the chunk becomes accessible.
    if (!complete) return;
    let extend=false;
    if (fixed) {
        if (perm.getState(verticalState)===index) return {perm};
        perm=perm.withState(verticalState,index);
    } else if (path) {
        const tile=pathTile(index>>2,p);
        if ((perm.getState("mzc:path_a") + 8*perm.getState("mzc:path_b"))===tile) return {perm};
        perm=perm.withState("mzc:path_a",tile&7).withState("mzc:path_b",tile>>3);
    } else if (full) {
        const stored = perm.getState(states[0]) + (perm.getState(states[1])<<3) + (perm.getState(states[2])<<6);
        if (stored===index) return {perm};
        for (let i=0;i<3;i++) perm=perm.withState(states[i],(index>>(i*3))&7);
    } else {
        const stored=perm.getState(capStates[0])+(perm.getState(capStates[1])<<2)+(perm.getState(capStates[2])<<5);
        if (stored===index) return {perm};
        extend=stored<4 && index>=4;
        perm=perm.withState(capStates[0],index&3).withState(capStates[1],(index>>2)&7).withState(capStates[2],(index>>5)&7);
    }
    return {perm,extend,changed:true};
}
// World generation and command placement can bypass onPlace.
export function refreshTerrain(block, neighbours=true) {
    if (neighbours) touch(block.dimension,block.location,fullTiles.has(block.typeId));
    else queue(block.dimension,block.location);
}
function update({dim,p}) {
    const {min,max} = dim.heightRange;
    if (p.y<min || p.y>=max) return true;
    if (!dim.isChunkLoaded(p)) return false;
    const block = dim.getBlock(p);
    if (!block) return false;
    const id = block.typeId;
    if (!ids.has(id)) return true;
    const result=connected(dim,p,block.permutation);
    if (!result) return false;
    const {perm,extend,changed}=result;
    if (!changed) return true;
    block.setPermutation(perm);
    if (extend) for(let j=2;j<6;j++){
        const np=shift(p,faces[j]),adj=dim.getBlock(np);
        if(adj?.typeId===id)consider(dim,np);
    }
    return true;
}
let warned = false;
function flush() {
    let count=0;
    for (const [key,data] of todo) {
        if (count++>=112) break;
        todo.delete(key);
        try {
            if (update(data)) continue;
        } catch (err) {
            if (!warned && !/unloaded|invalid block|out of bounds/i.test(String(err))) {
                warned=true;console.warn("[Mizuno] CTM update "+key+" "+String(err));
            }
        }
        if (later.size<8192) later.set(key,data);
    }
    busy=false;
    schedule();
}
// Only unresolved chunk boundaries are examined. No continuous wall scans.
system.runInterval(()=>{
    let count=0;
    for (const [key,data] of later) {
        if (count++>=48) break;
        later.delete(key);
        todo.set(key,data);
    }
    schedule();
},60);

system.beforeEvents.startup.subscribe(({blockComponentRegistry})=>{
    /** @type {import('@minecraft/server').BlockCustomComponent & {onNeighborChanged: (event: {block: import('@minecraft/server').Block, dimension: import('@minecraft/server').Dimension, getChanges: () => {previousPermutation: import('@minecraft/server').BlockPermutation, blockPermutation: import('@minecraft/server').BlockPermutation}[]}) => void}} */
    const hooks={
        beforeOnPlayerPlace(e) {
            if (beamGlass(e)) return;
            const result=connected(e.block.dimension,e.block.location,e.permutationToPlace);
            if (result?.changed) e.permutationToPlace=result.perm;
        },
        onPlace({block,dimension,previousBlock}) {
            touch(dimension,block.location,fullTiles.has(block.typeId)||fullTiles.has(previousBlock?.type?.id));
        },
        onBreak({block,dimension,brokenBlockPermutation}) {
            touch(dimension,block.location,fullTiles.has(brokenBlockPermutation?.type?.id));
        },
        onNeighborChanged(event) {
            const b=event.block;
            const id=b.typeId;
            const changes=event.getChanges();
            if (id===pathId && changes.some(c=>c.direction===Direction.Up) && covered(b)) {
                b.setType("minecraft:dirt");
                return;
            }
            // A material update never changes glass membership. Only physical
            // changes need to propagate to neighbouring and diagonal panes.
            const same=v=>v===id || (id===pathId && v==="minecraft:grass_path");
            if (!changes.some(c=>same(c.previousPermutation.type.id)!==same(c.blockPermutation.type.id))) return;
            const p=b.location;
            queue(event.dimension,p);
            for (const d of faces) queue(event.dimension,shift(p,d));
        }
    };
    blockComponentRegistry.registerCustomComponent("mzc:ctm",hooks);
});


// Upgrading from 1.2.5 can leave a perfectly valid wall state with default
// cap bits. Bedrock doesn't emit a placement notification for old chunks.
// Use a native block-type filter near visitors. Never change an unrelated
// block, add actors or force-load the rest of a structure.
const fanlights=new Set([...ids].filter(id=>!fullTiles.has(id)&&!fixedEnds.has(id)&&id!==pathId));
const oldRoofFilter={includeTypes:[...fanlights]};
const surveyed=new Map();
let surveyCursor=0,inspection;
function consider(dim,p){
    const b=dim.getBlock(p);
    if(!b||!fanlights.has(b.typeId))return;
    const s=b.permutation;
    if(s.getState(capStates[0])!==3&&s.getState(capStates[1])===0&&s.getState(capStates[2])===0)
        queue(dim,b.location);
}
function inspectNearby(player){
    const dim=player.dimension,p=player.location;
    // Players may be looking up at a tall canopy above the local volume.
    const hit=player.getBlockFromViewDirection({maxDistance:36,includePassableBlocks:true})?.block;
    if(hit&&fanlights.has(hit.typeId))consider(dim,hit.location);
    const x=12*Math.floor(p.x/12),y=12*Math.floor(p.y/12),z=12*Math.floor(p.z/12);
    const key=dim.id+"/"+x+"/"+y+"/"+z;
    if(surveyed.has(key))return;
    const {min,max}=dim.heightRange;
    const start={x:x-6,y:Math.max(min,y-7),z:z-6};
    const end={x:x+17,y:Math.min(max-1,y+19),z:z+17};
    if(start.y>end.y||![start,end,{...end,x:start.x},{...end,z:start.z}].every(a=>dim.isChunkLoaded(a)))return;
    const matches=dim.getBlocks(new BlockVolume(start,end),oldRoofFilter,true);
    inspection={dim,iterator:matches.getBlockLocationIterator(),key};
}
system.runInterval(()=>{
    try{
        if(!inspection){
            const visitors=world.getAllPlayers();
            if(!visitors.length)return;
            inspectNearby(visitors[surveyCursor++%visitors.length]);
        }
        // Skip healthy pieces; produce bounded work if a platform is dense.
        for(let j=0;inspection&&j<128;j++){
            const {done,value}=inspection.iterator.next();
            if(done){
                surveyed.set(inspection.key,true);
                if(surveyed.size>2048)surveyed.delete(surveyed.keys().next().value);
                inspection=undefined;
                break;
            }
            consider(inspection.dim,value);
        }
    }catch{inspection=undefined;}
},12);


