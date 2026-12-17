// node --experimental-vm-modules work/atrium/keepsakecheck.mjs
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
const read=file=>fs.readFileSync(new URL("../../packs/BP/scripts/"+file+".js",import.meta.url),"utf8");
const hooks={},sub=k=>({subscribe:f=>hooks[k]=f});
const queue=[],sounds=[],dots=[];
const world={beforeEvents:{playerInteractWithBlock:sub("tap")},afterEvents:{playerLeave:sub("leave")}};
const system={currentTick:0,beforeEvents:{startup:sub("init")},
    run(f){this.runTimeout(f,1);},
    runTimeout(f,n){queue.push([system.currentTick+n,f]);queue.sort((a,b)=>a[0]-b[0]);}};
function wait(n){
    while(n--){
        system.currentTick++;
        while(queue[0]?.[0]===system.currentTick)queue.shift()[1]();
    }
}
class MolangVariableMap{
    setFloat(k,v){
        if(k==="variable.radius")assert.ok(v>0&&v<=1);
        else assert.ok(["variable.col","variable.row"].includes(k)&&Number.isInteger(v)&&v>=0&&v<=3);
        this[k]=v;
    }
}
const context=vm.createContext({}),api={world,system,MolangVariableMap};
const script=new vm.SourceTextModule(read("keepsake")+"\nexport {floor,blueprint};",{context});
await script.link(name=>name==="./feedback.js"?new vm.SourceTextModule(read("feedback"),{context}):
    new vm.SyntheticModule(Object.keys(api),function(){for(const [k,v] of Object.entries(api))this.setExport(k,v);},{context}));
await script.evaluate();
const {floor,blueprint}=script.namespace;
let fallback;
hooks.init({blockComponentRegistry:{registerCustomComponent(id,handler){
    assert.equal(id,"mzc:keepsake");
    fallback=handler.onPlayerInteract;
}}});
let loaded=true;
const dimension={id:"overworld",isChunkLoaded:()=>loaded,getBlock:()=>block,
    playSound:(id,c,opts)=>sounds.push(id),spawnParticle:(id,pos,vars)=>{
        assert.equal(id,"mzc:keepsake");
        for(const v of Object.values(pos))assert.ok(Number.isFinite(v));
        dots.push([vars["variable.row"]*4+vars["variable.col"],pos.x,pos.y,pos.z,vars["variable.radius"]]);
    }};
const block={dimension,x:0,y:1,z:0,location:{x:0,y:1,z:0},center:()=>({x:.5,y:1.5,z:.5})};
const bag=[null,{typeId:"mzc:rotator",amount:1},{typeId:"mzc:wall_rotator",amount:1},
    {typeId:"mzc:chest_1",amount:64},{typeId:"mzc:chest_1",amount:5},{typeId:"mzc:chest_2",amount:2},
    {typeId:"minecraft:diamond",amount:64}];
const inventory=JSON.stringify(bag);
function visitor(id){
    const saved=new Map(),bars=[];
    return {id,dimension,isValid:true,inputInfo:{},location:{x:.5,y:1,z:2.5},bars,selectedSlotIndex:0,
        getComponent:()=>({container:{size:36,getItem:i=>bag[i]}}),getGameMode:()=>"creative",
        getHeadLocation(){return this.location;},getViewDirection(){return this.ray;},
        getDynamicProperty:key=>saved.get(key),setDynamicProperty:(k,v)=>saved.set(k,v),
        onScreenDisplay:{setActionBar:text=>bars.push(text)}};
}
const p=visitor("a"),q=visitor("b");
function click(id,sneak=false,who=p){
    const before=sounds.length;
    block.typeId="mzc:chest_"+id;
    who.isSneaking=sneak;
    dots.length=0;
    const ev={player:who,block,faceLocation:who.hit};
    hooks.tap(ev);
    assert.ok(ev.cancel);
    fallback({player:who,block,faceLocation:who.hit});
    hooks.tap({player:who,block,isFirstEvent:false});
    wait(4);
    who.isSneaking=false;
    assert.equal(sounds.length,before+1);
    return who.bars.at(-1);
}
for(let i=1;i<30;i++)for(let j=1;j<30;j++){
    const border=i<2||j<2?i*j:2*i+2*j-4;
    const msg=floor([-5,5],[i-6,6-j]);
    assert.ok(msg.includes("铺满 "+i*j+" 块")&&msg.includes("外圈 "+border+" 块"));
}
assert.match(click(1),/走到对角/);
p.location={x:-4.1,y:6,z:-.1};
wait(6);
assert.match(p.bars.at(-1),/6×4/);
p.isSneaking=true;
wait(6);
assert.match(p.bars.at(-1),/已量好.*铺满 24 块.*外圈 16 块/);
assert.match(click(1,true),/铺满 24 块/);
assert.match(click(1,true,q),/开始量/);
p.location={x:.5,y:1,z:2.5};
click(1);
loaded=false;wait(10);loaded=true;
assert.match(click(1),/走到对角/);
hooks.leave({playerId:p.id});
const n=p.bars.length;
wait(60);
assert.equal(p.bars.length,n);
for(let r=2;r<=7;r++){
    const {edge,area}=blueprint(r),d=r*2+1;
    assert.equal(new Set(edge.map(String)).size,edge.length);
    let count=0;
    for(let z=-r;z<=r;z++)for(let x=-r;x<=r;x++){
        const inside=(u,v)=>Math.round(Math.hypot(u,v))<=r;
        if(!inside(x,z))continue;
        count++;
        const exposed=[[1,0],[-1,0],[0,1],[0,-1]].some(([a,b])=>!inside(x+a,z+b));
        assert.equal(edge.some(([a,b])=>a===x&&b===z),exposed);
    }
    assert.equal(count,area);
    assert.match(click(2),new RegExp("直径 "+d+" 格.*圆环 "+edge.length+" 块.*实心 "+area+" 块"));
    assert.deepEqual(dots,[[8+r-2,.5,1+1.32,.5,.59]]);
}
assert.match(click(2,true),/直径 13 格/);
assert.equal(dots[0][0],12);
assert.match(click("2a"),/已用 6\/36 格 · 空 30 格/);
assert.match(click("2a",true),/2 种 · 共 71 件 · 占 3 格/);
assert.equal(JSON.stringify(bag),inventory);
const seen=new Set();
for(let i=0;i<8;i++){
    seen.add(click(4).split(" ")[0]);
    assert.deepEqual(dots,[[i,.5,1+1.26,.5,.51]]);
}
assert.equal(seen.size,8);
assert.match(click(4),/海盐小屋/);
assert.equal(dots[0][0],0);
assert.match(click(4,true),/青瓦庭院/);
assert.equal(dots[0][0],7);
wait(64);
assert.equal(dots.length,15);
assert.ok(dots.every(([tile])=>tile===7));
click(4);
click(4,false,q);
wait(8);
assert.deepEqual(dots.map(([tile])=>tile),[0,0,0]);
loaded=false;
wait(12);
loaded=true;
assert.equal(dots.length,3);
click(2);
block.typeId="minecraft:air";
wait(8);
assert.equal(dots.length,1);
for(let j=0;j<16;j++)for(const touch of [true,false])for(const side of [1,-1]){
    const a=j*Math.PI/8,s=Math.sin(a),c=Math.cos(a);
    p.location={x:.5+s*2,y:1.5,z:.5+c*2};
    p.hit={x:.5+c*side*.2,z:.5-s*side*.2};
    p.ray={x:-s*2+c*side*(touch?-.2:.2),z:-c*2-s*side*(touch?-.2:.2)};
    p.inputInfo.lastInputModeUsed=touch?"Touch":"KeyboardAndMouse";
    click(3);
    assert.equal(p.getDynamicProperty("mzc:pocket_tally"),side===1?1:0);
}
p.ray={x:0,z:0};
p.inputInfo.lastInputModeUsed="Mouse";
click(3);
assert.equal(q.getDynamicProperty("mzc:pocket_tally"),undefined);
assert.match(click(3,true),/§f0 /);
const total=sounds.length;
hooks.tap({block,player:p,itemStack:{typeId:"mzc:rotator"}});
wait(4);
hooks.tap({block,player:p});
block.typeId="minecraft:air";
wait(4);
assert.equal(sounds.length,total);
console.log("Pocket tools: 841 rectangles, 6 circle plans, pack audit, 64 tally taps and 8 palettes OK");
