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
 const out=await p.evaluate(async()=>{
  const ok=(truth,...msg)=>{if(!truth)throw Error(JSON.stringify(msg))};
  let cell=document.createElement('canvas');cell.width=cell.height=16;
  const ctx=cell.getContext('2d',{willReadFrequently:true});
  let seen=0,actual=0;
  const sig=buf=>[[7,0],[7,15],[0,7],[15,7],[0,0],[15,0],[0,15],[15,15]].reduce((s,[x,y],i)=>s|((buf[(y*16+x)*4+3]<240?1:0)<<i),0);
  const images=await Promise.all(D.glass.imgs.map(async base=>{
   let im=new Image();im.src='data:image/png;base64,'+base;await im.decode();
   ctx.clearRect(0,0,16,16);ctx.drawImage(im,0,0);
   return sig(ctx.getImageData(0,0,16,16).data);
  }));
  function check(k,side,mask,tile){
   if(k!==2&&side===2){
    const num=Number(D.glass.keys[tile].split('_').pop());
    ok(num===[3,0,2,1][mask%4],num,k,side,mask,tile);return;
   }
   let real=images[tile],expected=mask&15;
   if((mask&21)===21)expected|=16;
   if((mask&41)===41)expected|=32;
   if((mask&70)===70)expected|=64;
   if((mask&138)===138)expected|=128;
   if(side===1)expected=(expected&255-243)|((expected&1)<<1)|((expected&2)>>1)|((expected&48)<<2)|((expected&192)>>2);
   ok(real===expected,k,side,mask,real,expected);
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
    check(ink,face,mask,tile);ok(sig(data)===images[tile],'canvas',idx,ink,face,x,y);actual++;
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
  await draw(()=>document.querySelector('[data-style="clear"]').click());
  return {seen,actual,textures:images.length};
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

