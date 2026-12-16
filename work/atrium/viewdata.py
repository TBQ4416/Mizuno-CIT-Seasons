"""Material and mesh preparation for the offline voxel walkthrough renderer."""
from scene import *
import itertools,operator
VIZ=WORK/'viz';VIZ.mkdir(exist_ok=True)
source=read(WORK/'textures.json')
atlas=read(RP/'textures/terrain_texture.json')['texture_data']
models=RP/'models/blocks/mzc'
faces={'west':[2,3,1,0],'east':[7,6,4,5],'down':[1,5,4,0],'up':[2,6,7,3],'north':[6,2,0,4],'south':[3,7,5,1]}
textures=[];tri=[];units=[]
def reg(pixels):
 textures.append(np.ascontiguousarray(pixels,dtype=np.uint8))
 return len(textures)-1
@lru_cache(None)
def tex(k):
 if k.startswith('mzc_'):
  path=atlas[k]['textures'];path=path if isinstance(path,str)else path[0]
  if isinstance(path,dict):path=path['path']
  path=RP/(path+'.png')
 else:path=WORK/'mizuno'/source[k]
 im=Image.open(path).convert('RGBA');v=np.asarray(im).copy()
 if v.shape[0]>v.shape[1] and not k.startswith('mzc_'):v=v[:v.shape[1]]
 tints={'leaves_oak':(.65,.85,.36),'leaves_birch':(.78,.88,.4),'leaves_spruce':(.53,.78,.68),'grass_top':(.68,.82,.34),'tallgrass':(.6,.82,.27),'waterlily':(.48,.84,.4)}
 if k in tints:v[:,:,:3]=(v[:,:,:3]*tints[k]).astype(np.uint8)
 if k=='water_still':
  v[:,:,3]=156;v[:,:,:3]=v[:,:,:3]*[.46,.73,.72]
 if k=='glass':v[:,:,3]=np.where(v[:,:,3]>128,217,13);v[v[:,:,3]==13,:3]=[128,194,208]
 return reg(v)
def quad(p,tid,uv=(0,0,16,16),q=0,double=False):
 u,v,w,h=uv; A=[(u,v),(w,v),(w,h),(u,h)];A=A[-q:]+A[:-q]
 tu,tv=A[0];i,j=A[1];k,l=A[3]
 p=np.asarray(p,np.float32);o=p[0];a=p[1]-o;b=p[3]-o
 if np.dot(a,a)<1e-10 or np.dot(b,b)<1e-10:return
 tri.append((*o,*a,*b,tu/16,tv/16,(i-tu)/16,(j-tv)/16,(k-tu)/16,(l-tv)/16,tid,int(double)))
def rotate(v,angles,pivot=(.5,.5,.5)):
 v=np.array(v,float)-pivot
 for ax,angle in enumerate(angles):
  if not angle:continue
  rad=math.radians(angle);co,si=math.cos(rad),math.sin(rad)
  j=(ax+1)%3;k=(ax+2)%3
  v[:,j],v[:,k]=v[:,j]*co-v[:,k]*si,v[:,k]*co+v[:,j]*si
 return v+pivot
def cube(k,x=0,y=0,z=0,X=16,Y=16,Z=16,rot=0,uv=None,grain=None):
 verts=np.array(list(itertools.product([x,X],[y,Y],[z,Z])),float)/16
 if rot:verts=rotate(verts,(0,rot,0))
 for side,I in faces.items():
  tid=k.get(side,k.get('*'))if isinstance(k,dict) else k
  if not tid:continue
  if side in ['up','down']:a=(x,z,X,Z)
  elif side in ['north','south']:a=(x,16-Y,X,16-y)
  else:a=(z,16-Y,Z,16-y)
  if uv:a=uv.get(side,uv.get('*',a))
  spin=0
  if grain=='x':spin={'up':1,'down':1,'north':1,'south':-1}.get(side,0)
  if grain=='z':spin={'west':-1,'east':1}.get(side,0)
  quad(verts[I],tid if isinstance(tid,int)else tex(tid),a,spin)
def signface(k,t,glow):
 # Render the label as a face inside this model, including its real lines of text.
 import PIL.ImageFont
 d=Image.new('RGBA',(192,96));pen=ImageDraw.Draw(d)
 lines=t.splitlines()
 fs=min(21,int(172/max(len(s) for s in lines)))
 font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',fs)
 for i,s in enumerate(lines):
  pen.text((96,48+(i+.5-len(lines))*(fs+1)),s,(255,241,203,255)if glow else(50,30,20,255),font,anchor='mm')
 return reg(np.array(d))
wood=['oak','dark_oak','spruce','acacia','birch','jungle','cherry']
def plank(k):return 'planks_'+k.replace('dark_oak','big_oak') if k!='cherry' else'cherry_planks'
def mapping(k):
 if k=='jukebox':return {'*':'jukebox_side','up':'jukebox_top','down':'jukebox_side'}
 k=k.removeprefix('waxed_').removesuffix('_stairs').removesuffix('_slab').removesuffix('_fence')
 if k=='grass_block':return dict(up='grass_top',down='dirt',**{'*':'grass_side_carried'})
 if k.endswith('_planks'):k=k[:-7]
 if k.endswith('_wood'):return {'*':mapping(k[:-5]+'_log')['*']}
 if k.endswith('_log'):
  if k=='cherry_log':return {'*':'cherry_log_side','up':'cherry_log_top','down':'cherry_log_top'}
  a=k if k.startswith('stripped')else 'log_'+k[:-4].replace('dark_oak','big_oak')
  return {'*':a,'up':a+'_top','down':a+'_top'}
 if k in wood:return plank(k)
 if k.endswith('_wool'):return 'wool_colored_'+k[:-5].replace('light_gray','silver')
 if k.endswith('_terracotta'):return 'hardened_clay_stained_'+k[:-11].replace('light_gray','silver')
 if k.endswith('_stained_glass'):return 'glass_'+k[:-14].replace('light_gray','silver')
 if k in ['oak_leaves','spruce_leaves','birch_leaves']:return 'leaves_'+k[:-7]
 key={'short_grass':'tallgrass','lightning_rod':'copper_block','dandelion':'flower_dandelion','oxeye_daisy':'flower_oxeye_daisy','azure_bluet':'flower_houstonia','poppy':'flower_rose','lily_of_the_valley':'flower_lily_of_the_valley','blue_orchid':'flower_blue_orchid','cornflower':'flower_cornflower','azalea_leaves_flowered':'azalea_leaves_flowers','stone_brick':'stonebrick','stone_bricks':'stonebrick','chiseled_stone_bricks':'stonebrick_carved','mossy_cobblestone':'cobblestone_mossy','mossy_stone_bricks':'stonebrick_mossy','andesite':'stone_andesite','polished_andesite':'stone_andesite_smooth','dark_prismarine':'prismarine_dark','prismarine':'prismarine_rough','brick_block':'brick','cut_sandstone':{'*':'sandstone_smooth','up':'sandstone_top','down':'sandstone_bottom'},'smooth_sandstone':'sandstone_top','chiseled_sandstone':{'*':'sandstone_carved','up':'sandstone_top','down':'sandstone_top'},'chiseled_quartz_block':{'*':'quartz_block_chiseled','up':'quartz_block_chiseled_top','down':'quartz_block_chiseled_top'},'quartz_pillar':{'*':'quartz_block_lines','up':'quartz_block_lines_top','down':'quartz_block_lines_top'},'ochre_froglight':'ochre_froglight_top','white_concrete':'concrete_white','mud_brick':'mud_bricks','deepslate_tile':'deepslate_tiles','barrel':{'*':'barrel_side','up':'barrel_top','down':'barrel_bottom'},'anvil':'anvil_base','chest':'planks_oak','rail':'rail_normal','noteblock':'noteblock','water':'water_still','iron_chain':'chain1','enchanting_table':{'*':'enchanting_table_side','up':'enchanting_table_top','down':'enchanting_table_bottom'}}
 if k.endswith('_tulip'):return 'flower_tulip_'+k[:-6]
 return key.get(k,k)
def basic(k,st,extra):
 if k=='air':return 0,0
 light={'lantern':15,'sea_lantern':15,'ochre_froglight':15,'enchanting_table':7}.get(k,0)
 kind=2;tag=mapping(k)
 if k.endswith('_sign'):
  w='dark_oak' if k.startswith('darkoak') else 'birch'
  t,g=extra
  a={2:180,3:0,4:-90,5:90}.get(st.get('facing_direction'),-22.5*st.get('ground_sign_direction',0))
  zz=0 if k.endswith('wall_sign')else 7
  cube(plank(w),0,4,zz,16,13,zz+1.7,rot=a)
  verts=rotate([[0,13/16,(zz+1.74)/16],[1,13/16,(zz+1.74)/16],[1,4/16,(zz+1.74)/16],[0,4/16,(zz+1.74)/16]],(0,a,0))
  quad(verts,signface(w,t,g))
 elif k.endswith('_stairs'):
  t=[-90,90,180,0][st['weirdo_direction']]
  u=st['upside_down_bit']
  cube(tag,0,8 if u else 0,0,16,16 if u else 8,16)
  cube(tag,0,0 if u else 8,0,16,8 if u else 16,8,rot=t)
 elif k.endswith('_slab'):
  off=8 if st.get('minecraft:vertical_half')=='top'else 0
  cube(tag,0,off,0,16,off+8,16)
 elif k.endswith('_fence')or k=='iron_bars':
  a=2 if k!='iron_bars'else 1
  if k=='iron_bars':tag='iron_block'
  cube(tag,8-a,0,8-a,8+a,16,8+a)
  for j,v in enumerate(extra):
   if v:
    for h in (6,12):cube(tag,7,h,0,9,h+3,6,rot=-j*90)
 elif k in ['lantern','lightning_rod']:
  if k=='lantern':
   y=2 if st.get('hanging') else 0
   cube(tag,5,y,5,11,7+y,11,uv={'*':(0,9,6,16),'up':(0,0,6,6),'down':(0,0,6,6)})
   cube('polished_blackstone',6,7+y,6,10,9+y,10)
   cube('polished_blackstone',7,9+y,7,9,14+y,9)
  else:
   cube(tag,7,0,7,9,14,9);cube(tag,6,12,6,10,16,10)
 elif k=='anvil':
  cube(tag,2,0,2,14,4,14);cube(tag,4,4,5,12,10,11);cube(tag,0,10,2,16,16,14)
 elif k=='chest':
  cube(tag,1,0,1,15,14,15);cube('planks_big_oak',.9,9,.9,15.1,10,15.1);cube('gold_block',7,7,.5,9,11,15.5)
 elif k=='enchanting_table':cube(tag,0,0,0,16,12,16)
 elif k=='waterlily'or k=='rail':
  quad([[0,.025,0],[1,.025,0],[1,.025,1],[0,.025,1]],tex(tag),double=True)
 elif k=='flowering_azalea':
  cube({'*':'flowering_azalea_side','up':'flowering_azalea_top','down':'flowering_azalea_top'},0,6,0,16,16,16)
  for a in [-45,45]:
   verts=rotate([[0,1,.5],[1,1,.5],[1,0,.5],[0,0,.5]],(0,a,0))
   quad(verts,tex('azalea_plant'),double=True)
 elif k=='iron_chain':
  for a in (0,90):
   cube('polished_blackstone',7.46,0,7,8.54,16,9,rot=a)
 elif str(tag).startswith('flower_')or k in ['short_grass','web']:
  for a in [-45,45]:
   verts=rotate([[0,1,.5],[1,1,.5],[1,0,.5],[0,0,.5]],(0,a,0));quad(verts,tex(tag),double=True)
 else:
  if st.get('pillar_axis')in('x','z')and isinstance(tag,dict):
   c=tag.pop('up',tag['*']);tag.pop('down',None);axis=st['pillar_axis'];tag.update({'west':c,'east':c}if axis=='x' else {'north':c,'south':c})
  cube(tag,grain=st.get('pillar_axis'))
  kind=3 if k=='water'else 4 if 'glass'in k else 5 if 'leaves'in k else 1
 return kind,light
def testtex():
 restore()
 for k,st in pal:
  if not k.startswith('minecraft:'):continue
  try:basic(k[10:],st,('test',True)if 'sign'in k else (0,0,0,1))
  except Exception as e:print(k,type(e).__name__,e)
 print('textures',len(textures),'quads',len(tri))
if __name__=='__main__':testtex()
