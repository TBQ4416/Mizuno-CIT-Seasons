const path=require('path'),url=require('url'), assert=require('node:assert/strict'),fs=require('fs');
const {chromium}=require('playwright-core');
const entry=url.pathToFileURL(path.resolve('../../outputs/水野四季馆/Mizuno_Seasons_Guide.html')).href;
(async()=>{
 const soft=process.argv[2]==='soft',fast=process.argv[2]==='first';
 const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:[...(soft?['--disable-webgl']:['--enable-unsafe-swiftshader']),'--allow-file-access-from-files',...(process.argv.includes('isolated')?['--disable-features=AudioFocusEnforcement,MediaSessionService']:[])]});
 let p=await b.newPage({viewport:{width:1440,height:960},deviceScaleFactor:1,locale:'zh-CN'});
 try{
 const errs=[],requests=[];
 p.on('pageerror',e=>{console.log('PAGE',e.message.slice(0,160));errs.push(e.message.slice(0,180))});
 p.on('console',m=>{if(m.type()==='error')console.log('CONSOLE',m.text().slice(0,180))});
 p.on('request',r=>{if(r.url().startsWith('http'))requests.push(r.url().slice(0,90))});
 const snap=async n=>{await p.screenshot({path:'build/'+n+'.jpg',type:'jpeg',quality:90,animations:'disabled'})};
 const click=s=>p.locator(s).click({timeout:4800}),visible=s=>p.locator(s).isVisible();
 const size=async(w,h)=>{await p.setViewportSize({width:w,height:h});await p.waitForTimeout(180);let x=await p.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);assert(x[0]<=x[1],w+' overflow '+x)};
 await p.goto(entry,{waitUntil:'domcontentloaded',timeout:30000});
 await p.waitForSelector('#map button',{timeout:3500});
 await p.waitForFunction(()=>document.querySelector('#sphere').style.opacity==='1',null,{timeout:6000});
 await p.waitForTimeout(580);
 console.log('mode',await p.evaluate(()=>pano.mode),await p.title());
 await snap(soft?'soft':'desktop');
 const scene=async()=>await p.locator('#sphere').screenshot({type:'jpeg',quality:67});
 let from=await scene();await p.mouse.move(370,350);await p.mouse.down();await p.mouse.move(690,460,{steps:8});await p.mouse.up();await p.waitForTimeout(400);
 let to=await scene();assert(!from.equals(to)&&to.length>6000&&from.length>6000,'drag');
 await click('#recenter');await click('#zIn');await click('#zOut');
 await click('#full');await p.waitForTimeout(200);assert(await p.evaluate(()=>big()));
 await click('#nextPhoto');assert(await visible('#flat'));assert(!await visible('#sphere'));await p.keyboard.press('Escape');await p.waitForTimeout(200);if(await p.evaluate(()=>big()))await click('#full');
 await click('[data-loc="8"]');await p.waitForFunction(()=>zone===8);await p.waitForTimeout(300);await click('[data-picture="1"]');
 await snap(soft?'softwindow':'glazing');await click('[data-picture="2"]');
 await click('#explore');await p.waitForFunction(()=>curTab==='pattern');
 await click('[data-style="ring"]');await click('[data-face="1"]');await p.waitForTimeout(140);await snap('capview');
 await click('[data-ink="0"]');await click('[data-style="fill"]');await click('#squares button:nth-child(9)');
 await p.waitForTimeout(150);await snap('capblue');
 await click('#glassCard');await click('#tryThis');await click('[data-tab="tour"]');await p.waitForFunction(()=>curTab==='tour');
 await click('#shelf a');await p.waitForFunction(()=>curTab==='catalog');
 await p.locator('#category').selectOption('31');await snap('cards');
 assert.equal(await p.locator('#items .item').count(),13);
 await click('#items [data-card="1032"]');await snap('content');await click('#saveOne');
 assert.equal(await p.locator('#nStar').textContent(),'1');await click('.dismiss');await click('#pocket');assert.equal(await p.locator('#items .item').count(),1);
 await click('#clear');await p.locator('#query').fill('628');await click('#items .item');assert.equal(await p.locator('#dTitle').textContent(),'打字机');
 await snap('picture');await click('[data-view="plan"]');await snap('plan');await click('[data-view="single"]');
 await click('#goZone');await p.waitForFunction(()=>zone===5);await size(390,844);await p.waitForTimeout(400);await snap('mobile');
 await click('#garden');await p.waitForFunction(()=>zone===9);await p.waitForTimeout(200);await snap('phonekit');
 await click('[data-tab="visit"]');await p.waitForFunction(()=>curTab==='visit');await snap('manual');
 await click('[data-tab="pattern"]');await p.waitForFunction(()=>curTab==='pattern');await snap('mcap');await click('[data-tab="visit"]');await click('#toWindow');await p.waitForFunction(()=>zone===8&&photo===1);await snap('mroof');
 if(fast||soft){console.log('passed',errs,requests);return}
 await size(1440,900);
 await p.evaluate(()=>{window.events=[];const pause=audio.pause.bind(audio);audio.pause=()=>{events.push(['pause called',new Error().stack.split('\n').map(l=>l.split(' (')[0].slice(0,45))]);pause()};document.addEventListener("visibilitychange",()=>events.push(["visibility",document.visibilityState]));for(let event of ['pause','play','canplay','seeking','ended','error','emptied','abort','playing','stalled','suspend'])audio.addEventListener(event,()=>events.push([event,song,audio.paused,Math.round(audio.currentTime*1000),Math.round(performance.now())]));});
 await click('#play');
 await p.waitForTimeout(360); 
 const records=[];
 for(let i=0;i<10;i++){
  await click('[data-loc="'+i+'"]');
  await p.waitForFunction(k=>zone===k&&photo===0&&song===k&&audio.currentTime>0.18&&audio.duration>80&&$('sphere').style.opacity==='1',i,{timeout:11500}).catch(async e=>{console.log('context',i,await p.evaluate(()=>[location.hash,zone,photo,song,audio.currentTime,audio.duration,audio.paused,audio.readyState,$('sphere').style.opacity,events.slice(-12)]));throw e});
  const bytes=(await scene()).length;assert(bytes>12000);
  records.push([i,bytes,...(await p.evaluate(()=>[+audio.duration.toFixed(3),Math.round(audio.volume*100)]))]);
  await click('#nextPhoto');await click('#prevPhoto');
 }
 await click('#mute');assert(await p.evaluate(()=>audio.muted));await click('#mute');
 await click('#skip');assert(await p.evaluate(()=>!$('follow').checked&&song===0));
 await click('#listSongs');await click('[data-track="4"]');assert(await p.evaluate(()=>song===4));await click('#shortcut');assert(await p.evaluate(()=>audio.paused));
 await click('.follow');assert(await p.evaluate(()=>song===zone));
 // The extra take is reachable only from the ensemble hall photograph.
 assert(await p.evaluate(()=>D.TRACKS.length===10&&M.pano.length===10&&Object.keys(M.still).length===41));
 await click('[data-loc="7"]');await p.waitForFunction(()=>zone===7&&song===7&&audio.duration>0);
 await click('[data-picture="1"]');assert.equal(await p.locator('#sceneTitle').textContent(),'羊毛合奏厅');
 await p.evaluate(()=>{audio.currentTime=23});
 await click('#coda');
 await p.waitForFunction(()=>song==='coda'&&audio.currentTime>.15&&!audio.paused&&audio.duration>60&&$('sphere').style.opacity==='1');
 assert(await p.evaluate(()=>$('songName').textContent==='The End of the World'&&$('sceneTitle').textContent==='暮潮听音室'&&audio.loop));
 assert((await scene()).length>12000);
 await snap('codaRoom');
 await click('#codaPlay');assert(await p.evaluate(()=>audio.paused));
 await click('#skip');await p.waitForFunction(()=>audio.currentTime<2&&!audio.paused);
 await click('#mute');assert(await p.evaluate(()=>audio.muted));await click('#mute');
 await click('#coda');
 await p.waitForFunction(()=>song===7&&audio.paused&&Math.abs(audio.currentTime-23)<.15&&audio.readyState>0);
 assert.equal(await p.locator('#sceneTitle').textContent(),'羊毛合奏厅');
 await click('#skip');await p.waitForFunction(()=>song===8&&audio.currentTime>.1);
 await click('#coda');await p.waitForFunction(()=>song==='coda'&&audio.currentTime>.1);
 await size(320,780);
 assert(await p.evaluate(()=>$('coda').getBoundingClientRect().right<document.querySelector('.tools').getBoundingClientRect().left));
 await click('#codaPlay');await click('#coda');await p.waitForFunction(()=>song===8&&!audio.paused&&audio.currentTime>.1);
 await size(1440,900);
 await click('.follow');await click('#coda');await click('[data-loc="5"]');
 await p.waitForFunction(()=>zone===5&&song===5&&!encore&&!audio.paused&&audio.currentTime>.1);
 await click('#play');
 await click('[data-tab="catalog"]');await click('#clear');await click('#active');
 console.log('interactive',await p.locator('#nResults').textContent());await click('#clear');
 assert.equal(await p.locator('#items .item').count(),30);
 await click('[data-page="35"].page >> nth=0');assert.equal(await p.locator('#items .item').count(),9);
 await click('#clear');await p.locator('#query').fill('mzc:glass_pink');assert.equal(await p.locator('#items .item').count(),1);
 await click('#clear');await click('#items [data-card="1"]');await snap('bed');await size(390,844);await snap('mbed');await click('[data-view="plan"]');await snap('mplan');await click('.dismiss');
 for(let w of [360,375,430,512,640,660,700,720,810,940,1024,1280]){
  await size(w,820);await click('[data-tab="tour"]');await p.waitForFunction(()=>curTab==='tour');
  await size(w,820);
  let bad=await p.evaluate(()=>[...document.querySelectorAll('aside button,#player,.stage,#stills,#story,nav,.mast')].filter(e=>e.clientWidth+2<e.scrollWidth).map(e=>e.id||e.textContent.trim().slice(0,8)));if(bad.length)console.log('narrow',w,bad);
  await click('[data-tab="catalog"]');await p.waitForFunction(()=>curTab==='catalog');
 }
 await p.reload({waitUntil:'domcontentloaded'});
 await p.waitForSelector('#items .item');
 assert.equal(await p.locator('#nStar').textContent(),'1');
 assert.equal(errs.length,0);assert.equal(requests.length,0);
 fs.writeFileSync('build/guideQA.json',JSON.stringify({records,errs,requests}));
 console.log('OK',JSON.stringify(records));
 }finally{await b.close()}
})().catch(e=>{console.error(e.message.slice(0,750));process.exit(1)});

