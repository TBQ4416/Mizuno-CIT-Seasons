const path=require('path'),url=require('url'), fs=require('fs');
const {chromium}=require('playwright-core');
const entry=url.pathToFileURL(path.resolve('../../outputs/水野四季馆/Mizuno_Seasons_Guide.html')).href;
(async()=>{
const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-webgl','--allow-file-access-from-files', ...process.argv.slice(2)]});
try{
 const p=await b.newPage();
 const c=await p.context().newCDPSession(p);
 await c.send("Media.enable");
 c.on("Media.playerErrorsRaised",args=>console.log('mediaError',JSON.stringify(args.errors).slice(0,180)));
 c.on("Media.playerMessagesLogged",args=>{for (let m of args.messages) if(!m.message.includes('data:'))console.log('mediaMessage',m.level,m.message.slice(0,95))});
 for (let real of [false,true]){
  if(real)await p.goto(entry);
  else {
   const data=fs.readFileSync('score/sounds/music/seasons/bloom.ogg').toString('base64');
   await p.setContent('<button id="play" onclick="x.play()">Play</button><audio id="x" loop preload="metadata" src="data:audio/ogg;base64,'+data+'"></audio>');
  }
  await p.evaluate(()=>{window.a=document.querySelector('audio');window.aa=[];for(let e of ['pause','play','waiting','ended','stalled','error'])a.addEventListener(e,()=>aa.push([e,Math.round(a.currentTime*1000),document.visibilityState]));});
  await p.click('#play');
  await p.waitForTimeout(1800);
  console.log(real,await p.evaluate(()=>[aa,a.paused,a.currentTime,a.error?.message,a.muted]));
  if((await p.evaluate(()=>a.paused))){
   await p.click('#play');await p.waitForTimeout(1200);
   console.log('replay',await p.evaluate(()=>[aa,a.paused,a.currentTime]));
  }
 }
} finally {await b.close()}
})().catch(e=>{console.log(e.message.slice(0,150));process.exit(1)})
