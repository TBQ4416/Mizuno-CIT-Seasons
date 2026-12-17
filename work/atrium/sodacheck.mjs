// node --experimental-vm-modules work/atrium/sodacheck.mjs
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const read=file=>fs.readFileSync(new URL("../../packs/"+file,import.meta.url),"utf8");
const events={}, hook=key=>({subscribe(fn){events[key]=fn;}});
const jobs=[],sounds=[],particles=[],feedback=[];
const world={beforeEvents:{playerInteractWithBlock:hook("tap")},afterEvents:{playerLeave:hook("leave")}};
const system={
    currentTick:0,beforeEvents:{startup:hook("init")},
    run(fn){this.runTimeout(fn,1);},
    runTimeout(fn,n){jobs.push({fn,due:this.currentTick+n});}
};
function advance(ticks) {
    while(ticks--){
        system.currentTick++;
        for(const job of jobs.filter(j=>j.due===system.currentTick)){
            jobs.splice(jobs.indexOf(job),1);
            job.fn();
        }
    }
}
class MolangVariableMap {
    setFloat(name,value) {this[name.slice(9)]=value;}
}
const api={world,system,MolangVariableMap}, context=vm.createContext({});
const mod=name=>new vm.SourceTextModule(read("BP/scripts/"+name+".js"),{context});
const app=mod("soda");
await app.link(name=>name==="./feedback.js"?mod("feedback"):new vm.SyntheticModule(Object.keys(api),function(){
    for(const [k,v] of Object.entries(api))this.setExport(k,v);
},{context}));
await app.evaluate();
let hookBlock,block,loaded=true,mode="survival",slot;
events.init({blockComponentRegistry:{registerCustomComponent(id,registry){
    assert.equal(id,"mzc:soda");
    hookBlock=registry;
}}});
const dimension={id:"overworld",isChunkLoaded:()=>loaded,getBlock:()=>block,
    spawnParticle:(id,pos,vars)=>particles.push({id,pos,vars,t:system.currentTick}),
    playSound:(id,pos,data)=>sounds.push({id,pos,data})};
function person(id){
    return {dimension,id,isValid:true,location:{x:.5,y:1,z:2.5},
        getComponent:()=>({container:{getItem:()=>slot}}),getGameMode:()=>mode,
        onScreenDisplay:{setActionBar:text=>feedback.push({id,text})}};
}
const player=person("owner"),friend=person("friend");
function tap(who=player,extra={}){
    const e={player:who,block,itemStack:slot,...extra};
    events.tap(e);
    return e.cancel;
}
function place(key,angle=0){
    particles.length=sounds.length=feedback.length=0;
    const states={"minecraft:cardinal_direction":["north","east","south","west"][(angle+1>>2)%4],
        "mzc:turn":angle%4,"mzc:glazed":!!(angle%2)};
    block={dimension,typeId:"mzc:"+key,x:0,y:1,z:0,location:{x:0,y:1,z:0},
        center:()=>({x:.5,y:1.5,z:.5}),permutation:{getState:name=>states[name]}};
    hookBlock.onPlace({block});
}
const bucket="water_bottle_2";
const keys=["milk_bucket_1","sugar_6","sugar_7",
    ...["0","1","1a","1b","2","3","3a","4","5","6","7","7a","7b"].map(v=>"water_bottle_"+v)];
const count=name=>particles.filter(p=>p.id==="mzc:soda_"+name).length;
const used=new Set();
for(const key of keys){
    const b=JSON.parse(read("BP/blocks/"+key+".json"))["minecraft:block"];
    assert.deepEqual(b.components["mzc:soda"],{});
    for(let i=0;i<16;i++){
        place(key,i);
        mode=i%2?"creative":"survival";
        if(i%3!==0)assert.equal(tap(),true);
        if(i%3!==1)hookBlock.onPlayerInteract({player,block});
        advance(30);
        if(key===bucket){
            tap();
            advance(4);
            assert.match(feedback.at(-1).text,/接住了/);
        }else{
            assert.equal(feedback.length,1,key);
            if(key==="sugar_6"){
                assert.equal(count("latte"),1);
                assert.equal(particles[0].vars.row,i%3);
            }
            if(key.startsWith("water_bottle_7")){
                assert.equal(count("fruit"),2);
                const a=i*Math.PI/8;
                assert.ok(Math.abs(particles[0].pos.x-.5+2.5*(Math.sin(a)+Math.cos(a))/16)<1e-6);
                assert.ok(Math.abs(particles[0].pos.z-.5+2.5*(Math.sin(a)-Math.cos(a))/16)<1e-6);
            }
        }
        assert.equal(jobs.length,0);
        assert.ok(particles.length>0 && sounds.length>0);
        for(const {id,pos,vars} of particles){
            assert.ok(Object.values({...pos,...vars}).every(Number.isFinite));
            used.add(id);
        }
    }
}
assert.equal(used.size,5);
for(const id of used){
    const data=JSON.parse(read("RP/particles/"+id.slice(4)+".json")).particle_effect;
    assert.equal(data.description.identifier,id);
    const file=data.description.basic_render_parameters.texture;
    assert.ok(read("RP/"+file+".png").length>0);
}

// Probe every tick in both passes. In-between ticks use linear velocity,
// so the visible ice centre must be in the frame exactly when a tap wins.
for(let elapsed=2;elapsed<100;elapsed++){
    place(bucket);
    tap();
    advance(elapsed+1);
    const {pos,vars,t}=particles.filter(p=>p.id==="mzc:soda_ice").at(-1);
    const x=pos.x+vars.vx*(system.currentTick-t)/20;
    const win=Math.abs(x-.5)<.19;
    assert.equal(win,(elapsed>=27&&elapsed<=41)||(elapsed>=71&&elapsed<=85));
    tap();
    hookBlock.onPlayerInteract({player,block});
    advance(4);
    assert.equal(feedback.at(-1).text.includes("接住了"),win,"elapsed "+elapsed);
    assert.equal(jobs.length,0);
}
place(bucket);
tap();
advance(5);
tap(friend);
advance(1);
assert.equal(feedback.at(-1).id,"friend");
assert.match(feedback.at(-1).text,/有人在玩/);
tap(player,{isFirstEvent:false});
advance(10);
player.isSneaking=true;
tap();
advance(3);
assert.match(feedback.at(-1).text,/已退出/);
assert.equal(jobs.length,0);
player.isSneaking=false;
place(bucket);
tap();
advance(104);
assert.match(feedback.at(-1).text,/融化了/);
assert.equal(jobs.length,0);
for(const stop of [()=>hookBlock.onBreak({block}),()=>hookBlock.onPlace({block}),
    ()=>tap(player,{block:{...block,x:1,typeId:"mzc:book_1"},cancel:true}),
    ()=>events.leave({playerId:player.id}),()=>{loaded=false;},()=>{block.typeId="minecraft:air";},
    ()=>{mode="spectator";},()=>{player.location.x=16;}]){
    place(bucket);
    tap();
    advance(2);
    stop();
    advance(16);
    assert.equal(count("ice"),1);
    assert.equal(jobs.length,0);
    mode="survival"; loaded=true; player.location.x=.5;
}
place("sugar_6");
slot={typeId:"mzc:rotation_wand"};
assert.ok(!tap());
hookBlock.onPlayerInteract({player,block});
slot=undefined;
player.isSneaking=true;
assert.ok(!tap());
assert.equal(jobs.length,0);
console.log("Soda: 16 drinks × 16 orientations, 98 catch timings, timeout, ownership and interruptions OK");
