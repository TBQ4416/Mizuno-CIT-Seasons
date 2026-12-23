import {system, world} from "@minecraft/server";
import {conceal,forms,joined} from "./leaf_cover.js";
import {watch,unwatch} from "./view_cells.js";
import {views} from "./wall_data.js";

// turn 0..3 are the original meshes. 4 delegates drawing to a non-colliding
// projection. The real blocks still own interaction, lighting, loot and ticking.
const art="mzc:wall_art", turn="mzc:turn", facing="minecraft:cardinal_direction";
const part="minecraft:multi_block_part", dirs=["north","east","south","west"];
const rollState="mzc:wall_roll";
// The wall fern fits at right angles. Its existing unsqueezed projection
// doubles as its diagonal mesh, even when the in-plane roll is zero.
const needsFernView=(id,t)=>id==="mzc:fern_0_wall" && t>0 && t<4;
const active=new Map(), pending=new Map();
const tag=(d,p)=>"mzc:wall:"+d.id+":"+p.x+","+p.y+","+p.z;
const local=b=>views[b.typeId.slice(4)];
const center=p=>({x:p.x+.5,y:p.y,z:p.z+.5});
function anchor(b,info){
    const p=b.location;
    if(info.height)p.y-=Math.sign(info.height)*b.permutation.getState(part);
    return p;
}
function cells(dim,pos,info,b){
    const h=info.height||1, group=[],source=b.permutation;
    for(let i=0;i<Math.abs(h);i++){
        const target=dim.getBlock({x:pos.x,y:pos.y+Math.sign(h)*i,z:pos.z});
        if(!target||target.typeId!==b.typeId)return;
        const p=target.permutation;
        if((info.height&&p.getState(part)!==i)||p.getState(facing)!==source.getState(facing)||
           p.getState(turn)!==source.getState(turn))return;
        group.push({target,p});
    }
    return group;
}
function readPose(b,key){
    const s=world.getDynamicProperty(key);
    if(typeof s!=="string")return;
    const [id,t,r,fold]=s.split("/");
    if(id!==b.typeId||!Number.isInteger(+t)||!Number.isInteger(+r)||!(+t>=0&&+t<=3&&+r>=0&&+r<16))return;
    return fold==="1"&&isAwning(id)?{turn:+t,roll:+r,fold:true}:{turn:+t,roll:+r};
}
export function wallPose(b){
    const info=local(b),t=b.permutation.getState(turn);
    if(t===4&&info)return readPose(b,tag(b.dimension,anchor(b,info)))||{turn:0,roll:0};
    return {turn:t||0,roll:info?.native?b.permutation.getState(rollState)||0:0};
}
function forget(key){
    unwatch(active.get(key));
    active.delete(key);
}
function find(dim,pos,key){
    const rec=active.get(key);
    if(rec?.entity.isValid)return rec.entity;
    forget(key);
    const found=dim.getEntities({type:art,location:center(pos),maxDistance:.25});
    for(let i=1;i<found.length;i++)found[i].remove();
    return found[0];
}
function remove(dim,pos,key){
    const e=find(dim,pos,key);
    if(e?.isValid)e.remove();
    forget(key);
    if(world.getDynamicProperty(key)!==undefined)world.setDynamicProperty(key,undefined);
}
function show(b,info,pos,key,pose,dir){
    const dim=b.dimension,p=b.permutation;
    const view=info.frames[info.state?Number(p.getState(info.state)):0];
    const time=(p.getState("mzc:clock_hour")||0)*12+(p.getState("mzc:clock_minute")||0);
    const yaw=(dir*4+(pose.turn===3?-1:pose.turn)+16)%16;
    let e=find(dim,pos,key);
    const spawn=!e;
    if(spawn)e=dim.spawnEntity(art,center(pos),{initialRotation:0});
    try{
        const data={view,roll:pose.roll,pose:yaw,reverse:info.reverse?1:0,time};
        if(isAwning(b.typeId))data.fold=folding.get(key)?.step??(pose.fold?8:0);
        for(const [name,value] of Object.entries(data)){
            const prop="mzc:"+name;
            if(spawn||e.getProperty(prop)!==value)e.setProperty(prop,value);
        }
        const form=forms.indexOf(b.typeId);
        if(form>=0)conceal(b,e,form,yaw,pose.roll,true);
        let record=active.get(key);
        if(!record || record.entity.id!==e.id || record.type!==b.typeId){
            unwatch(record);
            record={entity:e,dim,pos};
            watch(record,pos,info.height||1,b.typeId,()=>remove(dim,pos,key));
            active.set(key,record);
        }
        Object.assign(record,{form,pose,yaw});
    }catch(err){
        if(spawn&&e?.isValid)e.remove();
        throw err;
    }
}
// Write the complete vertical group in one tick. Never clear the wall or
// adjacent blocks. Updating a clock, a lamp or a curtain preserves its state.
function change(group,direction,stage){
    try{
        for(const {target,p} of group){
            const next=p.withState(facing,direction).withState(turn,stage);
            if(p.getState(turn)!==stage||p.getState(facing)!==direction)target.setPermutation(next);
        }
        for(const {target,p} of group){
            if(target.typeId!==p.type.id||target.permutation.getState(turn)!==stage||
               target.permutation.getState(facing)!==direction)throw Error("incomplete wall");
        }
    }catch(err){
        for(const {target,p} of group)try{if(target.typeId===p.type.id)target.setPermutation(p);}catch{}
        throw err;
    }
}
// The three spice shelves have native combined poses. They never need a
// display entity, even after a yaw change or when opening a 1.2.9 save.
function setShelf(b,dir,t,r,key){
    const before=b.permutation;
    const next=before.withState(facing,dir).withState(turn,t).withState(rollState,r);
    b.setPermutation(next);
    if(before.getState(turn)===4)remove(b.dimension,b.location,key);
}
// Transfer a single wrap between the upright/tilted wall pipeline and real
// vanilla leaves. Store the original horizontal sub-angle before the next tick.
export function clearWrap(b){
    remove(b.dimension,b.location,tag(b.dimension,b.location));
}
export function restoreWrap(b,base,roll){
    if(!forms.includes(base.type.id))throw Error("invalid leaf decoration");
    if(!roll&&!joined(b)){b.setPermutation(base);return;}
    const dim=b.dimension,pos=b.location,key=tag(dim,pos);
    const pose={turn:base.getState(turn),roll};
    try{
        b.setPermutation(base.withState(turn,4));
        world.setDynamicProperty(key,[base.type.id,pose.turn,roll].join("/"));
        show(b,local(b),pos,key,pose,dirs.indexOf(base.getState(facing)));
    }catch(err){
        remove(dim,pos,key);
        throw err;
    }
}
// Retracted awnings use the same pose record as a wall turn. Old three-field
// records still open flat. No additional block permutations are required.
const folding=new Map();
const isAwning=id=>/^mzc:[a-z_]+_carpet_0a?$/.test(id);
export function toggleAwning(b){
    const dim=b.dimension,pos=b.location,key=tag(dim,pos),id=b.typeId;
    if(!isAwning(id)||folding.has(key))return;
    const closing=!wallPose(b).fold;
    const motion={step:closing?0:8};
    folding.set(key,motion);
    if(closing&&rotateWall(b,0,false,true).error){folding.delete(key);return;}
    const actor=active.get(key)?.entity;
    function advance(){
        if(folding.get(key)!==motion)return;
        try{
            if(!dim.isChunkLoaded(pos)||!actor?.isValid||active.get(key)?.entity!==actor){
                folding.delete(key);queue(dim,pos);return;
            }
            const target=dim.getBlock(pos);
            if(target?.typeId!==id||target.permutation.getState(turn)!==4){
                folding.delete(key);return;
            }
            motion.step+=closing?1:-1;
            actor.setProperty("mzc:fold",motion.step);
            if(motion.step>0&&motion.step<8){system.runTimeout(advance,1);return;}
            folding.delete(key);
            if(!closing&&rotateWall(target,0,false,false).error)queue(dim,pos);
        }catch{folding.delete(key);queue(dim,pos);}
    }
    system.runTimeout(advance,1);
    return closing;
}
export function rotateWall(b,sign,horizontal=false,folded){
    const info=local(b),p=b.permutation,dim=b.dimension;
    if(!info){
        if(p.getState("mzc:panel")!==undefined||p.getState(part)!==undefined)
            return {error:"此款占多格，不能在墙面上旋转。"};
        return {error:"请对壁挂装饰使用。落地和吊挂款请用普通旋转杖。"};
    }
    const pos=anchor(b,info),key=tag(dim,pos),group=cells(dim,pos,info,b);
    if(!group)return {error:"装饰不完整，请先补齐所有分件。"};
    if(group.some(({target})=>target.isWaterlogged))return {error:"请先排出装饰中的水。"};
    const old=wallPose(b),fold=folded??old.fold;
    let dir=dirs.indexOf(p.getState(facing)),t=old.turn,r=old.roll;
    if(horizontal){
        const next=(dir*4+(t===3?-1:t)+16+sign)%16;
        t=next%4;
        dir=((next-t)/4+(t===3?1:0))%4;
    }else r=(r+16+sign)%16;
    const previous=world.getDynamicProperty(key);
    try{
        if(info.native){
            setShelf(b,dirs[dir],t,r,key);
        }else if(!r&&!fold&&!needsFernView(b.typeId,t)&&!(forms.includes(b.typeId)&&joined(b))){
            // Upright decorations use the original terrain materials, lighting,
            // flipbooks and hit boxes, including all horizontal sub-angles.
            change(group,dirs[dir],t);
            remove(dim,pos,key);
        }else{
            show(b,info,pos,key,{turn:t,roll:r,fold},dir);
            world.setDynamicProperty(key,[b.typeId,t,r].join("/")+(fold?"/1":""));
            change(group,dirs[dir],4);
        }
    }catch(err){
        world.setDynamicProperty(key,previous);
        if(p.getState(turn)===4)queue(dim,pos);else remove(dim,pos,key);
        return {error:"未能转动，请靠近后重试。"};
    }
    return {angle:22.5*(horizontal?(dir*4+(t===3?-1:t)+16)%16:r),step:1};
}
function sync(dim,pos,key){
    if(!dim.isChunkLoaded(pos))return;
    const b=dim.getBlock(pos);
    if(!b)return;
    const info=b.typeId.startsWith("mzc:")&&local(b);
    if(info&&needsFernView(b.typeId,b.permutation.getState(turn))){
        rotateWall(b,0);
        return;
    }
    if(info&&forms.includes(b.typeId)&&b.permutation.getState(turn)!==4){
        // Do not hide the native mesh until show() has succeeded. A zero
        // step keeps the existing yaw, including the -22.5 degree sub-angle.
        if(joined(b))rotateWall(b,0);
        else if(active.has(key)||world.getDynamicProperty(key)!==undefined)remove(dim,pos,key);
        return;
    }
    if(!info||b.permutation.getState(turn)!==4||b.permutation.getState(part)>0){
        remove(dim,pos,key);return;
    }
    // A 1.2.10 projection can represent an upright object without a stored pose.
    const pose=readPose(b,key)||{turn:0,roll:0};
    if(info.native){
        setShelf(b,b.permutation.getState(facing),pose.turn,pose.roll,key);
        return;
    }
    if(!pose.roll&&!pose.fold&&!needsFernView(b.typeId,pose.turn)&&!(forms.includes(b.typeId)&&joined(b))){
        // Restore both halves together after the chunk has finished loading.
        const group=cells(dim,pos,info,b);
        if(!group)return;
        change(group,b.permutation.getState(facing),pose.turn);
        remove(dim,pos,key);
        return;
    }
    show(b,info,pos,key,pose,dirs.indexOf(b.permutation.getState(facing)));
}
let queued=false;
function flush(){
    queued=false;
    let remaining=24;
    for(const [key,{dim,pos}] of pending){
        pending.delete(key);
        try{sync(dim,pos,key);}catch{} // Retry via the block tick after chunk reload.
        if(--remaining===0)break;
    }
    if(pending.size){queued=true;system.run(flush);}
}
function queue(dim,pos){
    pending.set(tag(dim,pos),{dim,pos});
    if(!queued){queued=true;system.run(flush);}
}
function changed({block}){
    const info=local(block);
    if(info)queue(block.dimension,anchor(block,info));
}
system.beforeEvents.startup.subscribe(({blockComponentRegistry})=>{
    blockComponentRegistry.registerCustomComponent("mzc:wall_view",{
        onPlace({block}){
            const info=local(block);
            if(!info)return;
            const pos=anchor(block,info),dim=block.dimension;
            try{sync(dim,pos,tag(dim,pos));}catch{queue(dim,pos);}
        },
        onNeighborChanged(event){
            const b=event.block;
            if(!forms.includes(b.typeId))return;
            if(!event.getChanges().some(c=>c.previousPermutation.type.id!==c.blockPermutation.type.id))return;
            const dim=b.dimension,pos=b.location;
            try{sync(dim,pos,tag(dim,pos));}catch{queue(dim,pos);}
        },
        onBlockStateChange:changed,onTick:changed,
        onBreak({block,brokenBlockPermutation:p}){
            const info=views[p.type.id.slice(4)],pos=block.location;
            if(info?.height)pos.y-=Math.sign(info.height)*p.getState(part);
            // A shelf can be cleared and refilled with the same style within one tick.
            // Discard the previous orientation before that slot is reused.
            if(block.typeId!==p.type.id){
                const key=tag(block.dimension,pos);
                if(world.getDynamicProperty(key)!==undefined)world.setDynamicProperty(key,undefined);
            }
            queue(block.dimension,pos);
        }
    });
});
world.afterEvents.entityLoad.subscribe(({entity:e})=>{
    if(!e.isValid||e.typeId!==art)return;
    const p=e.location;
    queue(e.dimension,{x:Math.floor(p.x),y:Math.round(p.y),z:Math.floor(p.z)});
});
// Check only currently mounted objects, including command replacements.
let cursor;
system.runInterval(()=>{
    if(!active.size)return;
    if(!cursor)cursor=active.entries();
    for(let i=0;i<24;i++){
        const row=cursor.next();
        if(row.done){cursor=undefined;break;}
        const [key,{entity:e,dim,pos,form,yaw,pose}]=row.value;
        try{
            if(!dim.isChunkLoaded(pos)){forget(key);continue;}
            const b=dim.getBlock(pos);
            if(!e.isValid||b?.permutation.getState(turn)!==4){
                queue(dim,pos);continue;
            }
            if(form>=0)conceal(b,e,form,yaw,pose.roll);
            const p=e.location;
            if(p.x!==pos.x+.5||p.y!==pos.y||p.z!==pos.z+.5)e.teleport(center(pos),{dimension:dim});
        }catch{if(!e.isValid)forget(key);}
    }
},5);
