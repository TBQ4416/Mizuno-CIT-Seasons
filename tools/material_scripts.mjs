// Rewrite only ingredient reads. Never duplicate a function, listener, output or item mutation.
import {parse} from "acorn";
import {ancestor} from "acorn-walk";
import path from "node:path";

const parseModule = source => parse(source, {ecmaVersion: "latest", sourceType: "module", locations: true});

// Inspect the data without importing or executing code from a behavior pack.
export function readPairs(source) {
    const decls = parseModule(source).body
        .filter(n => n.type === "ExportNamedDeclaration")
        .flatMap(n => n.declaration?.declarations ?? []);
    const table = decls.find(d => d.id.name === "materialPairs")?.init;
    if (table?.type !== "ArrayExpression") throw Error("缺少导出的 materialPairs 原料对照表");
    const rows = JSON.parse(source.slice(table.start, table.end));
    const ids = new Map();
    for (const [base, model, count = 1] of rows) {
        if (!/^minecraft:[\w.]+$/.test(base) || !/^mzc:[\w.]+$/.test(model) ||
            !Number.isInteger(count) || count < 1 || count > 256) throw Error("无效的材料映射 " + base);
        const options = [base, ...Array.from({length:count}, (_,i) => i ? model+"_"+i : model)];
        for (const id of options) {
            if (ids.has(id)) throw Error("重复材料 ID " + id);
            ids.set(id, options);
        }
    }
    return ids;
}

const unwrap = n => n?.type === "ChainExpression" ? n.expression : n;
const field = n => !n?.computed ? n?.property?.name : n.property?.value;
function itemId(node) {
    const n = unwrap(node);
    if (n.type === "Identifier") return /^(?:held|stack|ingredient|material|input|item)(?:Type)?Id$/i.test(n.name);
    if (n.type !== "MemberExpression" || field(n) !== "typeId") return false;
    const owner = unwrap(n.object);
    if (owner.type === "CallExpression") return /^(getItem|getSlot|getEquipment)$/.test(field(owner.callee));
    return /(?:item|stack|slot|held|hand|ingredient|material|input)(?:beforeBreak|afterBreak|before|after)?$/i.test(owner.name ?? field(owner) ?? "");
}

export function adaptScript(source, modulePath, ids) {
    const tree = parseModule(source);
    const edits = [];
    const text = n => source.slice(n.start,n.end);
    const needs = n => n?.type === "Literal" && ids.has(n.value);
    const file = path.posix.relative(path.posix.dirname(modulePath),"model_materials.js");
    const spec = file.startsWith(".") ? file : "./"+file;
    const alias = "__mzcIngredients";
    const imported = tree.body.some(n => n.type === "ImportDeclaration" &&
        n.source.value === spec && n.specifiers.some(s => s.type === "ImportNamespaceSpecifier" && s.local.name === alias));
    const lines = source.split(/\r?\n/);
    function replace(n, value) {
        if (lines[n.loc.start.line-1].includes("mzc:exact-id")) return;
        edits.push({start:n.start,end:n.end,value});
    }
    // Local aliases are restricted to an unambiguous const in the same block.
    // Avoid guessing through function arguments or dynamic lookups.
    const scopes = new Map(), branches = new Map();
    const scopeOf = nodes => nodes.findLast(x => x.type==="BlockStatement" || x.type==="Program");
    ancestor(tree,{
        VariableDeclaration(n, nodes) {
            if (n.kind!=="const") return;
            const scope = scopeOf(nodes);
            if (!scopes.has(scope)) scopes.set(scope,new Map());
            for (const {id,init} of n.declarations)
                if (id.type==="Identifier" && init) scopes.get(scope).set(id.name,init);
        }
    });
    const local = (n,nodes) => n.type==="Identifier" ? scopes.get(scopeOf(nodes))?.get(n.name) ?? n : n;
    ancestor(tree,{
        BinaryExpression(n, nodes) {
            if (!["==","===","!=","!=="].includes(n.operator)) return;
            if (lines[n.loc.start.line-1].includes("mzc:exact-id")) return;
            const [item, expected] = needs(local(n.left,nodes)) ? [n.right,n.left] : [n.left,n.right];
            const value = local(expected,nodes);
            if (!needs(value) || !itemId(local(item,nodes))) return;
            // Do not let two pre-existing handlers for the same material both
            // fire after a rewrite. Ask for one explicit predicate instead.
            const owner = nodes.findLast(x=>/Function/.test(x.type)) ?? tree;
            const key = [owner.start,text(item),ids.get(value.value)[0]].join(" ");
            if (branches.has(key) && branches.get(key)!==value.value)
                throw Error(modulePath+" 有重复的原料分支，请合并为一次 isMaterial 判断或标注 mzc:exact-id");
            branches.set(key,value.value);
            const negative = n.operator.startsWith("!") ? "!" : "";
            replace(n, negative+alias+".isMaterial("+text(item)+", "+text(expected)+")");
        },
        CallExpression(n, nodes) {
            const receiver = n.callee.object;
            const method = field(n.callee);
            if (!receiver || !["includes","has"].includes(method) || n.arguments.length!==1 ||
                !itemId(local(n.arguments[0],nodes))) return;
            const value = local(receiver,nodes);
            const array = method==="includes" ? value :
                value.type==="NewExpression" && value.callee.name==="Set" ? value.arguments[0] : undefined;
            if (array?.type !== "ArrayExpression" ||
                !array.elements.every(e => e?.type === "Literal" && typeof e.value === "string") ||
                !array.elements.some(needs)) return;
            // Use the current collection; it may have changed since its declaration.
            replace(n, alias+".materialIds(..."+text(receiver)+").includes("+text(n.arguments[0])+")");
        },
        Property(n,nodes) {
            const key = n.key.name ?? n.key.value;
            const isFilter = key==="includeItems" || (key==="includeTypes" &&
                nodes.some(p=>p.type==="Property" && (p.key.name ?? p.key.value)==="itemFilter"));
            if (isFilter && n.value.type==="ArrayExpression" && n.value.elements.some(needs))
                replace(n.value,alias+".materialIds(..."+text(n.value)+")");
        },
        SwitchStatement(n,nodes) {
            if (!itemId(local(n.discriminant,nodes)) || !n.cases.some(c=>needs(c.test))) return;
            const cases = new Set();
            for (const c of n.cases) {
                if (!needs(c.test)) continue;
                const canonical = ids.get(c.test.value)[0];
                if (cases.has(canonical)) throw Error(modulePath+" 同一原料有多个 case，请手动合并 "+canonical);
                cases.add(canonical);
            }
            if (lines[n.loc.start.line-1].includes("mzc:exact-id")) return;
            replace(n.discriminant, alias+".materialId("+text(n.discriminant)+")");
            for (const c of n.cases) if (needs(c.test)) {
                const canonical = ids.get(c.test.value)[0];
                if (canonical!==c.test.value) replace(c.test, JSON.stringify(canonical));
            }
        }
    });
    if (!edits.length) return source;
    if (!imported && source.includes(alias)) throw Error(modulePath+" 存在同名变量 "+alias);
    let output = source;
    let cursor = source.length;
    for (const {start,end,value} of edits.sort((a,b)=>b.start-a.start)) {
        if (end>cursor) throw Error(modulePath+" 含有嵌套原料表达式，请直接调用 isMaterial");
        cursor=start;
        output = output.slice(0,start)+value+output.slice(end);
    }
    if (!imported) {
        const newline = source.includes("\r\n") ? "\r\n" : "\n";
        output = "import * as "+alias+" from "+JSON.stringify(spec)+";"+newline+output;
    }
    parseModule(output);
    return output;
}
