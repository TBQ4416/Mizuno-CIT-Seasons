// Exercise player-private forms, and every wall pose with the actual wall script.
import vm from "node:vm";
import assert from "node:assert/strict";
import fs from "node:fs";
const read=file=>fs.readFileSync(new URL("../../packs/BP/scripts/"+file,import.meta.url),"utf8");
const ctx=vm.createContext({console});
const hooks={}, components={}, later=[], values=new Map();
const hook=id=>({subscribe:fn=>(hooks[id]??=[]).push(fn)});
const world={
    beforeEvents:{playerInteractWithBlock:hook("tap")},
    afterEvents:{entityLoad:hook("load")},
    getDynamicProperty:k=>values.get(k),
    setDynamicProperty:(k,v)=>v===undefined?values.delete(k):values.set(k,v)
};
const system={
    beforeEvents:{startup:hook("startup")},runInterval(){},
    run(fn){this.runTimeout(fn,1);},
    runTimeout(fn,delay){later.push({fn,delay});}
};
async function flush(n=14){
    while(n--){
        for(const job of later.slice()){
            if(--job.delay)continue;
            later.splice(later.indexOf(job),1);
            await job.fn();
        }
    }
}
class Form{
    fields=[];buttons=[];
    title(){return this;}
    body(){return this;}
    button(text){this.buttons.push(text);return this;}
    textField(_label,_example,{defaultValue}){this.fields.push(defaultValue);return this;}
    submitButton(){return this;}
    async show(p){p.forms.push(this);return p.answers.shift();}
}
const api={system,world,forms:[],conceal(){},joined(){},ActionFormData:Form,ModalFormData:Form};
const modules=new Map();
function link(id){
    if(modules.has(id))return modules.get(id);
    const options={context:ctx,identifier:id};
    const mod=id.startsWith("@minecraft/")||id==="./leaf_cover.js"?
        new vm.SyntheticModule(Object.keys(api),function(){
            for(const [k,v] of Object.entries(api))this.setExport(k,v);
        },options):new vm.SourceTextModule(read(id),options);
    modules.set(id,mod);
    return mod;
}
const home=link("./home.js");
await home.link(link);
await home.evaluate();
for(const fn of hooks.startup)fn({blockComponentRegistry:{registerCustomComponent:(id,v)=>components[id]=v}});
const {rotateWall,wallPose,toggleAwning}=link("./wall.js").namespace;
const {views}=link("./wall_data.js").namespace;
let actor;
const d={id:"minecraft:overworld",isChunkLoaded:()=>true,getBlock:()=>b,playSound(){},
    getEntities:()=>actor?.isValid?[actor]:[],
    spawnEntity(typeId,location){
        const props={};
        return actor={typeId,location,isValid:true,remove(){this.isValid=false;},
            getProperty:k=>props[k],setProperty:(k,v)=>props[k]=v};
    }};
const perm=states=>({type:{id:b.typeId},getState:k=>states[k],withState:(k,v)=>perm({...states,[k]:v})});
const b={typeId:"mzc:painting_decor_10",dimension:d,location:{x:1,y:2,z:3},center(){return this.location;},
    setPermutation(v){this.permutation=v;}};
const player=id=>({id,dimension:d,isValid:true,isSneaking:false,answers:[],forms:[],playSound(){},
    getDynamicProperty(){return this.data;},setDynamicProperty(k,v){this.data=v;},
    getComponent(){},onScreenDisplay:{setActionBar(){}}});
const p=player("a"),q=player("b");
async function use(who,...answers){
    who.answers.push(...answers);
    const event={player:who,block:b,cancel:false};
    hooks.tap[0](event);
    assert.ok(event.cancel);
    components["mzc:home"].onPlayerInteract(event);
    await flush();
    assert.equal(who.answers.length,0);
    return JSON.parse(who.data??"[]");
}
let rows=await use(p,{formValues:["  收花§c\n","种树","🌲".repeat(30)]});
assert.equal(rows[0].text,"收花");
assert.equal(Array.from(rows[2].text).length,24);
assert.equal(p.forms.length,1);
assert.ok((await use(p,{selection:1}))[1].done);
assert.deepEqual(await use(q,{canceled:true}),[]);
assert.deepEqual(q.forms[0].fields,["","",""]);
rows=await use(p,{selection:3},{formValues:["","种树","打烊"]});
assert.deepEqual(rows,[{text:"种树",done:true},{text:"打烊",done:false}]);
p.isSneaking=true;
assert.deepEqual(await use(p,{canceled:true}),rows);
assert.deepEqual(await use(p,{formValues:["","",""]}),[]);
assert.equal(p.data,undefined);
p.isSneaking=false;

const awnings=Object.keys(views).filter(k=>/^[a-z_]+_carpet_0a?$/.test(k));
assert.equal(awnings.length,31);
let poses=0;
for(const k of awnings){
    b.typeId="mzc:"+k;
    for(const dir of ["north","east","south","west"])for(let t=0;t<4;t++){
        b.permutation=perm({"minecraft:cardinal_direction":dir,"mzc:turn":t});
        for(let r=0;r<16;r++){
            const click=async()=>{
                assert.equal(toggleAwning(b),true);
                assert.equal(toggleAwning(b),undefined);
                await flush();
                assert.equal(actor.getProperty("mzc:fold"),8);
                assert.equal(wallPose(b).fold,true);
                assert.equal(toggleAwning(b),false);
                await flush();
                assert.equal(!!wallPose(b).fold,false);
                assert.equal(wallPose(b).roll,r);
                assert.equal(wallPose(b).turn,t);
                assert.equal(b.permutation.getState("minecraft:cardinal_direction"),dir);
                assert.equal(actor.isValid,!!r);
                if(r)assert.equal(actor.getProperty("mzc:fold"),0);
            };
            await click();
            assert.ok(!rotateWall(b,1).error);
            poses++;
        }
        assert.equal(values.size,0);
    }
}
assert.equal(poses,7936);
console.log("Personal note forms and",poses,"awning poses OK");
