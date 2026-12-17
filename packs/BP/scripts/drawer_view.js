import {system,world} from "@minecraft/server";
import {wallPose} from "./wall.js";

const actor="mzc:drawer_slide";
const woods=["","a","b","c","d","e"].map(s=>"mzc:painting_decor_51"+s);
const active=new Map();
const key=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
function angles(b){
    const {turn,roll}=wallPose(b);
    const side=["north","east","south","west"].indexOf(b.permutation.getState("minecraft:cardinal_direction"));
    return {pose:(side*4+[0,1,2,-1][turn]+16)%16,roll};
}

// The original panel is 1 texel deep and the projecting handle adds another.
// Test both solids, so a high or sideways view still selects the nearest face.
function intersection(origin,ray,low,high){
    let start=0,end=Infinity;
    for(let i=0;i<3;i++){
        if(Math.abs(ray[i])<1e-8){
            if(origin[i]<low[i]||origin[i]>high[i])return Infinity;
            continue;
        }
        const a=(low[i]-origin[i])/ray[i],b=(high[i]-origin[i])/ray[i];
        start=Math.max(start,Math.min(a,b));
        end=Math.min(end,Math.max(a,b));
        if(start>end)return Infinity;
    }
    return start;
}

export function drawerSlot(b,p,hit){
    const {pose,roll}=angles(b), angle=pose*Math.PI/8, tilt=roll*Math.PI/8;
    const c=Math.cos(angle),s=Math.sin(angle),u=Math.cos(tilt),v=Math.sin(tilt);
    function local(x,y,z){
        const right=c*x+s*z;
        return [u*right-v*y,v*right+u*y,c*z-s*x];
    }
    const eye=p.getHeadLocation();
    const x=eye.x-b.x-.5,y=eye.y-b.y-.5,z=eye.z-b.z-.5;
    const o=local(x*16,y*16,z*16);
    // A touch can be substantially offset from the player's crosshair.
    const dir=hit&&p.inputInfo?.lastInputModeUsed==="Touch"
        ? {x:hit.x-.5-x,y:hit.y-.5-y,z:hit.z-.5-z}:p.getViewDirection();
    const r=local(dir.x,dir.y,dir.z);
    function drawer(h){
        return Math.min(intersection(o,r,[-8,h-3,-8],[8,h+3,-7]),
                        intersection(o,r,[-2,h+1,-7],[2,h+2,-6]));
    }
    const top=drawer(4),bottom=drawer(-4);
    if(top!==bottom)return top<bottom?0:1;
    // The gap between the two faces goes to the closer drawer.
    const t=(-7-o[2])/r[2];
    if(t>0&&Number.isFinite(t)&&Math.abs(r[2])>1e-6)return o[1]+t*r[1]>=0?0:1;
    return !hit||local(hit.x-.5,hit.y-.5,hit.z-.5)[1]>=0?0:1;
}

function retire(id,e){
    if(active.get(id)===e)active.delete(id);
    try{if(e?.isValid)e.remove();}catch{} // An unloaded slide is retired on entityLoad.
}
export function clearDrawer(b){
    const id=key(b);
    retire(id,active.get(id));
}
export function animateDrawer(b,slot){
    const wood=woods.indexOf(b.typeId);
    if(wood<0||!(slot===0||slot===1))return;
    const id=key(b),d=b.dimension,loc=b.location,{pose,roll}=angles(b);
    clearDrawer(b);
    let e;
    // A cosmetic failure must never retry, undo or interrupt inventory writes.
    try{
        e=d.spawnEntity(actor,{x:b.x+.5,y:b.y,z:b.z+.5},{initialRotation:0});
        active.set(id,e);
        for(const [k,n] of Object.entries({pose,roll,slot,wood}))e.setProperty("mzc:"+k,n);
        let age=0;
        function step(){
            if(active.get(id)!==e)return;
            try{
                age+=2;
                if(age<24&&e.isValid&&d.isChunkLoaded(loc)){
                    const here=d.getBlock(loc);
                    if(here?.typeId===woods[wood]){
                        const a=angles(here);
                        if(a.pose===pose&&a.roll===roll){
                            system.runTimeout(step,2);
                            return;
                        }
                    }
                }
            }catch{} // Chunk was unloaded between the two queries.
            retire(id,e);
        }
        system.runTimeout(step,2);
    }catch{
        retire(id,e);
    }
}
world.afterEvents.entityLoad.subscribe(({entity:e})=>{
    if(e.isValid&&e.typeId===actor&&![...active.values()].some(current=>current.id===e.id))e.remove();
});
