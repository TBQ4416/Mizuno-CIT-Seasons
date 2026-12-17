from scene import *
def match_grain():
 # Where a short tenon interrupted a continuous run, restore that run. Through
 # beams take precedence over a branch; avoid changing trunks or pier junctions.
 logcodes=[i for i,(k,_)in enumerate(pal) if k.endswith(('_log','_wood'))]
 fixes=[]
 for u,v,w in np.argwhere(np.isin(V,logcodes)):
  k,st=pal[V[u,v,w]];a=st['pillar_axis']
  nbs={ax:[pal[V[u+i*d,v+j*d,w+m*d]] for d in (-1,1)]for i,j,m,ax in [(1,0,0,'x'),(0,1,0,'z'),(0,0,1,'y')]}
  if any(t==k for t,info in nbs[a]):continue
  for side,run in nbs.items():
   if any(t!=k or info['pillar_axis']!=side for t,info in run):continue
   fixes.append([int(u-origin()),int(w-2),int(v-origin()),k,a,side]);break
 for x,y,z,k,_,t in fixes:put(x,y,z,B(k,pillar_axis=t))
 print('matched timber joints',len(fixes))
 save(WORK/'timber.json',fixes)
def grain_issues():
 code=np.array(['none'if not k.endswith(('_log','_wood'))else t['pillar_axis']for k,t in pal])
 idx=np.array([i for i,(k,t) in enumerate(pal) if k.endswith(('_log','_wood'))])
 its=np.argwhere(np.isin(V,idx))
 s=np.array([code[i+0]for i in V[tuple(its.T)]])
 print('timbers',len(its),dict(collections.Counter(s)))
 sides=np.zeros((len(pal),2),int)
 for j,k in enumerate(sorted({pal[x][0] for x in idx}),1):
  for n in idx:
   if pal[n][0]==k:sides[n]=[j,'xzy'.index(code[n])]
 count=collections.Counter()
 bins=collections.defaultdict(list)
 for u,v,w in its:
  k,a=sides[V[u,v,w]]
  if w<1:continue
  x,z,y=map(int,(u-origin(),v-origin(),w-2))
  if abs(x)>105 and x<275 or abs(z)>110:continue
  nbs=[(sides[V[u+i,v+j,w+m]][0]==k)+(sides[V[u-i,v-j,w-m]][0]==k)*1 for i,j,m in [(1,0,0),(0,1,0),(0,0,1)]]
  # A log isolated in its own direction but through-running in another.
  if nbs[a]==0 and max(nbs)==2:
   desc=(pal[V[u,v,w]][0][10:],'xzy'[a],'xzy'[nbs.index(2)])
   count[desc]+=1
   if len(bins[desc])<14:bins[desc].append((x,y,z))
 print('suspect',count.total())
 for desc,n in count.most_common():print(desc,n,bins[desc])
if __name__=='__main__':
 restore();grain_issues()
