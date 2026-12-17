// Exercise both routes into the actual empty-hand callback without a UI.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const read=file=>fs.readFileSync(new URL("../../packs/"+file,import.meta.url),"utf8");
const events={},hook=name=>({subscribe(fn){events[name]=fn;}});
const pending=[],audio=[];
const world={beforeEvents:{playerInteractWithBlock:hook("tap")},afterEvents:{playerLeave:hook("leave")}};
const system={beforeEvents:{startup:hook("startup")},currentTick:0,run:fn=>pending.push(fn)};
function advance(ticks=4){
    while(pending.length)pending.shift()();
    system.currentTick+=ticks;
}
const api={system,world},context=vm.createContext({});
const module=name=>new vm.SourceTextModule(read("BP/scripts/"+name+".js"),{context});
const app=module("story");
await app.link(name=>name==="./feedback.js"?module("feedback"):new vm.SyntheticModule(Object.keys(api),function(){
    for(const [k,v] of Object.entries(api))this.setExport(k,v);
},{context}));
await app.evaluate();
let story,block,loaded=true;
events.startup({blockComponentRegistry:{registerCustomComponent(id,c){
    assert.equal(id,"mzc:story");
    story=c;
}}});
const dimension={id:"minecraft:overworld",isChunkLoaded:()=>loaded,getBlock:()=>block,playSound:id=>audio.push(id)};
function player(id,keep=new Map()){
    const messages=[];
    return {id,dimension,isValid:true,messages,keep,inputInfo:{},getGameMode(){return this.mode??"creative";},
        getComponent(){return {container:{getItem:()=>this.item}};},
        getHeadLocation(){return this.eye;},getRotation(){return {y:180};},getViewDirection(){return this.ray;},
        onScreenDisplay:{setActionBar:txt=>messages.push(txt.replace(/§./g,""))},
        setDynamicProperty:(k,v)=>keep.set(k,v),getDynamicProperty:k=>keep.get(k)};
}
const titles=["猫邮局","第十三站","借雨铺","钟楼谜案","深夜面馆","空白地图","云鲸","雪山回声"];
const keys=[3,4,5,6].flatMap(i=>["book_"+i,"book_"+i+"a"]);
const dirs=["north","east","south","west"];
function place(k,pose,side=1){
    const doc=JSON.parse(read("BP/blocks/"+k+".json"))["minecraft:block"];
    assert.ok(doc.components["mzc:story"]);
    const step=pose%4,axis=dirs[(pose+1>>2)%4];
    const pick=condition=>doc.permutations.find(v=>v.condition===condition)?.components;
    const spin=pick("q.block_state('minecraft:cardinal_direction') == '"+axis+"'")?.["minecraft:transformation"].rotation[1]??0;
    const current=pick("q.block_state('mzc:turn') == "+step)??doc.components;
    const root=current["minecraft:geometry"].split(".").at(-1);
    const bones=JSON.parse(read("RP/models/blocks/mzc/"+root+".geo.json"))["minecraft:geometry"][0].bones;
    const angle=((bones[0].rotation?.[1]??0)-spin)*Math.PI/180;
    const box=doc.components["minecraft:selection_box"];
    const half=i=>(box.origin[i]+box.size[i]/2)/16;
    const cs=Math.cos(angle),sn=Math.sin(angle);
    const location={x:-18,y:24,z:-6};
    const state={"minecraft:cardinal_direction":axis,"mzc:turn":step};
    block={...location,dimension,location,typeId:"mzc:"+k,
        center:()=>({x:-17.5,y:24.5,z:-5.5}),permutation:{getState:n=>state[n]},
        x0:.5+half(0)*cs-half(2)*sn,z0:.5+half(0)*sn+half(2)*cs,sn:sn*side,cs:cs*side};
}
function aim(p,right=false,touch=false){
    const {sn,cs,x0,z0}=block;
    const offset=right ? .20 : -.20;
    const faceLocation={x:x0+cs*offset,z:z0+sn*offset,y:.38};
    p.eye={x:block.x+x0-2.5*sn,y:block.y+1.1,z:block.z+z0+2.5*cs};
    p.location={...p.eye,y:p.eye.y-1.62};
    // A touch can land on the side opposite the crosshair.
    const x=2.5*sn+(touch?-1:1)*offset*cs,z=-2.5*cs+(touch?-1:1)*offset*sn;
    const len=Math.hypot(x,z,.72);
    p.ray={x:x/len,y:-.72/len,z:z/len};
    p.inputInfo.lastInputModeUsed=touch?"Touch":"KeyboardAndMouse";
    return {block,player:p,faceLocation,isFirstEvent:true};
}
function tap(p,right=false,touch=false,sneak=false){
    const e=aim(p,right,touch);
    p.isSneaking=sneak;
    const n=p.messages.length,m=audio.length;
    if(!touch){events.tap(e);assert.ok(e.cancel);}
    story.onPlayerInteract(e);
    events.tap({...e,cancel:false,isFirstEvent:false});
    p.isSneaking=false;
    advance();
    assert.equal(p.messages.length,n+1);
    assert.equal(audio.length,m+1);
    const msg=p.messages.at(-1);
    assert.ok(msg.length<=38,msg);
    return msg;
}
const finales=new Set();
let rounds=0;
for(const [which,k] of keys.entries()){
    for(let i=0;i<16;i++)for(const touch of [true,false])for(const side of [1,-1]){
        place(k,i,side);
        const p=player("one");
        p.mode=touch?"survival":"creative";
        for(let j=0;j<4;j++){
            const root=tap(p,false,touch);
            assert.ok(root.includes(titles[which])&&root.includes("点左"),root);
            const branch=tap(p,j>=2,touch);
            assert.match(branch,/点左 .+ 右/);
            const end=tap(p,j%2,touch);
            assert.ok(end.startsWith("新结局 "+"ABCD"[j]+" · "+(j+1)+"/4"),end);
            finales.add(end.split("  ")[1]);
            rounds++;
        }
        events.leave({playerId:p.id});
    }
}
assert.equal(finales.size,32);
place("book_6",7);
let one=player("a"),two=player("b");
tap(one);tap(two);
tap(one,false);
tap(two,true);
events.leave({playerId:"a"});
one=player("a",one.keep);
assert.match(tap(one),/续读/);
assert.match(tap(one,true),/新结局 B/);
assert.match(tap(two,false),/新结局 C/);
tap(one);tap(one,true);
advance(200);
assert.match(tap(one),/续读/);
place("book_5",8);
assert.match(tap(one),/深夜面馆/);
place("book_6",10);
assert.match(tap(one),/续读/);
assert.match(tap(one,false,true,true),/重读/);
tap(one,false);
assert.match(tap(one,true),/^结局 B · 1\/4/);
for(const stop of [()=>loaded=false,()=>one.mode="spectator",()=>one.location.y+=15,
    ()=>block.typeId="minecraft:stone",()=>events.leave({playerId:one.id})]){
    const count=one.messages.length;
    place("book_3",0);
    loaded=true;one.mode="survival";
    events.tap(aim(one));stop();advance();
    assert.equal(one.messages.length,count);
}
place("book_3",3);
one.item={typeId:"mzc:rotator"};
const e=aim(one);e.itemStack=one.item;
events.tap(e);story.onPlayerInteract(e);
assert.equal(e.cancel,undefined);
assert.equal(pending.length,0);
console.log("Storybooks:",rounds,"runs, 32 distinct endings, 16 rotations, both sides, keyboard + touch, saved progress, reset and isolation OK");
