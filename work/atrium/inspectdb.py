"""Independent verification of the persisted overworld. Work on a private database copy."""
from scene import *
from baker import last,nb,nbt
import leveldb,tempfile,contextlib
def xyzkey(x,z,h):return struct.pack('<iiBb',x,z,47,h)
@contextlib.contextmanager
def openCopy(w):
 with tempfile.TemporaryDirectory(dir=WORK,prefix='check-') as d:
  f=Path(d)/'db'
  shutil.copytree(w/'db',f)
  db=leveldb.LevelDB(str(f))
  try:yield db
  finally:db.close()
def sub(raw):
 assert raw[0]==9
 f=io.BytesIO(raw);f.seek(3)
 for layer in range(raw[1]):
  n=f.read(1)[0];assert n%2==0;n>>=1
  if n:
   step=32//n
   vals=np.frombuffer(f.read(((4096+step-1)//step)*4),'<u4')
   vox=(((vals[:,None] >> np.arange(step,dtype=np.uint32)*n)&((1<<n)-1)).reshape(-1)[:4096]).reshape(16,16,16)
   size=int.from_bytes(f.read(4),'little',signed=True)
  else:size=1;vox=np.zeros((16,)*3,'u1')
  assert 0<size<65537,(size,f.tell())
  a=[nb.File.parse(f,byteorder='little').unpack()for _ in range(size)]
  yield vox,a
def get(db,x,y,z):
 k=xyzkey(x//16,z//16,y//16)
 if k not in db:return ('minecraft:air',{})
 v,p=next(sub(db[k]))
 q=p[v[x%16,z%16,y%16]]
 return q['name'],q['states']
def entities(db):
 out={}
 for key in db.keys():
  if len(key)==9 and key[-1]==49:
   f=io.BytesIO(db[key])
   while f.tell()<f.getbuffer().nbytes:
    obj=nb.File.parse(f,byteorder='little').unpack()
    out[obj['x'],obj['y']-63,obj['z']]=obj
 return out
def assess(w,show=False):
 values=[s for s,st in pal]
 live={};axes=collections.Counter()
 issues=[];wrong=[];missing=[];unmatched=[];ok=0;unique=set();actual=0;ct=collections.Counter();hit=0
 print(w.name,'checking actual database...',flush=True)
 with openCopy(w)as db:
  ents=entities(db)
  if show:print(str(ents)[:850])
  alias={'minecraft:chain':'minecraft:iron_chain','minecraft:water':'minecraft:flowing_water'}
  o=origin()
  for cx in range(-o//16,30):
   for cz in range(-o//16,o//16):
    x0=cx*16;z0=cz*16
    for cy in range(3,9):
     low=max(cy*16,61);hi=min((cy+1)*16,133)
     a=V[x0+o:x0+o+16,z0+o:z0+o+16,low-61:hi-61]
     if not a.any():continue
     k=xyzkey(cx,cz,cy)
     if k not in db: missing.append((cx,cy,cz));continue
     src=next(sub(db[k]))
     vv,look=src
     vv=vv[:,:,low%16:low%16+hi-low]
     # Pair local palette entries, then compare coordinates for unmatched keys.
     for codepair in np.unique(a.astype(np.uint32)*65536+vv):
      req,idx=int(codepair)>>16,int(codepair)&65535
      b=look[idx];bk=b['name'];st=b['states']
      exp,states=pal[req]
      custom=exp.startswith('mzc:')
      if exp!=bk and alias.get(exp)!=bk:
       hits=np.argwhere((a==req)&(vv==idx));example=hits[0]+[x0,z0,low]
       ex=(int(example[0]),int(example[2])-Y,int(example[1]))
       if req or bk.startswith('mzc:'):issues.append([ex,len(hits),exp,bk])
       else:ct[(bk,'extra')]+=len(hits)
      elif req:
       if custom:
        hits=np.argwhere((a==req)&(vv==idx))
        unique.add(exp[4:]);actual+=len(hits)
        for i,j,t in hits:live[f'{x0+i},{low+t-63},{z0+j}']=st
       if exp.endswith(('_log','_wood')):axes[st.get('pillar_axis')]+=int(np.count_nonzero((a==req)&(vv==idx)))
       for state,value in states.items():
        if st.get(state)!=value:
         h=np.argwhere((a==req)&(vv==idx))[0]+[x0,z0,low]
         wrong.append([(int(h[0]),int(h[2])-Y,int(h[1])),exp,state,value,st.get(state)])
      hit+=1
  for x,y,z,t,g,q in labels:
   en=ents.get((x,y,z),{})
   if t not in str(en.get('FrontText',{}).get('Text','')) or not en.get('IsWaxed'): unmatched.append([x,y,z,t,en.get('FrontText')])
  for x,y,z,items in fixtures:
   en=ents.get((x,y,z),{})
   if len([it for it in en.get('Items',[])if it['Name']])!=len(items):unmatched.append([x,y,z,items,en])
  assert len(live)==actual
  if not issues and not wrong and not missing and not unmatched:
   save(WORK/'live.json',live)
  print('pillar_axis',axes)
  result=dict(axes=axes,issues=issues,states=wrong,no_chunk=missing,signs=unmatched,unique=len(unique),models=actual,missing_ids=sorted(set(all_ids)-unique),extra=str(ct))
  save(WORK/'runs'/w.name/'report.json',result)
  print('Issues',len(issues),'states',len(wrong),'no chunk',len(missing),'labels',len(unmatched),'ids',len(unique),'physical models',actual,'expected',int(np.isin(V,[j for j,(k,v)in enumerate(pal)if k.startswith('mzc:')]).sum()),'extras',str(ct)[:380])
  for l in (issues,wrong,missing,unmatched):
   if l:print(str(l[:4])[:750])
  return result
if __name__=='__main__':
 if sys.argv[1]=='tester':
  from fixture import pilot
  pilot()
 else:restore()
 assess(last(sys.argv[1]),len(sys.argv)>2)

