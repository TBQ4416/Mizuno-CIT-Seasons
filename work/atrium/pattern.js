
// Local mock-up of a contiguous, one-block-thick array, rendered from the packaged tiles.
let sketch;
function openPattern(id){
 if(!sketch)sketch=makeBoard();
 if(id)sketch.select(id);
}
function makeBoard(){
 const {panes,imgs}=D.glass,reader=new Map(),colors=$('palette'),grid=$('squares'),canvas=$('sample'),ctx=canvas.getContext('2d');
 const sides=[[0,-1],[0,1],[-1,0],[1,0],[-1,-1],[1,-1],[-1,1],[1,1]];
 let board=[],size=5,face=0,ink=2,drawSerial=0;
 const at=(x,y)=>x<0||x>=size||y<0||y>=size?-1:board[x+y*size];
 const physical=q=>face===1?q%size+size*(size-1-Math.floor(q/size)):q;
 function brush(k){
  if(!reader.has(k)){
   const texture=new Image();texture.src='data:image/png;base64,'+imgs[k];
   reader.set(k,texture.decode().then(()=>texture));
  }
  return reader.get(k);
 }
 function material(i){
  const x=i%size,y=Math.floor(i/size),paint=board[i];
  if(paint===-1)return {tile:-1,turn:0};
  let mask=0;
  sides.forEach(([dx,dy],m)=>{if(at(x+dx,y+dy)===paint)mask|=1<<m});
  const pane=panes[paint];
  const turn=face!==2&&pane.across[mask&15]?(face===0?-1:1):0;
  return {tile:pane.boards[face][mask],turn};
 }
 function recolor(i){
  if(i===-1)return;
  const b=grid.children[i];
  const a=physical(i),x=a%size,y=Math.floor(a/size),c=board[a];
  const text='第 '+(y+1)+' 行，第 '+(x+1)+' 格 · '+(c<0?'空':panes[c].name)+'，'+(c===ink?'取下':'放置'+panes[ink].name);
  b.setAttribute('aria-label',text);b.title=text;enterTab(b,c!==-1);
 }
 async function draw(){
  const seq=++drawSerial,cells=board.map((_,n)=>material(physical(n)));
  const item=panes[ink];
  $('laid').textContent=board.filter(n=>n>=0).length+' / '+board.length+' 格';
  $('axisNote').textContent=['朝北俯看 · 上方为北','朝南仰看 · 上方为南','立起后正看 · 上方为天'][face];
  for(const n of all('[data-face]'))enterTab(n,face===Number(n.dataset.face));
  for(const n of all('[data-ink]'))enterTab(n,ink===Number(n.dataset.ink));
  $('glassCard').innerHTML=esc(row(item.id)[1])+'　#'+item.id+icon('arrow');
  $('explain').textContent=item.id===1032?'青色可在六面连纹。同色相邻时去掉内框，挖空处保留转角。':
  face===2?'同色竖叠延长花纹。单格为 3 号图，四格从上到下依次为 2、1、1、0。左右并排时保留窗棂。':
  '顶面和底面沿用原版花纹。相邻同色优先沿南北连成一列，仅东西相连时横向延伸。并排的花窗之间保留窗棂。';
  for(let j=0;j<board.length;j++)recolor(j);
  const images=await Promise.all(cells.map(({tile})=>tile<0?null:brush(tile)));
  if(seq!==drawSerial)return;
  ctx.clearRect(0,0,canvas.width,canvas.height);
  ctx.imageSmoothingEnabled=false;
  for(let j=0;j<cells.length;j++){
   if(!images[j])continue;
   const x=16*(j%size),y=16*Math.floor(j/size),t=cells[j].turn;
   if(!t){ctx.drawImage(images[j],x,y);continue}
   // Integral quarter-turn about the cell centre. Looking up reverses the turn.
   ctx.save();
   ctx.setTransform(0,t,-t,0,x+8,y+8);
   ctx.drawImage(images[j],-8,-8);
   ctx.restore();
  }
  canvas.dataset.ready=String(seq);
 }
 function preset(kind){
  board=[];const m=(size-1)/2;
  for(let y=0;y<size;y++)for(let x=0;x<size;x++){
   const on=kind==='fill'||(kind==='ring'&&(x!==m||y!==m))||(kind==='turn'&&(x<m||y>m))||(kind==='strip'&&x===m);
   board.push(on?ink:-1);
  }
  draw();
 }
 function resize(s){
  size=s;canvas.width=canvas.height=size*16;
  grid.style.setProperty('--steps',size);grid.innerHTML='<button></button>'.repeat(size*size);
  Array.from(grid.children).forEach((btn,j)=>{
   btn.onclick=()=>{let i=physical(j);board[i]=board[i]===ink?-1:ink;draw()};
   btn.onkeydown=ev=>{
    let other=j+({ArrowLeft:-1,ArrowRight:1,ArrowUp:-size,ArrowDown:size}[ev.key]||0);
    if(j!==other&&grid.children[other]){ev.preventDefault();grid.children[other].focus()}
   };
  });
  preset('fill');
 }
 function select(i,force=false){
  let n=panes.findIndex(p=>p.id===i);if(n<0)return;
  ink=n;
  if(force||!$('paint').checked)board=board.map(k=>k<0?-1:ink);
  draw();
 }
 colors.innerHTML=panes.map(({name,boards,id},n)=>'<button title="'+name+' · #'+id+'" data-ink="'+n+'"><img alt="" src="data:image/png;base64,'+imgs[boards[2][0]]+'">'+name+'</button>').join('');
 for(let el of all('[data-ink]'))el.onclick=()=>select(panes[+el.dataset.ink].id);
 for(let el of all('[data-face]'))el.onclick=()=>{face=+el.dataset.face;draw()};
 for(let el of all('[data-style]'))el.onclick=()=>preset(el.dataset.style);
 $('glassCard').onclick=()=>openItem(panes[ink].id);
 $('boardSize').onchange=()=>resize(+$('boardSize').value);
 $('guides').onchange=()=>grid.classList.toggle('showlines',$('guides').checked);
 $('paint').onchange=()=>{if(!$('paint').checked)select(panes[ink].id)};
 resize(+$('boardSize').value);
 return {select:i=>{select(i,true);if(board.every(c=>c===-1))preset('fill')},read:()=>({board:[...board],face,ink,size,material:board.map((_,j)=>material(physical(j)).tile)})};
}

