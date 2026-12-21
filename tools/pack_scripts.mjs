// The life pack keeps its original entry point. Standalone packs follow
// static imports, without evaluating BP scripts or rewriting their handlers.
import { readFileSync } from "node:fs";
import { posix as path } from "node:path";
import { parse } from "acorn";
import { readPairs } from "./material_scripts.mjs";

const main = "scripts/main.js";
const registry = "scripts/model_materials.js";
const owners = new Map([
    ["scripts/ctm.js", ["CTM"]],
    ["scripts/terrain_placement.js", ["CTM"]],
    ["scripts/masonry_walls.js", ["3D"]],
    ["scripts/rail.js", ["3D"]],
    ["scripts/placement.js", ["3D"]],
    ["scripts/model_placement.js", ["3D", "CTM"]],
]);
const { sources, targets } = JSON.parse(readFileSync(0, "utf8"));
const modules = new Map();
function syntax(file) {
    if (!modules.has(file)) {
        if (!Object.hasOwn(sources, file)) throw Error("Missing BP module " + file);
        modules.set(file, parse(sources[file], {ecmaVersion: "latest", sourceType: "module"}).body);
    }
    return modules.get(file);
}
function resolve(file, spec) {
    if (spec === "@minecraft/server" || spec === "@minecraft/server-ui") return null;
    if (!spec.startsWith(".")) throw Error("Unexpected BP import " + spec + " in " + file);
    return path.join(path.dirname(file), spec);
}

const entries = syntax(main).map(node => {
    if (node.type !== "ImportDeclaration" || node.specifiers.length)
        throw Error(main + " must only contain side-effect imports");
    const file = resolve(main, node.source.value);
    if (!file) throw Error("Expected a local entry module in " + main);
    return {file, source: sources[main].slice(node.start, node.end)};
});
for (const file of owners.keys()) {
    if (!entries.some(entry => entry.file === file)) throw Error("Missing startup import " + file);
}
const pairs = readPairs(sources[registry]);
const table = syntax(registry).flatMap(node => node.declaration?.declarations ?? [])
    .find(decl => decl.id.name === "materialPairs").init;
const rows = JSON.parse(sources[registry].slice(table.start, table.end));
const mapping = new Map();
const assigned = new Set();
for (const kind of ["CTM", "3D"]) {
    const blocks = new Set(targets[kind]);
    // Every disguised block must have an inventory route. Single slab
    // ingredients remain native and are never mapped to double slab items.
    mapping.set(kind, rows.filter(([source, primary]) => {
        if (!blocks.has(primary)) return false;
        for (const id of pairs.get(source).slice(1)) {
            if (!blocks.delete(id)) throw Error("Missing " + kind + " variant " + id);
            if (assigned.has(id)) throw Error("Multiple packs own " + id);
            assigned.add(id);
        }
        return true;
    }));
    if (blocks.size) throw Error("Unmapped " + kind + " models: " + [...blocks].join(", "));
}
for (const id of targets.CIT) {
    if (assigned.has(id)) throw Error("CIT overlaps a model pack at " + id);
}
if (mapping.get("CTM").length + mapping.get("3D").length !== rows.length)
    throw Error("Every vanilla material must have one owner");

function standalone(kind) {
    const roots = entries.filter(({file}) => (owners.get(file) ?? ["CIT"]).includes(kind));
    const files = { [main]: roots.map(root => root.source).join("\n") + "\n" };
    function visit(file) {
        if (Object.hasOwn(files, file)) return;
        if (owners.has(file) && !owners.get(file).includes(kind))
            throw Error(kind + " imports a foreign event handler " + file);
        const body = syntax(file);
        files[file] = sources[file];
        for (const node of body) {
            if (!node.source) continue;
            const dependency = resolve(file, node.source.value);
            if (dependency) visit(dependency);
        }
    }
    for (const root of roots) visit(root.file);
    if (Object.hasOwn(files, registry)) {
        // Only the literal table changes. For a CIT ingredient helper an
        // empty table leaves vanilla IDs intact without activating placers.
        files[registry] = sources[registry].slice(0, table.start)
            + JSON.stringify(mapping.get(kind) ?? []) + sources[registry].slice(table.end);
    }
    return files;
}
process.stdout.write(JSON.stringify(Object.fromEntries(
    ["CTM", "3D", "CIT"].map(kind => [kind, standalone(kind)])
)));
