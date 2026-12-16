from look import *
from fieldguide import dataset
HERE=WORK/'sights';HERE.mkdir(exist_ok=True)
pivots=[(0,0),(-64,-64),(0,-64),(64,-64),(64,0),(64,64),(0,64),(-64,64),(-64,0)]
def floor(j,w=1008,q=2,aa=2):
 x,z=pivots[j]
 # Roof-off survey from directly above. Each image covers 64x64 full blocks.
 return develop(shoot((x+.5,60,z+.50076),(x+.5,0,z+.5),width=w,height=w,ortho=64,quality=q,threads=5,aa=aa,daylight=1,exp=.86,fog=0))
@lru_cache(None)
def columns():
 return {(x,y,z):[(a,b,c)for a,b,c,t in parts]for i,x,y,z,q,room,parts in read(WORK/'world.json')['placed']}
def over(r,size,w=424,q=1,aa=2):
 eye=r[10],2.62,r[11]
 aim=r[12],r[13]-63,r[14]
 x,y,z=r[7],r[8]-63,r[9];elements=columns().get((x,y,z),[(x,y,z)])
 if len(elements)>1:
  aim=np.array(aim)+(np.mean(elements,axis=0)-np.array([x,y,z]))
 dist=math.dist(eye,aim)
 vertical=('向上'in size or '向下'in size)
 h=2.65 if vertical else 2.42 if size!='单格放置' else 1.8
 if vertical and size[0]=='3':h=3.3
 if r[3]==31:h=4.5
 if r[3]==32:h=2.8
 if r[3]==28:h=1.72
 if r[3]==30:h=2.3
 if '床架'in r[1]:h=2.48
 fov=max(21,min(82,math.degrees(2*math.atan((h*.5)/dist))))
 return develop(shoot(eye,aim,fov,width=w,height=round(w*.635),aa=aa,quality=q,threads=5,exp=.85,fog=.00035))
def sample():
 init(5)
 floor(8,480,1,1).save(HERE/'sample.jpg',quality=90)
 init()
 d,_=dataset(); w=194;h=round(w*.635)
 nums=[1,32,34,42,81,89,109,123,182,206,211,221,255,300,350,398,436,444,451,511,521,628,638,683,804,863,963,994,1001,1006,1031,1059]
 contact=Image.new('RGB',(w*4,8*h))
 for n,i in enumerate(nums):
  shot=over(d['CATALOG'][i-1],d['sizes'][i-1],w,1,2)
  contact.paste(shot,(n%4*w,n//4*h))
 contact.save(HERE/'contact.jpg',quality=95)
def record():
 start=time.time()
 init(5)
 for j in range(len(pivots)):
  p=HERE/('plan'+str(j)+'.webp')
  if not p.exists():floor(j,1024,2,2).save(p,quality=88,method=4)
 init();d,_=dataset();scores=[]
 for i,(r,s)in enumerate(zip(d['CATALOG'],d['sizes']),1):
  p=HERE/f'v{i}.webp'
  if not p.is_file():
   view=over(r,s,424,1,2)
   view.save(p,quality=79,method=4)
  with Image.open(p) as im:
   assert im.size==(424,269)
   a=np.array(im.convert('L'));scores.append([i,float(a.mean()),float(a.std()),p.stat().st_size])
  if i%100==0: print('item',i,round(time.time()-start,2),flush=True)
 save(HERE/'qa.json',scores)
 print('finished',len(scores),sum(row[-1]for row in scores),round(time.time()-start,1),sorted(scores,key=lambda d:d[2])[:4])
if __name__=='__main__':
 if len(sys.argv)==1:sample()
 else:record()

