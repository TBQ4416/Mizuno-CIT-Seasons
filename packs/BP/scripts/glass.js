import {BlockVolume,system,world} from "@minecraft/server";
import {fullTypes,recoverModel} from "./full_model.js";
// The block is authoritative. One non-colliding skin adds translucent pixels
// to a solid depth-writing core. Inventory and unsynchronised blocks retain
// their complete model and original blend materials.
const keys=["milk_bucket_5","honey_bottle_0","sugar_6","cookie_0","water_bottle_1","water_bottle_1a","water_bottle_1b","water_bottle_3","water_bottle_5","milk_bucket_1","sugar_5","sugar_5a","sugar_7","glass_bottle_1","glass_bottle_1a","glass_bottle_2","glass_bottle_2a","water_bottle_0","water_bottle_6","water_bottle_7","water_bottle_7a","water_bottle_7b","potion_0","splash_potion_0","lingering_potion_0"];
const kinds=new Map(keys.map((id,i)=>["mzc:"+id,i]));
const filter={includeTypes:[...kinds.keys(),...fullTypes]};
const shell="mzc:glass_shell", coated="mzc:glazed";
const dirs=["north","east","south","west"];
const active=new Map(), changes=new Map(), maintenance=new Map();
let scheduled=false, warned=false;
const anchor=p=>({x:Math.floor(p.x),y:Math.round(p.y),z:Math.floor(p.z)});

function queue(dim,p,urgent=false){
    const k=[dim.id,p.x,p.y,p.z].join("/");
    if(urgent)maintenance.delete(k);
    if(!changes.has(k))(urgent?changes:maintenance).set(k,{dim,p});
    if(!scheduled){scheduled=true;system.run(flush);}
}
function remove(e){
    const id=e.id;
    active.delete(id);
    if(e.isValid)e.remove();
}
function fallback(b){
    if(b?.isValid && b.permutation.getState(coated)===true)
        b.setPermutation(b.permutation.withState(coated,false));
}
function sync(dim,p){
    const b=dim.getBlock(p);
    if(!b)return;
    const kind=kinds.get(b.typeId);
    const center={x:p.x+.5,y:p.y,z:p.z+.5};
    let keep;
    for(const e of dim.getEntities({type:shell, location:center, maxDistance:.42})){
        if(!e.isValid)continue;
        if(kind===undefined||keep)remove(e);
        else keep=e;
    }
    if(kind===undefined)return;
    const before=b.permutation;
    const dir=dirs.indexOf(before.getState("minecraft:cardinal_direction")),turn=before.getState("mzc:turn");
    if(dir<0 || !Number.isInteger(turn) || turn<0 || turn>3)return;
    // Turn 3 is -22.5° from the current cardinal direction in the real mesh.
    const pose=4*dir+turn;
    try{
        if(!keep)keep=dim.spawnEntity(shell,center,{initialRotation:0});
        else{
            const a=keep.location,r=keep.getRotation();
            if(a.x!==center.x||a.y!==center.y||a.z!==center.z)keep.teleport(center);
            if(r.x!==0||r.y!==0)keep.setRotation({x:0,y:0});
        }
        if(!keep?.isValid){fallback(b);return;}
        active.set(keep.id,{e:keep,p,dim});
        if(keep.getProperty("mzc:kind")!==kind)keep.setProperty("mzc:kind",kind);
        if(keep.getProperty("mzc:pose")!==pose)keep.setProperty("mzc:pose",pose);
        if(!before.getState(coated))b.setPermutation(before.withState(coated,true));
    }catch(err){
        if(keep?.isValid)remove(keep);
        fallback(b);throw err;
    }
}
function flush(){
    let left=32;
    for(const jobs of [changes,maintenance]){
        for(const [key,{dim,p}] of jobs){
            if(!left)break;
            jobs.delete(key);left--;
            try{if(dim.isChunkLoaded(p))sync(dim,p);}
            catch(err){
                if(!warned&&!/unloaded|invalid entity/i.test(String(err))){
                    warned=true;console.warn("[Mizuno] Glass at "+key+" will retry on block tick: "+err);
                }
            }
        }
    }
    scheduled=changes.size+maintenance.size>0;
    if(scheduled)system.run(flush);
}
function changed({block,dimension}){queue(dimension,block.location,true);}
system.beforeEvents.startup.subscribe(({blockComponentRegistry})=>{
    blockComponentRegistry.registerCustomComponent("mzc:glass",{
        onPlace({block,dimension}){
            try{sync(dimension,block.location);}
            catch{queue(dimension,block.location,true);}
        },
        onBlockStateChange:changed,onBreak:changed,
        onTick({block,dimension}){queue(dimension,block.location);}
    });
});
function track({entity:e}){
    if(!e.isValid || e.typeId!==shell)return;
    const dim=e.dimension,p=anchor(e.location);
    active.set(e.id,{e,p,dim});
    queue(dim,p);
}
world.afterEvents.entityLoad.subscribe(track);
world.afterEvents.entitySpawn.subscribe(track);
world.afterEvents.entityRemove.subscribe(({removedEntityId:id,typeId})=>{
    if(typeId!==shell)return;
    const rec=active.get(id);active.delete(id);
    if(rec)queue(rec.dim,rec.p,true);
});
// Handle replacements that bypass onBreak, without scanning unrelated actors.
let cursor;
system.runInterval(()=>{
    if(!active.size)return;
    if(!cursor)cursor=active.entries();
    for(let i=0;i<32;i++){
        const next=cursor.next();
        if(next.done){cursor=undefined;break;}
        const [id,{e,dim,p}]=next.value;
        try{
            if(!e.isValid){active.delete(id);queue(dim,p);continue;}
            if(!dim.isChunkLoaded(p))continue;
            const b=dim.getBlock(p),a=e.location;
            if(!b)continue;
            if(a.x!==p.x+.5||a.y!==p.y||a.z!==p.z+.5||e.dimension.id!==dim.id||!kinds.has(b.typeId)){
                remove(e); if(kinds.has(b.typeId))queue(dim,p); continue;
            }
            if(kinds.get(b.typeId)!==e.getProperty("mzc:kind")||!b.permutation.getState(coated))queue(dim,p);
        }catch{if(!e.isValid)active.delete(id);}
    }
},5);
// Reattach old-save blocks which do not yet have a scheduled tick. Restrict
// the native filtered lookup to loaded areas close to a moving player.
const visited=new Map();let playerIndex=0;
world.afterEvents.playerLeave.subscribe(({playerId})=>visited.delete(playerId));
system.runInterval(()=>{
    const players=world.getAllPlayers();
    if(!players.length)return;
    const player=players[playerIndex++%players.length];
    if(!player?.isValid)return;
    const dim=player.dimension,p=anchor(player.location),old=visited.get(player.id);
    if(old&&old.dim===dim.id&&Math.abs(old.x-p.x)<7&&Math.abs(old.y-p.y)<5&&Math.abs(old.z-p.z)<7&&system.currentTick-old.at<1200)return;
    const {min,max}=dim.heightRange;
    const lo=Math.max(min,p.y-7),hi=Math.min(max-1,p.y+7);
    if(lo>hi)return;
    try{
        const region=new BlockVolume({x:p.x-12,y:lo,z:p.z-12},{x:p.x+12,y:hi,z:p.z+12});
        const found=dim.getBlocks(region,filter,true);
        for(const at of found.getBlockLocationIterator()){
            const block=dim.getBlock(at);
            if(!block)continue;
            if(kinds.has(block.typeId))queue(dim,at);
            else recoverModel(block);
        }
        visited.set(player.id,{...p,dim:dim.id,at:system.currentTick});
    }catch{}
},20);
