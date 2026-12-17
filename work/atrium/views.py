from common import *
import numpy as np,ctypes as ct,time
from scipy.ndimage import gaussian_filter
VIZ=WORK/'viz'
native=ct.CDLL(str(VIZ/'museum.dll'))
ptr=ct.c_void_p;I=ct.c_int
native.camera.argtypes=[ptr]+[I]*5+[ptr];native.camera.restype=None
native.bake.argtypes=[ptr]*5+[I]*2;native.bake.restype=None
cached=None
def init(height=70,cut=None):
 global cached
 data=np.load(VIZ/'geometry.npz')
 cached=[np.ascontiguousarray(data[k])for k in ['grid','pal','tex','pix','quad']]
 assert cached[-1].shape[1]==17
 assert cached[0].dtype=='uint16'and cached[1].dtype=='int32'
 if cut:cut(cached[0])
 if hasattr(native,"grid_size"):native.grid_size(*cached[0].shape[:2])
 native.bake(*[v.ctypes.data for v in cached],len(cached[-1]),height+2)
def shoot(eye,aim,fov=65,width=896,height=None,ratio=16/9,aa=1,quality=0,threads=8,ortho=0,shift=0,sun=(-.44,.71,.68),daylight=1,exp=1,fog=.0022):
 h=height or round(width/ratio)
 buf=np.empty((h,width,3),'f')
 opts=np.array([*eye,*aim,math.tan(math.radians(fov)/2)*2,ortho,shift,daylight,exp,fog,*sun],'f')
 native.camera(opts.ctypes.data,width,h,aa,quality,threads,buf.ctypes.data)
 assert np.isfinite(buf).all()
 return buf
def develop(buf,glow=.13):
 # Film response to the linear-light samples. Keep brick and oak colour separation.
 h,w=buf.shape[:2]
 buf=np.maximum(buf,0)
 small=buf[::2,::2]
 hot=np.maximum(small-.69,0)
 if glow:
  halo=gaussian_filter(hot,(max(.7,h/350),max(.7,h/350),0))*.76+gaussian_filter(hot,(h/83,h/83,0))*.66
  buf+=glow*halo.repeat(2,axis=0).repeat(2,axis=1)[:h,:w]
 a=buf*1.14
 result=(a*(1.22*a+.6))/(a*(1.15*a+.99)+.58)
 display=np.clip(result,0,1)**.46
 return Image.fromarray(np.uint8(display*255+.5))
views={
'court':((.5,3.35,18.5),(.5,9.3,.5),73),
'entry':((32,17,161),(0,17,70),57),
'front':((-.1,7,133),(.5,19,83),67),
'bird':((147,119,180),(0,16,0),58),
'bakery':((48.5,3,-74),(48.5,3,-81),67),
'toy':((-78.5,3,54),(-79.5,2,47),67),
'field':((414,15,49),(384,3,74),64),
'loft':((19.5,14,22),(-2,11,0),66),
'street':((65,3,-38),(65,6,-75),62),
'sea':((3,3,-60),(-17,6,-77),64),
'window':((-73.5,3,15.5),(-87.5,5,15.5),69)}
def render(tag,alias=None,**kw):
 t=time.time()
 p=VIZ/((alias or tag)+'.png')
 eye,aim,fov,*opts=views[tag]
 scene={**(opts[0]if opts else {}),**kw}
 img=develop(shoot(eye,aim,fov,**scene))
 img.save(p)
 print(p.name,img.size,round(time.time()-t,2),flush=True)
 return img
if __name__=='__main__':
 init()
 for tag in (sys.argv[1:]or views):render(tag)
