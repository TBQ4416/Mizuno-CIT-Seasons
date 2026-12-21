import {BlockPermutation, BlockVolume, world} from "@minecraft/server";

// The enchanting and beacon engines query hard-coded vanilla identifiers.
// Inspect just two shelf rings or one beam column, never the whole build.
const table="minecraft:enchanting_table", beacon="minecraft:beacon", shelf="minecraft:bookshelf";
const glass=new Map();
function *ring(block,dy) {
    const {min,max}=block.dimension.heightRange;
    for (const y of [block.y,block.y+dy]) {
        if (y<min || y>=max) continue;
        for (let x=-2;x<=2;x++) for (let z=-2;z<=2;z++) {
            if (Math.max(Math.abs(x),Math.abs(z))!==2) continue;
            const at={x:block.x+x,y,z:block.z+z};
            if (block.dimension.isChunkLoaded(at)) yield block.dimension.getBlock(at);
        }
    }
}
function column(block,first,last,types) {
    if (last<first) return [];
    const {dimension,x,z}=block;
    const area=new BlockVolume({x,y:first,z},{x,y:last,z});
    return dimension.getBlocks(area,{includeTypes:types},true).getBlockLocationIterator();
}
export function needsVanilla(block,source) {
    if (source===shelf) {
        for (const other of ring(block,-1)) if (other?.typeId===table) return true;
    } else if (source.endsWith("_stained_glass")) {
        for (const _ of column(block,block.dimension.heightRange.min,block.y-1,[beacon])) return true;
    }
    return false;
}
export function beamGlass(event) {
    const source=glass.get(event.permutationToPlace.type.id);
    if (!source || !needsVanilla(event.block,source)) return false;
    event.permutationToPlace=BlockPermutation.resolve(source);
    return true;
}
export function installNativeLinks(originals) {
    for (const [id,source] of originals) if (source.endsWith("_stained_glass")) glass.set(id,source);
    // Each standalone pack may own just one kind of link. An empty
    // includeTypes filter must never turn into an unfiltered beacon scan.
    const colors=[...glass.keys()];
    const shelves=[...originals.values()].includes(shelf);
    const blockTypes=[];
    if (shelves) blockTypes.push(table);
    if (colors.length) blockTypes.push(beacon);
    if (!blockTypes.length) return;
    function connect({block}) {
        if (!block.isValid) return;
        if (shelves && block.typeId===table) {
            for (const other of ring(block,1)) {
                if (other && originals.get(other.typeId)===shelf) other.setType(shelf);
            }
        } else if (colors.length && block.typeId===beacon) {
            for (const pos of column(block,block.y+1,block.dimension.heightRange.max-1,colors)) {
                const tile=block.dimension.getBlock(pos);
                const source=glass.get(tile?.typeId);
                if (source) tile.setType(source);
            }
        }
    }
    world.afterEvents.playerPlaceBlock.subscribe(connect,{blockTypes});
    // Also handle tables/beacons already present in upgraded worlds.
    world.afterEvents.blockContainerOpened.subscribe(connect);
}
