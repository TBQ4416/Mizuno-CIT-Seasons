from scene import *
from coating import assert_surface
def materials():
 surfs=assert_surface()
 live=read(WORK/'live.json')
 mapping={}
 rail={};miss=[];totals=collections.Counter()
 for pos,st in live.items():
  x,y,z=map(int,pos.split(','));k=at(x,y,z)
  if k in all_ids[1029:1059]:
   v=sum(st['mzc:ctm_'+c]<<(3*j)for j,c in enumerate('abc'))if 'mzc:ctm_a' in st else st['mzc:glass_join']+4*st['mzc:cap_a']+32*st['mzc:cap_b']
   mapping[pos]=[k,v];totals[k]+=1
  elif k.endswith('_fence'):
   rail[pos]=st;mask=0
   for j,(direction,dx,dz)in enumerate(zip(DIRS,[0,1,0,-1],[-1,0,1,0])):
    b=at(x+dx,y,z+dz);on=st['minecraft:connection_'+direction]
    if on:mask|=1<<j
    expected=b.endswith('_fence') or b.endswith('_fence_gate')
    if expected and not on:miss.append((pos,k,direction,b))
    if on and b=='air':miss.append((pos,k,direction,'air'))
    if expected:totals['abutments']+=1
    if on and ((dx and max(x,x+dx)%16==0)or(dz and max(z,z+dz)%16==0)):totals['seams']+=1
   totals['rail:'+str(mask)]+=1
  elif k.endswith('_fence_gate'):totals['gates']+=1
 save(WORK/'applied.json',mapping)
 save(WORK/'rail_check.json',dict(count=len(rail),errors=miss,totals=totals))
 print('rails',len(rail),len(miss),miss[:5], 'direct neighbours',totals['abutments'],'across chunks',totals['seams'])
 print('glass',sum(n for k,n in totals.items() if k.startswith('glass_')),'cyan',totals['glass_cyan'],'gates',totals['gates'])
 subprocess.run(['node','proof.mjs',str(BP/'scripts/ctm.js')],check=True)
 assert not miss
if __name__=='__main__':restore();materials()
