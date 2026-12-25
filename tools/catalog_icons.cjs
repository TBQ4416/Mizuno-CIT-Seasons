#!/usr/bin/env node
// Render transparent, orthographic inventory thumbnails for new catalogue entries.
const fs = require('node:fs');
const path = require('node:path');
const {PNG} = require('pngjs');
const {mesh} = require('./pack_icon.cjs');

const root = path.resolve(__dirname, '../packs');
const json = filename => JSON.parse(fs.readFileSync(path.join(root, filename), 'utf8'));
const atlas = json('RP/textures/terrain_texture.json').texture_data;
const cache = new Map();

function itemModel(key) {
    if (!/^[a-z0-9_]+$/.test(key)) throw Error('Invalid catalogue key: ' + key);
    const block = json('BP/blocks/' + key + '.json')['minecraft:block'];
    const c = block.components, visual = c['minecraft:item_visual'];
    const geometry = visual?.geometry ?? c['minecraft:geometry'];
    const id = geometry.identifier ?? geometry;
    const stem = id.split('.').at(-1);
    const geo = json('RP/models/blocks/mzc/' + stem + '.geo.json')['minecraft:geometry']
        .find(g => g.description.identifier === id);
    if (!geo) throw Error('No inventory geometry: ' + key);
    const slots = visual?.material_instances ?? c['minecraft:material_instances'];
    function material(slot) {
        const tile = (slots[slot] ?? slots['*']).texture;
        if (!cache.has(tile)) {
            const tiles = atlas[tile].textures;
            const first = Array.isArray(tiles) ? tiles[0] : tiles;
            const src = first.variations?.[0]?.path ?? first.path ?? first;
            cache.set(tile, PNG.sync.read(fs.readFileSync(path.join(root, 'RP', src + '.png'))));
        }
        return cache.get(tile);
    }
    return {geo, material};
}

function thumbnail(key) {
    const model = itemModel(key);
    const wall = model.geo.description.identifier === 'geometry.mzc.je_masonry_wall_inventory';
    const {faces} = mesh(model, wall ? 90 : 0);
    // Fit the same 162 px silhouette used by the archived 180 px thumbnails.
    const angle = Math.PI / 180, yaw = (wall ? 25 : 32) * angle, pitch = (wall ? 22 : 28) * angle;
    const s = Math.sin(yaw), c = Math.cos(yaw), a = Math.sin(pitch), b = Math.cos(pitch);
    const project = ([x,y,z]) => [x*c+z*s, (x*s-z*c)*a-y*b, (x*s-z*c)*b+y*a];
    const planes = faces.filter(f => project(f.normal)[2] > 1e-6).map(f =>
        ({o: project(f.o), u: project(f.u), v: project(f.v), color: f.color}));
    const xs = [], ys = [];
    for (const {o,u,v} of planes) for (const i of [0,1]) for (const j of [0,1]) {
        xs.push(o[0]+i*u[0]+j*v[0]);
        ys.push(o[1]+i*u[1]+j*v[1]);
    }
    const cx = (Math.max(...xs)+Math.min(...xs))/2, cy = (Math.max(...ys)+Math.min(...ys))/2;
    const scale = 162 / Math.max(Math.max(...xs)-Math.min(...xs),Math.max(...ys)-Math.min(...ys));
    const image = new PNG({width:180, height:180});
    const depth = new Float64Array(180*180).fill(-Infinity);
    let painted = false;
    for (const {o,u,v,color} of planes) {
        // Invert the two screen-space face axes. Sample exactly one texel at
        // each pixel centre so edges stay sharp on any display density.
        const det = u[0]*v[1]-u[1]*v[0];
        if (Math.abs(det)<1e-9) continue;
        for (let y=0;y<180;y++) for (let x=0;x<180;x++) {
            const dx = (x-89.5)/scale+cx-o[0], dy = (y-89.5)/scale+cy-o[1];
            const i = (dx*v[1]-dy*v[0])/det, j = (dy*u[0]-dx*u[1])/det;
            if (i<0 || j<0 || i>=1 || j>=1) continue;
            const index = y*180+x, z = o[2]+i*u[2]+j*v[2];
            if (z<=depth[index]) continue;
            const rgba = color(i,j);
            if (!rgba) continue;
            image.data.set(rgba,index*4);
            depth[index] = z;
            painted = true;
        }
    }
    if (!painted) throw Error('Empty catalogue thumbnail: ' + key);
    return PNG.sync.write(image).toString('base64');
}

const keys = process.argv.slice(2);
process.stdout.write(JSON.stringify(Object.fromEntries(keys.map(key => [key,thumbnail(key)]))));
