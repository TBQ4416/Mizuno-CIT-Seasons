// Exercise actual menu callbacks by collection index, separately from the
// server playthrough. This models the generated title predicates, not rendering.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const read = file => fs.readFileSync(path.join(__dirname, "build/noel", file), "utf8");
const ui = JSON.parse(read("score/ui/server_form.json"));
const cards = frame=>ui[frame].controls[0].atlas_frame.controls.map(c=>Object.values(c)[0]);
const data = JSON.parse(read("handbook.json"));
const {HALLS}=data;
const atlas = read("guide/scripts/atlas.js").replaceAll("export const ", "const ");
const menu = read("guide/scripts/menu.js").replace(/^import .*$/gm,"").replaceAll("export ","");
const ctx = {
    ...data, CODA:10, LISTEN:["听音室"], here:p=>p.hall, inHall:()=>false,
    go:(p,t)=>t, studio:()=>HALLS[9][4], snowfield:()=>HALLS[9][5][0],
    prop:(p,k,f)=>p[k]??f, put:(p,k,v)=>{p[k]=v;}, world:{gameRules:{doDayLightCycle:true}},
    WeatherType:{Rain:"Rain",Clear:"Clear"}, memory:()=>false, marks:()=>0,
    volume:p=>p.volume??55, fixed:p=>p.fixed??-1, soundtrack(){},
    count:()=>0, recent:()=>[], COMPASS:"minecraft:compass"
};
vm.runInNewContext(atlas+menu.slice(0,menu.indexOf("async function display("))+
    "function display(p,title,body,rows){return formContent(p,title,body,rows);}\n"+
    menu.slice(menu.indexOf("const home=")),ctx);

// Exhaust the tiny subset of JSON UI expressions emitted by visible().
// No eval of resource-pack values.
function visible(control,title){
    let s=control.bindings[1].source_property_name
        .replaceAll(/\(#title_text - '([^']+)'\) = #title_text/g,(_,prefix)=>String(!title.includes(prefix)))
        .replaceAll(/#title_text = '([^']+)'/g,(_,t)=>String(title===t));
    while(s!=="true"&&s!=="false"){
        const prior=s;
        s=s.replaceAll(/\((true|false)\)/g,"$1")
            .replaceAll(/not (true|false)/g,(_,v)=>String(v==="false"))
            .replaceAll(/(true|false) (and|or) (true|false)/g,(_,a,op,b)=>
                String(op==="and"?a==="true"&&b==="true":a==="true"||b==="true"));
        assert.notEqual(prior,s,s);
    }
    return s==="true";
}
// Compare with the named panel that displayed the 1.3.0 map in the game.
// A replacement root can satisfy all page checks without ever being mounted.
assert.ok(!ui.third_party_server_screen);
function append(template,array){
    const [patch]=template.modifications;
    assert.equal(patch.array_name,array);
    assert.equal(patch.operation,"insert_back");
    return patch.value;
}
const [entry]=append(ui.main_screen_content,"controls");
const mount=entry.mzc_atlas_factory;
assert.deepEqual(ui.main_screen_content.size,["100%","100%"]);
assert.deepEqual(mount.size,ui.main_screen_content.size);
assert.equal(mount.type,"panel");
assert.equal(mount.factory.name,"server_form_factory");
assert.deepEqual(mount.factory.control_ids,{long_form:"@server_form.mzc_atlas",custom_form:"@server_form.mzc_query"});
for(const name of ["mzc_atlas","mzc_query"]){
    assert.ok(!ui[name].bindings);
    assert.ok(!ui[name].controls[0].atlas_frame.bindings);
    assert.ok(ui[name].min_size.every(n=>n>0));
}

function route(title,custom=false,expectMap=true){
    const guards=custom?["custom_form"]:["long_form","long_form_panel","long_form_scrolling_content",
                                         "long_form_dynamic_buttons_panel","dynamic_button"];
    for(const name of guards){
        const bindings=ui[name].bindings||append(ui[name],"bindings");
        assert.equal(visible({bindings},title),!expectMap,title+" "+name);
    }
    const matching=cards(custom?"mzc_query":"mzc_atlas").filter(c=>visible(c,title));
    assert.equal(matching.length,Number(expectMap),title);
    return matching[0]?.controls;
}
route("普通对话框",false,false);
route("原版输入框",true,false);
route("星灯雪镇 · 查找展品",true);
function links(form,group="places"){
    const targets=route(form.title).find(c=>c[group])[group];
    assert.equal(targets.collection_name,"form_buttons");
    return targets.controls.map((c,i)=>{
        const index=Object.values(c)[0].collection_index;
        assert.equal(index,i+(group==="points"?3:0));
        assert.ok(form.rows[index],form.title+" index "+index);
        return form.rows[index];
    });
}
const expected=[...HALLS.slice(0,9).map(h=>h[4]),...HALLS.flatMap(h=>h[5]),HALLS[9][4]];
assert.equal(new Set(expected).size,66);

async function tour(mode){
    const visitor={id:"player"+mode,hall:0,location:{x:0,z:20},hasTag:()=>false};
    const picker=await ctx.main(visitor);
    const overview=await links(picker)[mode][2](visitor);
    assert.equal(visitor.atlasDevice,mode?"phone":"pc");
    const arrivals=new Set();
    const rows=links(overview);
    assert.equal(rows.length,26);
    for(const [name,,fn] of rows.slice(0,14)){
        const landing=fn(visitor);
        assert.equal(landing[0],name==="南门车站"?"南门钟楼":name);
        arrivals.add(landing);
    }
    assert.equal(rows[21][0],"参观设置");
    const settings=rows[21][2](visitor);
    const actions=links(settings);
    assert.equal(actions[0][0],"下雪 · 全镇");
    const nextSettings=links(actions[7][2](visitor));
    assert.equal(nextSettings[0][0],"装饰提示 · 开");
    assert.equal(links(nextSettings[5][2](visitor))[0][0],actions[0][0]);
    assert.equal((await nextSettings[6][2](visitor)).title,overview.title);
    for(const side of [actions,nextSettings])for(let i=0;i<12;i++)
        assert.equal(side[i+8][2](visitor),rows[i][2](visitor));
    const directory=links(rows[14][2](visitor));
    assert.equal(directory[2][2](visitor).body.split("\n")[0],HALLS[2][0]+"   1 / 2");
    assert.equal(directory[10][2](visitor),HALLS[2][4]);
    ctx.setReader(visitor,true);
    const plain=await ctx.main(visitor);
    route(plain.title,false,false);
    const textSettings=plain.rows[21][2](visitor);
    route(textSettings.title,false,false);
    assert.equal(textSettings.rows.length,7);
    assert.equal(textSettings.rows[5][0],"返回总图");
    const second=textSettings.rows[6][2](visitor);
    assert.equal(second.rows[0][0],"装饰提示 · 开");
    assert.equal(second.rows[5][0],"翻到上页");
    route((await second.rows[6][2](visitor)).title,false,false);
    const other=await ctx.main({...visitor,id:"independent"});
    assert.equal(other.title,overview.title);
    ctx.closePlayer(visitor.id);
    assert.equal((await ctx.main(visitor)).title,overview.title);
    const music=links(rows[20][2](visitor));
    assert.match(music[0][2](visitor).body,/50%/);
    assert.equal(visitor.volume,50);
    for(const i of [15,17,18,19,22,23,24])links(rows[i][2](visitor));
    let page=rows[25][2](visitor);
    const first=page.title, seen=new Set();
    for(let i=0;i<16;i++){
        assert.ok(!seen.has(page.title));
        seen.add(page.title);
        const list=links(page), pins=links(page,"points");
        assert.equal(list.length,pins.length+3);
        assert.equal((await list[0][2](visitor)).title,overview.title);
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
    console.log(visitor.atlasDevice,seen.size,"pages,",arrivals.size,"landings, exclusive lists and sidebar OK");
}
Promise.all([tour(0),tour(1)]).catch(e=>{console.error(e);process.exitCode=1;});
