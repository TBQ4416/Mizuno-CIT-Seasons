const { test } = require('node:test');
const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const { createHash } = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { PNG } = require('pngjs');

const script = path.join(__dirname,'pack_icon.cjs');
const pack = dir => path.resolve(__dirname,'../packs',dir);
const model = name => pack('RP/models/blocks/mzc/'+name+'.geo.json');
const block = name => pack('BP/blocks/'+name+'.json');

function fixture(t) {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(),'mizuno-icon-'));
    t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
    function run(...args) {
        return spawnSync(process.execPath,[script,...args],{cwd:dir,encoding:'utf8'});
    }
    function render(...args) {
        const result = run(...args);
        assert.equal(result.status,0,result.stderr);
        const png = PNG.sync.read(fs.readFileSync(result.stdout.trim()));
        assert.equal(png.width,128);
        assert.equal(png.height,128);
        return png.data;
    }
    return {dir,run,render};
}

test('raw geometry and block inputs match the approved CTM and 3D pixel grids',t=>{
    const {render}=fixture(t);
    // Compare decoded pixels so PNG compression differences between Node builds are harmless.
    for (const [title,geo,id,digest] of [
        ['CTM','connected_glass','glass_blue','f350846c5862256cda934dd2213d565edf446dbf18a477471315723941564d7b'],
        ['3D','je_bookshelf','je_bookshelf','c108146fa16089b554329d7d920ac85104a44fbe4aabbf19bcf9096427b9f0ff'],
    ]) {
        const pixels=render(title,model(geo));
        assert.equal(createHash('sha256').update(pixels).digest('hex'),digest);
        assert.deepEqual(render(title,block(id),'nested/pack_icon.png'),pixels);
    }
});

test('a shared model can select a different material, while a new title changes only the plate',t=>{
    const {render}=fixture(t);
    const blue=render('CTM',model('connected_glass'));
    const red=render('CTM',model('connected_glass'),'--block',block('glass_red'));
    const renamed=render('Red-2',block('glass_red'));
    const plate=96*128*4;
    assert.notDeepEqual(blue.subarray(0,plate),red.subarray(0,plate));
    assert.deepEqual(renamed.subarray(0,plate),red.subarray(0,plate));
    assert.notDeepEqual(renamed.subarray(plate),red.subarray(plate));
});

test('an exported geometry can supply a PNG outside the repository and rotate around Y',t=>{
    const {dir,render}=fixture(t);
    fs.copyFileSync(model('apple_0'),path.join(dir,'fruit.geo.json'));
    const atlas=JSON.parse(fs.readFileSync(pack('RP/textures/terrain_texture.json'),'utf8'));
    const texture=pack('RP/'+atlas.texture_data.mzc_cit_apple_0.textures[0]+'.png');
    const original=render('CIT',model('apple_0'));
    const turned=render('CIT','fruit.geo.json','--texture',texture,'--yaw','180');
    assert.notDeepEqual(original,turned);
    assert.deepEqual(render('CIT',block('apple_0'),'--yaw','180'),turned);
});

test('bad input fails without replacing an existing icon',t=>{
    const {dir,run}=fixture(t);
    const file=path.join(dir,'pack_icon.png');
    fs.writeFileSync(file,'keep');
    fs.copyFileSync(model('apple_0'),path.join(dir,'fruit.geo.json'));
    for (const args of [
        ['标题',model('apple_0')],
        ['ABCDEFGHIJKLM',model('apple_0')],
        ['CIT','fruit.geo.json'],
        ['CIT',model('apple_0'),'--block',block('glass_blue')],
        ['CIT',model('apple_0'),'--yaw','bad'],
    ]) {
        const result=run(...args);
        assert.equal(result.status,1);
        assert.ok(result.stderr.trim());
        assert.equal(fs.readFileSync(file,'utf8'),'keep');
    }
});
