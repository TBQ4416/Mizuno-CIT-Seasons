// node --experimental-vm-modules work/atrium/bubblescheck.mjs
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
const app=mod("bubbles");
await app.link(name=>name==="./feedback.js"?mod("feedback"):new vm.SyntheticModule(Object.keys(api),function(){
    for(const [k,v] of Object.entries(api))this.setExport(k,v);
},{context}));
await app.evaluate();
let hookBlock,block,loaded=true,mode="survival",slot;
events.init({blockComponentRegistry:{registerCustomComponent(id,registry){
    assert.equal(id,"mzc:bubbles");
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

const suffixes="0 1 1a 2 2a 3 4 5 6 7 8 9 10 11 12".split(" ");
const index=p=>p.vars.row*8+p.vars.col;
const log={};
for(const [i,n] of suffixes.entries()){
    const key="glass_bottle_"+n;
    const bp=JSON.parse(read("BP/blocks/"+key+".json"))["minecraft:block"];
    assert.deepEqual(bp.components["mzc:bubbles"],{});
    if([1,2,3,4].includes(i))assert.ok(bp.components["mzc:glass"]);
    const cubes=JSON.parse(read("RP/models/blocks/mzc/"+key+".geo.json"))["minecraft:geometry"][0].bones[0].cubes;
    const height=Math.max(...cubes.map(c=>c.origin[1]+c.size[1]));
    const rim=cubes.filter(c=>c.origin[1]+c.size[1]===height);
    for(let yaw=0;yaw<16;yaw++){
        mode=yaw%2?"survival":"creative";
        place(key,yaw);
        const first=system.currentTick+1;
        if(yaw!==1)assert.equal(tap(),true);
        if(yaw!==2)hookBlock.onPlayerInteract({player,block});
        advance(1);
        assert.equal(particles.length,1,key);
        const at=particles[0].pos;
        const a=yaw*Math.PI/8,c=Math.cos(a),s=Math.sin(a);
        const x=-(at.x-.5)*16*c-(at.z-.5)*16*s;
        const z=-(at.x-.5)*16*s+(at.z-.5)*16*c;
        const centre=(cube,j)=>cube.origin[j]+cube.size[j]/2;
        assert.ok(at.y>1+height/16,[key,at.y,height]);
        assert.ok(rim.some(v=>Math.hypot(centre(v,0)-x,centre(v,2)-z)<(n==="8"?2:.01)),[n,x,z]);
        for(let round=1;round<=3;round++){
            advance(18);
            assert.match(feedback.at(-1).text,/金边亮了/);
            for(const p of particles.slice(-round)){
                assert.equal(index(p),i+16);
                assert.equal(p.id,"mzc:bubbles_float");
            }
            tap();
            advance(1);
        }
        assert.match(feedback.at(-1).text,/三轮连中/);
        assert.equal(sounds.filter(s=>s.id==="bubble.pop").length,3);
        const burst=particles.filter(p=>p.id==="mzc:bubbles_burst");
        assert.equal(burst.length,42);
        assert.equal(burst.filter(p=>index(p)===32+i).length,6);
        for(const p of particles){
            assert.ok(Object.values(p.pos).every(Number.isFinite));
            assert.ok(Object.values(p.vars).every(Number.isFinite));
            assert.ok(index(p)<53&&p.vars.radius>0);
        }
        if(!yaw)log[key]=particles.map(p=>({...p,t:p.t-first}));
        const end=particles.length;
        advance(46);
        assert.equal(particles.length,end);
        assert.equal(jobs.length,0);
    }
}
for(let t=3;t<44;t++){
    place("glass_bottle_0");
    tap();
    advance(t+1);
    tap();
    advance(1);
    const text=feedback.at(-1).text;
    if(t<14)assert.match(text,/早了一点/);
    else if(t<=30)assert.match(text,/分裂成 2/);
    else assert.match(text,/晚了一点/);
    advance(48);
}
for(const stop of ["leave","break","place","distance","unload","item","sneak","other","timeout"]){
    place("glass_bottle_4");
    tap();
    advance(8);
    tap(friend);
    advance(1);
    assert.match(feedback.at(-1).text,/有人在玩/);
    assert.equal(feedback.at(-1).id,"friend");
    assert.equal(tap(player,{isFirstEvent:false}),true);
    if(stop==="leave")events.leave({playerId:player.id});
    if(stop==="break")hookBlock.onBreak({block});
    if(stop==="place")hookBlock.onPlace({block});
    if(stop==="distance")player.location.x=20;
    if(stop==="unload")loaded=false;
    if(stop==="item")assert.equal(tap(player,{itemStack:{typeId:"mzc:rotator"}}),undefined);
    if(stop==="sneak"){player.isSneaking=true;tap();advance(1);player.isSneaking=false;}
    if(stop==="other")tap(player,{block:{...block,x:3,typeId:"mzc:book_3"}});
    const end=particles.length;
    advance(60);
    if(stop==="timeout")assert.match(feedback.at(-1).text,/飘走/);
    else assert.equal(particles.length,end,stop);
    assert.equal(jobs.length,0);
    player.location.x=.5;
    loaded=true;
}
if(process.argv.includes("--preview"))console.log(JSON.stringify(log));
else console.log("Bubbles: 15 designs x 16 rotations, three-stage combos, 41 tap times, owner and 9 stops OK");
