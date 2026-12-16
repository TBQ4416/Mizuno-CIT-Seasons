from baker import *
from roofpane import COLS,corners,TABLE,mirror
def testtable():
 ids=['mzc:glass_'+c for c in COLS+['cyan']]
 sigs=corners()
 out=[]
 for bits in range(256):
  mask=[bool((bits>>p)&1)for p in range(8)]
  for j in range(4):mask[4+j]&=mask[j//2] and mask[2+j%2]
  out.append([sigs.index(mask),sigs.index([mask[j]for j in [1,0,2,3,6,7,4,5]])])
 dirs=[[0,-1],[0,1],[-1,0],[1,0],[-1,-1],[1,-1],[-1,1],[1,1]]
 samples=[];state={}
 for t in range(12):
  mods=[]
  def setb(x,y,z,k):
   mods.append([x,y,z,k])
   if k=='minecraft:air':del state[x,y,z]
   else:state[x,y,z]=k
  for i,k in enumerate(ids):
   x,z,y=16,16,140+8*i
   if t==0:
    for u in range(-1,2):
     for v in range(-1,2):setb(x+u,y,z+v,k)
   if t==1:setb(x,y,z,'minecraft:air')
   if t==2:setb(x,y,z,ids[i-1])
   if t==3:setb(x,y,z,k)
   if t==4:setb(x-1,y,z-1,'minecraft:air')
   if t==5:setb(x-1,y,z-1,k)
   if t in [6,7,8]:setb(x,y+t-5,z,k)
   if t==9:setb(x,y+1,z,'minecraft:air')
   if t==10:setb(x,y-1,z,k)
   if t==11:setb(x,y,z,'minecraft:air')
  samples.append([mods,[[*pos,k]for pos,k in state.items()]])
 kits=json.loads(re.search(r'const kits=(.*?);',(D/'guide/scripts/menu.js').read_text('utf8'),re.S)[1])
 items=[]
 for *_,group in kits:
  for entry in group:
   k,n=entry if type(entry)is list else [entry,1]
   items.append([k if ':'in k else 'minecraft:'+k,n])
 return dict(ids=ids,expected=out,fullrows=[r[:2]for r in TABLE['rows']],dirs=dirs,marks=[mirror[i]for i in range(47)],samples=samples,kit=items)
def go(s):
 s.command('tickingarea add -8 0 -8 67 254 67 panes true');time.sleep(3)
 s.command('scriptevent seasons:glass')
 r=s.until('SEASONS SUCCESS',230)
 save(WORK/'glass_lab.json',json.loads(r.split('SEASONS SUCCESS ')[1]))
 s.command('tickingarea remove_all');time.sleep(.7)
def test():
 data=testtable()
 w=startworld('glasslab',(D/'glasslab.js').read_text('utf-8-sig'),{'scripts/table.js':'\n'.join('export const '+k+'='+js(v)+';' for k,v in data.items())},True)
 issues=Session(w,'panes').run(go)
 assert not issues,issues[:3]
if __name__=='__main__':test()

