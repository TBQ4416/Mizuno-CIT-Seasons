import {MolangVariableMap, system, world} from "@minecraft/server";
import {feedback} from "./feedback.js";

// A bottle plays its own effect. Each cauldron cycles independently, with
// no ingredients, inventory changes or progress stored on the player.
const bottles = new Map([["mzc:potion_0",1],["mzc:splash_potion_0",2],["mzc:lingering_potion_0",4]]);
const pot="mzc:cauldron_0a", book="mzc:enchanted_book_1";
const spells=["","§b月潮","§c烟花","§d双星","§a萤火虫","§3水莲","§6金麦穗","§d极光"];
const colors=[[1,1,1],[.40,.87,1],[1,.39,.29],[1,.54,.87],[.57,1,.38],[.32,1,.83],[1,.79,.25],[.69,.5,1]];
const chord=[0,4,7,12,16,19,24];
const tau=2*Math.PI;
const nextSpell=new Map(), busy=new Map();
const address=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
function clear({block}){
    const key=address(block);
    nextSpell.delete(key);
    busy.delete(key);
}
function play(b,p){
    const id=b.typeId,d=b.dimension,l=b.location,key=address(b);
    if(busy.has(key))return;
    const spell=id===pot?(nextSpell.get(key)??7):bottles.get(id);
    if(id===pot){
        // Keep only recently visited cauldrons, including after command replacements.
        nextSpell.delete(key);
        if(nextSpell.size>=128)nextSpell.delete(nextSpell.keys().next().value);
        nextSpell.set(key,spell%7+1);
    }
    if(spell)feedback(p,spells[spell]);
    // Use the original five-pixel star, just above the lip of each vessel.
    const center=b.center(), steps=12, base=id===pot?1:.69;
    function note(i){
        d.playSound("note.chime",center,{volume:.35,pitch:.5*2**(chord[i]/12)});
    }
    function star(a,r,y,c,s=.067){
        const [red,green,blue]=colors[c],v=new MolangVariableMap();
        v.setFloat("variable.mzc_r",red);
        v.setFloat("variable.mzc_g",green);
        v.setFloat("variable.mzc_b",blue);
        v.setFloat("variable.mzc_size",s);
        d.spawnParticle("mzc:alchemy_star",{x:center.x+r*Math.cos(a),y:l.y+y,z:center.z+r*Math.sin(a)},v);
    }
    function frame(i){
        const block=d.getBlock(l);
        if(block?.typeId!==id)return;
        const pose=block.permutation;
        const dir=["north","east","south","west"].indexOf(pose.getState("minecraft:cardinal_direction"));
        const angle=(4*dir+[0,1,2,-1][pose.getState("mzc:turn")])*tau/16;
        const t=i/steps,a=angle+t*tau,h=base-.02+.84*t;
        if(id===book){
            if(i%3===0)note(i/3+1);
            // Stars rise from both pages as the book plays a short chord.
            for(const sign of [-1,1])star(angle,sign*(.08+.27*t),.19+.67*t+.08*Math.sin(a),1+i%7,.052);
        }else{
            if(i%3===0)note((spell===7?2:0)+i/3);
            switch(spell){
                case 1: // ripples
                    for(let j=0;j<3;j++)star(a+j*tau/3,.15+.45*t,base+.05+.24*t,1);
                    break;
                case 2: // rising rocket and six falling sparks
                    if(i<5)star(a,0,base+i*.16,6);
                    else for(let j=0;j<6;j++)star(angle+j*tau/6,.08*(i-5),base+.8-.016*(i-6)**2,j%2?6:2);
                    break;
                case 3: // two crossing helices
                    star(a,.28,h,1);
                    star(a+Math.PI,.28,h,3);
                    break;
                case 4: // fireflies
                    star(a,.27+.12*Math.cos(3*a),h+.13*t*Math.sin(2*a),4);
                    star(-a,.37,h+.09*t*Math.cos(3*a),6,.04);
                    break;
                case 5: // five unfurling petals
                    for(let j=0;j<5;j++)star(angle+j*tau/5,.12+.4*t,1+.55*Math.sin(t*2.5),i<6?4:5,.056);
                    break;
                case 6: // a bending ear of wheat
                    star(angle,.25*t*t,h,4,.046);
                    star(angle,.25*t*t+(i%2?1:-1)*.14*(1-t),h+.08,6);
                    break;
                case 7: // a curtain of light
                    for(let j=0;j<4;j++)star(angle,.1*(i-6),1.19+j*.19+.17*Math.sin(a+j*.42),[4,5,1,7][j]);
                    break;
            }
        }
        return i<steps;
    }
    const token={};
    busy.set(key,token);
    function run(i){
        if(busy.get(key)!==token)return;
        try{
            if(frame(i)){system.runTimeout(()=>run(i+1),2);return;}
        }catch(err){
            if(!/unloaded|out of world/i.test(String(err)))console.warn("[Mizuno] Alchemy: "+err);
        }
        busy.delete(key);
    }
    run(0);
}

function interact(e){
    if(e.cancel||e.itemStack)return;
    const b=e.block,id=b.typeId,p=e.player;
    if(p.isSneaking||(!bottles.has(id)&&id!==book&&id!==pot))return;
    e.cancel=true;
    if(e.isFirstEvent===false)return;
    const d=b.dimension,l=b.location;
    system.run(()=>{
        if(!p.isValid||p.dimension.id!==d.id||!d.isChunkLoaded(l))return;
        if(!["creative","survival"].includes(String(p.getGameMode()).toLowerCase()))return;
        const target=d.getBlock(l),v=p.location;
        if(target?.typeId===id&&(v.x-l.x-.5)**2+(v.y-l.y-.5)**2+(v.z-l.z-.5)**2<=64)play(target,p);
    });
}

world.beforeEvents.playerInteractWithBlock.subscribe(interact);
// Some empty-hand interactions only reach a native block component.
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    r.registerCustomComponent("mzc:alchemy",{
        onPlace:clear,onBreak:clear,
        onPlayerInteract({player,block}){
            if(player&&!player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({player,block});
        }
    });
});
