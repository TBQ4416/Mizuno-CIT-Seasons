const path=require('path'),url=require('url'),assert=require('node:assert/strict'),fs=require('fs');
const {chromium}=require('playwright-core');
const entry=url.pathToFileURL(path.resolve('../../outputs/水野四季馆/Mizuno_Seasons_Guide.html')).href;
(async()=>{
 const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-webgl']});
 let p=await b.newPage({viewport:{width:1440,height:960},deviceScaleFactor:1,locale:'zh-CN',offline:true});
 try{
 const errors=[];p.on('pageerror',e=>{errors.push(e.message.slice(0,140));console.log(e.message.slice(0,180))});
 await p.goto(entry+'#pattern',{waitUntil:'load'});
 await p.waitForFunction(()=>document.getElementById('sample').dataset.ready);
 const {keys,imgs}=await p.evaluate(()=>({keys:D.glass.keys,imgs:D.glass.imgs}));
 const root=path.resolve(__dirname,process.env.MZC_PACK_ROOT||'../../packs');
 assert.equal(keys.length,95);assert.equal(new Set(keys).size,95);assert.equal(imgs.length,95);
 for(const [n,key] of keys.entries()){
  assert.match(key,/^mzc_ctm_[a-z_]+_\d+$/);
  const file=path.join(root,'RP/textures/blocks/mzc/ctm',key.slice('mzc_ctm_'.length)+'.png');
  assert.equal(imgs[n],fs.readFileSync(file,'base64'),key+' differs from resource pack');
 }
 const out=await p.evaluate(async()=>{
  const ok=(truth,...msg)=>{if(!truth)throw Error(JSON.stringify(msg))};
  let cell=document.createElement('canvas');cell.width=cell.height=16;
  const ctx=cell.getContext('2d',{willReadFrequently:true});
  let seen=0,actual=0;
  const rotated=[new Set(),new Set()];
  const sig=buf=>[[7,0],[7,15],[0,7],[15,7],[0,0],[15,0],[0,15],[15,15]].reduce((s,[x,y],i)=>s|((buf[(y*16+x)*4+3]<240?1:0)<<i),0);
  const images=await Promise.all(D.glass.imgs.map(async base=>{
   let im=new Image();im.src='data:image/png;base64,'+base;await im.decode();
   ctx.clearRect(0,0,16,16);ctx.drawImage(im,0,0);
   ok(im.width===16&&im.height===16,'tile dimensions');
   const data=ctx.getImageData(0,0,16,16).data;
   return {signature:sig(data),pixels:new Uint32Array(data.buffer)};
  }));
  function check(k,side,mask,tile){
   const pane=D.glass.panes[k],color=D.CATALOG[pane.id-1][0].slice(6);
   // Independent expectation from physical neighbours, without consulting
   // the preview's rotation logic. North/south takes priority at junctions.
   const eastWest=color!=='cyan' && !(mask&3) && !!(mask&12);
   ok(pane.across[mask&15]===eastWest,'model rotation',color,mask);
   if(color!=='cyan'){
    const horizontal=side!==2&&eastWest;
    const join=horizontal?(mask>>2)&3:mask&3;
    const number=(side===1?[3,2,0,1]:[3,0,2,1])[join];
    ok(D.glass.keys[tile]==='mzc_ctm_'+color+'_'+number,'tile',color,side,mask,tile);
    return horizontal;
   }
   ok(D.glass.keys[tile].startsWith('mzc_ctm_cyan_'),'cyan',tile);
   let real=images[tile].signature,expected=mask&15;
   if((mask&21)===21)expected|=16;
   if((mask&41)===41)expected|=32;
   if((mask&70)===70)expected|=64;
   if((mask&138)===138)expected|=128;
   if(side===1)expected=(expected&255-243)|((expected&1)<<1)|((expected&2)>>1)|((expected&48)<<2)|((expected&192)>>2);
   ok(real===expected,k,side,mask,real,expected);
   return false;
  }
  for(let k=0;k<13;k++)for(let side=0;side<3;side++)for(let m=0;m<256;m++){
   check(k,side,m,D.glass.panes[k].boards[side][m]);seen++;
  }
  async function draw(fn){
   const old=$('sample').dataset.ready;fn();
   for(let i=0;i<20&&$('sample').dataset.ready===old;i++)await new Promise(r=>setTimeout(r,6));
   ok($('sample').dataset.ready!==old,'timeout');
   const {size,board,face,material}=sketch.read();
   for(let a=0;a<board.length;a++){
    const x=a%size,y=Math.floor(a/size),idx=face===1?(size-1-y)*size+x:a;
    const data=$('sample').getContext('2d').getImageData(16*x,16*y,16,16).data;
    if(board[idx]===-1){ok(!data.some(x=>x!==0),'not clear',a);continue}
    const ink=board[idx],tile=material[a];
    const hit=(i,j)=>{
     const ry=face===1?size-1-y:y;
     return x+i>=0&&x+i<size&&ry+j>=0&&ry+j<size&&board[x+i+(ry+j)*size]===ink;
    }
    let mask=[[0,-1],[0,1],[-1,0],[1,0],[-1,-1],[1,-1],[-1,1],[1,1]].reduce((s,p,k)=>s+(hit(...p)?1<<k:0),0);
    const sideways=check(ink,face,mask,tile);
    const pixels=new Uint32Array(data.buffer),source=images[tile].pixels;
    // Inverse pixel coordinates for CCW on the roof, CW underneath.
    for(let v=0;v<16;v++)for(let u=0;u<16;u++){
     const ref=!sideways?v*16+u:face===0?u*16+15-v:(15-u)*16+v;
     if(pixels[v*16+u]!==source[ref])throw Error(JSON.stringify(['canvas pixel',ink,face,mask,x,y,u,v]));
    }
    if(sideways)rotated[face].add(tile);
    actual++;
   }
  }
  for(const size of [3,5,7]){
   await draw(()=>{$('boardSize').value=size;$('boardSize').dispatchEvent(new Event('change'))});
   for(let k=0;k<13;k++){
    await draw(()=>document.querySelector('[data-ink="'+k+'"]').click());
    await draw(()=>document.querySelector('[data-style="fill"]').click());
    await draw(()=>$('squares').children[size+1].click());
    await draw(()=>$('squares').children[2].click());
    for(let j of [1,0,2])await draw(()=>document.querySelector('[data-face="'+j+'"]').click());
   }
   $('paint').click();
   for(let k of [6,2,1,5,2]){
    await draw(()=>document.querySelector('[data-ink="'+k+'"]').click());
    await draw(()=>$('squares').children[k].click());
   }
   for(let j of [1,0,2])await draw(()=>document.querySelector('[data-face="'+j+'"]').click());
   $('paint').click();
  }
  // Exercise both end tiles and the middle of an isolated east-west run
  // on both sides, then add a crossing and verify the upright view too.
  await draw(()=>{$('boardSize').value=3;$('boardSize').dispatchEvent(new Event('change'))});
  await draw(()=>document.querySelector('[data-style="clear"]').click());
  for(let i=3;i<=5;i++)await draw(()=>$('squares').children[i].click());
  for(let k=0;k<13;k++){
   await draw(()=>document.querySelector('[data-ink="'+k+'"]').click());
   for(let j of [0,1,2])await draw(()=>document.querySelector('[data-face="'+j+'"]').click());
  }
  for(let i of [1,7])await draw(()=>$('squares').children[i].click());
  for(let j of [0,1,2])await draw(()=>document.querySelector('[data-face="'+j+'"]').click());
  ok(rotated.every(s=>s.size===12*3),'rotated coverage',rotated.map(s=>s.size));
  await draw(()=>document.querySelector('[data-style="clear"]').click());
  return {seen,actual,textures:images.length,rotated:rotated.map(s=>s.size),pixels:actual*256};
 });
 console.log(out);
 for(let w of [320,360,390,540,691,721,755,842,900,968,971,1060,1250,1560]){
  await p.setViewportSize({width:w,height:844});await p.waitForTimeout(65);
  let size=await p.evaluate(()=>[innerWidth,document.documentElement.scrollWidth,[...document.querySelectorAll('nav a,#angle button,#palette button,.bench,#howTile')].filter(n=>n.clientWidth+1<n.scrollWidth).length]);
  if(size[0]<size[1]||size[2])console.log('overflow',w,size);
 }
 assert.equal(errors.length,0);
 fs.writeFileSync('build/sampleQA.json',JSON.stringify(out));
 }finally{await b.close()}
})().catch(e=>{console.error(e.message.slice(0,550));process.exit(1)});

