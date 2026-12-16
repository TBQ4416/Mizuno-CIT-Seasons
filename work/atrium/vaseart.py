"""Emit the flower catalog, cutout models and occupied vessel variants. No art is redrawn."""
from common import *
from copy import deepcopy

# Index is shared by the renderer, both galleries, and the interaction script.
# Centers are in the original geometry frame, measured from the base of the block.
# (x, root y, z, width, visible height limit, local twist)
SHAPES = [
    (0, 7.4, 0, 14, 14, 0),      # wide clay pot
    (0, 14.6, 0, 15, 16, 0),    # tall amphora
    (0, 10.55, 0, 11, 12, 0),   # narrow bottle
    (3.5, 4, -1.5, 7.5, 10, 12), (-3.5, 4, 1.5, 7.5, 9, -10),
    (0, 5.8, 0, 15, 14, 0),     # wooden planters
    (0, 2.35, 0, 13, 12, -8),   # basket
    (0, 1.8, 0, 12, 12, 5),     # shallow bowl
]
VASES = dict(terracotta_0=0, terracotta_1=1, terracotta_1a=1, terracotta_4=2,
             terracotta_4a=2, terracotta_4b=2, flower_pot_1=3, bucket_1=5,
             water_bucket_1=5, water_bucket_1a=5, bowl_6=6, bowl_7=7)
# Keep texture indices stable for saves. The final five flowers have two render layers.
SINGLE = dict(poppy='flower_rose', dandelion='flower_dandelion', blue_orchid='flower_blue_orchid',
    allium='flower_allium', azure_bluet='flower_houstonia', red_tulip='flower_tulip_red',
    orange_tulip='flower_tulip_orange', white_tulip='flower_tulip_white', pink_tulip='flower_tulip_pink',
    oxeye_daisy='flower_oxeye_daisy', cornflower='flower_cornflower', lily_of_the_valley='flower_lily_of_the_valley',
    wither_rose='flower_wither_rose', torchflower='torchflower', cactus_flower='cactus_flower',
    open_eyeblossom='eyeblossom_blooming', closed_eyeblossom='eyeblossom_dormant')
DOUBLE = dict(rose_bush=('double_plant_rose_top','double_plant_rose_bottom'),
    peony=('double_plant_paeonia_top','double_plant_paeonia_bottom'),
    lilac=('block_lilac_top','block_lilac_bottom'),
    pitcher_plant=('pitcher_crop_top_stage_4','pitcher_crop_bottom_stage_4'),
    sunflower=('double_plant_sunflower_front','double_plant_sunflower_bottom'))
FLOWERS = {k:i for i,k in enumerate([*SINGLE,*DOUBLE],1)}
STATE='mzc:flowers'
COMPONENT='mzc:vase'
ID='mzc:vase_flower'
GEO='minecraft:geometry'
SEL='minecraft:selection_box'
MAT='minecraft:material_instances'
MODELS=RP/'models/blocks/mzc'
ACTIVE="q.block_state('mzc:flowers') > 0"
files={}

def emit(path,value):
    if not isinstance(value,bytes):
        value=(value if isinstance(value,str) else js(value)).encode('utf8')
    files[path]=value

def catalog():
    data={k:dict(shape=i,high=SHAPES[i][1]+SHAPES[i][4]>16) for k,i in VASES.items()}
    emit(BP/'scripts/vase_data.js',f'export const VASES={js(data)};\nexport const FLOWERS={js(FLOWERS)};\n')

def strip(doc):
    b=doc['minecraft:block']
    b['description']['states'].pop(STATE,None)
    b['components'].pop(COMPONENT,None)
    b['permutations']=[p for p in b['permutations'] if not p['condition'].startswith(ACTIVE)]
    return doc

def vessel(k):
    path=BP/'blocks'/f'{k}.json'
    doc=strip(read(path))
    b=doc['minecraft:block']
    assert b['description']['states']=={'mzc:turn':[0,1,2,3]}
    b['description']['states'][STATE]=[0,1,2,3] if k=='flower_pot_1' else [0,1]
    b['components'][COMPONENT]={}
    # Keep the exact old shape and collisions whenever the vessel is empty.
    for turn in range(4):
        t="q.block_state('mzc:turn') == "+str(turn)
        base=b['components'] if not turn else next(p['components'] for p in b['permutations'] if p['condition']==t)
        box=deepcopy(base[SEL])
        box['size'][1]=min(16,math.ceil(sum(SHAPES[VASES[k]][i] for i in (1,4))))
        c={SEL:box,'mzc:pick_flower':{},'minecraft:movable':{'movement_type':'immovable'}}
        if k in ('flower_pot_1','bucket_1','bowl_6') or VASES[k]==2:
            name=base[GEO].split('.')[-1]
            source=read(MODELS/f'{name}.geo.json')
            g=source[GEO][0]
            assert g['description']['identifier']==base[GEO]
            ident='geometry.mzc.planted_'+name
            g['description']['identifier']=ident
            root=next(a for a in g['bones'] if a['name']=='root')
            cubes=root['cubes']
            c[GEO]={'identifier':ident}
            if k=='flower_pot_1':
                # Let either shoot flower independently, including after horizontal rotation.
                assert len(cubes)==14
                for i,start in enumerate((5,12)):
                    shoots=cubes[start:start+2]
                    assert all(x['size'][2]==0 and x['pivot'][0]==SHAPES[3+i][0] for x in shoots)
                    g['bones'].append(dict(name='bud'+str(i),parent='root',pivot=[0,0,0],cubes=shoots))
                root['cubes']=cubes[:5]+cubes[7:12]
                c[GEO]['bone_visibility']={'bud0':"q.block_state('mzc:flowers') == 2",
                                            'bud1':"q.block_state('mzc:flowers') == 1"}
            elif VASES[k]==2:
                neck=cubes[2]
                assert neck['size']==[2,4,2] and neck['origin']==[-1,8,-1]
                neck['size'][1]=2.75
                for f,uv in neck['uv'].items():
                    if f!='up':
                        uv['uv'][1]+=1.25
                        uv['uv_size'][1]-=1.25
            else:
                # The two dry planters acquire soil only while occupied.
                w=12 if k=='bucket_1' else 10
                y=6 if k=='bucket_1' else 2.5
                cubes.append(dict(origin=[-w/2,y,-w/2],size=[w,0,w],
                    uv={'up':dict(uv=[0,0],uv_size=[w,w],material_instance='soil')}))
                c[MAT]=deepcopy(b['components'][MAT])
                c[MAT]['soil']={**c[MAT]['*'],'texture':'mzc_block_dirt'}
            emit(MODELS/f'planted_{name}.geo.json',source)
        b['permutations'].append(dict(condition=ACTIVE+' && '+t,components=c))
    emit(path,doc)

def cross(shape,part):
    x,y,z,w,h,twist=SHAPES[shape]
    # Everything turns around the block center, including the two off-center sprouts.
    y-=8
    v=16
    if part in ('top','head'):
        y+=h*(.42 if part=='top' else .35)
        h*=.58 if part=='top' else .65
        if part=='head':
            # No coplanar cutouts across the flower head and the stem.
            w*=.8
            twist+=20
    if part in ('base','pitcher','stalk'):
        h*=.42 if part!='stalk' else .52
        if part=='pitcher':v=11
    cubes=[]
    for a in (-45,45):
        cubes.append(dict(origin=[x-w/2,round(y,5),z],size=[w,round(h,5),0],
                  pivot=[x,round(y,5),z],rotation=[0,a+twist,0],
                  uv={'north':dict(uv=[0,0],uv_size=[16,v]),'south':dict(uv=[16,0],uv_size=[-16,v])}))
    name=f'geometry.mzc.bloom_{shape}_{part}'
    return dict(description=dict(identifier=name,texture_width=16,texture_height=16,
            visible_bounds_width=2,visible_bounds_height=2.5,visible_bounds_offset=[0,.35,0]),
            bones=[dict(name='stem',pivot=[0,0,0],cubes=cubes)])

def actor():
    desc=dict(identifier=ID,is_spawnable=False,is_summonable=True,properties={
        'mzc:'+k:dict(type='int',range=[0,n],default=0,client_sync=True)
        for k,n in dict(shape=len(SHAPES)-1,bloom=len(FLOWERS),pose=15).items()})
    components=read(BP/'entities/glass_shell.json')['minecraft:entity']['components']
    components['minecraft:type_family']={'family':['mzc_bloom']}
    components['minecraft:inventory']=dict(inventory_size=1,container_type='inventory',
                    can_be_siphoned_from=False,private=True,restrict_to_owner=True)
    emit(BP/'entities/vase_flower.json',{'format_version':'1.26.70','minecraft:entity':
        dict(description=desc,components=components)})
    anim={'loop':True,'bones':{'stem':{'rotation':[0,
          "180.0 - q.body_y_rotation + 22.5 * q.property('mzc:pose')",0]}}}
    emit(RP/'animations/vase_flower.animation.json',{'format_version':'1.8.0',
        'animations':{'animation.mzc.vase':anim}})
    client=dict(identifier=ID,materials={'default':'mzc_wall_cutout'},geometry={},textures={},
           animations={'orient':'animation.mzc.vase'},scripts={'animate':['orient']},render_controllers=[])
    models=[]; controllers={}
    # Bundle exact pixels under our own path so the standalone add-on matches the museum.
    with zipfile.ZipFile(SOURCE) as pack:
        for texture in [*SINGLE.values(),*(n for pair in DOUBLE.values() for n in pair)]:
            if texture.startswith('block_'):
                path='textures/blocks/mzc/'+texture
                assert (RP/(path+'.png')).is_file()
            else:
                path='textures/entity/mzc/vase/'+texture
                raw=pack.read('textures/blocks/'+texture+'.png')
                assert Image.open(io.BytesIO(raw)).size==(16,16)
                emit(RP/(path+'.png'),raw)
            client['textures'][texture]=path
    index="q.property('mzc:bloom')"
    def layer(part,first,textures):
        controller='controller.render.mzc.bloom_'+part
        client['render_controllers'].append({controller:f'{index} >= {first} && {index} < {first+len(textures)}'})
        shapes=[]
        for n in range(len(SHAPES)):
            geo=cross(n,part)
            key=f'{part}_{n}'
            client['geometry'][key]=geo['description']['identifier']
            models.append(geo)
            shapes.append('Geometry.'+key)
        a='Array.model_'+part
        t='Array.flower_'+part
        controllers[controller]=dict(arrays={'geometries':{a:shapes},'textures':{t:['Texture.'+tex for tex in textures]}},
                geometry=a+"[q.property('mzc:shape')]",materials=[{'*':'Material.default'}],
                textures=[t+f'[{index} - {first}]'])
    tall=list(DOUBLE.values())
    layer('single',1,list(SINGLE.values()))
    layer('top',FLOWERS['rose_bush'],[a for a,b in tall[:-1]])
    layer('base',FLOWERS['rose_bush'],[b for a,b in tall[:3]])
    layer('pitcher',FLOWERS['pitcher_plant'],[tall[-2][1]])
    layer('head',FLOWERS['sunflower'],[tall[-1][0]])
    layer('stalk',FLOWERS['sunflower'],[tall[-1][1]])
    emit(RP/'models/entity/vase_flower.geo.json',{'format_version':'1.21.0',GEO:models})
    emit(RP/'entity/vase_flower.entity.json',{'format_version':'1.10.0',
         'minecraft:client_entity':{'description':client}})
    emit(RP/'render_controllers/vase_flower.json',{'format_version':'1.8.0','render_controllers':controllers})

def generate(check=True):
    files.clear()
    catalog()
    for k in VASES:vessel(k)
    actor()
    for path,raw in files.items():
        if check:assert path.read_bytes()==raw,path
        elif not path.exists() or path.read_bytes()!=raw:save(path,raw)
    print(len(VASES),'vessels,',len(FLOWERS),'flowers,',len(files),'generated resources')

if __name__=='__main__':generate('--check' in sys.argv)
