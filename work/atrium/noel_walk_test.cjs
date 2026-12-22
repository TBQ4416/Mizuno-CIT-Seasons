// Offline regression check of the shipped path code. Run after noel.py guide.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');

const scripts = path.join(__dirname, 'build/noel/guide/scripts');
const read = name => fs.readFileSync(path.join(scripts, name+'.js'), 'utf8');
const dance = read('dance').replace(/^export /gm, '');
const streets = dance+'\n'+read('streets')
    .replace(/^import .*$/gm, '').replace(/^export \{.*$/gm, '').replace(/^export /gm, '');
const live = read('life');
assert.equal(live.replaceAll('\r\n','\n'), fs.readFileSync(path.join(__dirname,'noel_life.js'),'utf8').replaceAll('\r\n','\n'), 'Rebuild the guide first');
const body = live.replace(/^import .*$/gm,'').replace(/^export /gm,'');
const {walkers,pose} = vm.runInNewContext(streets+'\n'+body+'\n({walkers,pose})', {
    system:{runInterval(){}}, world:{beforeEvents:{playerInteractWithEntity:{subscribe(){}}}}
});
assert.equal(walkers.length,36);
assert.equal(new Set(walkers.map(a=>a.skin)).size,36);
let minimum=Infinity, frames=0;
for(let i=0;i<walkers.length;i+=2){
    const a=walkers[i], b=walkers[i+1];
    assert.equal(a.walk,b.walk);
    assert.equal(a.rest,b.rest);
    const active=new Set(),stopped=new Set();
    for(let t=0;t<=2*(a.walk+a.rest);t++){
        for(const w of [a,b]){
            const before=w.pos;
            pose(w,t);
            const {x,y,z}=w.pos;
            assert.equal(y,64);
            assert(Math.abs(x)<150&&Math.abs(z)<150);
            assert(Number.isFinite(w.yaw));
            if(before){
                const distance=Math.hypot(x-before.x,z-before.z);
                assert(distance<=.09,"jump on route "+i/2);
                if(distance>.01)active.add(w.skin);
                if(distance===0&&w.mode===0)stopped.add(w.skin);
            }
        }
        const gap=Math.hypot(a.pos.x-b.pos.x,a.pos.z-b.pos.z);
        minimum=Math.min(minimum,gap);
        assert(gap>=.90,"walkers overlap on route "+i/2+" tick "+t);
        frames++;
    }
    assert.equal(active.size,2);
    assert.equal(stopped.size,2);
}
console.log('36 walkers, 18 return trips, '+frames+' ticks, minimum gap '+minimum.toFixed(3)+' blocks');
