from scene import *
from scipy.ndimage import label,find_objects
def scan():
 occupied=V>0
 occupied[:,:,0]=True
 out,n=label(occupied)
 dist=np.bincount(out.ravel())
 pieces=[];categories=collections.Counter()
 for j,g in enumerate(find_objects(out),1):
  if j==1:continue
  a,b,c=[r.start for r in g];x=a-160;z=b-160;y=c-2
  cells=V[g][out[g]==j]
  types=collections.Counter(name(k)for k in cells)
  categories[types.most_common()[0][0]]+=1
  pieces.append([int(dist[j]),x,y,z,dict(types)])
 print(len(pieces),'disconnected pieces,',sum(p[0]for p in pieces),'blocks',categories.most_common(25))
 pieces.sort(reverse=True)
 print(pieces[:6])
 save(WORK/'joins.json',pieces)
if __name__=='__main__':restore();scan()
