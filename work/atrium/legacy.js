
// Upgrading from 1.2.5 can leave a perfectly valid wall state with default
// cap bits. Bedrock doesn't emit a placement notification for old chunks.
// Use a native block-type filter near visitors. Never change an unrelated
// block, add actors or force-load the rest of a structure.
const oldRoofFilter={includeTypes:[...ids].filter(id=>!fullTiles.has(id))};
const surveyed=new Map();
let surveyCursor=0,inspection;
function consider(dim,p){
    const b=dim.getBlock(p);
    if(!b||!ids.has(b.typeId)||fullTiles.has(b.typeId))return;
    const s=b.permutation;
    if(s.getState(capStates[0])!==3&&s.getState(capStates[1])===0&&s.getState(capStates[2])===0)
        queue(dim,b.location);
}
function inspectNearby(player){
    const dim=player.dimension,p=player.location;
    // Players may be looking up at a tall canopy above the local volume.
    const hit=player.getBlockFromViewDirection({maxDistance:36,includePassableBlocks:true})?.block;
    if(hit&&ids.has(hit.typeId)&&!fullTiles.has(hit.typeId))consider(dim,hit.location);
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

