"""Animate three pocket puppies on top of the original bone and bowls."""
import argparse
from common import BP, RP, Image, ImageDraw, io, read, save

ID="mzc:pup"
HINTS={k:"空手叫来"+name+" · 再点"+trick+" · 潜行收起" for k,name,trick in [
    ("bone_0","奶糖","歪头"),("bone_1","可可","叼骨头"),("bone_1a","芝麻","转圈")]}
COATS=[
    ("dda25e","ac6339","fff1ce","f4c887","6f9d88"),
    ("93533b","573631","ffe9c9","c3845c","cf5248"),
    ("504958","2c2c3a","eee8db","bc885d","518cad"),
]


def atlas():
    tex=Image.new("RGBA",(32,32))
    ink=ImageDraw.Draw(tex)
    for i,palette in enumerate(COATS):
        for j,color in enumerate((*palette,"2d2328","fffdfa","f2bb55")):
            x,y=j*4,i*4
            ink.rectangle((x,y,x+3,y+3),"#"+color)
            if j<4:
                base=tuple(bytes.fromhex(color))
                ink.point((x+1,y+1),tuple(min(255,v+8) for v in base))
                ink.point((x+2,y+3),tuple(v-8 for v in base))
    return tex


def model(coat):
    # Origin is b.center(). Use the original bone's top plane as the paw rest.
    lift=-6 if coat==0 else -3
    bones=[]
    def bone(name,parent,x,y,z):
        joint=dict(name=name,pivot=[x,round(lift+y,3),z])
        if parent:joint["parent"]=parent
        bones.append(joint)
    def box(x,y,z,w,h,d,col):
        face=dict(uv=[4*col+.1,4*coat+.1],uv_size=[3.8,3.8])
        cube=dict(origin=[round(x-w/2,3),round(lift+y,3),round(z-d/2,3)],size=[w,h,d],
                  uv=dict.fromkeys(("up","down","north","south","east","west"),face))
        bones[-1].setdefault("cubes",[]).append(cube)
    bone("stand",None,0,0,0)
    bone("dog","stand",0,0,0)
    box(0,.12,-.66,3.85,4.1,3.22,0)
    box(0,.36,1,1.95,3.09,.23,2)
    box(0,3.09,-.5,4, .61,3.36,4)
    box(0,2.7,1.29,.79,.81,.21,7)
    for sign in (-1,1):
        box(sign*2.02,.05,-.84,1.23,1.84,2.12,0)
        box(sign*2.02,0,.28,1.22,.76,1.12,2)
    for side,sign in [("lf",-1),("rf",1)]:
        bone(side,"dog",sign*1.31,2.99,.7)
        box(sign*1.31,.54,.87,1.1,2.49,1.07,0)
        box(sign*1.31,0,.99,1.16,.77,1.4,2)
    bone("tail","dog",0,1.1,-2)
    box(0,.93,-3.08,1.09,1.1,2.36,0)
    box(0,1.7,-3.99,1.16,1.62,1.32,0)
    box(0,3.28,-3.99,1.18,1.05,1.36,2)
    bone("face","dog",0,4.25,.05)
    box(0,3.78,.23,5.95,4.43,4.14,0)
    box(0,3.72,2.31,4.86,1.68,.16,2)
    if coat!=2:
        box(0,5.38,2.31,1.1,2.84,.11,2)
        box(0,8.19,1.08,1.1,.06,2.59,2)
    for sign in (-1,1):
        x=sign*1.79
        if coat==2 or coat==1 and sign==1:
            box(x,5.16,2.33,1.99,1.87,.1,1)
        box(x,5.46,2.39,.87,1,.2,5)
        box(x-.17,6.04,2.51,.27,.27,.1,6)
        box(x,6.86,2.4,.76,.41,.14,3)
        box(sign*2.46,4.45,2.32,.7,.44,.25,3)
    box(0,4.01,2.9,2.53,1.66,1.39,2)
    box(0,5.07,3.59,1.19,.82,.41,5)
    box(0,4.57,3.62,.16,.52,.1,1)
    for side,sign in [("le",-1),("re",1)]:
        x=sign*2.16
        bone(side,"face",x,7.65,-.16)
        if coat==1 or coat==0 and sign==1:
            box(sign*3.06,5.3,-.07,1.24,2.86,2.38,1)
            box(sign*3.16,4.98,.02,1.04,.49,1.94,1)
        else:
            box(x,7.89,-.25,1.53,1.43,1.45,1)
            box(x+sign*.2,9.23,-.25,1.13,.74,1.39,1)
            box(x,8.31,.48,.76,.87,.12,3)
    bone("biscuit","face",0,4.41,3.72)
    box(0,4.08,3.94,4.1,.74,.72,2)
    for sign in (-1,1):
        box(sign*2.41,3.73,3.94,.91,1.43,1.17,2)
    desc=dict(identifier="geometry.mzc.pup_"+str(coat),texture_width=32,texture_height=32,
              visible_bounds_width=2,visible_bounds_height=2,visible_bounds_offset=[0,.25,0])
    return dict(description=desc,bones=bones)


def keys(axis,seq):
    return {str(i*2/(len(seq)-1)):[a if j==axis else 0 for j in range(3)] for i,a in enumerate(seq)}


def clips():
    # Continuous motion is additive to each two-second trick.
    base={"stand":dict(rotation=[0,"180.0 - q.body_y_rotation + 22.5 * q.property('mzc:pose')",0]),
          "tail":dict(rotation=keys(1,[0,68,0,-68,0,68,0,-68,0])),
          "face":dict(position=keys(1,[0,.13,0,.13,0]))}
    tilt={"face":dict(rotation=keys(2,[0,-19,-19,-3,16,20,18,7,0])),
          "lf":dict(rotation=keys(0,[0,0,-54,-56,0])),
          "le":dict(rotation=keys(2,[0,26,10,25,0]))}
    fetch={"face":dict(rotation=keys(0,[0,19,-12,-5,0])),
           "re":dict(rotation=keys(2,[0,-20,0,-22,0]))}
    spin={"dog":dict(rotation=keys(1,[0,18,93,179,273,347,360,360,360]),
                     position=keys(1,[0,.14,.86,1.06,.86,.14,0,.42,0])),
          "le":dict(rotation=keys(2,[0,8,19,11,0])),
          "re":dict(rotation=keys(2,[0,-8,-19,-11,0]))}
    return {k:dict(loop=True,animation_length=2.0,bones=v) for k,v in
            (("idle",base),("tilt",tilt),("fetch",fetch),("spin",spin))}


def assets():
    props={"mzc:"+key:dict(type="int",range=[0,num],default=0,client_sync=True)
           for key,num in dict(coat=2,pose=15,trick=1).items()}
    desc=dict(identifier=ID,is_spawnable=False,is_summonable=True,properties=props)
    components=read(BP/"entities/topiary.json")["minecraft:entity"]["components"]
    components.pop("minecraft:persistent",None)
    components["minecraft:type_family"]={"family":["mzc_pup"]}
    yield BP/"entities/pup.json",{"format_version":"1.26.70","minecraft:entity":dict(description=desc,components=components)}
    models=[model(i) for i in range(3)]
    yield RP/"models/entity/pup.geo.json",{"format_version":"1.21.0","minecraft:geometry":models}
    animations=clips()
    coat="q.property('mzc:coat')"
    mode="q.property('mzc:trick') == 1"
    conditions=[{name:f"{mode} && {coat} == {i}"} for i,name in enumerate(("tilt","fetch","spin"))]
    client=dict(identifier=ID,materials={"default":"entity_alphatest"},
        geometry={"pup_"+str(i):m["description"]["identifier"] for i,m in enumerate(models)},
        textures={"default":"textures/entity/mzc/pup"},
        animations={k:"animation.mzc.pup."+k for k in animations},scripts={"animate":["idle",*conditions]},
        render_controllers=["controller.render.mzc.pup"])
    yield RP/"entity/pup.entity.json",{"format_version":"1.10.0","minecraft:client_entity":{"description":client}}
    yield RP/"animations/pup.animation.json",{"format_version":"1.8.0",
          "animations":{"animation.mzc.pup."+name:a for name,a in animations.items()}}
    rc=dict(arrays={"geometries":{"Array.pups":["Geometry."+k for k in client["geometry"]]}},
            geometry=f"Array.pups[{coat}]",materials=[{"*":"Material.default"}],
            textures=["Texture.default"],part_visibility=[{"biscuit":f"{mode} && {coat} == 1"}])
    yield RP/"render_controllers/pup.json",{"format_version":"1.10.0",
          "render_controllers":{"controller.render.mzc.pup":rc}}


def strip(doc):
    doc["minecraft:block"]["components"].pop(ID,None)
    return doc


def generate(check=False):
    for i,k in enumerate(HINTS):
        path=BP/"blocks"/(k+".json")
        doc=read(path)
        block=doc["minecraft:block"]
        assert block["description"]["states"]=={"mzc:turn":[0,1,2,3]}
        assert block["components"]["minecraft:selection_box"]["size"][1]==(2 if i==0 else 5)
        block["components"][ID]={}
        if check:assert read(path)==doc,k
        else:save(path,doc)
    for path,data in assets():
        if check:assert read(path)==data,path
        else:save(path,data)
    tex=atlas()
    path=RP/"textures/entity/mzc/pup.png"
    if check:
        with Image.open(path) as img:assert img.convert("RGBA").tobytes()==tex.tobytes()
    else:
        buf=io.BytesIO()
        tex.save(buf,"PNG")
        save(path,buf.getvalue())
    print("Puppies: 3 independent puppets, 4 animations, no added states")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
