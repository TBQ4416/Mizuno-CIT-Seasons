import {readFileSync,writeFileSync} from "node:fs";
import vm from "node:vm";
import path from "node:path";
import {fileURLToPath} from "node:url";
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),process.env.MZC_PACK_ROOT||'../../packs');
const saved=JSON.parse(readFileSync('build/applied.json','utf8'));
const algorithm=readFileSync(process.argv[2]||path.join(root,'BP/scripts/ctm.js'),'utf8').split("const todo =")[0].replace(/^import[^\n]+\n/m,"");
const ctx=vm.createContext(Object.create(null));
new vm.Script(algorithm+"\nthis.calculate=(k,f)=>getIndex(fullTiles.has('mzc:'+k),f)").runInContext(ctx,{timeout:2000});
let bad=0,cells=0,edge=0,corners=0,roof=0,vertical=0;
for(const [pos,[id,index]] of Object.entries(saved)){
 const [x,y,z]=pos.split(",").map(Number);
 let border=false,diagonal=false;
 const actual=ctx.calculate(id,([i,j,k])=>{
  const m=[x+i,y+j,z+k];
  const same=saved[m.join(",")]?.[0]===id;
  if(same&&((x>>4)!==(m[0]>>4)||(z>>4)!==(m[2]>>4)))border=true;
  if(same&&Math.abs(i)+Math.abs(j)+Math.abs(k)>1)diagonal=true;
  return same;
 });
 cells++;
 if(border)edge++;if(diagonal)corners++;if(y>=20)roof++;
 if(id.startsWith('glass_')&&id!=='glass_cyan')vertical++;
 if(index!==actual&&++bad<4)console.log(pos,id,index,actual);
}
console.log({bad,cells,edge,corners,roof,vertical});
writeFileSync('build/ctm_check.json',JSON.stringify({bad,cells,edge,corners,roof,vertical}));
if(bad||!edge||!corners)process.exitCode=1;
