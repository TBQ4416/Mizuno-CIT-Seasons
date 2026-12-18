// node --experimental-vm-modules work/atrium/chalkcheck.mjs
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
const read=file=>fs.readFileSync(new URL("../../packs/"+file,import.meta.url),"utf8");
const world={beforeEvents:{playerInteractWithBlock:{subscribe(){}}},
    afterEvents:new Proxy({},{get:()=>({subscribe(){}})})};
const api={world,system:{runInterval(){},beforeEvents:{startup:{subscribe(){}}}},
    wallPose:b=>b.pose,feedback(){}};
// A repeatable opponent also lets the preview replay the recorded winning line.
let roll=0;
const math=Object.create(Math);
math.random=()=>roll;
const context=vm.createContext({Math:math});
const mod=new vm.SourceTextModule(read("BP/scripts/chalk.js")+
    "\nexport {cell,draw,rows,pixels,winner,move,cat,flip,setup,puzzles,pictures};",{context});
const imports=new vm.SyntheticModule(Object.keys(api),function(){
    for(const [k,v] of Object.entries(api))this.setExport(k,v);
},{context});
await mod.link(()=>imports);
await mod.evaluate();
const {cell,draw,rows,pixels,winner,move,cat,flip,setup,puzzles,pictures}=mod.namespace;
const blank=n=>Array(n*n).fill(0);
const geo=JSON.parse(read("RP/models/entity/chalk.geo.json"))["minecraft:geometry"][0];
const masks=JSON.parse(read("RP/render_controllers/chalk.json")).render_controllers["controller.render.mzc.chalk"].part_visibility;
const visible=Object.assign({},...masks);
assert.equal(Object.keys(visible).length,173);
const centres=[];
for(const {name,cubes} of geo.bones.filter(b=>b.name.startsWith("t"))){
    const [n,x,y,col]=name.slice(1).split("_").map(Number);
    const [{origin:[ox,oy,oz],size:[sx,sy,sz],uv}]=cubes;
    assert.deepEqual(uv.south.uv,[2+(n===3?54:0)+12*(col-1),2]);
    assert.ok(visible[name].includes("mzc:row"+y+"'")&&visible[name].includes("/ "+(5**x)+"), 5) == "+col));
    if(col===1)centres.push({n,x,y,u:-ox-sx/2,v:oy+sy/2-8,w:oz+sz});
}
assert.equal(centres.length,45);
// Check the normal ray strikes a real BP selection box first. Touch receives
// the block face intersection, not the position of the ink behind that face.
let checks=0;
const block=JSON.parse(read("BP/blocks/painting_0.json"))["minecraft:block"];
const selection="minecraft:selection_box";
const angled=block.permutations.at(-1);
assert.equal(angled.condition,"q.block_state('mzc:turn') > 0");
for(const id of pictures){
    const bp=JSON.parse(read("BP/blocks/"+id.slice(4)+".json"))["minecraft:block"];
    assert.deepEqual(bp.components[selection],block.components[selection]);
    assert.deepEqual(bp.permutations.at(-1),angled);
}
for(let yaw=0;yaw<16;yaw++)for(let roll=0;roll<16;roll++){
    const cardinal=Math.floor((yaw+1)/4)%4;
    const b={x:-17,y:13,z:4,pose:{turn:yaw%4,roll},
        permutation:{getState:()=>["north","east","south","west"][cardinal]}};
    const rad=Math.PI/8,a=yaw*rad,r=roll*rad,c=Math.cos(a),s=Math.sin(a);
    const {origin,size}=(!roll&&yaw%4===0?block:angled).components[selection];
    const angle=a-cardinal*Math.PI/2;
    for(const {n,x,y,u,v,w} of centres){
        const h=u*Math.cos(r)+v*Math.sin(r),k=v*Math.cos(r)-u*Math.sin(r);
        let low=-Infinity,high=Infinity;
        // h is constant on this normal. Find the nearest depth in the box.
        for(const [i,base,slope] of [[0,h*Math.cos(angle),-Math.sin(angle)],[1,k+8,0],[2,h*Math.sin(angle),Math.cos(angle)]]){
            const l=origin[i]-base,t=l+size[i];
            if(Math.abs(slope)<1e-6){assert.ok(l<=0&&t>=0);continue;}
            low=Math.max(low,Math.min(l/slope,t/slope));
            high=Math.min(high,Math.max(l/slope,t/slope));
        }
        assert.ok(high>=low,[yaw,roll,n,x,y].join("/"));
        const point=depth=>({x:.5+(h*c-depth*s)/16,y:.5+k/16,z:.5+(h*s+depth*c)/16});
        const eye=point(w+40);
        const p={getHeadLocation:()=>({x:b.x+eye.x,y:b.y+eye.y,z:b.z+eye.z}),getViewDirection:()=>({x:s,y:0,z:-c})};
        for(const touch of [false,true]){
            if(touch){p.inputInfo={lastInputModeUsed:"Touch"};p.getViewDirection=()=>{throw Error("touch used crosshair");};}
            assert.deepEqual({...cell(b,p,point(high),n)},{x,y});
            checks++;
        }
    }
}
for(let i=0;i<15625;i++)assert.equal(rows(pixels([i,0,0,0,0,0],6),6)[0],i);
for(let style=0;style<3;style++)for(let i=0;i<36;i++){
    const grid=blank(6);
    for(let j=1;j<=4;j++){
        draw(grid,style,i,false);
        assert.equal(grid.filter(v=>v===j).length,2**style);
    }
    draw(grid,style,i,true);
    assert.deepEqual(grid,blank(6));
}
const solutions=new Set();
for(let i=0;i<6;i++){
    const g=blank(3);
    setup(g,i);
    solutions.add(g.join(""));
    assert.ok(g.some(Boolean));
    for(const index of puzzles[i])flip(g,index);
    assert.deepEqual(g,blank(3));
}
assert.equal(solutions.size,6);
// The cat varies its first reply, sometimes leaves a line open, and takes a win
// even when the player also has two in a row. Include square zero in both roles.
const openings=new Set();
let blocks=0;
for(let r=0;r<100;r++){
    roll=(r+.5)/100;
    openings.add(cat([0,0,0,0,1,0,0,0,0]));
    const reply=cat([0,1,1,0,2,0,0,0,0]);
    assert.ok([0,3,5,6,7,8].includes(reply));
    if(reply===0)blocks++;
    assert.equal(cat([0,2,2,1,1,0,0,0,1]),0);
}
assert.equal(openings.size,8);
assert.equal(blocks,70);
roll=0;
const outcomes=new Map();
function visit(grid,path){
    const done=winner(grid);
    if(done){outcomes.set(done,path);return;}
    for(let i=0;i<9;i++){
        const g=grid.slice();
        move(g,i);
        if(grid[i]){assert.deepEqual(g,grid);continue;}
        assert.equal(g[i],1);
        assert.ok(g.every((v,j)=>!grid[j]||v===grid[j]));
        assert.equal(g.filter(v=>v===2).length,path.length+Number(winner(g)!==1&&winner(g)!==3));
        visit(g,[...path,i]);
    }
}
visit(blank(3),[]);
assert.equal(outcomes.size,3);
if(process.argv.includes("--preview")){
    const free=blank(6),game=blank(3),star=blank(6),frames=[];
    const paint=(g,style,i,c)=>{while(g[i]!==c)draw(g,style,i,false);};
    const flower=["020200","022200","004000","003030","303300","033000"].join("");
    const petals=[...flower].flatMap((v,i)=>+v?[i]:[]);
    const turns=outcomes.get(1),puzzle=blank(3);
    setup(puzzle,5);
    for(let i=0;i<petals.length;i++){
        const pos=petals[i];
        paint(free,0,pos,+flower[pos]);
        if(i<7)paint(star,2,[14,8,2,7,6,0,13][i],[4,2,1,3,4,2,1][i]);
        if(i%3===0&&i/3<turns.length)move(game,turns[i/3]);
        if(i%2===1)flip(puzzle,puzzles[5][Math.floor(i/2)]);
        frames.push([free.slice(),game.slice(),star.slice(),puzzle.slice()]);
    }
    assert.equal(winner(game),1);
    assert.ok(!puzzle.some(Boolean));
    setup(puzzle,0); // Tap again after level six to wrap around.
    frames.push([free,game,star,puzzle]);
    console.log(JSON.stringify(frames));
}else console.log(checks+" tile selections, 15625 row encodings, 6 puzzles, 3 game outcomes OK");
