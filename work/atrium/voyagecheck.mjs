// node --experimental-vm-modules work/atrium/voyagecheck.mjs
// Drive the actual block callbacks. Follow the particles to learn the winning
// lane and hit the chest itself, not the floating shells above its selection box.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const read=path=>fs.readFileSync(new URL("../../packs/"+path,import.meta.url),"utf8");
const hooks={},subscribe=name=>({subscribe(fn){hooks[name]=fn;}});
const jobs=new Map(),sounds=[],particles=[];
const system={
    currentTick:0,beforeEvents:{startup:subscribe("startup")},
    run:fn=>system.runTimeout(fn,1),
    runTimeout(fn,n){
        const t=system.currentTick+n;
        if(!jobs.has(t))jobs.set(t,[]);
        jobs.get(t).push(fn);
    }
};
function advance(n){
    while(n--){
        const t=++system.currentTick;
        for(const fn of jobs.get(t)??[])fn();
        jobs.delete(t);
    }
}
const world={beforeEvents:{playerInteractWithBlock:subscribe("tap")},afterEvents:{playerLeave:subscribe("leave")}};
class MolangVariableMap {
    setFloat(k,v){assert.ok(Number.isFinite(v)); this[k]=v;}
}
let draws=[];
const math=Object.create(Math);
math.random=()=>draws.shift()??.15;
const context=vm.createContext({Math:math});
const app=new vm.SourceTextModule(read("BP/scripts/voyage.js"),{context});
await app.link(name=>{
    if(name==="./feedback.js")return new vm.SourceTextModule(read("BP/scripts/feedback.js"),{context});
    assert.equal(name,"@minecraft/server");
    const api={system,world,MolangVariableMap};
    return new vm.SyntheticModule(Object.keys(api),function(){
        for(const [k,v] of Object.entries(api))this.setExport(k,v);
    },{context});
});
await app.evaluate();
const components={};
hooks.startup({blockComponentRegistry:{registerCustomComponent(k,v){components[k]=v;}}});
const voyage=components["mzc:voyage"];
const blocks=new Map();
const dimension={id:"minecraft:overworld",getBlock:p=>blocks.get(p.x),isChunkLoaded:()=>true,
    playSound:id=>sounds.push(id),
    spawnParticle(id,pos,vars){particles.push({id,pos,vars,t:system.currentTick});}};
function player(id){
    const messages=[];
    return {id,dimension,messages,isValid:true,inputInfo:{},getGameMode:()=>"creative",
        getComponent(){},onScreenDisplay:{setActionBar:text=>messages.push(text)},
        getHeadLocation(){return this.eye;},getViewDirection(){return this.ray;}};
}
const one=player("one"),two=player("two");
const last=p=>p.messages.at(-1);
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-6,a+" != "+b);
function stand(key="chest_10",axis="north",step=0,x=-4){
    const bp=JSON.parse(read("BP/blocks/"+key+".json"))["minecraft:block"];
    assert.ok(bp.components["mzc:voyage"]);
    const pick=expr=>bp.permutations.find(v=>v.condition===expr)?.components;
    const spin=pick("q.block_state('minecraft:cardinal_direction') == '"+axis+"'")?.["minecraft:transformation"].rotation[1]??0;
    const part=pick("q.block_state('mzc:turn') == "+step)??bp.components;
    const box=part["minecraft:selection_box"];
    const mesh=part["minecraft:geometry"].split(".").at(-1);
    const bones=JSON.parse(read("RP/models/blocks/mzc/"+mesh+".geo.json"))["minecraft:geometry"][0].bones;
    const yaw=((bones[0].rotation?.[1]??0)-spin)*Math.PI/180;
    const location={x,y:64,z:-7}, center=()=>({x:x+.5,y:64.5,z:-6.5});
    const b={...location,location,dimension,center,typeId:"mzc:"+key,box,spin,yaw,
        sn:Math.sin(yaw),cs:Math.cos(yaw)};
    blocks.set(x,b);
    voyage.onPlace({block:b});
    return b;
}
function tap(b,lane=1,p=one,touch=false,sneak=false){
    const {sn,cs}=b, width=(lane-1)*.35;
    const eye={x:-sn*2.7,z:cs*2.7}, vx=cs*width-eye.x,vz=sn*width-eye.z;
    // Clip the horizontal ray to the Bedrock box in its cardinal frame.
    const a=b.spin*Math.PI/180, c=Math.cos(a),s=Math.sin(a);
    const slab=(i,o,v)=>{
        const min=b.box.origin[i]/16,max=min+b.box.size[i]/16;
        return Math.abs(v)<1e-8?0:((v>0?min:max)-o)/v;
    };
    const t=Math.max(slab(0,eye.x*c-eye.z*s,vx*c-vz*s),slab(2,eye.x*s+eye.z*c,vx*s+vz*c));
    assert.ok(t>0&&t<1);
    const y=Math.min(.62,b.box.size[1]/32);
    const faceLocation={x:.5+eye.x+vx*t,y,z:.5+eye.z+vz*t};
    p.eye={x:b.x+.5+eye.x,y:b.y+y,z:b.z+.5+eye.z};
    p.location={...p.eye,y:p.eye.y-1.62};
    p.inputInfo.lastInputModeUsed=touch?"Touch":"KeyboardAndMouse";
    const len=Math.hypot(vx,vz);
    // A touchscreen tap can be off the crosshair. Keep its camera aimed centrally.
    p.ray=touch?{x:sn,y:0,z:-cs}:{x:vx/len,y:0,z:vz/len};
    p.isSneaking=sneak;
    const e={block:b,player:p,faceLocation,isFirstEvent:true};
    if(touch)voyage.onPlayerInteract(e);
    else {hooks.tap(e);assert.ok(e.cancel);voyage.onPlayerInteract(e);}
    p.isSneaking=false;
    advance(1);
}
const lanes=["左","中","右"];
const angles=new Set();
let games=0;
for(const axis of ["north","east","south","west"])for(let step=0;step<4;step++){
    const b=stand("chest_10",axis,step);
    angles.add(Math.round(b.yaw*8/Math.PI));
    const x=p=>b.cs*(p.x-b.center().x)+b.sn*(p.z-b.center().z);
    for(let start=0;start<3;start++)for(let order=0;order<2;order++)
    for(const touch of [false,true])for(const win of [true,false]){
        advance(2);
        particles.length=0;
        draws=[(start+.5)/3,(order+.5)/2];
        tap(b,1,one,touch);
        const gem=particles.find(q=>q.id==="mzc:voyage_gem");
        near(x(gem.pos),(start-1)*.335);
        assert.ok(last(one).includes("「"+lanes[start]+"」"));
        let winner=start;
        for(const [i,pair] of [order,1-order].entries()){
            advance(i===0?26:20);
            const moving=particles.filter(q=>q.t===system.currentTick&&q.id==="mzc:voyage_shell");
            assert.equal(moving.length,3);
            const swap=lane=>lane===pair?pair+1:lane===pair+1?pair:lane;
            for(const {pos,vars} of moving){
                const lane=Math.round(x(pos)/.335)+1,life=vars["variable.life"];
                const landing={x:pos.x+life*vars["variable.vx"],z:pos.z+life*vars["variable.vz"]};
                near(x(landing),(swap(lane)-1)*.335);
                near(vars["variable.vy"]*life+vars["variable.ay"]*life**2/2,0);
            }
            winner=swap(winner);
        }
        advance(16);
        assert.match(last(one),/宝石在哪/);
        const guess=win?winner:(winner+1)%3;
        tap(b,guess,one,touch);
        if(win)assert.match(last(one),/猜中了/);
        else assert.ok(last(one).includes("你猜了"+lanes[guess]));
        assert.equal(sounds.at(-1),win?"note.chime":"note.bass");
        assert.equal(particles.filter(q=>q.id==="mzc:gift_ribbons").length,+win);
        near(x(particles.filter(q=>q.id==="mzc:voyage_gem").at(-1).pos),(winner-1)*.335);
        games++;
    }
}
assert.equal(angles.size,16);
assert.equal(games,384);

// A second player cannot answer or cancel another player's game.
let b=stand();
advance(2);
tap(b);
advance(4);
tap(b,0,two,true,true);
assert.match(last(two),/有人/);
tap(b,0); // Too early.
assert.match(last(one),/蓝宝石在/);
advance(60);
assert.match(last(one),/宝石在哪/);
tap(b,1,two);
assert.match(last(two),/有人/);
tap(b,1,one,false,true);
assert.match(last(one),/已退出/);
advance(2);
tap(b,1,two);
advance(262);
assert.match(last(two),/合上了/);
tap(b,1,one);
hooks.leave({playerId:one.id});
tap(b,1,two);
assert.match(last(two),/蓝宝石在/);
voyage.onBreak({block:b});
b=stand();
advance(4);
tap(b);
assert.match(last(one),/蓝宝石在/);
blocks.set(b.x,{...b,typeId:"minecraft:air"});
const before=particles.length;
advance(280);
assert.equal(particles.length,before,"stale effects after replacement");
assert.equal(jobs.size,0);

// Independent page progress, including wraparound, reset on leave and both event paths.
const book=stand("book_1a");
for(const [p,n] of [[one,1],[one,2],[two,1],[one,3],[one,4],[one,1],[two,2]]){
    tap(book,1,p,n%2===0);
    assert.ok(last(p).includes("海岛手记 "+n+"/4"),last(p));
    advance(22);
}
hooks.leave({playerId:two.id});
tap(book,1,two);
assert.match(last(two),/海岛手记 1\/4/);
advance(22);
assert.equal(jobs.size,0);
console.log("Voyage: 16 angles, 384 shell rounds, PC and touch, ownership, timeout, exit, replacement and independent stories OK");
