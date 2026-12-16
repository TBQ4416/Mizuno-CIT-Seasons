// Atlas generator for the additional, originally absent, horizontal panes.
// New 16 x 16 pixel materials, drawn from the connectivity mask, no resampling.
// u/v reflection is deliberately symmetric so courses align under a flipped soffit.
import {readFileSync,writeFileSync,mkdirSync} from "node:fs";
import {deflateSync} from "node:zlib";
const {signatures,root}=JSON.parse(readFileSync(process.argv[2],"utf8"));
const be=n=>{let v=Buffer.alloc(4);v.writeUInt32BE(n>>>0);return v};
function chunk(tag,raw) {
 const payload=Buffer.concat([Buffer.from(tag,"ascii"),raw]);
 let crc=-1;
 for(let c of payload) {
  crc^=c;
  for(let i=0;i<8;i++)crc=(crc>>>1)^((crc&1)?0xedb88320:0);
 }
 return Buffer.concat([be(raw.length),payload,be(~crc)]);
}
function tile(fn) {
 const rows=[];
 for(let y=0;y<16;y++){
  const row=[0];
  for(let x=0;x<16;x++)row.push(...fn(x,y));
  rows.push(Buffer.from(row));
 }
 return Buffer.concat([Buffer.from("89504e470d0a1a0a","hex"),chunk("IHDR",Buffer.from([0,0,0,16,0,0,0,16,8,6,0,0,0])),chunk("IDAT",deflateSync(Buffer.concat(rows),{level:9})),chunk("IEND",Buffer.alloc(0))]);
}
const colors={
 // exterior iron, inner edge, flush brass stud, field, cut glass, rosette, alpha
 blue:     ["211f1f","47403a","d8b879","8aa4c7","78bcca","c4dddf",94],
 red:      ["241d1b","533733","c99159","c55757","e58973","ffca9d",88],
 orange:   ["231d18","584331","f9cb7b","e38a36","efb762","ffe0a1",86],
 yellow:   ["231e17","584a31","f5d784","beac57","d6c760","f8e6a1",81],
 purple:   ["221d21","4c3942","dea975","a481ac","be99b9","d8c9e4",91],
 light_blue:["171619","474140","b69869","b7d5dd","bfd3d6","ecece0",22],
 magenta:  ["201b1a","534437","dcc18c","ccacb0","d8c0c1","e8d7cf",106],
 lime:     ["1c280c","38491d","a99f58","a5b478","a5b478","a5b478",0],
 brown:    ["161511","3e362b","b5854c","d7b484","d7b484","d7b484",0],
 gray:     ["151414","403836","947855","aaa398","aaa398","aaa398",0],
 pink:     ["1d191a","453736","bb8d69","dfacb0","dfacb0","dfacb0",0],
 light_gray:["bfbab0","e9e6db","fffae6","f5efe2","f5efe2","f5efe2",0]
};
const rgb=s=>[0,2,4].map(j=>parseInt(s.slice(j,j+2),16));
mkdirSync(root,{recursive:true});
for(const [name,swatch] of Object.entries(colors)) {
 const [iron,lip,gold,field,facet,light]=swatch.slice(0,6).map(rgb),alpha=swatch[6];
 for(let i=1;i<47;i++){
  let S=signatures[i];
  writeFileSync(root+"/"+name+"_"+i+".png",tile((x,y)=>{
   const u=Math.min(x,15-x),v=Math.min(y,15-y);
   const left=!S[2+(x>>3)],top=!S[y>>3],notch=!S[4+2*(y>>3)+(x>>3)]&&!left&&!top;
   const depth=Math.min(left?u:16,top?v:16,notch?Math.max(u,v):16);
   if(depth<=1) {
    const pin=(left&&top&&u===1&&v===1)||(notch&&u===1&&v===1);
    let base=pin?gold:depth===0?iron:lip;
    const d=pin?0:[0,-2,2,1,-3,1,0,-2][Math.max(u,v)];
    return [...base.map(c=>Math.max(0,Math.min(c+d,255))),255];
   }
   if((left&&top&&(u+v===4||u+v===5))||(notch&&u===2&&v===2))
    return [...(u===v?lip:gold),255];
   if(!alpha)return [...field,0];
   // The quatrefoil in the glass is a tinted highlight, not a second lead border.
   // Matching half-motifs meet at the join, with no dark line along a tile boundary.
   const a=Math.min(u,7-u),b=Math.min(v,7-v),d=a+b;
   const star=d<=1 || (u+v>=12&&Math.max(u,v)===7);
   const bright=(d===2||u+v>=11||u+v<=3);
   const col=star?light:bright?facet:field;
   return [...col,alpha+(star?32:bright?11:0)];
  }));
 }
}

