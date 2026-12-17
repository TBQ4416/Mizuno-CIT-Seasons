import {MolangVariableMap, system, world} from "@minecraft/server";
import {feedback} from "./feedback.js";

// Two building scenes follow the four paint designs.
const scenes = new Map([
    ["crafting_table_6", 0], ["crafting_table_6a", 1],
    ["crafting_table_7", 2], ["crafting_table_7a", 3],
    ["brick_0", 4], ["nether_brick_0", 5]
]);
const props = new Set([...scenes.keys(), "crafting_table_0", "crafting_table_0a",
    "crafting_table_1", "crafting_table_1a", "crafting_table_5", "crafting_table_5a",
    "gold_ingot_0", "iron_ingot_0"]);
const running = new Map();
const address = b => [b.dimension.id,b.x,b.y,b.z].join("/");
const near = (p,b) => p.isValid && p.dimension.id===b.dimension.id &&
    (p.location.x-b.x-.5)**2+(p.location.y-b.y-.5)**2+(p.location.z-b.z-.5)**2<=64;

// Match Bedrock geometry pixels, including the reflected X axis. Only effects
// anchored to the viewer (the pair of meshing gears) use a different basis.
function effects(b) {
    const state=b.permutation;
    const face=["north","east","south","west"].indexOf(state.getState("minecraft:cardinal_direction"));
    const yaw=(face*4+[0,1,2,-1][state.getState("mzc:turn")])*Math.PI/8;
    const c=Math.cos(yaw), s=Math.sin(yaw);
    const vector=(x,z)=>({vx:-x*c-z*s,vz:-x*s+z*c});
    return {
        point(x,y,z) {
            const {vx,vz}=vector(x,z);
            return {x:b.x+.5+vx/16,y:b.y+y/16,z:b.z+.5+vz/16};
        },
        emit(name,pos,params={}) {
            const vars=new MolangVariableMap();
            for(const [key,value] of Object.entries(params))vars.setFloat("variable."+key,value);
            b.dimension.spawnParticle("mzc:craft_"+name,pos,vars);
        },
        sound(id,pitch,volume=.37) {
            b.dimension.playSound(id,b.center(),{pitch,volume});
        },
        vector
    };
}

function stroke(b,p,kind,i) {
    const {point,emit,sound,vector}=effects(b);
    const row=scenes.get(kind);
    if(row!==undefined) {
        const paint=row<4;
        // Frame 0..7 advances every two ticks and holds the completed picture.
        // Add the final glint when its last line has been revealed.
        const x=row<2 ? -2.5 : 0, z=row<2 ? -2.5 : 0;
        if(!i)emit("picture",point(x,paint?15:14,z),{row});
        if(i===3) {
            emit("glint",point(x+5,20,z+1));
            sound(paint?"note.harp":"note.bell",row===5 ? .86 : 1.49);
        } else {
            sound(paint?"brush.generic":row===4?"place.stone":"place.nether_brick",.86+i*.18);
        }
    } else if(kind.startsWith("crafting_table_5")) {
        // Count whole blocks along the two horizontal axes, endpoints included.
        if(!i) {
            const width=Math.abs(Math.floor(p.location.x)-b.x)+1;
            const depth=Math.abs(Math.floor(p.location.z)-b.z)+1;
            feedback(p,"§6铺地 §f"+width+" × "+depth+" 格 · 共 §e"+width*depth+" §f块 §7（含两端）");
            sound("random.chestopen",1.35,.22);
        }
        if(i===3) {
            sound("random.chestclosed",1.26,.23);
        } else {
            emit("tool",point(4-4*i,11,2),{col:i,spin:i===1?-260:260});
            sound("note.xylophone",.79*2**([0,4,7][i]/12));
        }
    } else if(kind==="gold_ingot_0") {
        const angle=i*Math.PI*.75;
        emit("coin",point(0,9,0),vector(.56*Math.cos(angle),.56*Math.sin(angle)));
        sound("note.bell",.76*2**([0,4,7,9,12][i]/12));
    } else if(kind==="iron_ingot_0") {
        if(!i) {
            const angle=Math.atan2(p.location.x-b.x-.5,p.location.z-b.z-.5);
            for(const side of [-1,1]) {
                const pos=point(0,15,0);
                pos.x+=side*.182*Math.cos(angle);
                pos.z-=side*.182*Math.sin(angle);
                emit("gear",pos,{radius:.235,spin:side*132,tilt:side===1?22.5:0});
            }
        }
        emit("glint",point(0,14.4+i*.38,0));
        sound("note.iron_xylophone",[.86,1.29,1.08,1.72][i]);
    } else {
        const saw=kind.startsWith("crafting_table_1");
        const birch=kind.endsWith("a");
        // The oak block is on opposite sides in the saw and hammer meshes.
        const x=saw ? (i%2===0?-5:-1) : 3;
        const pos=point(x,6.2,saw?-3:-2);
        if(saw) {
            sound("brush.suspicious_gravel",i%2===0?1.26:.88);
        } else {
            emit("glint",pos);
            sound("hit.wood",birch?1.43:.92,.65);
            sound("random.wood_click",.77+i*.24,.28);
        }
        for(const side of [-1,1]) {
            const speed=vector(saw?(i%2===0 ? .55 : -.55):side*.5,side*.39);
            emit("chip",pos,{col:birch?6:5,spin:side*370,...speed});
        }
    }
}

function beats(kind) {
    if(scenes.has(kind))return [0,5,10,15];
    if(kind.startsWith("crafting_table_5"))return [0,6,12,25];
    if(kind.startsWith("crafting_table_0"))return [0,7,13];
    if(kind==="iron_ingot_0")return [0,6,12,18];
    return [0,4,8,12,16];
}

function interact(e) {
    if(e.cancel || e.itemStack || e.player.isSneaking)return;
    const b=e.block, id=b.typeId, kind=id.slice(4);
    if(!id.startsWith("mzc:") || !props.has(kind))return;
    e.cancel=true;
    const key=address(b);
    if(e.isFirstEvent===false || running.has(key))return;
    const p=e.player, d=b.dimension, pos=b.location, schedule=beats(kind);
    const ticket={owner:p.id};
    running.set(key,ticket);
    function beat(i) {
        if(running.get(key)!==ticket)return;
        try {
            if(i===schedule.length || !d.isChunkLoaded(pos))return running.delete(key);
            const a=d.getBlock(pos);
            if(a?.typeId!==id || !near(p,a) ||
               !["creative","survival"].includes(String(p.getGameMode()).toLowerCase()))return running.delete(key);
            stroke(a,p,kind,i);
            system.runTimeout(()=>beat(i+1),(schedule[i+1]??28)-schedule[i]);
        } catch {
            running.delete(key);
        }
    }
    // Reserve the position before deferring so either empty-hand event can win.
    system.run(()=>beat(0));
}
world.beforeEvents.playerInteractWithBlock.subscribe(interact);
world.afterEvents.playerLeave.subscribe(({playerId})=>{
    for(const [key,ticket] of running)if(ticket.owner===playerId)running.delete(key);
});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    const clear=({block})=>running.delete(address(block));
    r.registerCustomComponent("mzc:handcraft",{
        onPlace:clear,onBreak:clear,
        onPlayerInteract({block,player}) {
            if(player&&!player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({block,player});
        }
    });
});
