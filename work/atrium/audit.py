from scene import *
def supports():
 by=collections.defaultdict(list)
 for i,x,y,z,q,r,cells in placements:
  k=dk(i)
  m=C.get(k,{'mount':'floor'})
  nx,nz=normal(q)
  pts=set(tuple(a[:3])for a in cells)
  face=m['mount']
  if face=='floor':off=(0,-1,0)
  elif face=='wall':off=(-nx,0,-nz)
  elif face=='ceiling':off=(0,1,0)
  sup=[(u+off[0],v+off[1],w+off[2])for u,v,w in pts]
  sup=[pt for pt in sup if pt not in pts]
  if all(at(*a) in passthru for a in sup):by[(face,r)].append((i,x,y,z,q))
 print('missing support',sum(len(v) for v in by.values()))
 for k,v in by.items():print(*k,len(v),v[:5])
 for n,x,y,z,*_ in spots:
  a=[at(x,y+off,z)for off in range(-1,2)]
  if not (a[0] not in passthru and a[1:]==['air','air']):print('land',n,x,y,z,a)
 print('shared sign',[(v,n)for v,n in collections.Counter(tuple(p[:3])for p in labels).items()if n>1])
 print('missing',catalog())
if __name__=='__main__':restore();supports()
