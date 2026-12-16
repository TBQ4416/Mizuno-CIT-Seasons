
// Rectilinear viewer for the saved equirectangular panoramas.
// GPU and software paths use the same forward/right/up basis.
function tourRenderer(canvas,ready,notify) {
 let serial=0,img=null,saved=[0,0],yaw=0,pitch=0,fov=1.1,gl=null,ctx=null,active=false,src=null,queued=false,timer;
 const clamp=(x,l,h)=>Math.min(h,Math.max(l,x)), TAU=Math.PI*2;
 let GPU, softmode=false;
 const note=()=>{document.getElementById('dragTip').classList.add('done')};
 function makeGL(){
  gl=canvas.getContext('webgl',{alpha:false,depth:false,antialias:false,preserveDrawingBuffer:true,powerPreference:'low-power'});
  if(!gl||gl.getParameter(gl.MAX_TEXTURE_SIZE)<3840)throw Error('Software projection');
  const program=gl.createProgram();
  for(let [kind,code] of [[gl.VERTEX_SHADER,'attribute vec2 XY; varying vec2 p; void main(){p=XY;gl_Position=vec4(XY,0.,1.);}'],[gl.FRAGMENT_SHADER,
  'precision highp float; varying vec2 p; uniform vec3 f,r,u; uniform sampler2D sky; void main(){vec3 d=normalize(f+p.x*r+p.y*u);vec2 st=vec2(fract(.5+atan(d.x,-d.z)*.15915494309),.5-asin(clamp(d.y,-1.,1.))*.31830988618); gl_FragColor=texture2D(sky,st);}']]){
   const obj=gl.createShader(kind);gl.shaderSource(obj,code);gl.compileShader(obj);
   if(!gl.getShaderParameter(obj,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(obj));
   gl.attachShader(program,obj);gl.deleteShader(obj);
  }
  gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error('Projection program');
  gl.useProgram(program);
  let pos=gl.getAttribLocation(program,'XY');gl.enableVertexAttribArray(pos);
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
  gl.vertexAttribPointer(pos,2,gl.FLOAT,false,0,0);
  gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  const loc=['f','r','u'].map(t=>gl.getUniformLocation(program,t));
  GPU=(w,h,f,r,u)=>{gl.viewport(0,0,w,h);gl.uniform3fv(loc[0],f);gl.uniform3fv(loc[1],r);gl.uniform3fv(loc[2],u);gl.drawArrays(gl.TRIANGLES,0,3)};
 }
 function asSoft(){
  if(gl){let other=canvas.cloneNode(false);canvas.replaceWith(other);canvas=other;gl=null}
  softmode=true;ctx=canvas.getContext('2d',{alpha:false});
 }
 try{makeGL()}catch(e){asSoft()}
 function upload(){
  if(!img)return;
  if(!softmode)gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);
  else{
   const tmp=document.createElement('canvas');tmp.width=img.naturalWidth;tmp.height=img.naturalHeight;
   let c=tmp.getContext('2d',{willReadFrequently:true});c.drawImage(img,0,0);
   src=c.getImageData(0,0,tmp.width,tmp.height);tmp.width=tmp.height=1;
  }
 }
 function cpu(w,h,f,r,u){
  const sw=src.width,sh=src.height,pixels=new Uint32Array(src.data.buffer);
  const frame=ctx.createImageData(w,h),to=new Uint32Array(frame.data.buffer);
  for(let y=0;y<h;y++){
   let b=1-(y+.5)*2/h;
   let a=f[0]+b*u[0],e=f[1]+b*u[1],g=f[2]+b*u[2];
   for(let x=0;x<w;x++){
    let k=(x+.5)*2/w-1,X=a+k*r[0],Y=e+k*r[1],Z=g+k*r[2];
    let col=(sw*(.5+Math.atan2(X,-Z)/TAU))|0;
    let row=(sh*(.5-Math.atan2(Y,Math.sqrt(X*X+Z*Z))/Math.PI))|0;
    to[y*w+x]=pixels[Math.min(row,sh-1)*sw+(col%sw)];
   }
  }
  ctx.putImageData(frame,0,0);
 }
 function paint(fast=false){
  queued=false;
  if(!active||!img||!canvas.clientWidth||!canvas.clientHeight)return;
  const {clientWidth:W,clientHeight:H}=canvas;
  let ratio=Math.min(window.devicePixelRatio||1,2,Math.sqrt((softmode?(fast?126000:1100000):3200000)/(W*H)));
  let w=Math.max(1,Math.round(W*ratio)),h=Math.max(1,Math.round(H*ratio));
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
  const x=Math.sin(yaw),z=Math.cos(yaw),y=Math.sin(pitch),b=Math.cos(pitch),dy=Math.tan(fov/2),dx=dy*(w/h);
  (softmode?cpu:GPU)(w,h,[x*b,y,-z*b],[z*dx,0,x*dx],[-x*y*dy,b*dy,z*y*dy]);
  ready(true);
 }
 function redraw(fast=false){
  pitch=clamp(pitch,-Math.PI/2+.0001,Math.PI/2-.0001);fov=clamp(fov,.45,1.68);yaw%=TAU;
  if(!queued){queued=true;requestAnimationFrame(()=>paint(fast))}
  if(softmode){clearTimeout(timer);if(fast)timer=setTimeout(()=>paint(),135)}
 }
 function reset(){[yaw,pitch]=saved;fov=canvas.clientWidth<550?1.36:1.125;redraw()}
 function zoom(delta){if(active){fov*=Math.exp(delta);redraw(true);note()}}
 function dispose(){serial++;active=false;img=src=null;canvas.style.opacity='0';canvas.hidden=true;ready(false)}
 function set(source,angle){
  dispose();active=true;canvas.hidden=false;saved=angle.slice();
  let i=new Image(),run=serial;
  i.onload=()=>{if(serial!==run)return;img=i;upload();reset()};
  i.onerror=()=>{if(serial===run){dispose();notify('全景暂时无法读取，已切到静态图。')}};
  i.src=source;
 }
 const held=new Map();
 const pair=()=>{let [a,b]=held.values();return Math.hypot(a[0]-b[0],a[1]-b[1])};
 canvas.addEventListener('pointerdown',e=>{
  if(!active||e.button!==0)return;
  canvas.setPointerCapture(e.pointerId);held.set(e.pointerId,[e.clientX,e.clientY]);
  canvas.classList.add('dragging');note();
 });
 canvas.addEventListener('pointermove',e=>{
  if(!active||!held.has(e.pointerId))return;
  let [x,y]=held.get(e.pointerId),last=held.size===2?pair():0;
  held.set(e.pointerId,[e.clientX,e.clientY]);
  if(held.size==1){let k=fov/canvas.clientHeight;yaw-=(e.clientX-x)*k;pitch+=(e.clientY-y)*k;redraw(true)}
  if(held.size===2&&last>4&&pair()>4)zoom(Math.log(last/pair()));
 });
 for(let event of ['pointerup','lostpointercapture','pointercancel'])canvas.addEventListener(event,e=>{
  held.delete(e.pointerId);if(!held.size)canvas.classList.remove('dragging');
 });
 canvas.addEventListener('wheel',e=>{if(!active||e.ctrlKey)return;e.preventDefault();zoom(clamp(e.deltaY*.0014,-.17,.17))},{passive:false});
 canvas.addEventListener('dblclick',reset);
 canvas.addEventListener('keydown',e=>{
  if(!active)return;
  switch(e.key){case 'ArrowRight':yaw+=.13;break;case 'ArrowLeft':yaw-=.13;break;case 'ArrowUp':pitch+=.12;break;case 'ArrowDown':pitch-=.12;break;
   case '+':case '=':zoom(-.13);break;case '-':zoom(.13);break;case 'Home':reset();break;default:return}
  e.preventDefault();note();redraw(true);
 });
 if(gl){
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();ready(false)});
  canvas.addEventListener('webglcontextrestored',()=>{makeGL();upload();redraw()});
 }
 new ResizeObserver(()=>redraw()).observe(canvas);
 return {set,dispose,reset,zoom,redraw,mode:softmode?'2d':'gl'};
}

