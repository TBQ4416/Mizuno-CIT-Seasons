"""Compile in-plane wall views. Reuse block geometry, face UVs and live material paths.
A fifth mzc:turn value avoids multiplying every existing yaw, clock and curtain state by 16.
Only the three spice shelves use native roll permutations to preserve their block lighting.
Run after editing wall models. --check compares the would-be resources without writing.
"""
from street import project_interaction, LARGE_PRINTS, PRINT_SCALE
from common import *
from copy import deepcopy
import leafart
from viewmesh import readgeo, mol

TURN='mzc:turn'
ACTIVE="q.block_state('mzc:turn') == 4"
ROLL='mzc:wall_roll'
ROLLED=f"q.block_state('{ROLL}') == "
SHELVES=('painting_decor_32','painting_decor_32a','painting_decor_32b')
GEO='minecraft:geometry'
SEL='minecraft:selection_box'
MULTI='minecraft:multi_block_part'
WALL='mzc:wall_art'
TEX=read(RP/'textures/terrain_texture.json')['texture_data']
STRIPS={row['flipbook_texture']:row for row in read(RP/'textures/flipbook_textures.json')}
models={}
slots=[]
catalog={}
files={}
def output(p,doc):
    files[p]=doc if isinstance(doc,str) else js(doc)

def parts(k,b,state):
    cfg=b['description']
    multi=cfg['traits'].get('minecraft:multi_block',{})
    count=multi.get('parts',1)
    dy=-1 if multi.get('direction')=='down' else 1
    values={key:v[0] for key,v in cfg['states'].items()}
    values.update(state)
    values['minecraft:cardinal_direction']='north'
    for i in range(count):
        values[MULTI]=i
        c=b['components'].copy()
        for p in b['permutations']:
            if mol(p['condition'],values):c.update(p['components'])
        assert c['minecraft:collision_box']==False,k
        name=c[GEO]
        if isinstance(name,dict):name=name['identifier']
        geo=readgeo(name)
        assert geo['description']['texture_width']==geo['description']['texture_height']==16
        yield (i*16*dy,c,geo)

def split(k,b,values):
    """One pass per distinct source texture. Keep the original winding and UV rotations."""
    slices=list(parts(k,b,values))
    layers={}
    flipped=slices[0][1].get('minecraft:transformation',{}).get('rotation',[0,0,0])[1]==180
    source=0
    for offset,c,g in slices:
        mats=c['minecraft:material_instances']
        for bone in g['bones']:
            name=bone['name']
            if name.startswith('hand_'):
                if not name.endswith('_0'):continue # animate one of each instead of showing 36 hands
                name=name[:-2]
            else:assert name=='root',name
            for cube in bone.get('cubes',[]):
                groups={}
                for side,raw in cube['uv'].items():
                    face=raw.copy()
                    mat=mats[face.pop('material_instance','*')]
                    if isinstance(mat,str):mat=mats[mat]
                    path,=TEX[mat['texture']]['textures']
                    assert (RP/(path+'.png')).exists(),path
                    assert mat['render_method'] in ('alpha_test_single_sided','blend'),(k,mat)
                    groups.setdefault((path,mat['render_method']=='blend'),{})[side]=face
                    source+=1
                for material,uv in groups.items():
                    layer=layers.setdefault(material,{})
                    if name not in layer:
                        pivot=list(bone['pivot'])
                        pivot[1]+=offset
                        layer[name]=dict(name=name,pivot=pivot,parent='paper',cubes=[])
                    item=deepcopy(cube)
                    item['origin'][1]+=offset
                    if 'pivot' in item:item['pivot'][1]+=offset
                    item['uv']=uv
                    layer[name]['cubes'].append(item)
    assert source==sum(len(o['uv']) for layer in layers.values() for s in layer.values() for o in s['cubes'])
    renders=[]
    for (path,blend),layer in layers.items():
        bounds=2+len(slices)
        center=8+slices[-1][0]//2
        # Native bedrock models face either +Z or -Z. Normalize the facing before rolling.
        bones=[dict(name='hang',pivot=[0,8,0]),
               dict(name='paper',parent='hang',pivot=[0,center,0]),*layer.values()]
        if k in leafart.FORMS:
            root,=layer.values()
            bones=bones[:2]+leafart.segments(leafart.FORMS.index(k),root['cubes'])
        shape=js(bones)
        if shape not in models:
            name='geometry.mzc.wall.art'+str(len(models))
            models[shape]={'description':dict(identifier=name,texture_width=16,texture_height=16,
               visible_bounds_width=bounds,visible_bounds_height=bounds,visible_bounds_offset=[0,center/16,0]),'bones':bones}
        renders.append((models[shape]['description']['identifier'],path))
    assert 1<=len(renders)<=4,k
    assert len({m[1] for m in layers})==1,k
    return flipped, list(layers)[0][1],renders

def compile_shelf(k,b,selection):
    """Share the same 60 meshes across the three finishes. Materials stay on the block."""
    source=readgeo(b['components'][GEO])
    root,=source['bones']
    assert root['name']=='root' and root['pivot']==[0,0,0] and 'rotation' not in root,k
    assert source['bones']==readgeo('geometry.mzc.'+SHELVES[0])['bones'],k
    catalog[k]['native']=True
    b['description']['states'][ROLL]=list(range(16))
    for turn,yaw in enumerate((0,22.5,45,-22.5)):
        for roll in range(1,16):
            stem=f'wall_shelf_t{turn}_r{roll}'
            name='geometry.mzc.'+stem
            if k==SHELVES[0]:
                # Roll in the shelf's own plane, then apply the original horizontal turn.
                bones=[dict(name='mzc_rotate',pivot=[0,0,0],rotation=[0,yaw,0]),
                       dict(root,parent='mzc_rotate',pivot=[0,8,0],rotation=[0,0,-22.5*roll])]
                geo=dict(description=dict(source['description'],identifier=name),bones=bones)
                output(RP/'models/blocks/mzc'/(stem+'.geo.json'),{'format_version':'1.21.0',GEO:[geo]})
            condition=ROLLED+f"{roll} && q.block_state('{TURN}') == {turn}"
            b['permutations'].append(dict(condition=condition,components={GEO:name,SEL:selection}))

def compile_block(k):
    path=BP/'blocks'/(k+'.json')
    doc=read(path)
    b=doc['minecraft:block']
    props=b['description']['states']
    assert props[TURN] in ([0,1,2,3],[0,1,2,3,4])
    b['permutations']=[p for p in b['permutations'] if not p['condition'].startswith((ACTIVE,ROLLED))]
    multi=b['description']['traits'].get('minecraft:multi_block',{})
    step=multi.get('parts',1)*(-1 if multi.get('direction')=='down' else 1)
    state=next((key for key in ('mzc:lit','mzc:swing','mzc:lift','mzc:drape') if key in props),'')
    for val in (range(len(props[state])) if state else [0]):
        flipped,blend,layers=split(k,b,{state:bool(val) if state=='mzc:lit' else val} if state else {})
        slots.append((k,val,flipped,blend,layers))
    catalog[k]={}
    if state:catalog[k]['state']=state
    if abs(step)>1:catalog[k]['height']=step
    if flipped:catalog[k]['reverse']=True
    props[TURN]=[0,1,2,3,4]
    # A visual-only helper never replaces the breakable block. Keep a centred hit
    # envelope for all 16 angles, including models that only occupy the upper half.
    boxes=[b['components'][SEL]]+[p['components'][SEL] for p in b['permutations']
        if SEL in p['components'] and ("'mzc:turn'" not in p['condition'] or "'mzc:turn') == 0" in p['condition'])]
    radius=0
    for box in boxes:
        x,y,z=box['origin'];w,h,l=box['size']
        radius=max(radius,math.hypot(max(abs(x),abs(x+w)),max(abs(y-8),abs(y+h-8))))
    d=min(8,math.ceil(radius*8)/8)
    lo=min(bb['origin'][2] for bb in boxes)
    hi=max(bb['origin'][2]+bb['size'][2] for bb in boxes)
    if abs(step)>1:d=8
    comps={GEO:{'identifier':'geometry.mzc.wall.anchor','bone_visibility':{'hidden':False}},
           SEL:{'origin':[-d,8-d,lo],'size':[d*2,d*2,min(8,hi)-lo]},'mzc:wall_view':{}}
    if k not in leafart.FORMS and 'minecraft:tick' not in b['components']:
        comps['minecraft:tick']={'interval_range':[40,60],'looping':True}
    if 'mzc:full_view' in b['components']:
        comps['mzc:full_view']={}
    if k in SHELVES:
        assert not (flipped or state or multi),k
        compile_shelf(k,b,comps[SEL])
    # Keep turn 4 for previously rotated shelves until the script migrates them.
    b['permutations'].append(dict(condition=ACTIVE,components=comps))
    project_interaction(b)
    if k in leafart.FORMS:leafart.attach(b)
    if 'mzc:chalk' in b['components'] or 'mzc:drawer' in b['components']:
        import chalkart
        chalkart.selection(b)
    output(path,doc)

def frame_models(source,path):
    """A terrain flipbook isn't applied to an entity. Select a 16px UV window
    in the original PNG, with unchanged bones, material, face rotation and scale.
    Bake only the animated layer so the mount never moves with the flame.
    """
    spec=STRIPS[path]
    with Image.open(RP/(path+'.png')) as im:
        width,height=im.size
    assert width==16 and height>width and height%width==0,path
    assert not spec.get('blend_frames') and 'frames' not in spec,path
    ticks=spec['ticks_per_frame']
    count=height//width
    assert 1<=count<=96 and type(ticks)==int and ticks>0,path
    frames=[]
    for i in range(count):
        g=deepcopy(source)
        name=g['description']['identifier']+f'_h{height}_f{i}'
        g['description'].update(identifier=name,texture_height=height)
        for bone in g['bones']:
            for cube in bone.get('cubes',[]):
                for face in cube['uv'].values():
                    face['uv'][1]+=i*width
        frames.append(g)
    return frames,f'math.mod(math.floor(q.life_time * 20.0 / {ticks}), {count})'

def generate():
    models.clear()
    slots.clear()
    catalog.clear()
    files.clear()
    for k,r in sorted(CAT.items()):
        if r['放置方式']!='壁挂':continue
        occupy=r['占位']
        if occupy=='单格放置' or '向上延伸' in occupy or '向下延伸' in occupy:compile_block(k)
    anchor={'description':dict(identifier='geometry.mzc.wall.anchor',texture_width=16,texture_height=16),
        'bones':[dict(name='hidden',pivot=[0,0,0],cubes=[dict(origin=[0,0,0],size=[1,1,1],uv=[0,0])])]}
    output(RP/'models/blocks/mzc/wall_anchor.geo.json',{'format_version':'1.21.0','minecraft:geometry':[anchor]})
    shapes={g['description']['identifier']:g for g in models.values()}
    used={}
    actor=read(BP/'entities/glass_shell.json')
    desc=actor['minecraft:entity']['description']
    desc['identifier']=WALL
    # A tilted plant must also allow native in-place replacement.
    desc['runtime_identifier']='minecraft:snowball'
    actor['minecraft:entity']['components']['minecraft:type_family']['family']=['mzc_wall']
    desc['properties']={'mzc:'+key:dict(type='int',range=[0,end],default=0,client_sync=True)
        for key,end in dict(view=len(slots)-1,roll=15,pose=15,reverse=1,time=143,hidden=1023,fold=8).items()}
    output(BP/'entities/wall_art.json',actor)
    # The engine adds body yaw and faces its entity model backward relative to a block.
    # The inner bone rolls after normalization. The outer bone turns the complete panel.
    animation={'loop':True,'bones':{
        'hang':{'rotation':[0,"180.0 - q.body_y_rotation + 180.0 * q.property('mzc:reverse') + 22.5 * q.property('mzc:pose')",0]},
        'paper':{'rotation':[0,0,"(q.property('mzc:reverse') == 1 ? 22.5 : -22.5) * q.property('mzc:roll')"]},
        'root':{'scale': [1, "1.0 - 0.085 * q.property('mzc:fold')", "1.0 - 0.1 * q.property('mzc:fold')"], 'position': [0, "1.36 * q.property('mzc:fold')", "-0.8 * q.property('mzc:fold')"]},
        'hand_hour':{'rotation':[0,0,"-15.0 * math.floor(q.property('mzc:time') / 6.0)"]},
        'hand_minute':{'rotation':[0,0,"-30.0 * math.mod(q.property('mzc:time'), 12.0)"]}}}
    renderers={}
    mapping={'geometries':{},'textures':{}}
    # Each cutout plane already has explicit front and back UVs. Drawing
    # both sides of each face causes conflicting, mirrored pixels on leaves.
    output(RP/'materials/entity.material',{'materials':{'version':'1.0.0',
        'mzc_wall_cutout:entity_alphatest':{'-states':['DisableCulling']}}})
    client=dict(identifier=WALL,materials={'default':'mzc_wall_cutout','blend':'entity_alphablend'},
      animations={'orient':'animation.mzc.wall'},scripts={'animate':['orient']},render_controllers=[])
    # Group by number of layers and shader. Bound each array, including geometry arrays.
    ordered=sorted(enumerate(slots),key=lambda v:(v[1][3],len(v[1][4]),v[0]))
    lookup=[0]*len(slots)
    for index,(old,_) in enumerate(ordered):lookup[old]=index
    for k,data in catalog.items():
        data['frames']=[lookup[j] for j,slot in enumerate(slots) if slot[0]==k]
    # Keep the original view indices and scale only the four 32px prints,
    # around the same root as their upright entity and animated overlay.
    prints=" || ".join(f"q.property('mzc:view') == {catalog[k]['frames'][0]}" for k in LARGE_PRINTS)
    animation['bones']['root']['scale'][0]=f"({prints}) ? {PRINT_SCALE:.9f} : 1.0"
    for axis in (1,2):
        value=animation['bones']['root']['scale'][axis]
        animation['bones']['root']['scale'][axis]=f"({prints}) ? {PRINT_SCALE:.9f} : ({value})"
    output(RP/'animations/wall_art.animation.json',{'format_version':'1.8.0','animations':{'animation.mzc.wall':animation}})
    output(BP/'scripts/wall_data.js','// Generated by work/atrium/wallart.py. Keep model and skin indices together.\nexport const views='+js(catalog)+';\n')
    start=0
    while start<len(ordered):
        _,(_,_,_,blend,front)=ordered[start]
        end=start+1
        # Isolate animated views without renumbering persisted mzc:view IDs.
        # Each layer has its own clock, including the two different strips on the twin candles.
        if not any(path in STRIPS for _,path in front):
            while end<min(start+96,len(ordered)):
                other=ordered[end][1]
                if other[3]!=blend or len(other[4])!=len(front) or any(path in STRIPS for _,path in other[4]):break
                end+=1
        for n in range(len(front)):
            controller='controller.render.mzc.wall_'+str(start)+'_'+str(n)
            x="q.property('mzc:view')"
            client['render_controllers'].append({controller:f'{x} >= {start} && {x} < {end}'})
            arrays={}
            rec={'arrays':arrays,'materials':[{'*':'Material.'+('blend' if blend else 'default')}]}
            for col,(key,typ) in enumerate((('geometries','Geometry'),('textures','Texture'))):
                arr='Array.'+typ[0].lower()+str(start)+'_'+str(n)
                names=[]
                refs=[slot[4][n][col] for _,slot in ordered[start:end]]
                index=f'{x} - {start}'
                if col==0:
                    geo,path=front[n]
                    if path in STRIPS:
                        assert end==start+1
                        frames,index=frame_models(shapes[geo],path)
                        refs=[g['description']['identifier'] for g in frames]
                        used.update(zip(refs,frames))
                    else:
                        used.update((name,shapes[name]) for name in refs)
                for name in refs:
                    alias=mapping[key].setdefault(name,typ[0].lower()+str(len(mapping[key])))
                    names.append(typ+'.'+alias)
                arrays[key]={arr:names}
                select=f'{arr}[{index}]'
                if col==0:rec['geometry']=select
                else:rec['textures']=[select]
            trims=[shapes[slot[4][n][0]] for _,slot in ordered[start:end] if slot[0] in leafart.FORMS]
            if trims:rec['part_visibility']=leafart.visibility(max(len(m['bones'])-2 for m in trims))
            renderers[controller]=rec
        start=end
    for key,typ in [('geometries','geometry'),('textures','textures')]:
        client[typ]={v:k for k,v in mapping[key].items()}
    output(RP/'models/entity/wall_art.geo.json',{'format_version':'1.21.0','minecraft:geometry':list(used.values())})
    output(RP/'entity/wall_art.entity.json',{'format_version':'1.26.70','minecraft:client_entity':{'description':client}})
    output(RP/'render_controllers/wall_art.json',{'format_version':'1.10.0','render_controllers':renderers})
    for path,data in files.items():
        if path.exists() and path.read_text('utf8')==data:continue
        if '--check' in sys.argv:raise AssertionError('Stale wall resource: '+str(path))
        save(path,data)
    print(len(catalog),'wall decorations,',len(ordered),'views,',len(used),'meshes,',len(renderers),'render passes across all groups')
if __name__=='__main__':generate()
