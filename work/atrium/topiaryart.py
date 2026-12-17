"""Build five independently prunable, three-shoot tabletop gardens."""
import argparse
from common import BP, RP, Image, read, save, io

ID='mzc:topiary'
SIDES=('left','middle','right')
HINTS={'oak_sapling_'+str(i+4):'空手点盆左中右 · 培育'+name+' · 潜行修剪'
       for i,name in enumerate(('红果','雪铃','粉石莲','金麦穗','金盏花'))}
# Swatches come entirely from these pack textures. Each face samples the
# centre of one 4x4 square to keep the original muted colours at a distance.
PALETTE={
    'cit_oak_sapling_4':'3a4c1f 415a1b 4b6720 5e7819',
    'cit_oak_sapling_7':'636a20 808a2b 96a133 b1be3d',
    'cit_apple_0':'801207 b91e0e d9523a f7e896',
    'block_white_tulip':'b6a69a e5d8c6 f3f7df f2f9e8',
    'block_pink_tulip':'993d49 b74c5e d28a7d e7aaa0',
    'cit_wheat_0':'978833 b6a066 c2b04c c8b479',
    'cit_dandelion_0':'c98f22 dfb12c f5d73c ffde2e'
}


def palette():
    tiles=read(RP/'textures/terrain_texture.json')['texture_data']
    tex=Image.new('RGB',(32,32))
    for row,(key,colors) in enumerate(PALETTE.items()):
        src=RP/(tiles['mzc_'+key]['textures'][0]+'.png')
        with Image.open(src) as im:
            shades={p for n,p in im.convert('RGBA').getcolors(4096)}
        for j,value in enumerate(colors.split()):
            rgb=tuple(bytes.fromhex(value))
            assert (*rgb,255) in shades
            u=4*j+16*(row%2)
            v=4*(row//2)
            tex.paste(rgb,(u,v,u+4,v+4))
    return tex


def sprig(kind,lane,level):
    # Entity origin is block centre. Positive model X is screen left when
    # looking north. The two side branches fork out from inside the pot.
    cubes=[]
    def box(x,y,z,w,h,d,color):
        def tint(i):
            row,shade=divmod(i,4)
            return dict(uv=[4*shade+16*(row%2)+1,4*(row//2)+1],uv_size=[2,2])
        face=tint(color)
        uv=dict.fromkeys(['east','west','north','south'],face)
        uv['up']=tint(color+1 if color%4<3 else color)
        uv['down']=tint(color-1 if color%4 else color)
        cubes.append(dict(origin=[round(x-w/2,3),round(y-8,3),round(z-d/2,3)],size=[w,h,d],uv=uv))

    # Shoots sit just in front of the taller crossed leaves. The central
    # flower is set back so the three silhouettes also separate from above.
    x=(1-lane)*3.95
    z=-.95 if not x else 1.58
    base=[4.8,4.93,2.92,5.8,6.9][kind]
    bud=[12.2,9.1,7,13.65,11.7][kind]+[0,1.48,.64][lane]
    green=4 if kind in (2,3) else 0
    red=8+kind*4
    top=bud+[0,1.25,2.1][level-1]
    elbow=bud-2
    stem=x*.48
    box(stem,base,z,.68,round(elbow-base,3),.68,green+1)
    if x:
        box((stem+x)/2,elbow,z,round(abs(stem-x)+.68,3),.63,.68,green+1)
    start=elbow+.63 if x else elbow
    box(x,start,z,.63,round(top-start,3),.63,green+2)
    side=-1 if lane==2 else 1
    for sign,drop in [(side,1.08),(-side,.37)]:
        box(x+sign*.77,bud-drop,z,1.08,.57,1.11,green+2)
        box(x+sign*1.4,bud-drop+.41,z,.58,.56,.73,green+3)
    if level==1:
        box(x,top,z,.79,.85,.82,green+3)
    elif level==2:
        box(x,top,z,1.6,.81,1.6,green+1)
        box(x,top+.81,z,1.28,1.22,1.28,red+1)
    elif kind==0:
        # Small scarlet fruit with a cut crown and a fresh leaf.
        box(x,top-.15,z,2.69,2.29,2.69,red+1)
        box(x,top+2.14,z,1.71,.49,1.71,red)
        box(x+.56,top+2.63,z,1.49,.47,.85,green+3)
        box(x+.6,top+1.2,z+1.37,.68,.68,.15,red+2)
    elif kind==1:
        # Hanging campanula. The stalk bends over the petals.
        box(x,top,z,.62,1.43,.63,green+2)
        box(x,top+1.43,z+.51,.62,.59,1.6,green+2)
        box(x,top+1.08,z+1.49,1.48,.67,1.48,green+1)
        box(x,top-.3,z+1.49,2.42,1.38,2.26,red+1)
        for dx,dz in [(-1,0),(1,0),(0,-1),(0,1)]:
            box(x+dx*1.12,top-1.04,z+1.49+dz*1.12,1.16,.75,1.16,red+2)
        box(x,top-1.2,z+1.49,.8,.91,.8,26)
    elif kind==2:
        box(x,top,z,2.08,1.1,2.08,red+1)
        for i in [-1,1]:
            box(x+1.29*i,top+.56,z,.92,1.1,1.64,red+2)
            box(x,top+.56,z+1.29*i,1.65,1.1,.92,red+2)
        box(x,top+1.1,z,1.38,1.09,1.38,red+3)
    elif kind==3:
        box(x,top,z,.51,3.5,.5,red)
        for i in range(5):
            sign=(-1)**i*side
            box(x+.6*sign,top+.68*i,z,.82,1.07,.87,red+1+(i%2))
        box(x,top+3.5,z,.67,.86,.67,red+3)
    else:
        box(x,top,z,2.28,.68,2.28,green+2)
        box(x,top+.68,z,1.23,1.23,1.23,8+2)
        for dx,dz in [(-1,0),(1,0),(0,1),(0,-1)]:
            box(x+1.13*dx,top+.68,z+1.13*dz,1.03,1.54,1.03,red+2)
        for i in [-1,1]:
            for j in [-1,1]:
                box(x+i,top+1.04,z+j,.73,.87,.73,red+1)
    return cubes


def model(kind):
    bones=[dict(name='trunk',pivot=[0,-6,0])]
    for i,side in enumerate(SIDES):
        for n in range(1,4):
            bones.append(dict(name=side+str(n),parent='trunk',pivot=[0,0,0],cubes=sprig(kind,i,n)))
    desc=dict(identifier='geometry.mzc.topiary_'+str(kind),texture_width=32,texture_height=32,
              visible_bounds_width=2,visible_bounds_height=3,visible_bounds_offset=[0,.35,0])
    return dict(description=desc,bones=bones)


def assets():
    desc=dict(identifier=ID,is_spawnable=False,is_summonable=True,properties={
        'mzc:'+key:dict(type='int',range=[0,num],default=0,client_sync=True)
        for key,num in dict(shape=4,pose=15,left=3,middle=3,right=3,compact=1).items()})
    components=read(BP/'entities/glass_shell.json')['minecraft:entity']['components']
    components['minecraft:type_family']={'family':['mzc_topiary']}
    yield BP/'entities/topiary.json',{'format_version':'1.26.70','minecraft:entity':
            dict(description=desc,components=components)}
    models=[model(i) for i in range(5)]
    yield RP/'models/entity/topiary.geo.json',{'format_version':'1.21.0','minecraft:geometry':models}
    client=dict(identifier=ID,materials={'default':'entity_alphatest'},
        geometry={'shrub_'+str(i):m['description']['identifier'] for i,m in enumerate(models)},
        textures={'default':'textures/entity/mzc/topiary'},
        animations={'orient':'animation.mzc.topiary'},scripts={'animate':['orient']},
        render_controllers=['controller.render.mzc.topiary'])
    yield RP/'entity/topiary.entity.json',{'format_version':'1.10.0','minecraft:client_entity':{'description':client}}
    anim={'loop':True,'bones':{'trunk':{
        'rotation':[0,"180.0 - q.body_y_rotation + 22.5 * q.property('mzc:pose')",0],
        'scale':[1,"1.0 - 0.30 * q.property('mzc:compact')",1]}}}
    yield RP/'animations/topiary.animation.json',{'format_version':'1.8.0','animations':{'animation.mzc.topiary':anim}}
    rc=dict(arrays={'geometries':{'Array.shrubs':['Geometry.'+k for k in client['geometry']]}},
            geometry="Array.shrubs[q.property('mzc:shape')]",materials=[{'*':'Material.default'}],
            textures=['Texture.default'],part_visibility=[
                {side+str(i):f"q.property('mzc:{side}') == {i}"} for side in SIDES for i in range(1,4)])
    yield RP/'render_controllers/topiary.json',{'format_version':'1.8.0','render_controllers':{'controller.render.mzc.topiary':rc}}


def strip(doc):
    doc['minecraft:block']['components'].pop(ID,None)
    return doc


def generate(check=False):
    for key in HINTS:
        path=BP/'blocks'/(key+'.json')
        doc=read(path)
        b=doc['minecraft:block']
        assert b['description']['states']=={'mzc:turn':[0,1,2,3]}
        if check:
            assert b['components'][ID]=={}
        else:
            b['components'][ID]={}
            save(path,doc)
    for path,data in assets():
        if check:
            assert read(path)==data,path
        else:
            save(path,data)
    image=palette()
    path=RP/'textures/entity/mzc/topiary.png'
    if check:
        with Image.open(path) as pic:
            assert pic.size==image.size and pic.convert('RGB').tobytes()==image.tobytes()
    else:
        buf=io.BytesIO()
        image.save(buf,'PNG')
        save(path,buf.getvalue())
    print('Topiary: 5 potted plants, three independently prunable branches, no new block states')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    generate(parser.parse_args().check)
