// Only loaded by GameTest in a disposable copy of the packaged small gallery.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {BlockPermutation,GameMode,ItemStack,system,world} from "@minecraft/server";
const wait=n=>new Promise(done=>system.runTimeout(done,n));
const mark=k=>console.log("MOMENT_AT "+k);
const check=(ok,what)=>{if(!ok)throw Error(what);};
const inventory=e=>e.getComponent("minecraft:inventory").container;
const woods=["","a","b","c","d","e"].map(s=>"painting_decor_51"+s);
function stack(id,amount,name){
    const item=new ItemStack("minecraft:"+id,amount);
    item.nameTag=name;
    item.setLore(["画里的小街",name+" · 茶室"]);
    return item;
}
function same(a,b){
    return a?.typeId===b?.typeId&&(!a||a.amount===b.amount&&a.nameTag===b.nameTag&&
        JSON.stringify(a.getLore())===JSON.stringify(b.getLore()));
}

async function run(){
    const d=world.getDimension("overworld");
    const p=spawnSimulatedPlayer({x:.5,y:-60,z:.5,dimension:d},"Visitor",GameMode.Creative);
    try{
        for(let i=0;i<50&&!p.hasTag("mzc_gallery_user");i++)await wait(4);
        await wait(10);
        const base=world.getDefaultSpawnLocation(),bag=inventory(p);
        const feather=Array.from({length:8},(_,i)=>i).find(i=>bag.getItem(i)?.typeId==="minecraft:feather");
        check(p.hasTag("mzc_gallery_user")&&feather<8&&!bag.getItem(8),"starter tools");
        const at=(x,y,z)=>d.getBlock({x:base.x+x,y:base.y+y,z:base.z+z});
        function exhibit(i){
            const x=4*(i%5-2),z=-16-7*Math.floor(i/5);
            for(const dx of [0,-1,1])for(let dz=0;dz<3;dz++)for(let y=1;y<=3;y++){
                const b=at(x+dx,y,z+dz);
                if(b.typeId.startsWith("mzc:"))return b.typeId.slice(4);
            }
            throw Error("empty stand "+i);
        }
        const keys=Array.from({length:15},(_,i)=>exhibit(i)),extras=woods.filter(k=>!keys.includes(k));
        const middle=at(0,2,-23),left=at(-8,2,-23),right=at(4,2,-23);
        for(const [b,n] of [[middle,0],[left,1],[right,5]])
            check(b.typeId==="mzc:"+woods[n],"wrong stand "+b.typeId);
        const nearby=(b,kind)=>d.getEntities({type:"mzc:drawer_"+kind,location:b.center(),maxDistance:.7});
        function stored(b,top,bottom){
            const stores=nearby(b,"store");
            check(stores.length===(top||bottom?1:0),"wrong store count "+stores.length);
            if(stores.length){
                const c=inventory(stores[0]);
                check(same(c.getItem(0),top)&&same(c.getItem(1),bottom),"wrong contents at "+b.x);
            }
        }
        function slide(b,index){
            const list=nearby(b,"slide");
            check(list.length===1&&list[0].getProperty("mzc:slot")===index&&
                list[0].getProperty("mzc:wood")===woods.indexOf(b.typeId.slice(4)),"wrong slide "+b.typeId+"/"+index);
        }
        async function aim(b,index){
            p.teleport({x:b.x+.5,y:base.y,z:b.z+3.4});
            await wait(2);
            p.lookAtLocation({x:b.x+.5,y:b.y+(index?.25:.75),z:b.z+1/16});
            await wait(5);
            const hit=p.getBlockFromViewDirection({maxDistance:5,includePassableBlocks:true});
            check(hit?.block.typeId===b.typeId&&(hit.faceLocation.y<.5)===!!index,
                "missed "+b.typeId+"/"+index+" hit "+hit?.block.typeId+" "+JSON.stringify(hit?.faceLocation));
            return hit;
        }
        async function tap(id,b,index,item=8){
            mark(id);
            p.selectedSlotIndex=item;
            const hit=await aim(b,index),held=bag.getItem(item);
            if(held)p.useItemInSlotOnBlock(item,b.location,hit.face,hit.faceLocation);
            else p.interactWithBlock(b.location,hit.face);
            await wait(2);
            if(held)p.stopUsingItem();else p.stopInteracting();
            await wait(4);
        }
        async function put(id,b,index,item){
            check(!bag.getItem(8),"would overwrite hand "+id);
            bag.setItem(8,item);
            await tap(id,b,index);
            check(!bag.getItem(8),"deposit did not empty hand "+id);
            slide(b,index);
        }
        const top=stack("amethyst_shard",17,"紫晶"),bottom=stack("gold_nugget",23,"金粒");
        const third=stack("emerald",9,"宝石");
        await put("top",middle,0,top);
        stored(middle,top);
        await put("bottom",middle,1,bottom);
        stored(middle,top,bottom);
        bag.setItem(8,third);
        await tap("busy",middle,0);
        check(same(bag.getItem(8),third),"overwrote occupied slot");
        stored(middle,top,bottom);
        bag.setItem(8);
        await tap("protect",middle,1,feather);
        await wait(8);
        check(middle.typeId==="mzc:"+woods[0]&&bag.getItem(feather)?.typeId==="minecraft:feather","page tool protection");
        stored(middle,top,bottom);
        await tap("takeTop",middle,0);
        check(same(bag.getItem(8),top),"upper stack changed");
        slide(middle,0);
        stored(middle,undefined,bottom);
        bag.setItem(8);
        p.runCommand("scriptevent mzc:gallery pocket");
        await wait(10);
        check(middle.typeId==="mzc:"+woods[0],"script bypassed single-layer protection");
        stored(middle,undefined,bottom);
        await tap("takeBottom",middle,1);
        check(same(bag.getItem(8),bottom),"lower stack changed");
        slide(middle,1);
        stored(middle);
        bag.setItem(8);
        await wait(25);
        check(!nearby(middle,"slide").length,"slide did not close");

        await put("breakTop",left,0,top);
        await put("breakBottom",left,1,bottom);
        stored(left,top,bottom);
        mark("break");
        const hit=await aim(left,1);
        p.breakBlock(left.location,hit.face);
        await wait(18);
        check(left.isAir&&!nearby(left,"slide").length,"drawer break");
        stored(left);
        const drops=d.getEntities({type:"minecraft:item",location:left.center(),maxDistance:3})
            .map(e=>e.getComponent("minecraft:item").itemStack);
        check(drops.length===2&&[top,bottom].every(s=>drops.some(v=>same(s,v))),
            "wrong drops "+drops.map(v=>v.typeId+"/"+v.amount));

        // The three wood variants outside this exhibit borrow the now empty stand.
        for(const k of extras){
            left.setPermutation(BlockPermutation.resolve("mzc:"+k,{"minecraft:cardinal_direction":"north"}));
            await tap(k,left,0);
            slide(left,0);
            stored(left);
        }
        await tap("empty",right,1);
        slide(right,1);
        stored(right);
        await tap("next",right,1,feather);
        await wait(8);
        check(middle.typeId!=="mzc:"+woods[0]&&!d.getEntities({type:"mzc:drawer_slide"}).length&&
            !d.getEntities({type:"mzc:drawer_store"}).length,"empty page blocked or orphaned actors");
        return {keys,extras,drops:drops.length};
    }finally{if(p.isValid)p.disconnect();}
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:drawer")run().then(r=>console.log("SEASONS SUCCESS "+JSON.stringify(r)))
        .catch(e=>console.log("SEASONS FAIL "+e+" "+e.stack));
});
