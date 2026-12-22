// Drive the generated menu by numeric collection index, including both
// the side list and the numbered map controls. No simulated display is needed.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const read = file => fs.readFileSync(path.join(__dirname, "build/noel", file), "utf8");
const ui = JSON.parse(read("score/ui/server_form.json"));
const cards = ui.mzc_atlas.controls[0].atlas_frame.controls;
const {HALLS} = JSON.parse(read("handbook.json"));
const atlas = read("guide/scripts/atlas.js").replaceAll("export const ", "const ");
const menu = read("guide/scripts/menu.js");
const actions = menu.slice(menu.indexOf("function device("),menu.indexOf("export async function main("));
const ctx = {
    HALLS, CODA:10, LISTEN:["听音室"], here:p=>p.hall, inHall:()=>false,
    go:(p,t)=>t, studio:()=>HALLS[9][4], snowfield:()=>HALLS[9][5][0],
    home:["返回导览"], album(){}, mapMenu(){}, search(){}, main:p=>p,
    choose:(p,title,body,rows)=>({title,body,rows}),
    prop:(p,k,f)=>p[k]??f, put:(p,k,v)=>{p[k]=v;}
};
vm.runInNewContext(atlas+actions.replace("export function ","function ")+
    "\nthis.openMap=townMap;this.picker=deviceMenu;",ctx);

const [pc,phone] = [0,1].map(()=>({hall:0,location:{x:0,z:20}}));
ctx.picker(pc).rows[0][2](pc);
ctx.picker(phone).rows[1][2](phone);
assert.equal(pc.atlasDevice,"pc");
assert.equal(phone.atlasDevice,"phone");

function panel(form){
    const matching=cards.map(c=>Object.values(c)[0]).filter(c=>
        c.bindings[1].source_property_name.includes("'"+form.title+"'"));
    assert.equal(matching.length,1,form.title);
    return matching[0].controls;
}

function links(form,group){
    const targets=panel(form).find(c=>c[group])[group];
    assert.equal(targets.collection_name,"form_buttons");
    return targets.controls.map(c=>{
        const index=Object.values(c)[0].collection_index;
        assert.ok(form.rows[index],form.title+" index "+index);
        return form.rows[index];
    });
}

const expected=[...HALLS.slice(0,9).map(h=>h[4]),...HALLS.flatMap(h=>h[5]),HALLS[9][4]];
assert.equal(new Set(expected).size,66);
for(const visitor of [pc,phone]){
    const arrivals=new Set();
    const overview=ctx.openMap(visitor);
    const rows=links(overview,"places");
    assert.equal(rows.length,19);
    for(const [name,,fn] of rows.slice(0,14)){
        const landing=fn(visitor);
        assert.equal(landing[0],name==="南门车站"?"南门钟楼":name);
        arrivals.add(landing);
    }
    let page=rows[18][2](visitor);
    const first=page.title, seen=new Set();
    for(let i=0;i<cards.length-2;i++){
        assert.ok(!seen.has(page.title));
        seen.add(page.title);
        const list=links(page,"places"), pins=links(page,"points");
        assert.equal(list.length,pins.length+3);
        assert.equal(list[0][2](visitor).title,overview.title);
        pins.forEach(([name,,fn],j)=>{
            const target=fn(visitor);
            assert.equal(target[0],name);
            assert.equal(target,list[j+3][2](visitor));
            arrivals.add(target);
        });
        const next=list[2][2](visitor);
        assert.equal(next.rows[1][2](visitor).title,page.title);
        page=next;
    }
    assert.equal(page.title,first);
    assert.deepEqual(arrivals,new Set(expected));
    console.log(visitor.atlasDevice,seen.size,"pages,",arrivals.size,"unique landings");
}
