"""Map-only playable keyboard, one octave per block. All faces refer to existing Mizuno art."""
from common import *
from instrument import sound, R
import numpy as np, imageio_ffmpeg

PARTS={'ivory':'quartz_block_side','ebony':'concrete_black','case':'polished_blackstone','trim':'gold_block'}
GUIDE=D/'guide'
SCORE=D/'score'
def keys():
    # Extents in world space, observer on the +Z side. Use one model
    # definition for the Bedrock mesh and the offline room render.
    yield 'case',0,0,0,16,5,15.93
    yield 'case',0,5,0,16,7.8,15.91
    yield 'trim',0,4.55,15.94,16,4.93,16
    for n in range(7):
        yield 'ivory',16*n/7+.06,5.04,2,16*(n+1)/7-.06,8,16
    for n in [1,2,4,5,6]:
        yield 'ebony',16*n/7-.68,8,2,16*n/7+.68,9.21,10.6
    yield 'case',0,7.85,0,16,9.4,2

def build_keys():
    cubes=[]
    for part,x,y,z,X,Y,Z in keys():
        faces={face:{'uv':[0,0],'uv_size':[16,16],'material_instance':part}
               for face in ['north','south','west','east','up','down']}
        cubes.append({'origin':[round(8-X,4),y,z-8],'size':[round(X-x,4),round(Y-y,4),round(Z-z,4)],'uv':faces})
    geo='geometry.seasons.keyboard'
    save(SCORE/'models/blocks/keyboard.geo.json',{'format_version':'1.21.0','minecraft:geometry':[
        {'description':{'identifier':geo,'texture_height':16,'texture_width':16,'visible_bounds_width':2,'visible_bounds_height':2,'visible_bounds_offset':[0,.5,0]},
         'bones':[{'name':'keys','pivot':[0,0,0],'cubes':cubes}]}]})
    mats={k:{'texture':'seasons_'+k,'render_method':'opaque'} for k in PARTS}
    mats['*']=mats['case']
    tex={f'seasons_{k}':{'textures':'textures/blocks/'+v}for k,v in PARTS.items()}
    for v in PARTS.values():assert (WORK/'mizuno/textures/blocks'/(v+'.png')).is_file()
    save(SCORE/'textures/terrain_texture.json',{'resource_pack_name':'seasons','texture_name':'atlas.terrain','texture_data':tex})
    box={'origin':[-8,0,-8],'size':[16,9.4,16]}
    save(GUIDE/'blocks/keyboard.json',{'format_version':'1.26.70','minecraft:block':{
        'description':{'identifier':'seasons:keyboard','menu_category':{'category':'none'}},
        'components':{'minecraft:display_name':'琴键','minecraft:geometry':{'identifier':geo},
            'minecraft:material_instances':mats,'minecraft:collision_box':[{'min':[0,0,0],'max':[16,9.4,16]}],'minecraft:selection_box':box,
            'minecraft:light_dampening':0,'minecraft:destructible_by_mining':{'base_time_to_destroy':1.3}}}})

def key_sounds(sounds):
    for n in range(6):
        stem='sounds/keys/f'+str(n+2)
        item=SCORE/(stem+'.ogg')
        if not item.exists():
            item.parent.mkdir(exist_ok=True,parents=True)
            t=sound('felt',41+12*n,1.9,1)
            t*=.84/abs(t).max()
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-f','f32le','-ar',str(R),
                '-ac','1','-i','pipe:0','-codec:a','libvorbis','-q:a','4.5',str(item)],
                input=t.astype('<f4').tobytes(),check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        sounds['seasons.piano.'+str(n)]={'category':'block','sounds':[{'name':stem,'volume':.83}]}
