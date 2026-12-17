import {MolangVariableMap, system, world} from "@minecraft/server";
import {stamp} from "./post.js";

const pose = "mzc:garden_pose", can = "mzc:water_bucket_3";
const butterflies = new Set(["mzc:blue_orchid_1", "mzc:dandelion_1", "mzc:dandelion_2"]);
const active = new Map(), water = new Map();
const address = (d, p) => [d.id,p.x,p.y,p.z].join("/");
const near = (a,b) => (a.x-b.x)**2 + (a.y-b.y)**2 + (a.z-b.z)**2 <= 64;

// Flower heads sit at different heights. Use the colour of each blossom for
// its petals and one of the pentatonic notes for its voice.
const white = 0xfff6da, gold = 0xffd04c, blue = 0x76baff, pink = 0xff99b5,
      red = 0xf35151, orange = 0xff994b, lilac = 0xc988ff;
const blooms = {
    azure_bluet_0: [17,white,12], blue_orchid_0: [17,blue,7], cornflower_0: [17,blue,9],
    dandelion_0: [17,gold,4], oxeye_daisy_0: [17,white,7], poppy_0: [17,red,0],
    lilac_0: [27,lilac,14], peony_0: [27,pink,9], rose_bush_0: [27,red,4],
    sunflower_0: [26,gold,12], allium_0: [16,lilac,7], lily_of_the_valley_0: [7,white,16],
    wither_rose_0: [17,0x714c87,-5], cactus_2: [14,pink,7],
    red_tulip_0: [16,red,0], red_tulip_0a: [16,red,0,orange],
    orange_tulip_0: [16,orange,2], orange_tulip_0a: [16,orange,2,pink],
    pink_tulip_0: [16,pink,4], pink_tulip_0a: [16,pink,4,white],
    white_tulip_0: [16,white,7], white_tulip_0a: [16,white,7,lilac]
};

function petals(d, at, color) {
    const v = new MolangVariableMap();
    v.setFloat("variable.red", (color >> 16) / 255);
    v.setFloat("variable.green", ((color >> 8) & 255) / 255);
    v.setFloat("variable.blue", (color & 255) / 255);
    d.spawnParticle("mzc:garden_petal", at, v);
}
function visitors(d, at) {
    // Each sprite occupies one half of its UV window. Two mirrored copies
    // follow the same path and fold around their common centre.
    for (const hand of [-1,1]) for (const span of [3,2]) {
        const v = new MolangVariableMap();
        v.setFloat("variable.hand",hand);
        v.setFloat("variable.span",span);
        v.setFloat("variable.row",span===3 ? 8 : 12);
        v.setFloat("variable.phase",span===3 ? 0 : 180);
        d.spawnParticle("mzc:garden_wing",at,v);
    }
}
function bloom(b, p, [height,color,note,second]) {
    const d = b.dimension, at = b.center(), id = p.id;
    const token = water.get(id);
    const fresh = token && token.dim===d.id && near(token.at, b.location);
    at.y = b.y + height/16;
    d.playSound("note.harp",at,{volume:.42,pitch:.68*2**(note/12)});
    petals(d,at,color);
    if (second) petals(d,at,second);
    if (fresh) {
        water.delete(id);
        visitors(d,at);
        d.playSound("chime.amethyst_block",at,{volume:.55,pitch:1.17});
        stamp(p,"flower");
    }
}

function spray(b) {
    // At 58 degrees the nozzle is 9.02 px toward model +X (west) and
    // 4.58 px above the shelf. Re-read the yaw in case the player turns it.
    const d = b.dimension, state = b.permutation;
    const axis = ["north","east","south","west"].indexOf(state.getState("minecraft:cardinal_direction"));
    const yaw = (axis*4 + [0,1,2,-1][state.getState("mzc:turn")])*Math.PI/8;
    const x = -Math.cos(yaw), z = -Math.sin(yaw);
    const v = new MolangVariableMap();
    v.setFloat("variable.flow_x",x*1.06);
    v.setFloat("variable.flow_z",z*1.06);
    d.spawnParticle("mzc:garden_rain",{x:b.x+.5+x*.57,y:b.y+.286,z:b.z+.5+z*.57},v);
}
function setPose(b,i) {
    const state = b.permutation;
    if (state.getState(pose)!==i) b.setPermutation(state.withState(pose,i));
}
function animate(b) {
    const d = b.dimension, loc = b.location, kind = b.typeId, key = address(d,loc);
    if (active.has(key)) return;
    const ticket = {};
    active.set(key,ticket);
    function frame(t) {
        if (active.get(key)!==ticket) return;
        try {
            const a = d.getBlock(loc);
            if (a?.typeId!==kind) return active.delete(key);
            if (t>=30) {
                active.delete(key);
                setPose(a,0);
                return;
            }
            if (kind===can) {
                const i = Math.min(4, 1+Math.floor(Math.min(t,29-t)/2));
                setPose(a,i);
                if (i===4) spray(a);
                if (t===6) d.playSound("cauldron.fillwater",a.center(),{volume:.42,pitch:1.16});
                if (t===24) d.playSound("bubble.pop",a.center(),{volume:.27,pitch:1.46});
                system.runTimeout(()=>frame(t+1),1);
            } else {
                // Let the original five-frame wing flipbook keep running.
                setPose(a,[1,2,3,4,0][(t/3)%5]);
                if (t%6===0) {
                    const pitch = (kind==="mzc:dandelion_2" ? .7 : .88)*2**([0,4,9,7,2][t/6]/12);
                    d.playSound("note.flute",a.center(),{volume:.27,pitch});
                }
                system.runTimeout(()=>frame(t+3),3);
            }
        } catch {
            // Only a non-resting pose has a ticking reset when a chunk reloads.
            active.delete(key);
        }
    }
    frame(0);
}

function interact(e) {
    if (e.cancel || e.itemStack || e.player.isSneaking) return;
    const b = e.block, id = b.typeId;
    if (!id.startsWith("mzc:")) return;
    const flower = blooms[id.slice(4)];
    if (!flower && id!==can && !butterflies.has(id)) return;
    e.cancel = true;
    if (e.isFirstEvent===false) return;
    const p = e.player, d = b.dimension, loc = b.location;
    system.run(()=>{
        if (!p.isValid || p.dimension.id!==d.id || !d.isChunkLoaded(loc)) return;
        if (!["creative","survival"].includes(String(p.getGameMode()).toLowerCase())) return;
        const current = d.getBlock(loc);
        if (current?.typeId!==id || !near(current.center(),p.location)) return;
        if (flower) {
            const key = address(d,loc)+"/"+p.id;
            if (active.has(key)) return;
            active.set(key,true);
            system.runTimeout(()=>active.delete(key),5);
            bloom(current,p,flower);
            return;
        }
        if (id===can) {
            const token = {at:loc,dim:d.id}, visitor = p.id;
            water.set(visitor,token);
            system.runTimeout(()=>{
                if (water.get(visitor)===token) water.delete(visitor);
            },300);
            p.onScreenDisplay.setActionBar("§b装好水了 §f· 15 秒内空手点 8 格内的花，引来蝴蝶");
        }
        animate(current);
    });
}
world.afterEvents.playerLeave.subscribe(({playerId})=>water.delete(playerId));
world.beforeEvents.playerInteractWithBlock.subscribe(interact);
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    const clear = ({block:b})=>active.delete(address(b.dimension,b.location));
    r.registerCustomComponent("mzc:garden",{
        onPlace:clear, onBreak:clear,
        onPlayerInteract({player,block}){
            if (player && !player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({player,block});
        }
    });
    r.registerCustomComponent("mzc:garden_reset",{
        onTick({block:b}){
            if (!active.has(address(b.dimension,b.location))) setPose(b,0);
        }
    });
});
