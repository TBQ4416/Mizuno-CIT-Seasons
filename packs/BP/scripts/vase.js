import {world,system} from "@minecraft/server";
import {VASES,FLOWERS} from "./vase_data.js";

const kind="mzc:vase_flower",state="mzc:flowers",anchor="mzc:vase_anchor";
const dirs=["north","east","south","west"];
const inventory=e=>e.getComponent("minecraft:inventory")?.container;
const vessel=id=>id.startsWith("mzc:")?VASES[id.slice(4)]:undefined;
const bloom=id=>id?.startsWith("minecraft:")?FLOWERS[id.slice(10)]:undefined;
const loaded=new Map(),locks=new Set();

function pose(perm){
    const n=dirs.indexOf(perm.getState("minecraft:cardinal_direction"));
    const s=perm.getState("mzc:turn");
    return (4*n+(s===3?-1:s)+16)%16;
}
// Distance to the front of a box along a ray. Both are in unrotated
// block coordinates (16 units per block, +X east and +Z south).
function entry(o,d,x,z,r,low,high){
    let near=0,far=Infinity;
    for(const [offset,speed,min,max] of [[o.x-x,d.x,-r,r],[o.z-z,d.z,-r,r],[o.y,d.y,low,high]]){
        if(Math.abs(speed)<1e-7){
            if(offset<min||offset>max)return Infinity;
            continue;
        }
        const t1=(min-offset)/speed,t2=(max-offset)/speed;
        near=Math.max(near,Math.min(t1,t2));
        far=Math.min(far,Math.max(t1,t2));
        if(near>far)return Infinity;
    }
    return near;
}
function mouth(player,block,hit){
    if(block.typeId!=="mzc:flower_pot_1")return 1;
    // The shared selection box can be several pixels in front of the pot
    // being pointed at. Follow the ray into the model before choosing a slot.
    const perm=block.permutation,mask=perm.getState(state);
    const a=pose(perm)*Math.PI/8,c=Math.cos(a),s=Math.sin(a);
    const local=({x,y,z})=>({x:x*c+z*s,y,z:z*c-x*s});
    const eye=player.getHeadLocation(),pos=block.location;
    const origin=local({x:16*(eye.x-pos.x-.5),y:16*(eye.y-pos.y),z:16*(eye.z-pos.z-.5)});
    function pick(d){
        function pot(bit,x,z,top){
            const occupied=mask&bit;
            return Math.min(entry(origin,d,x,z,2.5,0,5),
                entry(origin,d,x,z,occupied?2.5:1.5,5,occupied?top:8));
        }
        // Keep the same bit order as bud0 / bud1 and the saved flower actors.
        const first=pot(1,-3.5,-1.5,14),second=pot(2,3.5,1.5,13);
        return first===second?0:first<second?1:2;
    }
    const aim=()=>pick(local(player.getViewDirection()));
    if(!hit)return aim();
    const tap=()=>pick(local({x:hit.x-(eye.x-pos.x),y:hit.y-(eye.y-pos.y),z:hit.z-(eye.z-pos.z)}));
    // Touch players can tap away from the crosshair. Empty-hand events
    // sometimes omit faceLocation entirely, so never guess from occupancy.
    return player.inputInfo?.lastInputModeUsed==="Touch" ? tap() : aim()||tap();
}
function watch(e){
    const raw=e.getDynamicProperty(anchor);
    if(!raw)return;
    const data=JSON.parse(raw);
    const record={e,data,id:e.id,since:system.currentTick};
    loaded.set(e.id,record);
    return record;
}
function at(block){
    const records=[];
    for(const e of block.dimension.getEntities({type:kind,location:block.center(),maxDistance:.35})){
        const rec=loaded.get(e.id)??watch(e);
        if(!rec)continue;
        const {x,y,z}=rec.data,p=block.location;
        if(x===p.x&&y===p.y&&z===p.z)records.push(rec);
    }
    return records;
}
function orient(e,b,bit,stack){
    const props={shape:vessel(b.typeId).shape+(bit===2?1:0),pose:pose(b.permutation),bloom:bloom(stack.typeId)};
    for(const [key,value] of Object.entries(props)){
        const prop="mzc:"+key;
        if(e.getProperty(prop)!==value)e.setProperty(prop,value);
    }
}
export function syncFlowers(b){
    if(!b.permutation.getState(state))return;
    for(const {e,data} of at(b)){
        const stack=inventory(e)?.getItem(0);
        if(stack&&b.typeId===data.base)orient(e,b,data.bit,stack);
    }
}
function refund(stack,player,dim,where){
    if(player?.isValid){
        try{
            const bag=inventory(player);
            if(bag)stack=bag.addItem(stack);
        }catch{}
    }
    if(stack)dim.spawnItem(stack,where);
}
function discard(rec){
    loaded.delete(rec.id);
    if(rec.e.isValid)rec.e.remove();
}
// Only a flower paid for in survival is recoverable. Clear the vault before
// returning the exact ItemStack so a delayed break callback cannot pay twice.
function release(rec,player){
    const {e,data}=rec;
    if(!e.isValid)return;
    const vault=inventory(e), old=vault.getItem(0);
    vault.setItem(0);
    try{
        if(data.paid&&old)refund(old,player,e.dimension,player?.location??e.location);
    }catch(err){
        vault.setItem(0,old);
        throw err;
    }
    discard(rec);
}
function setMask(b,mask){
    if(b.permutation.getState(state)===mask)return;
    b.setPermutation(b.permutation.withState(state,mask));
    if(b.permutation.getState(state)!==mask)throw Error("vessel state did not change");
}
function exchange(b,p,bit,slot,stack,paid){
    const mask=b.permutation.getState(state);
    const rec=at(b).find(r=>r.data.bit===bit&&r.data.base===b.typeId);
    if(!stack){
        if(!rec){
            if(mask&bit)setMask(b,mask&~bit);
            return "§f手持鲜花点击插花，再持花替换，空手取回。";
        }
        setMask(b,mask&~bit);
        try{release(rec,p);}catch(err){setMask(b,mask);throw err;}
        return rec.data.paid?"§a已取回鲜花。":"§a已取下鲜花。";
    }
    if(vessel(b.typeId).high&&!b.above()?.isAir)return "§e瓶口上方需要留一格空间。";
    const bag=inventory(p), one=stack.clone();
    one.amount=1;
    const data={...b.location,base:b.typeId,bit,paid};
    const e=b.dimension.spawnEntity(kind,b.center(),{initialRotation:0});
    let debited=false;
    try{
        const vault=inventory(e);
        vault.setItem(0,one);
        e.setDynamicProperty(anchor,JSON.stringify(data));
        orient(e,b,bit,one);
        watch(e);
        setMask(b,mask|bit);
        if(paid){
            const rest=stack.clone();
            if(rest.amount>1){rest.amount--;bag.setItem(slot,rest);}
            else bag.setItem(slot);
            debited=true;
        }
        if(rec)release(rec,p);
    }catch(err){
        if(debited)bag.setItem(slot,stack);
        loaded.delete(e.id);
        if(e.isValid)e.remove();
        setMask(b,mask);
        throw err;
    }
    return (rec?"§a已换花":"§a已插花")+"  §7·  §f空手点击取回";
}

function interact(p,b,held,hit){
    if(locks.has(p.id))return;
    const id=p.id,slot=p.selectedSlotIndex,pos=b.location,dim=b.dimension;
    const perm=b.permutation;
    const bit=mouth(p,b,hit);
    if(!bit){
        system.run(()=>{if(p.isValid)p.onScreenDisplay.setActionBar("§e请对准其中一个小盆或花茎。");});
        return;
    }
    locks.add(id);
    system.runTimeout(()=>locks.delete(id),3);
    system.run(()=>{
        try{
            if(!p.isValid||p.dimension.id!==dim.id||p.selectedSlotIndex!==slot)return;
            const mode=String(p.getGameMode()).toLowerCase();
            if(mode!=="survival"&&mode!=="creative")return;
            const loc=p.location;
            if((loc.x-pos.x)**2+(loc.y-pos.y)**2+(loc.z-pos.z)**2>64)return;
            const target=dim.getBlock(pos),stack=inventory(p)?.getItem(slot);
            if(!target||target.typeId!==perm.type.id||stack?.typeId!==held?.typeId||
               stack?.amount!==held?.amount||Object.entries(perm.getAllStates()).some(([k,v])=>target.permutation.getState(k)!==v))return;
            const msg=exchange(target,p,bit,slot,stack,mode==="survival");
            p.onScreenDisplay.setActionBar(msg);
            if(msg.startsWith("§a"))dim.playSound("dig.grass",target.center(),{volume:.5,pitch:stack?1.35:.95});
        }catch(err){
            console.warn("Vase interaction: "+err);
            if(p.isValid)p.onScreenDisplay.setActionBar("§e暂时无法调整插花，请稍后再试。");
        }
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(event=>{
    const b=event.block,held=event.itemStack;
    if(event.cancel||!vessel(b.typeId)||(held&&!bloom(held.typeId)))return;
    event.cancel=true;
    if(event.isFirstEvent!==false)interact(event.player,b,held,event.faceLocation);
});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    // Only occupied vessels need a native empty-hand action. Empty ones
    // retain normal placement of unrelated blocks on top.
    r.registerCustomComponent("mzc:pick_flower",{
        onPlayerInteract({player:p,block:b,faceLocation:hit}){
            if(p&&vessel(b.typeId)&&!inventory(p)?.getItem(p.selectedSlotIndex))interact(p,b,undefined,hit);
        }
    });
    r.registerCustomComponent("mzc:vase",{
        onBreak({block,brokenBlockPermutation:old}){
            if(block.typeId===old.type.id||!old.getState(state))return;
            for(const rec of at(block))if(rec.data.base===old.type.id)release(rec);
        }
    });
});
world.afterEvents.entityLoad.subscribe(({entity:e})=>{
    if(e.typeId===kind)watch(e);
});
// Keep only a bounded working set per tick. Never infer removal from an
// unloaded chunk. Commands may replace a block without a player-break event.
let cursor;
system.runInterval(()=>{
    if(!loaded.size){cursor=undefined;return;}
    if(!cursor)cursor=loaded.values();
    for(let i=0;i<32;i++){
        const next=cursor.next();
        if(next.done){cursor=undefined;break;}
        const rec=next.value,{e,data}=rec;
        try{
            if(!e.isValid){loaded.delete(rec.id);continue;}
            if(system.currentTick-rec.since<5||!e.dimension.isChunkLoaded(data))continue;
            const b=e.dimension.getBlock(data);
            if(!b)continue;
            if(b.typeId!==data.base||!(b.permutation.getState(state)&data.bit))release(rec);
            else if(pose(b.permutation)!==e.getProperty("mzc:pose"))orient(e,b,data.bit,inventory(e).getItem(0));
        }catch{}
    }
},5);
