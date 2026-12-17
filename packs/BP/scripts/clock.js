import {system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";

// The actual angle is encoded in two native block states so the hands survive
// unloading, multiplayer and rotation. Only paused clocks store a marker.
const hourKey="mzc:clock_hour", minuteKey="mzc:clock_minute";
const dialCount=12, timeKey=(b)=>"mzc:freeze:"+b.dimension.id+":"+b.x+","+b.y+","+b.z;
const heldTool=new Set(["minecraft:compass","minecraft:paper","minecraft:feather"]);
const locks=new Set();
function clockReading(ticks) {
    // 0 ticks is 06:00. Preserve a 12-hour dial and step every 5 game minutes.
    return Math.floor((((ticks+6000)%12000+12000)%12000)*dialCount/1000);
}
function show(b,reading){
    const h=Math.floor(reading/dialCount),m=reading%dialCount,p=b.permutation;
    if(p.getState(hourKey)===h && p.getState(minuteKey)===m)return;
    b.setPermutation(p.withState(hourKey,h).withState(minuteKey,m));
}
function reset(b) {
    const k=timeKey(b);
    if(world.getDynamicProperty(k)!==undefined)world.setDynamicProperty(k,undefined);
}
function synchronize(b) {
    if(!b?.isValid||b.permutation.getState(hourKey)===undefined)return;
    if(world.getDynamicProperty(timeKey(b))===undefined)show(b,clockReading(world.getTimeOfDay()));
}
function toggle(b,player,step=0){
    const k=timeKey(b),paused=world.getDynamicProperty(k)!==undefined;
    const p=b.permutation;
    const pose=p.getState(hourKey)*dialCount+p.getState(minuteKey);
    const hold=!paused||step!==0;
    const reading=hold?(pose+step)%(12*dialCount):clockReading(world.getTimeOfDay());
    // Pressing pause keeps the very pose that was visible on the wall.
    show(b,reading);
    world.setDynamicProperty(k,hold?reading:undefined);
    const hh=String(Math.floor(reading/dialCount)||12).padStart(2,"0");
    const mm=String(reading%dialCount*5).padStart(2,"0");
    try{b.dimension.playSound("random.click",b.center(),{pitch:hold?.86:1.28,volume:.5});}catch{}
    try{feedback(player,(hold?"§6已暂停  ":"§a自动走时  ")+"§f"+hh+":"+mm+(hold?"   §7· 再按恢复":""));}catch{}
}
system.beforeEvents.startup.subscribe(({blockComponentRegistry:registry})=>{
    registry.registerCustomComponent("mzc:clock",{
        onPlace({block,previousBlock}){
            if(previousBlock?.type?.id===block.typeId)return;
            reset(block);synchronize(block);
        },
        onTick({block}){synchronize(block);},
        onBreak({block,brokenBlockPermutation}){
            if(block.typeId===brokenBlockPermutation?.type?.id)return;
            reset(block);
        }
    });
});
world.beforeEvents.playerInteractWithBlock.subscribe(e=>{
    const b=e.block;
    if(e.cancel||!b.typeId.startsWith("mzc:clock_")||b.permutation.getState(hourKey)===undefined)return;
    const player=e.player, held=e.itemStack?.typeId;
    if(held==="mzc:rotator"||heldTool.has(held)&&player.hasTag("mzc_gallery_user"))return;
    // Sneaking with a building item still places on the block.
    if(player.isSneaking&&held&&held!=="minecraft:clock")return;
    const pos=b.location,dim=b.dimension,type=b.typeId,id=player.id;
    const step=player.isSneaking?(held==="minecraft:clock"?dialCount:1):0;
    e.cancel=true;
    if(e.isFirstEvent===false||locks.has(id))return;
    locks.add(id);system.runTimeout(()=>locks.delete(id),3);
    system.run(()=>{
        try{
            if(!player.isValid || player.dimension.id!==dim.id ||
               !["creative","survival"].includes(String(player.getGameMode()).toLowerCase()))return;
            const current=dim.getBlock(pos),a=player.location;
            if(!current||current.typeId!==type||
                (a.x-pos.x-.5)**2+(a.y-pos.y-.5)**2+(a.z-pos.z-.5)**2>64)return;
            toggle(current,player,step);
        }catch{try{feedback(player,"§e请重新点击时钟。");}catch{}}
    });
});
