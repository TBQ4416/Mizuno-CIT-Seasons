from scene import *
from baker import *
def vanilla_check():
 v=read(WORK/'vanilla.json')
 for k,st in pal:
  if k.startswith('minecraft:'):
   i=k.split(':')[1]
   assert i in v or i in ('chain',),(k,st)
   if i in v:assert not set(st)-v[i][1].keys(),(k,st,v[i])
def packdata():
 vanilla_check()
 batches=[]
 o=origin()
 for x0,xend,z0,zend in [(-o,o,-o,o),(288,480,-o if o>160 else -96,96)]:
  for x in range(x0,xend,128):
   for z in range(z0,zend,128):
    sx=min(xend-x,128);sz=min(zend-z,128)
    a=V[x+o:x+o+sx,z+o:z+o+sz,:]
    if not a.any():continue
    b=np.pad(a,((0,0),(0,0),(1,1)))
    starts,ends=np.where((b[:,:,:-1]!=b[:,:,1:]).reshape(sx*sz,-1))
    ix,iz,j=np.where((a!=0)&(a!=b[:,:,:-2]))
    u=a[ix,iz,j].astype(np.int32)
    count=np.where((a!=0)&(a!=b[:,:,2:]))[-1]-j+1
    assert int(count.sum())==np.count_nonzero(a) and min(count)>0
    pos=ix*16384+iz*128+j
    phase=[]
    for k,s in pal:
     t=k.split(':')[-1]
     if k.startswith('mzc:'):phase.append(4 if 'minecraft:multi_block_part' in s else 3)
     elif t=='water':phase.append(5)
     elif t=='waterlily':phase.append(6)
     elif t.endswith(('sign','lantern','_carpet','_plate','_rod','torch','flower','flowering_azalea','bush','_tulip','poppy','daisy','fern','_grass','_rail','rail','azure_bluet','flower_pot','orchid','dandelion','allium','lily_pad','snow_layer','candle','mushroom'))and t!='sea_lantern':phase.append(2)
     else:phase.append(0)
    order=np.argsort(np.array(phase)[u]*1000+j,kind='stable')
    table=np.stack([u,pos,count],axis=1)[order].reshape(-1).tolist()
    batches.append([x,z,sx,sz,table])
 script='export const palette='+js(pal)+';\nexport const signs='+js(labels)+';\nexport const containers='+js(fixtures)+';\nexport const batches='+js(batches)+';\n'
 print('batches',len(batches),[sum(a[4][2::3])for a in batches],'script chars',len(script),flush=True)
 return batches,script
def cast(key,surface='grass_block'):
 batches,script=packdata()
 w=startworld(key,(D/'construct.js').read_text('utf-8-sig'),{'scripts/data.js':script,'blocks/keyboard.json':(D/'guide/blocks/keyboard.json').read_bytes()},True,music=True,surface=surface)
 # Build CTM in its final state; avoid propagating partial neighbourhoods before
 # the next batch exists. This swaps only the hard link in this fresh build world.
 if (WORK/'finish.json').is_file() and any('mzc:ctm_a' in t for n,t in pal):
  target=w/'behavior_packs/mzc/scripts/ctm.js'
  assert target.resolve().is_relative_to(w.resolve()) and target.samefile(BP/'scripts/ctm.js')
  digest=sha(BP/'scripts/ctm.js')
  tmp=target.with_suffix('.build')
  save(tmp,'import {system} from "@minecraft/server";\nsystem.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>r.registerCustomComponent("mzc:ctm",{onPlace(){}}));\n')
  os.replace(tmp,target)
  assert not target.samefile(BP/'scripts/ctm.js') and digest==sha(BP/'scripts/ctm.js')
 def go(s):
  s.command('gamerule domobspawning false','gamerule dofiretick false','gamerule randomtickspeed 0','gamerule doweathercycle false','gamerule dodaylightcycle false','gamerule doTileDrops false','time set 4400','setworldspawn 0 64 18')
  for i,(x,z,sx,sz,ops)in enumerate(batches):
   a=f'tickingarea add {x-16} 0 {z-16} {x+sx+15} 100 {z+sz+15} b{i} true'
   s.command(a);time.sleep(.65)
   s.command('scriptevent seasons:bake '+str(i))
   s.until('SEASONS DONE '+str(i)+' ',155)
   time.sleep(1.55);s.command('tickingarea remove b'+str(i));time.sleep(.35)
  s.command('gamerule doTileDrops true','save hold')
  time.sleep(2);s.command('save resume');time.sleep(.5)
 report=Session(w).run(go)
 print('issues',report[:4])
 return w
if __name__=='__main__':
 restore()
 cast(sys.argv[1] if len(sys.argv)>1 else 'stage')


