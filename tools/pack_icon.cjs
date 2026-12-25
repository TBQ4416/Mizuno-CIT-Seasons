#!/usr/bin/env node
// Render a Bedrock block and the pack's wood frame, one ray per output pixel.
const fs = require('node:fs');
const path = require('node:path');
const { parseArgs } = require('node:util');
const { PNG } = require('pngjs');

const usage = `node tools/pack_icon.cjs <标题> <模型.geo.json 或方块.json> [输出.png]
  --block <方块.json>    为共享模型指定材质来源
  --texture <贴图.png>  所有面使用这张 PNG，也适用于包外模型
  --rp <资源包目录>      指定模型和图集所在的资源包
  --yaw <角度>           绕竖轴旋转模型，默认 0
标题为 1 至 12 个英文字母、数字、空格或 - _ . + &。默认输出当前目录下的 pack_icon.png。`;

const json = file => JSON.parse(fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, ''));
const png = file => PNG.sync.read(fs.readFileSync(file));
const sample = (p,x,y) => p.data.subarray((p.width*y+x)*4, (p.width*y+x)*4+4);
const put = (p,x,y,c) => p.data.set(c,(p.width*y+x)*4);

// Each digit is a five-bit column, from top to bottom.
const font = {
    A:[30,5,30], B:[31,21,10], C:[31,17,17], D:[31,17,14], E:[31,21,17],
    F:[31,5,1], G:[31,17,29], H:[31,4,31], I:[31], J:[16,16,31],
    K:[31,4,27], L:[31,16,16], M:[31,2,4,2,31], N:[31,2,4,31], O:[31,17,31],
    P:[31,5,7], Q:[15,9,31], R:[31,5,26], S:[23,21,29], T:[1,31,1],
    U:[31,16,31], V:[15,16,15], W:[31,8,4,8,31], X:[27,4,27], Y:[3,28,3], Z:[25,21,19],
    0:[31,17,31], 1:[2,31,0], 2:[29,21,23], 3:[21,21,31], 4:[7,4,31],
    5:[23,21,29], 6:[31,21,29], 7:[1,1,31], 8:[31,21,31], 9:[23,21,31],
    ' ':[0,0], '-':[4,4,4], '_':[16,16,16], '.':[16], '+':[4,14,4], '&':[10,21,21,8,20],
};

function frame(text) {
    const title = text.trim().normalize('NFKC').toUpperCase();
    if (!title || title.length > 12 || [...title].some(c => !font[c])) {
        throw new Error('无效的图标标题。' + usage.split('\n').at(-1));
    }
    const src = png(path.join(__dirname,'icon/frame.png'));
    const dst = new PNG({width:128,height:128});
    PNG.bitblt(src,dst,0,0,128,128,0,0);
    // The supplied template already has the original 3D lettering.
    if (title === '3D') return dst;
    const cols = [...title].flatMap(c => [...font[c], 0]).slice(0,-1);
    const size = Math.min(4,Math.floor(100/cols.length));
    const left = Math.floor(64-cols.length*size/2), top = Math.floor(110-size*2.5);
    const start = Math.min(40,left-6), end = 128-start;
    for (let y=96; y<124; y++) for (let x=start; x<end; x++) {
        let tx;
        if (x < start+6) tx = 42+x-start;
        else if (x >= end-6) tx = 86+x-end;
        else if (y<100 || y>=120) tx = 56;
        else {
            const i = Math.floor((x-left)/size), j = Math.floor((y-top)/size);
            const ink = j>=0 && j<5 && (cols[i] & (1<<j));
            if (ink) {
                put(dst,x,y,sample(src,(i+j)%3?56:52,100));
                continue;
            }
            tx = 64;
        }
        put(dst,x,y,sample(src,tx,y));
    }
    return dst;
}

function ancestor(file,marker) {
    let dir = path.dirname(file);
    while (dir !== path.dirname(dir)) {
        if (fs.existsSync(path.join(dir,marker))) return dir;
        dir = path.dirname(dir);
    }
}

function geometryId(block) {
    const value = block.components['minecraft:geometry'];
    return value?.identifier ?? value;
}

function loadModel(filename, {block, rp, texture}) {
    const file = path.resolve(filename);
    const input = json(file);
    let definition = input['minecraft:block'];
    rp = rp ? path.resolve(rp) : ancestor(file,'textures/terrain_texture.json');
    let geometries = input['minecraft:geometry'];
    if (definition) {
        if (block) throw Error('请直接传入一个方块定义，或将 --block 和模型文件一起使用。');
        const bp = ancestor(file,'blocks');
        if (bp) rp ??= path.resolve(bp,'../RP');
        if (!rp) throw Error('找不到相邻的资源包，请指定 --rp。');
        const id = geometryId(definition);
        if (!id?.startsWith('geometry.')) throw Error('方块缺少静态 minecraft:geometry 定义。');
        const dir = path.join(rp,'models');
        const basename = id.split('.').at(-1)+'.geo.json';
        let model = path.join(dir,'blocks/mzc',basename);
        if (!fs.existsSync(model)) {
            const found = fs.readdirSync(dir,{recursive:true}).find(f => path.basename(f)===basename);
            if (!found) throw Error('未找到模型 ' + id + '，请传入 .geo.json 文件和 --block。');
            model = path.join(dir,found);
        }
        geometries = json(model)['minecraft:geometry'];
    } else if (block) {
        definition = json(block)['minecraft:block'];
        if (!definition) throw Error('--block 需要一个有效的基岩版方块定义。');
        const bp = ancestor(path.resolve(block),'blocks');
        if (bp) rp ??= path.resolve(bp,'../RP');
    }
    if (!Array.isArray(geometries) || !geometries.length) throw Error('请输入带 minecraft:geometry 的基岩版模型或方块定义。');
    const selected = definition ? geometryId(definition) : undefined;
    const geo = selected ? geometries.find(g => g.description.identifier===selected) : geometries[0];
    if (!geo) throw Error('指定的方块没有使用这个模型，预期 ' + selected);
    const name = geo.description.identifier.split('.').at(-1);
    if (texture) {
        const bitmap = png(texture);
        return {geo, material:() => bitmap};
    }
    // The connected cube is shared by all glass and terracotta blocks.
    // Use the blue window for a bare geometry file, or pass its BP JSON to choose a variant.
    if (rp && !definition) {
        const stem = name==='connected_glass' ? 'glass_blue' : name.replace(/_(r[123]|item)$/,'');
        const candidate = path.resolve(rp,'../BP/blocks',stem+'.json');
        if (fs.existsSync(candidate)) definition = json(candidate)['minecraft:block'];
    }
    const atlas = rp && json(path.join(rp,'textures/terrain_texture.json')).texture_data;
    const instances = definition?.components['minecraft:material_instances'];
    const cache = new Map();
    function material(key) {
        const entry = instances?.[key] ?? instances?.['*'];
        const id = entry?.texture ?? key;
        if (cache.has(id)) return cache.get(id);
        let image = atlas?.[id]?.textures;
        if (Array.isArray(image)) image = image[0];
        image = image?.variations?.[0]?.path ?? image?.path ?? image;
        const src = image ? path.join(rp,image+'.png') : path.join(path.dirname(file),name+'.png');
        if (!fs.existsSync(src)) throw Error('找不到材质 ' + (id ?? name) + ' 的 PNG。请指定 --block 或 --texture。');
        const data = png(src);
        cache.set(id,data);
        return data;
    }
    return {geo,material};
}

// Perspective and lighting fitted to the CIT apple. Y points up, camera at -Z.
const radians = d => d*Math.PI/180;
const dot = (u,v) => u[0]*v[0]+u[1]*v[1]+u[2]*v[2];
const mix = (a,s,b,t) => a.map((v,k)=>s*v+t*b[k]);
const sub = (a,b) => mix(a,1,b,-1);
const axes = [[1,0,0],[0,1,0],[0,0,1]];
const light = [.095,1,-.206];

function camera() {
    const [yaw,pitch,roll] = [27.59,34.07,-1.76].map(radians);
    const ca=Math.cos(yaw),sa=Math.sin(yaw),cb=Math.cos(pitch),sb=Math.sin(pitch);
    const x=[ca,0,-sa], y=[-sb*sa,-cb,-sb*ca], z=[-cb*sa,sb,-cb*ca];
    return [mix(x,Math.cos(roll),y,-Math.sin(roll)),mix(x,Math.sin(roll),y,Math.cos(roll)),z];
}

// Compose cube, bone and parent rotations about their own pivots.
function transform({pivot=[0,0,0],rotation}, parent=p=>p) {
    if (!rotation) return parent;
    const [a,b,c] = rotation.map(radians);
    const ca=Math.cos(a),sa=Math.sin(a),cb=Math.cos(b),sb=Math.sin(b),cc=Math.cos(c),sc=Math.sin(c);
    return p => {
        let [x,y,z] = sub(p,pivot);
        [y,z] = [ca*y-sa*z,sa*y+ca*z];
        [x,z] = [cb*x+sb*z,-sb*x+cb*z];
        [x,y] = [cc*x-sc*y,sc*x+cc*y];
        return parent(mix(pivot,1,[x,y,z],1));
    };
}

function unwrap([u,v],[w,h,d]) {
    return {
        west:{uv:[u,v+d]}, north:{uv:[u+d,v+d]}, east:{uv:[u+d+w,v+d]},
        south:{uv:[u+2*d+w,v+d]}, up:{uv:[u+d,v]}, down:{uv:[u+d+w,v+d],uv_size:[w,-d]},
    };
}

function mesh({geo,material},yaw) {
    const {texture_width:tw=16,texture_height:th=16} = geo.description;
    const faces=[], points=[], boxes=[];
    const bones = new Map(geo.bones?.map(b=>[b.name,b]));
    const orient = transform({rotation:[0,yaw,0]});
    function pose(bone,depth=0) {
        if (!bone || depth>bones.size) throw Error('模型的骨骼父级缺失或循环引用。');
        return transform(bone,bone.parent ? pose(bones.get(bone.parent),depth+1) : orient);
    }
    for (const bone of bones.values()) for (const cube of bone.cubes ?? []) {
        const apply=transform(cube,pose(bone)), center=apply([0,0,0]);
        const axis=axes.map(a=>sub(apply(a),center));
        const [x,y,z]=cube.origin,[w,h,d]=cube.size,X=x+w,Y=y+h,Z=z+d;
        boxes.push({center,axis,min:cube.origin,max:[X,Y,Z]});
        for (const i of [x,X]) for (const j of [y,Y]) for (const k of [z,Z]) points.push(apply([i,j,k]));
        const vectors={
            north:[[x,Y,z],[w,0,0],[0,-h,0],2,-1], east:[[X,Y,z],[0,0,d],[0,-h,0],0,1],
            south:[[X,Y,Z],[-w,0,0],[0,-h,0],2,1], west:[[x,Y,Z],[0,0,-d],[0,-h,0],0,-1],
            up:[[x,Y,Z],[w,0,0],[0,0,-d],1,1], down:[[x,y,z],[w,0,0],[0,0,d],1,-1],
        };
        const mapping=Array.isArray(cube.uv)?unwrap(cube.uv,cube.size):cube.uv;
        for (const [side,uv] of Object.entries(mapping ?? {})) {
            const [origin,U,V,k,sign]=vectors[side];
            const o=apply(origin), u=sub(apply(U),center), v=sub(apply(V),center);
            const uu=dot(u,u),vv=dot(v,v);
            if (!uu || !vv) continue;
            const normal=axis[k].map(n=>n*sign);
            const shade=.5595*normal[0]**2 + .6932*normal[2]**2 + (normal[1]<0 ? .5595 : .98)*normal[1]**2;
            const t=material(uv.material_instance);
            const [du,dv]=uv.uv_size ?? [Math.sqrt(uu),Math.sqrt(vv)];
            const [tx,ty]=uv.uv;
            function color(a,b) {
                switch (uv.uv_rotation) {
                    case 90: [a,b]=[b,1-a]; break;
                    case 180: [a,b]=[1-a,1-b]; break;
                    case 270: [a,b]=[1-b,a]; break;
                }
                const i=Math.floor((tx+a*du)*t.width/tw), j=Math.floor((ty+b*dv)*t.height/th);
                const p=sample(t,Math.max(0,Math.min(t.width-1,i)),Math.max(0,Math.min(t.height-1,j)));
                if (p[3]) return [Math.round(p[0]*shade),Math.round(p[1]*shade),Math.round(p[2]*shade),255];
            }
            faces.push({o,u,v,uu,vv,normal,color});
        }
    }
    if (!faces.length) throw Error('模型缺少可渲染的立方体面。');
    const min=axes.map((_,i)=>Math.min(...points.map(p=>p[i])));
    const max=axes.map((_,i)=>Math.max(...points.map(p=>p[i])));
    return {faces,boxes,center:mix(min,.5,max,.5),extent:Math.max(...sub(max,min)),floor:min[1]};
}

// Ray against the box's local slabs. Only a box between the floor and the
// light can darken a pixel. The frame and the plaque are never shaded.
function castsShadow({center,axis,min,max},point) {
    const p=sub(point,center);
    let start=0, end=Infinity;
    for (let i=0; i<3; i++) {
        const origin=dot(p,axis[i]), direction=dot(light,axis[i]);
        if (Math.abs(direction)<1e-9) {
            if (origin<min[i] || origin>max[i]) return false;
            continue;
        }
        const a=(min[i]-origin)/direction, b=(max[i]-origin)/direction;
        start=Math.max(start,Math.min(a,b));
        end=Math.min(end,Math.max(a,b));
        if (start>end) return false;
    }
    return true;
}

function render(dst,model,yaw) {
    const {faces,boxes,center,extent,floor}=mesh(model,yaw);
    const [right,down,eye]=camera(), distance=extent*14.42/3;
    const cameraPos=mix(center,1,eye,distance);
    const visible=faces.filter(f=>dot(f.normal,sub(cameraPos,f.o))>0);
    if (!visible.length) throw Error('没有正对相机的面。');
    const corners=[];
    for (const {o,u,v} of visible) for (const a of [0,1]) for (const b of [0,1]) {
        const p=sub(o.map((n,i)=>n+a*u[i]+b*v[i]),center);
        const w=1-dot(p,eye)/distance;
        corners.push([dot(p,right)/w,dot(p,down)/w]);
    }
    const mid=[],span=[];
    for (let k=0;k<2;k++) {
        const t=corners.map(v=>v[k]), min=Math.min(...t), max=Math.max(...t);
        mid.push((min+max)/2);
        span.push(max-min);
    }
    const scale=59/Math.max(...span);
    function hit(O,D) {
        let depth=-Infinity, pixel;
        for (const {o,u,v,uu,vv,normal,color} of visible) {
            const z=dot(sub(o,O),normal)/dot(D,normal);
            if (z<=depth) continue;
            const rel=O.map((n,i)=>n+z*D[i]-o[i]);
            const a=dot(rel,u)/uu, b=dot(rel,v)/vv;
            if (a<0 || b<0 || a>=1 || b>=1) continue;
            const pix=color(a,b);
            if (pix) { depth=z; pixel=pix; }
        }
        return pixel;
    }
    let painted=false;
    for (let y=28; y<96; y++) for (let x=28; x<104; x++) {
        const q=mix(right,(x+.5-66.5)/scale+mid[0],down,(y+.5-63.5)/scale+mid[1]);
        const O=mix(center,1,q,1), D=mix(eye,1,q,-1/distance);
        const pixel=hit(O,D);
        if (pixel) {
            put(dst,x,y,pixel);
            painted=true;
        } else {
            const point=mix(O,1,D,(floor-O[1])/D[1]);
            if (boxes.some(box=>castsShadow(box,point))) put(dst,x,y,[148,144,120,255]);
        }
    }
    if (!painted) throw Error('未绘制到有效像素，请检查 UV 和贴图。');
    return dst;
}

function main() {
    const {values,positionals}=parseArgs({
        options:{block:{type:'string'},texture:{type:'string'},rp:{type:'string'},yaw:{type:'string'},help:{type:'boolean',short:'h'}},
        allowPositionals:true,
    });
    if (values.help) return console.log(usage);
    if (positionals.length<2 || positionals.length>3) throw Error(usage);
    const [title,input,output='pack_icon.png']=positionals;
    if (!/\.png$/i.test(output)) throw Error('输出文件应为 PNG。');
    if (values.texture && path.resolve(values.texture)===path.resolve(output)) throw Error('输出路径不能覆盖输入贴图。');
    const yaw=Number(values.yaw ?? 0);
    if (!Number.isFinite(yaw)) throw Error('--yaw 应为角度数值。');
    const result=render(frame(title),loadModel(input,values),yaw);
    fs.mkdirSync(path.dirname(output),{recursive:true});
    fs.writeFileSync(output,PNG.sync.write(result));
    console.log(path.resolve(output));
}

module.exports = {mesh};
if (require.main === module) {
    try {
        main();
    } catch (error) {
        console.error(error.message);
        process.exitCode=1;
    }
}
