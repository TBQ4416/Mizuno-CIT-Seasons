// Test both drawers against the client geometry with a normal and oblique
// viewing ray. In touch mode only the entry point on the BP box is available.
import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";
const read=file=>fs.readFileSync(new URL("../../packs/"+file,import.meta.url),"utf8");
const doc=file=>JSON.parse(read(file));
const context=vm.createContext({});
let load;
const jobs=[];
const api={
    wallPose:b=>b.pose,
    world:{afterEvents:{entityLoad:{subscribe(f){load=f;}}}},
    system:{runTimeout(f,ticks){assert.equal(ticks,2); jobs.push(f);}}
};
function advance(n){
    for(let i=0;i<n;i+=2)for(const f of jobs.splice(0))f();
}
const mod=new vm.SourceTextModule(read("BP/scripts/drawer_view.js"),{context});
const imports=new vm.SyntheticModule(Object.keys(api),function(){
    for(const [k,v] of Object.entries(api))this.setExport(k,v);
},{context});
await mod.link(()=>imports);
await mod.evaluate();
const {drawerSlot,animateDrawer,clearDrawer}=mod.namespace;
const geos=doc("RP/models/entity/drawer_slide.geo.json")["minecraft:geometry"];
assert.equal(geos.length,6);
const sides=["north","east","south","west"];
let checks=0,animations=0,serial=0;
for(const [wood,suffix] of ["","a","b","c","d","e"].entries()){
    const key="painting_decor_51"+suffix;
    const bp=doc("BP/blocks/"+key+".json")["minecraft:block"];
    const src=doc("RP/models/blocks/mzc/"+key+".geo.json")["minecraft:geometry"][0].bones[0].cubes;
    const moving=geos[wood].bones.find(node=>node.name==="front").cubes;
    for(let i=0;i<2;i++){
        const face=moving[i].uv.south;
        assert.deepEqual(face.uv,[2+20*wood,2+20*i]);
        assert.deepEqual(face.uv_size,src[2*i].uv.south.uv_size);
        assert.ok(Math.abs(moving[i].origin[1]-src[2*i].origin[1])<.04);
    }
    assert(bp.components["mzc:drawer"]);
    const angled=bp.permutations.at(-1);
    assert.equal(angled.condition,"q.block_state('mzc:turn') > 0");
    let b,entity;
    const d={id:"overworld",getBlock:()=>b,isChunkLoaded:()=>true,
        spawnEntity(typeId,loc){
            assert.equal(typeId,"mzc:drawer_slide");
            assert.deepEqual({...loc},{x:b.x+.5,y:b.y,z:b.z+.5});
            assert(!entity?.isValid);
            return entity={typeId,id:"e"+serial++,isValid:true,props:{},
                setProperty(k,v){this.props[k]=v;},remove(){this.isValid=false;}};
        }};
    for(let yaw=0;yaw<16;yaw++)for(let roll=0;roll<16;roll++){
        const side=Math.floor((yaw+1)/4)%4;
        b={x:-18,y:59,z:113,pose:{turn:yaw%4,roll},dimension:d,typeId:"mzc:"+key,
            permutation:{getState:()=>sides[side]}};
        const {origin,size}=(!roll&&yaw%4===0?bp:angled).components["minecraft:selection_box"];
        const a=yaw*Math.PI/8,t=roll*Math.PI/8;
        function transform(x,y,z,theta=a){
            const h=x*Math.cos(t)+y*Math.sin(t), k=y*Math.cos(t)-x*Math.sin(t);
            return [h*Math.cos(theta)-z*Math.sin(theta),k,h*Math.sin(theta)+z*Math.cos(theta)];
        }
        for(const slot of [0,1]){
            const {origin:[,oy,oz],size:[,sy,sz]}=src[slot];
            const y=oy+sy/2-8;
            for(const [dx,dy,dz,slope,rise] of [[0,0,oz+sz,0,0],[-1,1.5,-6,0,0],
                [1,1.5,-6,.17,.29],[-1.5,-1,-7,-.12,-.1],[1,-.5,-7,.1,.17]]){
                const base=transform(dx,y+dy,dz,a-side*Math.PI/2);
                const direction=transform(slope,rise,1,a-side*Math.PI/2);
                base[1]+=8;
                let low=-Infinity,high=Infinity;
                for(let i=0;i<3;i++){
                    const left=origin[i]-base[i],right=left+size[i];
                    if(Math.abs(direction[i])<1e-7){
                        assert(left<1e-7&&right> -1e-7);
                        continue;
                    }
                    const l=left/direction[i],r=right/direction[i];
                    low=Math.max(low,Math.min(l,r));
                    high=Math.min(high,Math.max(l,r));
                }
                assert.ok(high>=low,[wood,yaw,roll,slot,dx,dy].join("/"));
                function point(distance){
                    const [x,y1,z]=transform(dx+slope*distance,y+dy+rise*distance,dz+distance);
                    return {x:.5+x/16,y:.5+y1/16,z:.5+z/16};
                }
                const eye=point(44),hit=point(high);
                const p={getHeadLocation:()=>({x:b.x+eye.x,y:b.y+eye.y,z:b.z+eye.z}),
                    getViewDirection:()=>({x:hit.x-eye.x,y:hit.y-eye.y,z:hit.z-eye.z})};
                assert.equal(drawerSlot(b,p),slot);
                p.inputInfo={lastInputModeUsed:"Touch"};
                p.getViewDirection=()=>{throw Error("used crosshair instead of touch");};
                assert.equal(drawerSlot(b,p,hit),slot);
                checks+=2;
            }
            animateDrawer(b,slot);
            assert.deepEqual(entity.props,{"mzc:pose":yaw,"mzc:roll":roll,"mzc:wood":wood,"mzc:slot":slot});
            advance(22);
            assert(entity.isValid);
            advance(2);
            assert(!entity.isValid);
            animations++;
        }
    }
    animateDrawer(b,0);
    animateDrawer(b,1);
    advance(6);
    assert(entity.isValid);
    clearDrawer(b);
    assert(!entity.isValid);
    animateDrawer(b,1);
    b.pose.roll=1;
    advance(2);
    assert(!entity.isValid);
    animateDrawer(b,0);
    b.typeId="minecraft:air";
    advance(2);
    assert(!entity.isValid&&!jobs.length);
    entity.isValid=true;
    load({entity});
    assert(!entity.isValid);
}
console.log("Drawers:",checks,"mouse and touch selections,",animations,"overlays, replacement, rotation and unload OK");
