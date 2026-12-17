import {MolangVariableMap, system, world} from "@minecraft/server";

// The three bits are moon, ember and firefly. Each visitor mixes their own
// selection, even when two people share the same display. No item is consumed.
const bottles = new Map([["mzc:potion_0",1],["mzc:splash_potion_0",2],["mzc:lingering_potion_0",4]]);
const pot="mzc:cauldron_0a", book="mzc:enchanted_book_1";
const names=["","§b月露","§c花火","","§a萤光"];
const spells=["","§b月潮","§c烟花","§d双星","§a萤火虫","§3水莲","§6金麦穗","§d极光"];
const recipes=[3,5,6,7];
const colors=[[1,1,1],[.40,.87,1],[1,.39,.29],[1,.54,.87],[.57,1,.38],[.32,1,.83],[1,.79,.25],[.69,.5,1]];
const chord=[0,4,7,12,16,19,24];
const mixes=new Map(), busy=new Set();
const tau=2*Math.PI;
const ingredients=mask=>[1,2,4].filter(bit=>mask&bit).map(bit=>names[bit]).join(" §7+ ");
world.afterEvents.playerLeave.subscribe(({playerId})=>mixes.delete(playerId));

function play(b,p,bit,reset){
    const id=b.typeId,d=b.dimension,l=b.location,now=system.currentTick;
    const key=[d.id,l.x,l.y,l.z].join("/");
    const previous=mixes.get(p.id);
    if(previous&&now-previous.tick<4)return;
    if(busy.has(key)){
        p.onScreenDisplay.setActionBar("§7等星光散去再点一下。");
        return;
    }
    const state=previous?.dim===d.id && now-previous.tick<2400 ? previous : {mask:0,page:0};
    const mask=state.mask;
    let message;
    if(bit){
        state.mask^=bit;
        message=state.mask ? ingredients(state.mask)+" §7· §f点坩埚调和" : "§7已撤回全部材料";
    }else if(id===book){
        if(reset){
            state.mask=0;
            state.page=0;
            message="§7已清空配方";
        }else{
            const recipe=recipes[state.page];
            message="§6配方 "+(state.page+1)+" §7· "+ingredients(recipe)+" §f→ "+spells[recipe];
            state.page=(state.page+1)%recipes.length;
        }
    }else{
        message=mask ? spells[mask]+" §7· "+ingredients(mask) : "§b咕噜…… §f先空手点药水瓶，再点坩埚。";
        state.mask=0;
    }
    mixes.set(p.id,{...state,dim:d.id,tick:now});
    p.onScreenDisplay.setActionBar(message);
    // Use the first frame's five-pixel star from the original enchanted book.
    // All emitters are single shots, so removing a display stops the trail.
    const center=b.center(), steps=id===pot&&mask?12:4;
    const removed=Boolean(bit&mask);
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
        const t=i/steps,a=angle+t*tau,h=.98+.84*t;
        if(bit){
            if(!i)note(removed?0:bit);
            const u=removed?1-t:t;
            if(bit===1)star(a,.085,.67+.36*u,bit);
            if(bit===2)for(let j=0;j<3;j++)star(angle+j*tau/3,.22*u,.66+.29*Math.sin(u*2.5),bit,.052);
            if(bit===4)star(a,.06+.18*u,.71+.13*u,bit);
        }else if(id===book){
            if(!i||i===3)note(reset?0:i+1);
            star(angle,.58*t-.29,.19+.37*Math.sin(t*Math.PI),reset?0:7);
        }else if(!mask){
            if(!i)d.playSound("random.pop",center,{volume:.4,pitch:.7});
            star(a,.17,1+.42*t,0,.05);
        }else{
            if(i%3===0)note((mask===7?2:0)+i/3);
            switch(mask){
                case 1: // ripples
                    for(let j=0;j<3;j++)star(a+j*tau/3,.15+.45*t,1.05+.24*t,1);
                    break;
                case 2: // rising rocket and six falling sparks
                    if(i<5)star(a,0,1+i*.16,6);
                    else for(let j=0;j<6;j++)star(angle+j*tau/6,.08*(i-5),1.8-.016*(i-6)**2,j%2?6:2);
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
    busy.add(key);
    function run(i){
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
    const b=e.block,id=b.typeId,bit=bottles.get(id),p=e.player,reset=p.isSneaking;
    if(!bit&&id!==book&&id!==pot||reset&&id!==book)return;
    e.cancel=true;
    if(e.isFirstEvent===false)return;
    const d=b.dimension,l=b.location;
    system.run(()=>{
        if(!p.isValid||p.dimension.id!==d.id||!d.isChunkLoaded(l))return;
        if(!["creative","survival"].includes(String(p.getGameMode()).toLowerCase()))return;
        const target=d.getBlock(l),v=p.location;
        if(target?.typeId===id&&(v.x-l.x-.5)**2+(v.y-l.y-.5)**2+(v.z-l.z-.5)**2<=64)play(target,p,bit,reset);
    });
}

world.beforeEvents.playerInteractWithBlock.subscribe(interact);
// Some empty-hand interactions only reach a native block component.
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    r.registerCustomComponent("mzc:alchemy",{
        onPlayerInteract({player,block}){
            if(player&&!player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({player,block});
        }
    });
});
