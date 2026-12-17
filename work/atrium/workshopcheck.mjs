// node --experimental-vm-modules work/atrium/workshopcheck.mjs
// Drive the real interaction events with a deterministic clock and rays aimed at RP meshes.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const read=name=>fs.readFileSync(new URL("../../packs/"+name,import.meta.url),"utf8");
const laptop="book_and_quill_4", scale="light_weighted_pressure_plate_0";
const show="mzc:show", turn="mzc:turn", face="minecraft:cardinal_direction";
const hooks={}, subscribe=name=>({subscribe(fn){hooks[name]=fn;}});
const jobs=new Map(), sounds=[], particles=[];
const world={beforeEvents:{playerInteractWithBlock:subscribe("tap")},afterEvents:{playerLeave:subscribe("leave")}};
const system={
    currentTick:0, beforeEvents:{startup:subscribe("start")}, run:fn=>system.runTimeout(fn,1),
    runTimeout(fn,n){
        const t=system.currentTick+n;
        if(!jobs.has(t))jobs.set(t,[]);
        jobs.get(t).push(fn);
    }
};
function advance(n){
    while(n--){
        const t=++system.currentTick;
        for(const job of jobs.get(t)??[])job();
        jobs.delete(t);
    }
}
// Always include all three keys in the first round. Read the actual flashes to play back.
let seed=0;
const math=Object.create(Math);
math.random=()=>[.03,.03,.97,.81,.27][seed++%5];
const context=vm.createContext({Math:math});
const app=new vm.SourceTextModule(read("BP/scripts/workshop.js"),{context});
await app.link(name=>{
    if(name==="./feedback.js")return new vm.SourceTextModule(read("BP/scripts/feedback.js"),{context});
    assert.equal(name,"@minecraft/server");
    return new vm.SyntheticModule(["system","world"],function(){
        this.setExport("world",world);this.setExport("system",system);
    },{context});
});
await app.evaluate();
const components={};
hooks.start({blockComponentRegistry:{registerCustomComponent(k,v){components[k]=v;}}});

const blocks=new Map();
const dimension={id:"minecraft:overworld",getBlock:p=>blocks.get(p.x),
    playSound:id=>sounds.push(id),spawnParticle:id=>particles.push(id)};
function player(id){
    const messages=[];
    return {id,dimension,isValid:true,getGameMode:()=>"survival",messages,
        onScreenDisplay:{setActionBar:text=>messages.push(text)},
        getHeadLocation(){return this.eye;},getViewDirection(){return this.ray;}};
}
const one=player("one"),two=player("two");
function permutation(states){
    return {getState:k=>states[k],withState:(k,v)=>permutation({...states,[k]:v})};
}
const resources={};
for(const key of [laptop,scale]){
    const bp=JSON.parse(read("BP/blocks/"+key+".json"))["minecraft:block"];
    const rp=JSON.parse(read("RP/models/blocks/mzc/show_"+key+".geo.json"))["minecraft:geometry"];
    resources[key]={bp,rp};
}
function stand(key,axis,step,x){
    const {bp,rp}=resources[key], pos={x,y:64,z:-7};
    const pick=condition=>bp.permutations.find(p=>p.condition===condition)?.components;
    const spin=pick("q.block_state('"+face+"') == '"+axis+"'")?.["minecraft:transformation"].rotation[1]??0;
    const box=(pick("q.block_state('"+turn+"') == "+step)??bp.components)["minecraft:selection_box"];
    const shape=i=>{
        const name=pick("q.block_state('"+show+"') == "+i+" && q.block_state('"+turn+"') == "+step)["minecraft:geometry"];
        return rp.find(g=>g.description.identifier===name).bones;
    };
    const yaw=((shape(1)[0].rotation?.[1]??0)-spin)*Math.PI/180;
    const b={...pos,location:pos,dimension,key,shape,yaw,typeId:"mzc:"+key,
        permutation:permutation({[face]:axis,[turn]:step,[show]:0}),
        setPermutation(p){this.permutation=p;},center(){return {x:x+.5,y:64.5,z:-6.5};},
        pose(){return this.permutation.getState(show);},
        half:(Math.abs(spin)===90?[box.size[2],box.size[0]]:[box.size[0],box.size[2]]).map(n=>n/32)};
    assert.ok(bp.components["mzc:tabletop"]);
    blocks.set(x,b);
    components["mzc:tabletop"].onPlace({block:b});
    return b;
}

// +X in model space is left. Compute the centre of each illuminated key on the
// tilted panel from its cube and pivot, independently of the script's hit calculation.
function target(b,i){
    const cubes=b.shape(i).at(-1).cubes;
    const key=b.key===scale?cubes[i===1?5:8]:cubes.find(c=>c.size[0]===3&&c.uv.south.uv[0]===11.125);
    const [x,y,z]=key.origin.map((v,j)=>v+key.size[j]/2);
    if(b.key===scale)return [-x/16,y/16,z/16];
    const [,py,pz]=key.pivot,a=-key.rotation[0]*Math.PI/180;
    const c=Math.cos(a),s=Math.sin(a);
    return [-x,py+c*(y-py)-s*(z-pz),pz+s*(y-py)+c*(z-pz)].map(n=>n/16);
}
function tap(b,n=2,p=one,sneak=false){
    const c=Math.cos(b.yaw),s=Math.sin(b.yaw);
    const rotate=([x,y,z])=>[x*c-z*s,y,x*s+z*c];
    const eye=rotate([b.key===scale?0:.8,.62,2.4]);
    const aim=rotate(target(b,n));
    const v=aim.map((a,i)=>a-eye[i]), len=Math.hypot(...v);
    p.eye={x:b.x+.5+eye[0],y:b.y+eye[1],z:b.z+.5+eye[2]};
    p.location={...p.eye,y:p.eye.y-1.62};
    p.ray={x:v[0]/len,y:v[1]/len,z:v[2]/len};
    // The event reports the first hit on the selection box, well in front of the screen.
    const entry=(i,r)=>Math.abs(eye[i])<=r?0:(Math.sign(eye[i])*r-eye[i])/v[i];
    const t=Math.max(entry(0,b.half[0]),entry(2,b.half[1]));
    assert(t>0&&t<=1);
    const hit={x:.5+eye[0]+t*v[0],y:eye[1]+t*v[1],z:.5+eye[2]+t*v[2]};
    p.isSneaking=sneak;
    const e={block:b,player:p,faceLocation:hit,isFirstEvent:true,cancel:false};
    hooks.tap(e);
    assert(e.cancel);
    advance(1);
}
function listen(b,length){
    const order=[];
    for(let i=0;i<length;i++){
        const note=b.pose();
        assert([1,2,3].includes(note)&&note!==order.at(-1));
        order.push(note);
        advance(7);assert.equal(b.pose(),0);
        advance(4);
    }
    assert.match(one.messages.at(-1),/轮到你/);
    return order;
}
const angles=new Set();
for(const axis of ["north","east","south","west"])for(let step=0;step<4;step++){
    const b=stand(laptop,axis,step,-3);
    angles.add(Math.round(b.yaw*8/Math.PI));
    seed=0;tap(b);
    let last=[];
    for(const length of [3,4,5]){
        const order=listen(b,length);
        assert.deepEqual(order.slice(0,last.length),last);
        assert.equal(new Set(order).size,3);
        last=order;
        for(const note of order){
            tap(b,note);
            assert.equal(b.pose(),note,axis+" / "+step+" key "+note);
            advance(4);
        }
        if(length<5)advance(12);
    }
    assert.match(one.messages.at(-1),/三轮全对/);
    advance(24);
    assert.equal(b.pose(),0);
    const balance=stand(scale,axis,step,3);
    for(const side of [1,3]){
        tap(balance,side);
        assert.equal(balance.pose(),side);
        advance(2);
        const pans=balance.shape(balance.pose()).at(-1).cubes;
        assert.equal(pans[5].origin[1]<pans[8].origin[1],side===1,"wrong pan lowered");
        advance(17);assert.equal(balance.pose(),0);
    }
}
assert.equal(angles.size,16);
assert.equal(particles.filter(id=>id==="mzc:gift_ribbons").length,16);

const b=stand(laptop,"north",1,-3);
tap(b);const first=listen(b,3)[0];
tap(b,first,two,true);
assert.match(two.messages.at(-1),/有人/);
tap(b,first%3+1);
assert.match(one.messages.at(-1),/再试/);
assert.equal(sounds.at(-1),"note.bass");
tap(b);tap(b,2,one,true);
assert.match(one.messages.at(-1),/已退出/);assert.equal(b.pose(),0);
tap(b,2,two);advance(33);
assert.match(two.messages.at(-1),/轮到你/);
hooks.leave({playerId:two.id});
tap(b);listen(b,3);
advance(300);tap(b,2,two);
assert.match(two.messages.at(-1),/记住/);
// Leave mid-phrase. Neither stale frames nor an abandoned game should hold the next visitor.
hooks.leave({playerId:two.id});
components["mzc:show_reset"].onTick({block:b});
assert.equal(b.pose(),0);
tap(b);listen(b,3);
components["mzc:tabletop"].onBreak({block:b});
const replacement=stand(laptop,"south",2,-3);
tap(replacement,2,two);advance(33);
assert.match(two.messages.at(-1),/轮到你/);
console.log("Workshop: 16 angles, 192 correct keys, 32 pan tilts, loss, exit, ownership, timeout and replacement OK");
