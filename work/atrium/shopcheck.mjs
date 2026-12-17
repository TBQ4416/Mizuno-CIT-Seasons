// Exercise the real script, wall projection and both Bedrock input paths.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const read=path=>fs.readFileSync(new URL("../../packs/"+path,import.meta.url),"utf8");
const records=new Map(), listeners={}, components={}, jobs=new Map();
const particles=[], messages=[], sounds=[];
const hook=name=>({subscribe(fn){(listeners[name]??=[]).push(fn);}});
const system={
    beforeEvents:{startup:hook("register")},currentTick:0,runInterval(){},
    run(fn){this.runTimeout(fn,1);},
    runTimeout(fn,delay){
        const tick=this.currentTick+delay;
        if(!jobs.has(tick))jobs.set(tick,[]);
        jobs.get(tick).push(fn);
    },
};
function advance(n){
    while(n-->0){
        const tick=++system.currentTick;
        for(const fn of jobs.get(tick)||[])fn();
        jobs.delete(tick);
    }
}
let time=0, current, item, loaded=true, epoch=0;
const world={
    getDimension:()=>overworld,getTimeOfDay:()=>time,
    setDynamicProperty(key,value){
        if(value===undefined)records.delete(key);
        else records.set(key,value);
    },
    getDynamicProperty(key){return records.get(key);},
    beforeEvents:{playerInteractWithBlock:hook("tap")},
    afterEvents:{entityLoad:hook("load"),playerLeave:hook("leave"),weatherChange:hook("weather")},
};
const overworld={
    id:"minecraft:overworld",getBlock:l=>l.y===current.y?current:undefined,
    isChunkLoaded:()=>loaded,
    spawnParticle(id,pos,params){
        particles.push({id,pos,params,t:system.currentTick-epoch});
    },
    playSound(id){sounds.push(id);},
};
const player={
    id:"tester",isValid:true,isSneaking:false,location:{x:.5,y:0,z:3},dimension:overworld,
    getGameMode:()=>"survival",getComponent:()=>({container:{getItem:()=>item}}),
    onScreenDisplay:{setActionBar(t){messages.push(t);}},
};
class MolangVariableMap{
    setFloat(id,v){assert(Number.isFinite(v));this[id.slice(9)]=v;}
}
const api={system,world,MolangVariableMap};
const context=vm.createContext({console:{warn:s=>assert.fail(s)}});
const modules={"@minecraft/server":new vm.SyntheticModule(
    Object.keys(api),function(){for(const [k,v] of Object.entries(api))this.setExport(k,v);},{context})};
const load=name=>modules[name]??=new vm.SourceTextModule(read("BP/scripts/"+name),{context});
const script=load("shop.js");
await script.link(load);
await script.evaluate();
for(const fn of listeners.register)fn({blockComponentRegistry:{registerCustomComponent(k,c){components[k]=c;}}});
const hand=components["mzc:shop"];
assert.equal(listeners.tap.length,1);
const defs={plaque:2,sky:5,bat:3,leaf:3};
for(const name of Object.keys(defs)){
    const spec=JSON.parse(read("RP/particles/shop_"+name+".json")).particle_effect;
    assert.equal(spec.description.identifier,"mzc:shop_"+name);
    assert.equal(spec.description.basic_render_parameters.texture,"textures/particle/mzc_shop");
}
function setup(key,step=0,roll=0,x=0){
    const typeId="mzc:"+key;
    const table={"mzc:turn":roll?4:step%4,
        "minecraft:cardinal_direction":["north","east","south","west"][((step+1)>>2)%4]};
    if(roll)records.set("mzc:wall:minecraft:overworld:"+x+",0,0",[typeId,step%4,roll].join("/"));
    const create=part=>({
        x,y:part,z:0,typeId,dimension:overworld,location:{x,y:part,z:0},center:()=>({x:x+.5,y:part+.5,z:.5}),
        permutation:{type:{id:typeId},getState:k=>k==="minecraft:multi_block_part"?part:table[k]},
    });
    current=create(0);
    return create(1);
}
function reset(){
    epoch=system.currentTick+1;
    particles.length=messages.length=sounds.length=0;
}
function tap(block=current,extra={}){
    const e={block,player,...extra};
    listeners.tap[0](e);
    return e.cancel;
}
function play(target=current,how=0){
    reset();
    if(how!==1)assert.ok(tap(target));
    if(how!==2)hand.onPlayerInteract({block:target,player});
    advance(41);
    assert.equal(jobs.size,0);
    assert.equal(messages.length,1);
    assert(sounds.length&&particles.length);
    for(const e of particles){
        assert.ok(Object.values(e.pos).every(Number.isFinite));
        assert(e.params.icon>=0&&e.params.icon<defs[e.id.slice(9)],e.id);
        assert(e.params.radius>0&&e.params.width>0);
    }
    return messages[0];
}
const signs=fs.readdirSync(new URL("../../packs/BP/blocks/",import.meta.url))
    .filter(name=>name.endsWith(".json")&&name.includes("_sign_"))
    .map(name=>name.slice(0,-5))
    .filter(name=>Object.hasOwn(JSON.parse(read("BP/blocks/"+name+".json"))["minecraft:block"].components,"mzc:shop"));
assert.equal(signs.length,151);
for(const [index,key] of signs.entries()){
    setup(key,index%16,key==="oak_sign_2"?0:index%16);
    assert.match(play(current,index%3),/营业中/);
    assert.equal(particles.length,20);
    assert.equal(particles[0].params.icon,1);
    assert.equal(particles.at(-1).params.icon,0);
    player.isSneaking=true;
    assert.match(play(),/营业中/);
    assert(particles.every(e=>e.params.icon===0));
    player.isSneaking=false;
    assert.match(play(),/已打烊/);
    assert.equal(particles.at(-1).params.icon,1);
    assert(!records.has("mzc:shop:minecraft:overworld:0,0,0"));
}
setup("oak_sign_coffee");
assert.match(play(),/营业中/);
setup("oak_sign_coffee",3,4,1);
assert.match(play(),/营业中/);
assert.match(play(),/已打烊/);
setup("oak_sign_coffee",3,4,0);
hand.onPlace({block:current,previousBlock:current.permutation});
player.isSneaking=true;
assert.match(play(),/营业中/);
hand.onBreak({block:{...current,typeId:"minecraft:air"},brokenBlockPermutation:current.permutation});
assert.match(play(),/已打烊/);
player.isSneaking=false;
reset();
tap(); advance(3); tap(); advance(4); tap(); advance(41);
assert.equal(messages.length,2);
assert.match(messages[0],/营业中/);
assert.match(messages[1],/已打烊/);
reset();
assert(!tap(current,{itemStack:{typeId:"mzc:wall_rotator"}}));
assert(tap(current,{cancel:true}));
assert(tap(current,{isFirstEvent:false}));
item={typeId:"minecraft:stone"};
hand.onPlayerInteract({block:current,player});
item=undefined;
advance(5);
assert.equal(messages.length,0);
const log={};
player.location={x:1.45,y:0,z:3};
for(const key of ["oak_sign_bakery","oak_sign_2"]){
    setup(key);
    play();
    log[key]=particles.slice();
    play();
    log[key+"_closed"]=particles.slice();
}
for(let step=0;step<16;step++){
    for(let roll=0;roll<16;roll++){
        setup("painting_decor_91",step,roll);
        assert.match(play(current,step%3),/小蝙蝠/);
        assert.equal(particles.length,68);
        for(let j=0;j<4;j++){
            const first=particles.find(e=>e.t===2*j);
            assert(first&&first.id==="mzc:shop_bat");
        }
        const origin=particles[0].pos,last=particles.at(-1).pos;
        const angle=step*Math.PI/8;
        const dx=(origin.x+last.x)/2-.5,dz=(origin.z+last.z)/2-.5;
        assert(Math.abs(dx-.36*Math.sin(angle))<1e-6);
        assert(Math.abs(dz+.36*Math.cos(angle))<1e-6);
        if(!step&&!roll)log.painting_decor_91=particles.slice();
    }
    const top=setup("egg_3",step);
    time=step%2?13500:6000;
    assert.match(play(step%2?top:current,step%3),step%2?/19∶30.*夜间/:/12∶00.*白昼/);
    assert.equal(particles.filter(e=>e.id==="mzc:shop_sky").length,20);
    assert.equal(particles.filter(e=>e.id==="mzc:shop_leaf").length,60);
    assert.equal(particles[0].params.icon,4);
}
for(const [name,index,description] of [["Rain",1,/降雨/],["Thunder",2,/雷雨/],["Clear",3,/晴朗/]]){
    listeners.weather[0]({dimension:"minecraft:overworld",newWeather:name});
    assert.match(play(),description);
    assert.equal(particles[0].params.icon,index);
    log["egg_3_"+index]=particles.slice();
}
overworld.getWeather=()=>"Clear";
time=130;
assert.match(play(),/06∶07/);
assert.equal(particles[0].params.icon,0);
log.egg_3=particles.slice();
for(const stop of [()=>{loaded=false;},()=>{current.typeId="minecraft:air";},
    ()=>hand.onBreak({block:current}),()=>hand.onPlace({block:current}),
    ()=>listeners.leave[0]({playerId:player.id}),()=>{player.isValid=false;}]){
    setup("painting_decor_91");
    reset();tap();advance(8);
    const n=particles.length;
    stop();advance(42);
    assert.equal(particles.length,n);
    player.isValid=loaded=true;
}
if(process.argv.includes("--preview"))console.log(JSON.stringify(log));
else console.log("Shop: 151 independent signs, opening, inspection, rotation, break, dual input, 256 bat rotations, both vane halves, 5 sky motifs and cleanup OK");
