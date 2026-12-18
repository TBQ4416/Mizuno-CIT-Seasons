import {MolangVariableMap} from "@minecraft/server";
import {GLOBE_TOP} from "./data.js";
import {inHall, onStage, enterHall, leaveHall} from "./show.js";

export function district(x,z,y=64){
    if(inHall({x,y,z}))return 2;
    if(x>=149&&x<188&&z>=-187&&z< -148&&y>=61&&y<83)return CODA;
    if(x>=288&&x<480&&z>=-224&&z<106)return 9;
    if(x>=-184&&x< -123&&Math.abs(z-.5)<=26)return 8;
    // The perimeter viewpoints share the southern station's music.
    if(Math.abs(x-.5)>128.5||Math.abs(z-.5)>128.5)return 6;
    return [[1,2,3],[8,0,4],[7,6,5]][z< -48?0:z>=49?2:1][x< -48?0:x>=49?2:1];
}

// Both building plots share a soundtrack and a return point, but have separate signs.
function heading(p,n){
    if(n!==9)return HALLS[n];
    return p.location.z< -96
        ? ["东岭雪原","§b","128 × 96 格雪地 · 木工棚 · 返回展馆"]
        : ["筑梦庭院",HALLS[9][1],"128 × 128 格草坪 · 试装木亭 · 返回展馆"];
}

export async function snowfield(p){
    const dest=HALLS[9][5].find(t=>t[0]==="东岭雪原");
    if(await excursion(p,dest,"origin","space"))
        tell(p,"北侧 128 × 96 格雪地可自由建造，木工棚在西侧。潜行用指南针回到参观处。");
}

const guards=new Map();
export function protectedCell({x,y,z}){
    if(onStage({x,y,z})||district(x,z,y)===CODA||dialCell({x,y,z}))return true;
    // The studio departure point and the three noticeboards must survive.
    if(x>=380&&x<=388&&z>=77&&z<=78&&y>=63&&y<=67)return true;
    if(x===384&&(z===67||z===-108)&&y===63)return true;
    if(x< -224||x>=224||z< -224||z>=224||y<61||y>132)return false;
    if(!guards.has(x))guards.set(x,COLUMNS[x+224].split("|"));
    const code=guards.get(x)[z+224];
    for(let i=0;i<code.length;i+=2)
        if(code.charCodeAt(i)-1024<=y&&y<code.charCodeAt(i+1)-1024)return true;
    return false;
}

function snowLanding(d,x,y,z){
    // Freshly loaded ice plains may already have several layers of snow.
    // Land on the surface without shifting sideways or clipping a low roof.
    const feet=d.getBlock({x:Math.floor(x),y:Math.floor(y),z:Math.floor(z)});
    if(!feet?.above()?.isAir)return null;
    if(feet.isAir)return {x,y,z};
    if(feet.typeId!=="minecraft:snow_layer")return null;
    const h=feet.permutation.getState("height");
    if(h>0&&!feet.above(2)?.isAir)return null;
    const surface=Math.floor(y)+(h>0?(h+1)/8:0);
    return {x,y:Math.max(y,surface),z};
}

function clearAt(d,x,y,z){return snowLanding(d,x,y,z)!==null;}

function globeSnow(x,y,z){
    // Outdoor snow now comes from the biome. Keep a little stage snow
    // inside the sealed globe, above the village roofs and below the glass.
    const u=Math.floor(x), w=Math.floor(z);
    const r2=(u+158)**2+w*w;
    return r2+(y-83)**2 < 22**2 && GLOBE_TOP[(u+182)*49+w+24] <= Math.floor(y);
}

export function snow(p){
    if(!prop(p,"snow",true)||p.dimension.id!==TOWN)return;
    const {x,y,z}=p.location;
    if(y<62||y>92||!globeSnow(x,y,z))return;
    const v=p.getViewDirection(), angle=Math.atan2(v.z,v.x);
    for(let i=0;i<2;i++){
        const theta=angle+(Math.random()-.5)*1.7;
        const distance=3+Math.random()*5;
        const u=x+distance*Math.cos(theta), w=z+distance*Math.sin(theta);
        const h=y+1.65+Math.random()*2.8;
        if(!globeSnow(u,y,w)||!globeSnow(u,h,w))continue;
        const vars=new MolangVariableMap();
        vars.setFloat("variable.vx",.09+Math.random()*.12);
        vars.setFloat("variable.vz",.08-Math.random()*.16);
        p.spawnParticle("mzc:winter_snow",{x:u,y:h,z:w},vars);
    }
}
