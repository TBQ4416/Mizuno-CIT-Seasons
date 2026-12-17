import {system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";
import {animateDrawer,drawerSlot,clearDrawer} from "./drawer_view.js";

// The two real slots travel with the chunk. No stringified ItemStacks,
// loot-table copies or render entities are involved in deposits.
const kind="mzc:drawer_store", anchor="mzc:drawer_host";
const holders=new Map(), busy=new Set();
const inventory=e=>e.getComponent("minecraft:inventory")?.container;
const drawer=id=>/^mzc:painting_decor_51[a-e]?$/.test(id);

function bind(e){
    const raw=e.getDynamicProperty(anchor);
    if(!raw)return;
    const data=JSON.parse(raw);
    holders.set(e.id,{e,data});
    return data;
}
function here(b){
    return b.dimension.getEntities({type:kind,location:b.center(),maxDistance:.35});
}
function discard(e){
    holders.delete(e.id);
    if(e.isValid)e.remove();
}
function empty(e){
    const c=inventory(e);
    return c&&!c.getItem(0)&&!c.getItem(1);
}
function create(b){
    const e=b.dimension.spawnEntity(kind,b.center());
    try{
        e.setDynamicProperty(anchor,JSON.stringify({...b.location,base:b.typeId}));
        bind(e);
        return e;
    }catch(error){discard(e);throw error;}
}
function spill(e){
    const c=inventory(e);
    if(!c)return;
    for(let i=0;i<2;i++){
        const stack=c.getItem(i);
        if(!stack)continue;
        c.setItem(i);
        try{e.dimension.spawnItem(stack,e.location);}
        catch(err){c.setItem(i,stack);throw err;}
    }
    discard(e);
}
function exchange(b,p,index,slot,bag,held){
    const label=index?"下层":"上层";
    const entries=here(b);
    let e=entries[0];
    if(entries.length>1||(e&&bind(e)?.base!==b.typeId))return "§e抽屉正在整理中，请稍后再试。";
    const old=e&&inventory(e)?.getItem(index);
    if(held&&old)return "§6"+label+"已有 "+old.amount+" 件物品，空手取回后再存入。";
    if(!held&&!old){
        animateDrawer(b,index);
        b.dimension.playSound("random.click",b.center(),{volume:.35,pitch:.82});
        return "§f"+label+"是空的 · 手持物品点这里存入整组";
    }
    if(!e)e=create(b);
    try{
        // Validate both endpoints before swapping. Creative also moves the
        // real stack. Another player's item is never overwritten or merged.
        const c=inventory(e);
        if(!c)throw Error("drawer inventory unavailable");
        bag.swapItems(slot,index,c);
    }finally{
        if(e.isValid&&empty(e))discard(e);
    }
    try{
        animateDrawer(b,index);
        b.dimension.playSound(held?"random.chestclosed":"random.chestopen",b.center(),{volume:.32,pitch:1.24});
    }catch(err){console.warn("[Mizuno] Drawer motion: "+err);}
    return "§a"+label+" · "+(held?"已存入 ":"已取回 ")+(held||old).amount+" 件";
}

function interact(e){
    const {block:b,player:p,itemStack:held}=e;
    if(!p||!drawer(b.typeId)||e.cancel||p.isSneaking)return;
    if(held){
        const id=held.typeId;
        if(id==="mzc:rotator"||id==="mzc:wall_rotator")return;
        if(p.hasTag("mzc_gallery_user")&&["minecraft:compass","minecraft:feather","minecraft:paper"].includes(id))return;
    }
    if("cancel" in e)e.cancel=true;
    if(e.isFirstEvent===false||busy.has(p.id))return;
    const pos=b.location,d=b.dimension,perm=b.permutation,slot=p.selectedSlotIndex,id=p.id;
    const index=drawerSlot(b,p,e.faceLocation);
    if(index!==0&&index!==1)return;
    busy.add(id);
    system.runTimeout(()=>busy.delete(id),4);
    system.run(()=>{
        if(!p.isValid||p.dimension.id!==d.id||p.selectedSlotIndex!==slot||!d.isChunkLoaded(pos))return;
        if(!["survival","creative"].includes(String(p.getGameMode()).toLowerCase()))return;
        const at=p.location;
        if((at.x-pos.x)**2+(at.y-pos.y)**2+(at.z-pos.z)**2>64)return;
        try{
            const b=d.getBlock(pos),bag=inventory(p),cur=bag?.getItem(slot);
            if(!bag||b?.typeId!==perm.type.id||cur?.typeId!==held?.typeId||cur?.amount!==held?.amount||
               Object.entries(perm.getAllStates()).some(([k,v])=>b.permutation.getState(k)!==v))return;
            if(cur&&String(cur.lockMode).toLowerCase()!=="none"){
                feedback(p,"§e锁定物品不能存入抽屉。");return;
            }
            feedback(p,exchange(b,p,index,slot,bag,cur));
        }catch(err){
            console.warn("[Mizuno] Drawer: "+err);
            if(p.isValid)feedback(p,"§e暂时无法使用抽屉，请检查手中的物品。");
        }
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(interact);
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    r.registerCustomComponent("mzc:drawer",{
        onPlayerInteract({player,block,faceLocation}){
            if(player)interact({player,block,faceLocation,itemStack:inventory(player)?.getItem(player.selectedSlotIndex)});
        },
        onBreak({block,brokenBlockPermutation:old}){
            if(block.typeId===old.type.id)return;
            clearDrawer(block);
            for(const e of here(block)){
                if(bind(e)?.base===old.type.id)spill(e);
            }
        }
    });
});
world.afterEvents.entityLoad.subscribe(({entity:e})=>{
    if(e.typeId===kind)bind(e);
});
// Fallback for command replacement and explosions. A missing chunk does
// not mean that the drawer is gone. Retry failed drops with the same stack.
let scan;
system.runInterval(()=>{
    if(!holders.size){scan=undefined;return;}
    if(!scan)scan=holders.entries();
    for(let i=0;i<16;i++){
        const next=scan.next();
        if(next.done){scan=undefined;break;}
        const [id,{e,data}]=next.value;
        if(!e.isValid){holders.delete(id);continue;}
        try{
            const d=e.dimension;
            if(!d.isChunkLoaded(data))continue;
            const b=d.getBlock(data);
            if(!b)continue;
            if(b.typeId!==data.base)spill(e);
            else if(empty(e))discard(e);
        }catch{} // A chunk can unload before the transfer finishes.
    }
},10);
