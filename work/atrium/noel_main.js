import {feedbackTag, pauseHints, showingFeedback} from "./quiet.js";
import {Direction} from "@minecraft/server";
import {deviceMenu,setReader} from "./menu.js";
import {WIDE} from "./data.js";
import {snow, snowfield} from "./visit.js";
import {perform} from "./show.js";

const wide=new Set(WIDE);
function identify(b){
    if(b.typeId.startsWith("mzc:"))return idFor.get(b.typeId.slice(4))??0;
    return EXTRA[key(b.location)+"/"+b.typeId]??0;
}
async function arrive(p,initial){
    if(!p?.isValid)return;
    if(!p.hasTag("mzc_gallery_user"))p.addTag("mzc_gallery_user");
    if(initial&&p.hasTag(feedbackTag))p.removeTag(feedbackTag);
    supplyGuide(p);
    if(initial&&!prop(p,"checkedIn",false)){
        if(!await go(p,HALLS[0][4],false))return;
        put(p,"checkedIn",true);
        tell(p,"§f圣诞快乐！点两侧的「自由建造」牌，或用指南针点方块打开导览。");
    }else wander(p);
    if(initial&&!prop(p,"atlasDevice","")){
        // Let the loading screen clear. A cancelled or busy form is retried
        // only when the visitor next opens the compass.
        system.runTimeout(()=>{
            if(p.isValid&&!pending.has(p.id)&&!prop(p,"atlasDevice",""))invoke(p,deviceMenu);
        },35);
    }
}

function caption(p){
    if(p.dimension.id!==TOWN||!prop(p,"hints",true))return;
    const b=p.getBlockFromViewDirection({maxDistance:6,includePassableBlocks:true})?.block;
    // A late animation result also owns the bar if the visitor turned away.
    if(showingFeedback(p,b)||!b||system.currentTick-(pending.get(p.id)??-100)<45)return;
    const id=identify(b);
    if(!id)return;
    const r=CATALOG[id-1];
    const held=p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex)?.typeId;
    const wand=held==="mzc:rotator"||held==="mzc:wall_rotator";
    if(wand&&!wide.has(r[0]))return;
    // Don't cover the screen with labels for the building fabric. The
    // numbered wall, fence and glass displays themselves still show a label.
    if(id>=1009&&!r[16]&&here(p)<8&&key(b.location)!==r.slice(7,10).join("/"))return;
    const target=key(b.location)+"/"+held, prev=pointed.get(p.id);
    if(prev&&prev[0]===target&&system.currentTick-prev[1]<54)return;
    pointed.set(p.id,[target,system.currentTick]);
    const hint=wand?"横向占多格，请按所需方向重新放置":r[16];
    tip(p,"§f"+r[1]+"   §7#"+id+(hint?"   §e"+hint:""));
}

system.runInterval(()=>{
    for(const p of world.getAllPlayers()){
        if(!p.isValid||!p.hasTag("mzc_gallery_user"))continue;
        try{wander(p);caption(p);}catch{}
        try{snow(p);}catch{} // The snow globe's interior effect is player-local.
    }
},8);
system.runInterval(service,100);
