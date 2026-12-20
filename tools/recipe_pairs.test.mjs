import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import {sync} from "./sync_recipes.mjs";
import {readPairs, adaptScript} from "./material_scripts.mjs";

const table = 'export const materialPairs = [["minecraft:bookshelf","mzc:je_bookshelf",3],["minecraft:oak_fence","mzc:je_oak_fence"]];';
const groups = readPairs(table);
const kind = "minecraft:recipe_shapeless";
function fixture(t) {
    const root = fs.mkdtempSync(path.join(os.tmpdir(),"mzc-pair-test-"));
    const file = p=>path.join(root,p);
    t.after(()=>{
        const dir = fs.realpathSync(root);
        assert.equal(path.dirname(dir),fs.realpathSync(os.tmpdir()));
        assert.match(path.basename(dir),/^mzc-pair-test-[a-zA-Z0-9]+$/);
        fs.rmSync(dir,{recursive:true});
    });
    for (const p of ["scripts","recipes/nested"]) fs.mkdirSync(file(p),{recursive:true});
    fs.writeFileSync(file("scripts/model_materials.js"),table);
    const catalog = file("catalog.json");
    fs.writeFileSync(catalog,"[]");
    const pairs = ()=>fs.readdirSync(file("recipes/mzc_pairs")).map(p=>file("recipes/mzc_pairs/"+p));
    const run = options=>sync(root,{catalog,...options});
    const put = (p,doc)=>fs.writeFileSync(file(p),JSON.stringify(doc));
    return {root,file,run,put,pairs};
}
const json = p=>JSON.parse(fs.readFileSync(p,"utf8"));

test("双原料、解锁和产物，重复执行、改动和移除源文件",t=>{
    const {file,put,pairs,run}=fixture(t);
    const doc={format_version:"1.26.70",[kind]:{
        description:{identifier:"mzc:demo"},tags:["crafting_table"],
        ingredients:[{item:"minecraft:oak_fence",count:2},{item:"minecraft:bookshelf"},{tag:"minecraft:planks"}],
        unlock:[{item:"minecraft:bookshelf"},{item:"minecraft:book"}],
        result:{item:"minecraft:bookshelf",count:3}
    }};
    put("recipes/nested/example.json",doc);
    assert.equal(run({check:true}).todo.length,1);
    assert.equal(fs.existsSync(file("recipes/mzc_pairs")),false);
    assert.equal(run().companions,1);
    const paired=json(pairs()[0])[kind];
    assert.deepEqual(paired.ingredients,[{item:"mzc:je_oak_fence",count:2},{item:"mzc:je_bookshelf"},{tag:"minecraft:planks"}]);
    assert.deepEqual(paired.unlock,[{item:"mzc:je_bookshelf"},{item:"minecraft:book"}]);
    assert.deepEqual(paired.result,doc[kind].result);
    assert.notEqual(paired.description.identifier,doc[kind].description.identifier);
    assert.deepEqual(run().todo,[]);
    doc[kind].result.count=2;
    put("recipes/nested/example.json",doc);
    run();
    assert.equal(pairs().length,1);
    assert.equal(json(pairs()[0])[kind].result.count,2);
    assert.deepEqual(json(file("recipes/nested/example.json")),doc);
    fs.unlinkSync(file("recipes/nested/example.json"));
    run();
    assert.deepEqual(pairs(),[]);
});

test("反向转换自定义原料，跳过纯产物和已有的对照配方",t=>{
    const {run,put,pairs}=fixture(t);
    const oven=(id,input)=>({"minecraft:recipe_furnace":{description:{identifier:id},input,output:"mzc:je_bookshelf",tags:["furnace"]}});
    put("recipes/a.json",oven("mzc:a","mzc:je_bookshelf_2"));
    put("recipes/b.json",oven("mzc:b","minecraft:coal"));
    assert.equal(run().companions,1);
    const r=json(pairs()[0])["minecraft:recipe_furnace"];
    assert.equal(r.input,"minecraft:bookshelf");
    assert.equal(r.output,"mzc:je_bookshelf");
    put("recipes/c.json",oven("mzc:c","minecraft:bookshelf"));
    assert.equal(run().companions,0);
    assert.deepEqual(pairs(),[]);
});

test("拒绝重复标识符，保护修改过的自动文件",t=>{
    const {run,put,pairs}=fixture(t);
    const doc={[kind]:{description:{identifier:"mzc:x"},ingredients:[{item:"minecraft:bookshelf"}],result:{item:"minecraft:book"}}};
    put("recipes/x.json",doc);run();
    put("recipes/y.json",doc);
    assert.throws(()=>run(),/重复配方/);
    const p=pairs()[0],copy=json(p);
    copy[kind].result.count=4;
    fs.writeFileSync(p,JSON.stringify(copy));
    assert.throws(()=>run(),/改过的文件/);
    assert.deepEqual(json(p),copy);
});

test("内置讲台只生成三个模型版本，不重复生成原版",t=>{
    const {root}=fixture(t);
    const first=sync(root);
    assert.equal(first.stock,12);
    assert.equal(first.todo.length,12);
    assert.equal(sync(root,{check:true}).todo.length,0);
});

test("脚本只改原料判断，保留事件注册、方块、注释和产物",()=>{
    const source=`events.subscribe(e=>{
        const id=e.itemStack?.typeId;
        if (id==="minecraft:bookshelf") craft();
        if (block.typeId==="minecraft:oak_fence") keep();
        if (["minecraft:oak_fence","minecraft:stick"].includes(e.itemStack.typeId)) use();
        const materials=new Set(["minecraft:oak_fence"]);
        if (materials.has(id)) show();
        return new ItemStack("minecraft:bookshelf");
    },{includeItems:["minecraft:bookshelf"]});
    // if (item.typeId==="minecraft:bookshelf") skip();
    `;
    const out=adaptScript(source,"sub/recipe.js",groups);
    assert.equal(adaptScript(out,"sub/recipe.js",groups),out);
    assert.match(out,/from "\.\.\/model_materials.js"/);
    assert.equal(out.match(/events\.subscribe/g).length,1);
    assert.equal(out.match(/craft\(\)/g).length,1);
    assert.equal(out.match(/\.materialIds\(/g).length,3);
    assert.ok(out.includes('materialIds(...materials).includes(id)'));
    assert.ok(out.includes('isMaterial(id, "minecraft:bookshelf")'));
    for(const s of ['block.typeId==="minecraft:oak_fence"','new ItemStack("minecraft:bookshelf")','// if (item.typeId===']) assert.ok(out.includes(s));
});

test("同原料多分支不擅自合并，switch 单次匹配主款和变体",()=>{
    const code='if(item.typeId==="minecraft:bookshelf") f(); if(item.typeId==="mzc:je_bookshelf") g();';
    assert.throws(()=>adaptScript(code,"a.js",groups),/重复的原料分支/);
    const src='function test(stack){switch (stack.typeId){case "mzc:je_bookshelf": return 1;default:return 0}}';
    const out=adaptScript(src,"a.js",groups);
    assert.ok(out.includes('materialId(stack.typeId)'));
    assert.ok(out.includes('case "minecraft:bookshelf"'));
    assert.equal(adaptScript(out,"a.js",groups),out);
});
