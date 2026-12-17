// Replay the actual cauldron, book and bottles. The preview reads this trace.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
const read=file=>fs.readFileSync(new URL("../../packs/"+file,import.meta.url),"utf8");
const context=vm.createContext({});
const sub={subscribe(){}};
let tick=0,queue=[],trace=[],notes=0;
const world={beforeEvents:{playerInteractWithBlock:sub}};
const system={beforeEvents:{startup:sub},runTimeout(f,delay){queue.push([f,tick+delay]);}};
class MolangVariableMap{
    setFloat(k,v){this[k]=v;}
}
const api={world,system,MolangVariableMap,feedback(){}};
const mod=new vm.SourceTextModule(read("BP/scripts/alchemy.js")+"\nexport {play};",{context});
const imports=new vm.SyntheticModule(Object.keys(api),function(){
    for(const [k,v] of Object.entries(api))this.setExport(k,v);
},{context});
await mod.link(()=>imports);
await mod.evaluate();
const saved={};
for(let turn=0;turn<16;turn++){
    const dimension={
        id:"overworld",getBlock:()=>block,
        playSound(id){assert.equal(id,"note.chime");notes++;},
        spawnParticle(id,at,vars){
            assert.equal(id,"mzc:alchemy_star");
            const gem=vars["variable.gem"],radius=vars["variable.mzc_size"];
            assert.ok(Number.isInteger(gem)&&gem>=0&&gem<7);
            assert.ok(radius>0&&radius<=.067);
            assert.ok(Object.values(at).every(Number.isFinite));
            trace.push({tick,at,gem,radius});
        },
    };
    const block={dimension,location:{x:turn,y:0,z:0},x:turn,y:0,z:0,
        center:()=>({x:.5+turn,y:.5,z:.5}),
        permutation:{getState:key=>key==="mzc:turn"?turn%4:["north","east","south","west"][Math.floor(turn/4)]}};
    function replay(key,count,label=key){
        block.typeId="mzc:"+key;
        tick=notes=0;
        trace=[];
        mod.namespace.play(block,{});
        while(queue.length){
            const [f,next]=queue.shift();
            assert.equal(next,tick+2);
            tick=next;
            f();
        }
        assert.equal(tick,24);
        assert.equal(notes,5);
        assert.equal(trace.length,count,label);
        if(turn===0)saved[label]=trace;
    }
    [52,39,53,26,26,65,26,52].forEach((count,i)=>replay("cauldron_0a",count,"spell"+i));
    replay("potion_0",39);
    replay("splash_potion_0",53);
    replay("lingering_potion_0",26);
    replay("enchanted_book_1",26);
    assert.equal(new Set(trace.map(t=>t.gem)).size,7);
}
assert.deepEqual(saved.spell7,saved.spell0);
if(process.argv.includes("--preview"))console.log(JSON.stringify(saved));
else console.log("Alchemy: 16 poses, 7 spells and wraparound, 3 bottles, book, particle and chime counts OK");
