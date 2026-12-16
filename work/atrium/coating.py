"""Connected architectural blocks are not additional catalogue entries.
Resolve CTM shapes once across batch boundaries. The original event callbacks
remain in the final world, so new work and changes still reconnect normally.
"""
from scene import *
from roofpane import tiles,code
def schema():
 text=(BP/'scripts/ctm.js').read_text('utf-8-sig')
 return [json.loads(re.search('const '+k+r'\s*=\s*(\[.*?\]);',text)[1])for k in ['faces','plans']]
def target(k):
 if not k.startswith('minecraft:'):return
 block=k[10:]
 if block.endswith('_fence'):return 'mzc:je_'+block
 if block in ('glass','light_gray_stained_glass','cyan_stained_glass'):return 'mzc:glass_cyan'
 if block.endswith('_stained_glass'):return 'mzc:glass_'+block.removesuffix('_stained_glass')
def properties(k,off):
 if k=='mzc:glass_cyan'or k.startswith('mzc:terracotta'):
  return {'mzc:ctm_'+t:int((off>>(j*3))&7)for j,t in enumerate('abc')}
 return code(int(off))
def refresh():
 dirs,plans=schema()
 # All cells of each architecture material share a transient base palette entry.
 table,counts={},collections.Counter()
 for p,(k,st) in enumerate(list(pal)):
  dst=target(k)
  if not dst:continue
  assert dst[4:]in CAT,(k,dst)
  table[p]=B(dst)
  counts[k,dst]+=int((V==p).sum())
 remap=np.arange(len(pal),dtype='u2')
 for j,k in table.items():remap[j]=k
 V[:]=remap[V]
 # Compare against the entire volume, keeping connections across chunk boundaries.
 use=collections.Counter()
 for p,(id,st)in enumerate(pal[:]):
  if not id.startswith('mzc:')or id[4:] not in all_ids[1029:1059]:continue
  assert not st,(id,st)
  x,z,y=np.where(V==p)
  def same(delta,t=None):
   a,b,c=delta
   if t is None:return V[x+a,z+c,y+b]==p
   return V[x[t]+a,z[t]+c,y[t]+b]==p
  full=id=='mzc:glass_cyan'or id.startswith('mzc:terracotta')
  nb=np.zeros(len(y),np.uint16)
  for j,f in enumerate(dirs):nb|=same(f).astype('u2')<<j
  joins=nb&3
  if not full:nb&=60
  codes=nb.copy()
  for mask in np.unique(nb):
   mask=int(mask);sel=nb==mask
   start,diag=plans[mask]
   codes[sel]=start
   for t,d in enumerate(diag):codes[sel]+=same(d,sel).astype('u2')<<t
  if not full:
   uv=np.array([tiles.get(i,255) for i in range(483)],'u2')
   assert np.all(uv[codes]<47)
   codes=joins+np.where(joins==3,0,uv[codes]<<2)
  use[id]=[len(codes),len(np.unique(codes))]
  for off in np.unique(codes):
   a=codes==off
   V[x[a],z[a],y[a]]=B(id,**properties(id,int(off)))
 for rec in placements:
  i,x,y,z,q,r,cells=rec
  if 1030<=i<=1059:
   for item in cells:
    u,v,w,j=item
    ij=peek(u,v,w);assert pal[ij][0]==pal[j][0]
    item[-1]=ij;reserved[u,v,w]=i,r,ij
 info={'converted':[[src,dst,n]for (src,dst),n in counts.items()if n],'distribution':use}
 save(WORK/'finish.json',info)
 print('glazing',sum(n for (src,dst),n in counts.items()if 'glass'in dst),'railings',sum(n for (src,dst),n in counts.items()if 'fence'in dst),'cyan',use['mzc:glass_cyan'])
def assert_surface():
 used=np.unique(V)
 stock=[(k,st)for n in used for k,st in [pal[n]] if target(k)]
 assert not stock,stock
 return [int(n)for n in used if pal[n][0].startswith('mzc:') and (pal[n][0].endswith('_fence') or pal[n][0][4:] in all_ids[1029:1059])]
if __name__=='__main__':
 restore();refresh();assert_surface();assert check()
