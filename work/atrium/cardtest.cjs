const {chromium}=require('playwright-core');const fs=require('fs'),path=require('path'),url=require('url');
const uri=url.pathToFileURL(path.resolve('../../outputs/水野四季馆/Mizuno_Seasons_Guide.html')).href;
(async()=>{
const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-webgl']});
try{
 const p=await b.newPage({offline:true,viewport:{width:1366,height:825}});
 const exceptions=[];p.on('pageerror',e=>exceptions.push(e.message.slice(0,110)));
 await p.goto(uri+'#catalog');await p.waitForSelector('#items .item');
 const checks=await p.evaluate(async()=>{
  let checks={cards:0,objects:0,plans:0,sights:0,kits:0,angles:0,posters:0,pages:0,pins:0,miss:0};
  const check=(v,m)=>{if(!v)throw Error('Mismatch '+m)};
  const decode=async(src,w,h=0)=>{
   let im=new Image();im.src=src;await im.decode();check(im.width>=w&&im.height>=h,'bad dimensions');im.src='';
  };
  for(let i=0;i<M.plan.length;i++){await decode('data:image/webp;base64,'+M.plan[i],1024,1024);checks.plans++}
  for(let i=0;i<D.views.length;i++){
   const v=D.views[i];
   await decode('data:image/webp;base64,'+M.pano[i],3840,1920);checks.angles++;
   for(let [k,name] of v.images){await decode(still(k),1280,720);checks.posters++}
  }
  for(let i=1;i<=catalog.length;i++){
   let record=catalog[i-1];
   await decode('data:image/png;base64,'+M.thumb[i-1],180,180);checks.objects++;
   await decode('data:image/webp;base64,'+M.sight[i-1],424,269);checks.sights++;
   openItem(i);
   check(dt.open&&$('dTitle').textContent===record[1],i);
   check($('copyCommand').title.endsWith('mzc:'+catalog[record[4]-1][0]+' 1'),i+' command');
   checks.cards++;
   for(let mode of ['plan','single','sight']){
    dt.querySelector('[data-view="'+mode+'"]').click();
    if(mode==='plan'){
     for(let s of ['.spot','.pin']){
      const style=dt.querySelector(s).style;
      const xy=[parseFloat(style.left),parseFloat(style.top)];
      if(xy.some(t=>t<0||t>100))checks.miss++;else checks.pins++;
     }
    }
   }
  }
  close();
  $('clear').click();
  for(let page=0;page<Math.ceil(catalog.length/per);page++){
   pageNumber=page;results(false);
   for(let el of $('items').querySelectorAll('[data-card]')){checks.pages++;check(+el.dataset.card===checks.pages,'paging')}
  }
  for(let l of motes.flat()){check(!!row(l),'picks');checks.kits++}
  return checks;
 });
 const result={...checks,exceptions};
 console.log('All files loaded from local sources',JSON.stringify(result));
 if(checks.miss||exceptions.length)throw Error('Check markers');
 fs.writeFileSync('build/allcardsQA.json',JSON.stringify(result));
} finally{await b.close()}
})().catch(e=>{console.log(e.message.slice(0,420));process.exit(1)});

