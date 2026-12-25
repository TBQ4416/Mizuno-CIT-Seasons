// Run from npm or the packager. No JavaScript from the pack is evaluated.
import {createHash} from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";
import {parseArgs} from "node:util";
import {readPairs, adaptScript} from "./material_scripts.mjs";

const tools = path.dirname(fileURLToPath(import.meta.url));
const stock = path.join(tools,"vanilla_recipe_inputs.json");
const read = file => fs.readFileSync(file,"utf8").replace(/^\uFEFF/,"");
const json = file => JSON.parse(read(file));
const digest = text => createHash("sha256").update(text).digest("hex").slice(0,16);
const fullId = id => id.includes(":") ? id : "minecraft:"+id;
const cmp = (a,b) => a<b ? -1 : a>b ? 1 : 0;
const stringify = x => JSON.stringify(x)+"\n";
function files(root, suffix) {
    return fs.readdirSync(root,{withFileTypes:true}).sort((a,b)=>cmp(a.name,b.name)).flatMap(entry=>{
        const child = path.join(root,entry.name);
        if (entry.isSymbolicLink()) throw Error("不跟随链接 "+child);
        return entry.isDirectory() ? files(child,suffix) : entry.name.endsWith(suffix) ? [child] : [];
    });
}
function recipe(doc) {
    const kind = Object.keys(doc).find(k=>k.startsWith("minecraft:recipe_"));
    if (!kind || !doc[kind]?.description?.identifier) throw Error("无法识别配方类型或标识符");
    return doc[kind];
}

// Visit only typed inputs. Never rewrite result, output, pattern symbols, tags or metadata.
function visitInputs(r, convert) {
    const item = value => {
        if (typeof value === "string") return convert(value);
        if (Array.isArray(value)) return value.map(item);
        if (value && typeof value.item === "string") value.item = convert(value.item);
        return value;
    };
    for (const k of Object.keys(r.key ?? {})) r.key[k] = item(r.key[k]);
    for (const field of ["ingredients","input","base","addition","template","reagent"]) {
        if (Object.hasOwn(r,field)) r[field] = item(r[field]);
    }
}
function mapped(doc, ids, choose) {
    const out = structuredClone(doc), r = recipe(out), touched = new Set(), sides = new Set();
    visitInputs(r, id=>{
        const options = ids.get(fullId(id));
        if (!options) return id;
        touched.add(options);
        sides.add(fullId(id)===options[0] ? 0 : 1);
        return choose(options);
    });
    if (!touched.size) return null;
    if (Array.isArray(r.unlock)) for (const trigger of r.unlock) {
        if (!trigger?.item) continue;
        const group = ids.get(fullId(trigger.item));
        if (touched.has(group)) trigger.item = choose(group);
    }
    return {out,touched,sides};
}

// Equal material layouts with identical outputs need only one record even when
// the author supplied both sides explicitly or used a different unlock.
function signature(doc) {
    const copy = structuredClone(doc), r = recipe(copy);
    delete copy.format_version;
    delete r.description;
    delete r.unlock;
    visitInputs(r,fullId);
    if (r.ingredients) r.ingredients.sort((a,b)=>cmp(JSON.stringify(a),JSON.stringify(b)));
    const sort = x => Array.isArray(x) ? x.map(sort) :
        x && typeof x === "object" ? Object.fromEntries(Object.keys(x).sort().map(k=>[k,sort(x[k])])) : x;
    return JSON.stringify(sort(copy));
}
function companionPath(doc) {
    const key = recipe(doc).description.identifier.slice(4);
    return "recipes/mzc_pairs/"+key+"_"+digest(stringify(doc))+".json";
}
function atomic(file, data) {
    fs.mkdirSync(path.dirname(file),{recursive:true});
    const temp = file+"."+process.pid+".writing";
    fs.writeFileSync(temp,data,{flag:"wx"});
    try { fs.renameSync(temp,file); }
    finally { if (fs.existsSync(temp)) fs.unlinkSync(temp); }
}

export function sync(bp, {check=false, catalog=stock, scripts=true}={}) {
    bp = fs.realpathSync(bp);
    const at = rel => path.join(bp,rel);
    const relative = f => path.relative(bp,f).split(path.sep).join("/");
    const source = at("scripts/model_materials.js");
    const ids = readPairs(read(source));
    const plans = new Map(), previous = new Map(), manual = [], identifiers = new Set(), signatures = new Set();
    const scriptOriginals = new Map();
    const stockDocs = json(catalog);
    const generated = new Map();
    const reserve = (id,where) => {
        if (identifiers.has(id)) throw Error("重复配方 ID "+id+" "+where);
        identifiers.add(id);
    };
    // Bedrock already loads the vanilla member of each pair.
    for (const doc of stockDocs) {
        const sourceId = recipe(doc).description.identifier;
        if (!/^minecraft:[a-z0-9_.-]+$/.test(sourceId)) throw Error("原版配方标识符无效 "+sourceId);
        signatures.add(signature(doc));
        const first = mapped(doc,ids,row=>row[1]);
        if (!first) continue;
        const add = (output,suffix) => {
            const key = sourceId.slice(10)+suffix;
            recipe(output).description.identifier = "mzc:compat_"+key;
            if (generated.has("recipes/mzc_compat_"+key+".json")) throw Error("重复内置配方 "+key);
            generated.set("recipes/mzc_compat_"+key+".json",output);
        };
        add(first.out,"");
        // Normally carried items use the primary ID. Older containers or a
        // crafter may still hold an exact placed model, such as bookshelf_2.
        for (const group of first.touched) for (const other of group.slice(2)) {
            add(mapped(doc,ids,row=>row===group ? other : row[1]).out,"__"+other.slice(4));
        }
    }
    for (const file of files(at("recipes"),".json")) {
        const where = relative(file);
        let doc,id;
        try { doc=json(file); id=recipe(doc).description.identifier; }
        catch (e) { throw Error(where+" "+e.message); }
        if (where.startsWith("recipes/mzc_pairs/")) {
            if (!/^mzc:pair_[a-f0-9]{16}$/.test(id) || companionPath(doc)!==where)
                throw Error("自动目录中有手写或被改过的文件，请先移到 recipes 根目录并改用独立 ID "+where);
            previous.set(where,read(file));
        } else if (generated.has(where)) {
            if (recipe(generated.get(where)).description.identifier !== id) throw Error("生成目标已有其他配方 "+where);
        } else {
            reserve(id,where);
            manual.push([where,doc]);
            signatures.add(signature(doc));
        }
    }
    for (const [where,doc] of generated) {
        reserve(recipe(doc).description.identifier,where);
        const sig = signature(doc);
        if (signatures.has(sig)) throw Error("已有与内置兼容配方相同的输入和输出 "+where);
        signatures.add(sig);
        if (!fs.existsSync(at(where)) || stringify(json(at(where)))!==stringify(doc))
            plans.set(where,stringify(doc));
    }
    let companions=0;
    // A hand-authored alternate model already represents the custom side.
    // Do not manufacture a third recipe if its vanilla counterpart also exists.
    for (const [,doc] of manual) {
        const model = mapped(doc,ids,row=>row[1]);
        if (model?.sides.size===1 && model.sides.has(1)) signatures.add(signature(model.out));
    }
    for (const [,doc] of manual) {
        for (const [name,index] of [["vanilla",0],["model",1]]) {
            const result = mapped(doc,ids,row=>row[index]);
            if (!result || (result.sides.size===1 && result.sides.has(index))) continue;
            const sig = signature(result.out);
            if (signatures.has(sig)) continue;
            signatures.add(sig);
            const id = "mzc:pair_"+digest(recipe(doc).description.identifier+"/"+name);
            reserve(id,"自动配方");
            recipe(result.out).description.identifier = id;
            const where = companionPath(result.out);
            if (!previous.has(where)) plans.set(where,stringify(result.out));
            previous.delete(where);
            companions++;
        }
    }
    if (scripts) for (const file of files(at("scripts"),".js")) {
        if (file===source) continue;
        const raw = read(file), where = relative(file);
        const output = adaptScript(raw,where.slice(8),ids);
        if (output!==raw) {
            scriptOriginals.set(where,raw);
            plans.set(where,output);
        }
    }
    const todo = [...plans.keys(), ...previous.keys()];
    if (!check) {
        for (const [rel,value] of plans) {
            if (scriptOriginals.has(rel) && read(at(rel))!==scriptOriginals.get(rel))
                throw Error("脚本已修改，请重新同步 "+rel);
            atomic(at(rel),value);
        }
        // Only delete exact, unmodified files generated under our own namespace.
        for (const [rel,before] of previous) {
            if (read(at(rel))!==before) throw Error("文件已改动 "+rel);
            fs.unlinkSync(at(rel));
        }
    }
    return {stock:generated.size,companions,manual:manual.length,todo};
}

function run() {
    const {values:o} = parseArgs({options:{
        bp:{type:"string"},check:{type:"boolean"},watch:{type:"boolean"},repo:{type:"boolean"}
    }});
    const dev = path.join(process.env.APPDATA ?? "", "Minecraft Bedrock/Users/Shared/games/com.mojang/development_behavior_packs/MizunoSeasonsDev");
    const bp = path.resolve(o.bp ?? (o.repo ? path.join(tools,"../packs/BP") : dev));
    if (o.watch && o.check) throw Error("请选择 --watch 或 --check");
    function update() {
        const {stock,companions,manual,todo} = sync(bp,{check:o.check});
        console.log(bp+"\n内置配方兼容 "+stock+"，手写 "+manual+"，补充配方 "+companions+
            (o.check ? "，待同步 " : "，已变更 ")+todo.length);
        for (const rel of todo) console.log("  "+rel);
        if (o.check && todo.length) process.exitCode=1;
    }
    if (!o.watch) return update();
    let timer;
    const schedule = ()=> {
        clearTimeout(timer);
        timer=setTimeout(()=>{ try {update();} catch(e){console.error(e.message);} },350);
    };
    for (const name of ["recipes","scripts"]) fs.watch(path.join(bp,name),{recursive:true},(_,file)=>{
        if (!file || /\.(json|js)$/i.test(file)) schedule();
    });
    console.log("监听配方与材料脚本，按 Ctrl+C 退出");
    try { update(); } catch (e) { console.error(e.message); }
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
    try { run(); } catch(e) { console.error(e.message); process.exitCode=1; }
}
