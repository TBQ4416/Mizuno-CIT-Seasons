
const $=id=>document.getElementById(id), all=sel=>[...document.querySelectorAll(sel)];
const esc=t=>String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const icon=n=>'<svg class="i" aria-hidden="true"><use href="#i-'+n+'"></use></svg>';
const pad=(n,m=2)=>String(n).padStart(m,'0'), hall=n=>D.HALLS[n][0], catalog=D.CATALOG, dt=$('detail');
const still=k=>'data:image/webp;base64,'+M.still[k], usePhoto=(e,key)=>{e.src=still(key)};
const imageTag=(k,label='')=>'<img draggable="false" src="'+still(k)+'" alt="'+esc(label)+'">';
const row=i=>catalog[i-1],thumb=i=>'<img draggable="false" src="data:image/png;base64,'+M.thumb[i-1]+'" alt="">';
const enterTab=(k,v)=>k.setAttribute('aria-pressed',String(v));
const integer=(n,start,end)=>/^\d+$/.test(n)&&+n>=start&&+n<=end?Number(n):start;
let messageTimer,curTab='',zone=0,photo=0,song=-1,filterFav=false,pageNumber=0,saved=new Set(),activeCard=0,playOrder=0;
const favKey='mz-seasons-1-list';
try{saved=new Set(JSON.parse(localStorage.getItem(favKey)||'[]').filter(n=>Number.isInteger(n)&&row(n)))}catch(e){}
for(let k of all('[data-i]'))k.outerHTML=icon(k.dataset.i);
function notice(msg){
 clearTimeout(messageTimer);
 const e=$('notice');(dt.open?dt:document.body).appendChild(e);
 e.hidden=false;e.textContent=msg;messageTimer=setTimeout(()=>{e.hidden=true},2800);
}
function close(){if(dt.open)dt.close()}
function sheet(html){
 $('content').innerHTML=html;
 if(!dt.open)dt.showModal();
 dt.scrollTop=0;
}
dt.querySelector('button.dismiss').onclick=close;
dt.onclose=()=>{activeCard=0;$('content').replaceChildren();$('notice').hidden=true;document.body.appendChild($('notice'))};
dt.addEventListener('click',e=>{if(e.target===dt){let a=dt.getBoundingClientRect();if(e.clientX<a.left||e.clientX>a.right||e.clientY<a.top||e.clientY>a.bottom)close()}});
async function copy(text){
 try{await navigator.clipboard.writeText(text);notice('已复制到剪贴板');return}catch(e){}
 const t=document.createElement('textarea');(dt.open?dt:document.body).appendChild(t);t.value=text;t.select();
 let ok=false;try{ok=document.execCommand('copy')}catch(e){}t.remove();
 if(ok)notice('已复制到剪贴板');else window.prompt('请手动复制',text);
}
// Opening the encore is an explicit request to hear it. Remember the
// visitor's previous track, position and pause state while it plays.
let encore=null;
const codaName='The End of the World';
const audio=$('audio'),sec=n=>!Number.isFinite(n)?'0:00':Math.floor(n/60)+':'+pad(Math.floor(n%60));
function range(el){el.style.setProperty('--pct',100*el.value/Math.max(1,+el.max)+'%')}
function volume(){
 audio.volume=$('vol').value/100;audio.muted=audio.volume===0;
 $('volText').textContent=$('vol').value+'%';range($('vol'));
 $('mute').innerHTML=icon(audio.muted?'mute':'vol');
 $('mute').setAttribute('aria-label',audio.muted?'取消静音':'静音');
}
let rememberVol=55;
$('vol').oninput=volume;
$('mute').onclick=()=>{if(+ $('vol').value>0){rememberVol=+$('vol').value;$('vol').value=0}else $('vol').value=rememberVol;volume()};
function progress(){
 let t=audio.currentTime||0,d=audio.duration;
 $('elapsed').textContent=sec(t);$('length').textContent=sec(d);
 $('seek').max=Number.isFinite(d)?d:1;$('seek').value=t;range($('seek'));
}
function playState(){
 let stop=audio.paused;
 for(let btn of [$('play'),$('shortcut'),$('codaPlay')]){
  btn.innerHTML=icon(stop?'play':'pause');btn.title=(stop?'播放':'暂停')+'《'+$('songName').textContent+'》';btn.setAttribute('aria-label',btn.title);
 }
 $('disk').style.animationPlayState=stop?'paused':'running';
}
audio.onplay=audio.onpause=playState;
audio.ontimeupdate=audio.onloadedmetadata=progress;
audio.onerror=()=>notice('此浏览器无法播放 Ogg，可用新版 Edge 或 Chrome 打开。');
$('seek').oninput=()=>{if(Number.isFinite(audio.duration))audio.currentTime=Number($('seek').value);range($('seek'))};
function playSong(){
 let seq=++playOrder;
 audio.play().catch(e=>{if(seq===playOrder&&e.name!=='AbortError')notice('请在支持 Ogg 的浏览器中点播放。')});
}
function selectSong(n,keepPlaying=!audio.paused,position=0){
 if(song!==n){
  song=n;playOrder++;
  const special=n==='coda';
  audio.src='data:audio/ogg;base64,'+(special?M.coda.audio:M.audio[n]);audio.load();
  if(position)audio.currentTime=position;
  $('songName').textContent=special?codaName:D.TRACKS[n][1];
  $('songName').title=special?'纯器乐交响改编':D.TRACKS[n][2];
  $('songHall').textContent=special?'暮潮听音室 · 交响版':hall(n)+' · '+pad(n+1)+' / 10';
  const art=special?'data:image/webp;base64,'+M.coda.still:still(D.views[n].anchor);
  $('disk').firstElementChild.style.backgroundImage='url("'+art+'")';
  playState();progress();
 }
 if(keepPlaying&&audio.paused)playSong();
}
function toggleSong(){if(audio.paused)playSong();else audio.pause()}
$('shortcut').onclick=$('disk').onclick=$('play').onclick=$('codaPlay').onclick=toggleSong;
$('skip').onclick=()=>{
 if(encore){audio.currentTime=0;playSong();return}
 $('follow').checked=false;selectSong((song+1)%10,true);
};
$('follow').onchange=()=>{if($('follow').checked)selectSong(zone)};
$('listSongs').onclick=()=>{
 const h=D.TRACKS.map(([key,name,desc],n)=>'<button data-track="'+n+'" '+(n===song?'aria-current="true"':'')+'>'+imageTag(D.views[n].anchor)+'<span><b>'+esc(name)+'</b>　'+esc(hall(n))+'<small>'+esc(desc)+'</small></span>'+icon(n===song&&!audio.paused?'pause':'play')+'</button>').join('');
 sheet('<div class="sheet"><h2 id="dTitle">馆内乐曲</h2>'+h+'</div>');
 for(let el of all('[data-track]'))el.onclick=()=>{
  const i=+el.dataset.track;close();
  if(i===song)toggleSong();else{$('follow').checked=false;selectSong(i,true)}
 };
};
volume();
function encoreControls(on){
 $('follow').parentElement.hidden=$('listSongs').hidden=document.querySelector('.cycle').hidden=on;
 $('codaPlay').hidden=!on;
 $('skip').title=on?'从头播放':'下一首';
 $('skip').setAttribute('aria-label',$('skip').title);
 $('skip').innerHTML=icon(on?'orbit':'skip');
 $('coda').innerHTML=on?icon('back')+'返回合奏厅':icon('note')+'散场之后，还有一首'+icon('play');
 $('coda').title=on?'回到羊毛合奏厅':'进入听音室并播放音乐';
}
function leaveEncore(){
 if(!encore)return;
 const saved=encore;encore=null;
 encoreControls(false);
 $('place').textContent=hall(zone);$('prose').textContent=D.story[zone];
 selectSong(saved.song,saved.playing,saved.time);
}
$('coda').onclick=()=>{
 if(encore){showPhoto(photo);return}
 encore={song,time:audio.currentTime,playing:!audio.paused};
 encoreControls(true);
 selectSong('coda',true);
 $('flat').src='data:image/webp;base64,'+M.coda.still;
 $('flat').alt=$('sceneTitle').textContent=$('place').textContent='暮潮听音室';
 $('photoHint').textContent=codaName;
 $('where').textContent='360° 全景 · 交响器乐版';
 $('prose').textContent='帷幕落下，琴声又响了起来。窗外的海上还留着一条月光。回到游戏，在羊毛合奏厅的蓝白旗下，轻点唱片机就能来这里坐一坐。';
 $('dragTip').hidden=$('zoom').hidden=false;
 $('stage').classList.remove('flat');
 pano.set('data:image/webp;base64,'+M.coda.pano,[0,.05]);
};
// The map's orientation matches the floor plan: north is the fish market.
const motes=[[628,444,182,1,639,1032],[267,255,320,308,332,356],[372,396,428,436,195,1001],[444,451,518,521,511,32],[34,36,45,579,711,733],[628,638,601,625,633,42],[1,3,15,31,128,138],[182,206,221,162,181,211],[1032,1036,1040,1043,1011,1027],[1,34,807,123,1032,1027]];
const pano=tourRenderer($('sphere'),ok=>{$('sphere').style.opacity=ok?'1':'0'},notice);
const mapNode=n=>imageTag(D.views[n].anchor)+esc(hall(n));
$('map').innerHTML=[1,2,3,8,0,4,7,6,5].map(n=>'<button data-loc="'+n+'" title="'+D.HALLS[n][2]+'">'+mapNode(n)+'</button>').join('');
$('garden').innerHTML=mapNode(9)+' <small>128 × 128 自由建造区</small>'+icon('arrow');$('garden').dataset.loc='9';
for(let el of all('[data-loc]'))el.onclick=()=>goRoom(+el.dataset.loc);
function nextScene(n){
 const count=D.views[zone].images.length;
 goRoom(zone,(photo+n+count)%count,false);
}
$('prevPhoto').onclick=()=>nextScene(-1);$('nextPhoto').onclick=()=>nextScene(1);
$('recenter').onclick=pano.reset;$('zIn').onclick=()=>pano.zoom(-.14);$('zOut').onclick=()=>pano.zoom(.14);
function big(){return !!document.fullscreenElement||$('stage').classList.contains('big')}
function bigIcon(){$('full').innerHTML=icon(big()?'close':'full');$('full').title=big()?'退出全屏':'全屏';$('full').setAttribute('aria-label',$('full').title);pano.redraw()}
$('full').onclick=async()=>{
 const s=$('stage');
 if(document.fullscreenElement)await document.exitFullscreen();
 else if(s.classList.contains('big'))s.classList.remove('big');
 else try{await s.requestFullscreen()}catch(e){s.classList.add('big')}
 bigIcon();
};
document.addEventListener('fullscreenchange',bigIcon);
document.addEventListener('keydown',e=>{
 if(dt.open||curTab!=='tour')return;
 if(e.key==='Escape'&&$('stage').classList.contains('big'))$('full').click();
 if(e.target===$('sphere')||e.target.tagName==='INPUT'||e.altKey||e.metaKey||e.ctrlKey)return;
 if(e.key==='ArrowLeft'||e.key==='ArrowRight')nextScene(e.key==='ArrowLeft'?-1:1);
});
function showPhoto(n){
 leaveEncore();
 const v=D.views[zone];photo=n;
 const [key,label]=v.images[photo];
 const piano=key==='piano'&&zone===7;
 $('stamp').hidden=piano;$('coda').hidden=!piano;
 if(piano)encoreControls(false);
 usePhoto($('flat'),key);$('flat').alt=label;
 $('sceneTitle').textContent=label;
 const spot=D.HALLS[zone][5].find(s=>s[0]===label)||(key==='central'||key==='atnight'?D.HALLS[6][5][0]:null);
 $('where').textContent=(spot?'传送点  ':'馆口  ')+(spot||D.HALLS[zone][4])[1].join(' · ');
 $('photoHint').textContent=n===0?hall(zone):'取景　'+pad(n+1);
 $('frameNum').textContent=pad(n+1)+' / '+pad(v.images.length);
 $('stamp').innerHTML=n===0?icon('pan')+'360° 全景':icon('compass')+hall(zone);
 if(zone===8){
  $('explore').innerHTML='试铺花窗'+icon('tile');$('explore').onclick=()=>{location.hash='#pattern'};
  $('shelf').querySelector('a').textContent='本馆全部装饰　→';
  $('shelf').querySelector('a').onclick=e=>{e.preventDefault();openCatalog(8,false)};
 }else{
  $('shelf').querySelector('a').innerHTML='全部装饰'+icon('arrow');
  $('shelf').querySelector('a').onclick=e=>{e.preventDefault();openCatalog()};
 }
 $('dragTip').hidden=$('zoom').hidden=n>0;
 $('stage').classList.toggle('flat',n!==0);
 if(n===0)pano.set('data:image/webp;base64,'+M.pano[zone],v.angle);
 else pano.dispose();
 for(let e of all('#stills button'))enterTab(e,+e.dataset.picture===n);
}
function mountRoom(n){
 zone=n;const v=D.views[zone],record=D.HALLS[n];
 for(let el of all('[data-loc]'))enterTab(el,+el.dataset.loc===n);
 $('stills').innerHTML=v.images.map(([k,name],j)=>'<button data-picture="'+j+'">'+imageTag(k)+(j===0?icon('pan'):'')+'<span>'+name+'</span></button>').join('');
 for(let el of all('[data-picture]'))el.onclick=()=>goRoom(zone,+el.dataset.picture,false);
 $('place').textContent=record[0];$('where').textContent='XYZ  '+record[4][1].join(' · ');$('prose').textContent=D.story[n];
 $('explore').innerHTML=(n===0?'浏览图鉴':n===9?'查看试摆清单':'本馆装饰 · '+catalog.filter(r=>r[5]===n).length)+icon('arrow');
 $('explore').onclick=()=>{if(zone===9)openCatalog(-1,true);else openCatalog(zone===0?-1:zone,false)};
 $('shelfTitle').textContent=n===0?'初次来访，试试这几件':n===9?'带去庭院试一试':'本馆选品';
 listCards($('picks'),motes[n]);
 if($('follow').checked||song<0)selectSong(n);
 document.querySelector('nav a[data-tab=tour]').href='#tour/'+zone+'/0';
}
function goRoom(n,m=0,up=true){
 close();
 const h='#tour/'+n+'/'+m;
 if(location.hash===h){if(encore)showPhoto(m);else if(!m)pano.reset();if(up)toTop();return}
 if(!up){history.replaceState(null,'',h);showPhoto(m);return}
 location.hash=h;
}
const toTop=()=>window.scrollTo(0,0);
function route(){
 leaveEncore();
 const [tab,i,k]=location.hash.slice(1).split('/');
 const t=['catalog','visit','tour','pattern'].includes(tab)?tab:'tour';
 const before=curTab;curTab=t;close();
 for(let a of all('nav a')){if(a.dataset.tab===t)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')}
 for(let name of ['catalog','visit','tour','pattern'])$(name).hidden=t!==name;
 if(t==='tour'){
  const n=integer(i,0,9),m=integer(k,0,D.views[n].images.length-1);
  if(n!==zone||before!=='tour')mountRoom(n);
  showPhoto(m);
 }else{
  if(before==='tour')pano.dispose();
  if(song<0)selectSong(0,false);
  if(t==='visit')manual();else if(t==='pattern')openPattern();else results(false);
 }
 if(!big())toTop();
}


// Inventory and the visitor's local shortlist.
function displayStars(){
 $('nStar').textContent=saved.size;$('pocket').classList.toggle('saved',saved.size>0);
 for(let el of all('[data-card] .flag')){
  const n=+el.parentNode.dataset.card;
  el.innerHTML=(row(n)[16]?'可互动 ':'')+(saved.has(n)?icon('star'):'');
 }
}
function storeStar(i){
 if(saved.has(i))saved.delete(i);else saved.add(i);
 try{localStorage.setItem(favKey,JSON.stringify([...saved]))}catch(e){notice('浏览器未允许保存，清单仅本次打开有效。')}
 displayStars();if(curTab==='catalog')results(false);
 if(activeCard===i)updateStar(i);
}
function updateStar(i){
 const yes=saved.has(i);enterTab($('saveOne'),yes);$('saveOne').innerHTML=icon('star')+(yes?'移出清单':'加入试摆清单');
}
function openItem(i){
 const r=row(i),primary=row(r[4]),command='/give @s mzc:'+primary[0]+' 1';
 const root=i===r[4]?'':'<div class="sub">领取「'+esc(primary[1])+'」后按'+esc(r[17])+'方式放置。</div>';
 const notes=i===1032?"青色玻璃的六面均会连纹。试着用同色铺成 3 × 3 的墙或天窗，再挖去中间一块，内角会自动补上窗框。":D.NOTES[r[15]]||r[16]||'可以在游戏中用指南针查询用法，领取同款带到庭院试摆。';
 activeCard=i;
 sheet('<div class="data"><div class="art"><div class="exhibitTabs"><button data-view="sight">陈列</button><button data-view="single">单品</button><button data-view="plan">位置图</button></div><div id="previewPlace"></div><small id="picNote"></small></div><div class="entry">'+
 '<div class="kicker">#'+pad(i,4)+'　/　'+esc(D.CATEGORIES[r[3]])+'</div><h2 id="dTitle">'+esc(r[1])+'</h2><div class="sub">'+esc(r[2])+'</div>'+
 '<code>mzc:'+esc(r[0])+'</code>'+root+'<p>'+esc(notes)+'</p>'+
 '<button class="stop" id="goZone">'+icon('compass')+esc(hall(r[5]))+'  ·  '+esc(D.ROOMS[r[6]])+icon('arrow')+'</button>'+
 '<div class="sub">展品坐标　'+r.slice(7,10).join('　')+'</div><div class="actions"><button id="saveOne" class="outline"></button><button class="go" id="copyCommand" title="'+esc(command)+'">复制领取指令</button></div></div></div>');
 const viewItem=mode=>{
  for(let e of all('[data-view]'))enterTab(e,mode===e.dataset.view);
  let code=thumb(i),text=esc(r[17])+'　·　'+esc(D.sizes[i-1]);
  if(mode==='sight'){
   code='<img class="vignette" alt="'+esc(r[1])+'在展馆内的陈列视角" src="data:image/webp;base64,'+M.sight[i-1]+'">';
   text=esc(D.ROOMS[r[6]])+'　·　存档渲染';
  }
  if(mode==='plan'){
   const [cx,cz]=[[0,0],[-64,-64],[0,-64],[64,-64],[64,0],[64,64],[0,64],[-64,64],[-64,0]][r[5]];
   const pos=(x,z)=>'left:'+((x-cx+31.5)/64*100)+'%;top:'+((z-cz+31.5)/64*100)+'%';
   code='<div class="planPic"><img alt="'+esc(hall(r[5]))+'楼层位置图" src="data:image/webp;base64,'+M.plan[r[5]]+'"><span class="spot" style="'+pos(r[7]+.5,r[9]+.5)+'"></span><span class="pin" style="'+pos(r[10],r[11])+'"></span></div>';
   text='<b class="tinyDiamond">◆</b> 展品　<b class="tinyMark">●</b> 落脚点　↑ 北';
  }
  $('previewPlace').className=mode;$('previewPlace').innerHTML=code;$('picNote').innerHTML=text;
 };
 for(let e of all('[data-view]'))e.onclick=()=>viewItem(e.dataset.view);
 viewItem('sight');
 if(r[3]===31){
  const preview=document.createElement('button');preview.className='outline';preview.id='tryThis';preview.textContent='试铺这款';
  preview.onclick=()=>{close();openPattern(i);location.hash='#pattern'};
  dt.querySelector('.actions').appendChild(preview);
 }
 updateStar(i);$('saveOne').onclick=()=>storeStar(i);
 $('copyCommand').onclick=()=>copy(command);$('goZone').onclick=()=>goRoom(r[5]);
}
function listCards(el,list){
 if(!list.length){el.innerHTML='<div class="empty">'+(filterFav&&!saved.size?'清单还是空的。打开一件装饰，点「加入试摆清单」。':'没有匹配的装饰，试试更短的关键词或重置筛选。')+'</div>';return}
 el.innerHTML=list.map(i=>{
  const r=row(i);
  return '<button class="item" data-card="'+i+'" title="'+esc(hall(r[5])+' · '+D.ROOMS[r[6]]+'　'+r[1])+'"><span class="code">#'+pad(i,4)+'</span><span class="flag">'+(r[16]?'可互动 ':'')+(saved.has(i)?icon('star'):'')+'</span>'+thumb(i)+'<b>'+esc(r[1])+'</b><small>'+esc(D.ROOMS[r[6]])+'</small></button>';
 }).join('');
 for(let e of el.querySelectorAll('[data-card]'))e.onclick=()=>openItem(+e.dataset.card);
}
function options(arr){return arr.map((title,k)=>'<option value="'+k+'">'+esc(title)+'</option>').join('')}
$('category').innerHTML='<option value="-1">全部类别</option>'+options(D.CATEGORIES);
$('zone').innerHTML='<option value="-1">全部展馆</option>'+options(D.HALLS.slice(0,9).map(r=>r[0]));
const normalize=t=>t.toLowerCase().normalize('NFKC').replace(/[\s·_\-]/g,'');
const itemKeys=catalog.map((r,i)=>normalize([r[1],r[2],'mzc:'+r[0],D.CATEGORIES[r[3]],D.ROOMS[r[6]],hall(r[5]),r[16],r[17],r[3]===31?'玻璃无缝连纹顶面底面CTM':''].join(' ')));
const per=30;
function results(reset=true){
 if(reset)pageNumber=0;
 const q=$('query').value.trim().normalize('NFKC'), num=/^#?\s*\d+$/.test(q)?Number(q.replace(/[#\s]/g,'')):null;
 const terms=q.toLowerCase().split(/\s+/).map(normalize),z=+$('zone').value,g=+$('category').value,act=$('active').checked;
 let matches=[];
 for(let j=0;j<catalog.length;j++){
  const r=catalog[j];
  if(filterFav&&!saved.has(j+1)||z>=0&&r[5]!==z||g>=0&&r[3]!==g||act&&!r[16])continue;
  if(num===null?terms.every(s=>itemKeys[j].includes(s)):num===j+1)matches.push(j+1);
 }
 const total=matches.length,count=Math.ceil(total/per);
 pageNumber=Math.max(0,Math.min(pageNumber,count-1));
 const start=pageNumber*per;
 $('nResults').textContent=(filterFav?'试摆清单　':'')+'共 '+total+' 款'+(count>1?'　·　第 '+(pageNumber+1)+' / '+count+' 页':'');
 $('export').hidden=!filterFav||total===0;
 $('export').onclick=()=>copy(matches.map(i=>{
  let r=row(i);return '#'+pad(i,4)+'　'+r[1]+'　'+hall(r[5])+' / '+D.ROOMS[r[6]]+'　'+r.slice(7,10).join(' ')+'　/give @s mzc:'+row(r[4])[0]+' 1';
 }).join('\n'));
 enterTab($('onlyStar'),filterFav);
 listCards($('items'),matches.slice(start,start+per));
 let html='';
 if(count>1){
  const link=(n,label)=>'<button class="page" data-page="'+n+'" aria-label="第 '+(n+1)+' 页" '+(n===pageNumber?'aria-current="page" ':'')+(n<0||n>=count?'disabled':'')+'>'+label+'</button>';
  html=link(pageNumber-1,icon('back'));
  let skip=false;
  for(let j=0;j<count;j++){
   if(j>0&&j<count-1&&Math.abs(j-pageNumber)>1){if(!skip)html+='<span>…</span>';skip=true;continue}
   html+=link(j,j+1);skip=false;
  }
  html+=link(pageNumber+1,icon('next'));
 }
 $('pages').innerHTML=html;
 for(let e of all('[data-page]'))e.onclick=()=>{pageNumber=+e.dataset.page;results(false);$('filters').scrollIntoView()};
}
function resetFilters(z=-1,fav=false,category=-1){
 $('query').value='';$('zone').value=z;$('category').value=category;$('active').checked=false;filterFav=fav;pageNumber=0;
}
function openCatalog(z=-1,fav=false,category=-1){
 close();resetFilters(z,fav,category);
 if(curTab==='catalog'){toTop();results()}else location.hash='#catalog';
}
$('clear').onclick=()=>{resetFilters();results()};
$('pocket').onclick=()=>openCatalog(-1,true);
$('onlyStar').onclick=()=>{filterFav=!filterFav;results()};
for(let k of ['zone','category','active'])$(k).onchange=()=>results();
$('query').oninput=()=>results();
$('query').onkeydown=e=>{if(e.key==='Enter'&&$('items').querySelectorAll('[data-card]').length===1)$('items').querySelector('[data-card]').click()};
$('toWindow').onclick=$('roofLink').onclick=()=>goRoom(8,1);
function manual(){
 if($('manual').children.length)return;
 const cards=[
 ['central','打开地图','用基岩版 26.70 或更高版本打开 <em>Mizuno_Seasons_1.0.5.mcworld</em>，导入完成后进入「水野四季馆」。水野工艺 1.21.110 材质、装饰、十首分区配乐和隐藏曲都在存档里。单独的 <em>Mizuno_CIT_1.2.11.mcaddon</em> 留给其他世界使用。','从中庭出发',()=>goRoom(0)],
 ['balcony','用指南针找路','手持指南针点方块，选择「九馆地图」即可传送到展区和小店。点一件装饰能查看同款。走遍九馆后可在地图页领一颗纪念星。也可用「搜索展品」输入编号、名称或 ID。指南针放在背包里，空手轻点就能试用大部分互动装饰。','试搜一件装饰',()=>openCatalog()],
 ['roof','同一扇窗，从两边看','在「彩陶花窗馆」的陶瓦廊点牌子登上琉璃露台，或在九馆地图里选「花窗仰望」。青色玻璃六面连纹。其余 12 色用 Mizuno 原图，顶底和侧面都是单格 3、两格 2 和 0、三格 2、1、0。成片天窗按南北分列，东西单排会自动转向。','查看 13 款花窗',()=>openCatalog(-1,false,31)],
 ['yard','自由建造，原路返回','<kbd>潜行</kbd> 并用指南针点任意方块，前往「筑梦庭院」。完整草坪有 128 × 128 格，南侧木亭备有试装墙和吊梁。再做一次相同操作即可返回上次离开的位置。在「材料与互动用品」里领壁挂旋转杖。点墙上的装饰顺时针转 22.5°，潜行时反向。','走进筑梦庭院',()=>goRoom(9)],
 ['snowy','动手试一试','拿胡萝卜轻点兔子、拿雪球找雪人，或用音符盒试玩合奏。床架需要手持床安装。到咖啡馆磨豆，到书院看纸上多出一行字。可分次吃的点心用完后约 45 秒会补齐。','先看兔子怎么玩',()=>openItem(182)],
 ['atnight','给散步选一首曲子','在游戏里打开指南针的「音乐」，音量可按 5% 调整，0 为静音。可以固定一曲，也能随馆自动切换。若听不到，请检查游戏的主音量和音乐音量。这里的试听与游戏设置相互独立。','试听十首配乐',()=>$('listSongs').click()],
 ['field2','随身试摆清单','在图鉴打开装饰，可在「陈列」「单品」「位置图」间切换。点「加入试摆清单」就能先记下几件。清单会保存在此浏览器允许的本地存储里，可以一并复制。回到游戏，按编号搜索即可领同款。合并的壁挂或吊挂款会自动对应到主物品。网页清单不写入存档。','查看清单',()=>openCatalog(-1,true)],
 ['ceiling','转动视角','全景中按住鼠标或用单指拖动，滚轮或双指缩放，双击回正。可用方向键环顾，按 <kbd>Home</kbd> 回正。点缩略图看细节，点右上角进入全屏。离线视图按存档数据绘制，互动与动态光照请进游戏体验。','仰望连纹天窗',()=>goRoom(8,2)]
 ];
 $('manual').innerHTML=cards.map(([im,title,description,cta],n)=>'<article class="manualCard"><img class="sectionpic" src="'+still(im)+'" alt=""><h2>'+title+'</h2><p>'+description+'</p><button data-lesson="'+n+'">'+cta+icon('arrow')+'</button></article>').join('');
 for(let e of all('[data-lesson]'))e.onclick=cards[+e.dataset.lesson][4];
}
history.scrollRestoration='manual';
window.addEventListener('hashchange',route);
displayStars();route();

