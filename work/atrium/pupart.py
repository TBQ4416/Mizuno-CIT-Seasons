"""Animate three pocket puppies on top of the original bone and bowls."""
import argparse
from common import BP, RP, Image, io, read, save

ID="mzc:pup"
HINTS={k:"空手叫来"+name+" · 再点"+trick+" · 潜行收起" for k,name,trick in [
    ("bone_0","奶糖","歪头"),("bone_1","可可","叼骨头"),("bone_1a","芝麻","转圈")]}
# Pigments follow the golden and black JE wolf variants (wolf_tame3,
# wolf_tame), Bedrock's chestnut coat and the CIT rabbit and bone fabrics.
# d/s/b/l are the fur ramp, a/c/w are the muzzle, r/t are the woven collar.
ATLAS=64
COATS=[
    "815632 996b3c a98146 b78e4e c1aa77 dccda1 f0e6c1 536250 768365",
    "493328 644737 7f654f 906f55 b6a08a d8ceba e1d9c7 742626 942b2b",
    "23201f 302b26 383533 46413a 937b5d b9a47b cdbd92 203945 386070",
]
FACES=[
    ("sbbbblbb","bllccllb","bclwwlcb","lxlwwlxl","acwwwwca","aaccccaa"),
    ("sbblcbsd","blccwcbs","lcaccals","lxaccaxs","acwwwwca","aaccccaa"),
    ("ssbbbbss","sbbbbbbs","blcbbclb","axallaxa","accwwcca","saaccaas"),
]


def swatches(coat):
    # A small pattern is a face, never a stretched single texel across the rig.
    # The muzzle steps out into the cheek colour on both sides of the head.
    return {
        "face":FACES[coat],
        "temple":("ssbbbs","bsbbll","bbllbb","lbblbb","clbbbs","aasssd"),
        "crown":("ssbbssbb","sbbbbsbb","bblbbbbb","bbllblbb","bblbblbb","bbblblbb"),
        "nape":("ssbbssbb","sbbblbbb","bbbllbbs","bbblbbbs","sbbbbssb","dssssssd"),
        "bib":("bbccbb","bcwwcb","bcwwcb","blccbb","bsccsb","ssssss"),
        "body":("ssbbs","bbblb","bblbb","bbbbs","sbbbs","dsssd"),
        "haunch":("blb","bbb","ssb"),
        "leg":("bl","lb","bb","ss"),
        "sock":("wc","ca"),
        "tail":("bs","lb","bb","bs"),
        "tip":("wc","cw"),
        "fold":("ss","sd","sd","ds","dd"),
        "ear":("sss","bab","blb"),
        "ruff":("ssb","bbs","sbs","bsd"),
        "pad":("wwcc","cwwc","acca"),
        "lip":("ccwwc","wwnww","acmca"),
        "nose":("nx","xx"),
        "gold":("yy","yh"),
        "ribbon":("trtttrtt","rrtrtrrr"),
        "ivory":("iipipii","pppiipp"),
        "bone":("ip","pi","pa"),
    }


def cloth(coat):
    ink=dict(zip("dsblacwrtxnyhipm",COATS[coat].split()+[
        "181615" if coat==2 else "241c19","362f22","c9a259","977341","e2dfca","cdc7ac","826e5a"]))
    # Use opaque fur between patches so a distant mip never reveals holes.
    tile=Image.new("RGBA",(ATLAS,21),"#"+ink["b"])
    coords={}
    x=y=h=0
    for name,rows in swatches(coat).items():
        w=len(rows[0])
        assert all(len(row)==w for row in rows),name
        if x+w>ATLAS:
            x,y,h=0,y+h+1,0
        assert y+len(rows)<=tile.height
        for j,row in enumerate(rows):
            for i,k in enumerate(row):
                tile.putpixel((x+i,y+j),(*bytes.fromhex(ink[k]),255))
        coords[name]=dict(uv=[x+.02,coat*21+y+.02],uv_size=[w-.04,len(rows)-.04])
        x+=w+1
        h=max(h,len(rows))
    x,y=coords["temple"]["uv"]
    width,height=coords["temple"]["uv_size"]
    coords["temple_mirror"]=dict(uv=[round(x+width,2),y],uv_size=[-width,height])
    return tile,coords


def atlas():
    tex=Image.new("RGBA",(ATLAS,ATLAS),"#383533")
    for i in range(len(COATS)):
        tex.paste(cloth(i)[0],(0,i*21))
    return tex


def model(coat):
    # Origin is b.center(). Use the original bone's top plane as the paw rest.
    lift=-6 if coat==0 else -3
    bones=[]
    _,uvs=cloth(coat)
    def bone(name,parent,x,y,z):
        joint=dict(name=name,pivot=[x,round(lift+y,3),z])
        if parent:joint["parent"]=parent
        bones.append(joint)
    def box(x,y,z,w,h,d,fabric,**faces):
        uv={side:uvs[faces.get(side,fabric)] for side in ("up","down","north","south","east","west")}
        cube=dict(origin=[round(x-w/2,3),round(lift+y,3),round(z-d/2,3)],size=[w,h,d],uv=uv)
        bones[-1].setdefault("cubes",[]).append(cube)
    bone("stand",None,0,0,0)
    bone("dog","stand",0,0,0)
    box(0,.12,-.66,3.85,4.1,3.22,"body",south="bib")
    box(0,2.97,-.5,4,.76,3.36,"ribbon")
    box(0,2.6,1.23,.79,.81,.27,"gold")
    for sign in (-1,1):
        box(sign*2.02,.05,-.84,1.23,1.84,2.12,"haunch")
        box(sign*2.02,.04,.20,1.22,.76,1.12,"sock")
    for side,sign in [("lf",-1),("rf",1)]:
        bone(side,"dog",sign*1.31,2.99,.29)
        box(sign*1.31,.54,.87,1.1,2.49,1.07,"leg")
        box(sign*1.31,0,.99,1.16,.77,1.4,"sock")
    bone("tail","dog",0,1.1,-2)
    box(0,.93,-3.08,1.09,1.1,2.36,"haunch")
    box(0,1.7,-3.99,1.16,1.62,1.32,"tail")
    box(0,3.28,-3.99,1.18,1.05,1.36,"tip")
    bone("face","dog",0,4.25,.05)
    box(0,3.78,.23,5.95,4.43,4.14,"temple",up="crown",down="nape",
        north="nape",south="face",west="temple_mirror")
    box(0,4.01,2.9,2.53,1.66,1.39,"pad",south="lip")
    box(0,5.07,3.59,1.1,.74,.41,"nose")
    for side,sign in [("le",-1),("re",1)]:
        x=sign*2.16
        bone(side,"face",x,7.65,-.16)
        if coat==1 or coat==0 and sign==1:
            box(sign*3.15,5.3,.33,1.46,3.00,2.58,"ruff",south="fold",north="fold")
            box(sign*3.2,4.98,.4,1.12,.49,2.05,"ruff")
        else:
            box(x,7.89,-.25,1.53,1.43,1.45,"ruff",south="ear")
            box(x+sign*.14,9.23,-.25,1.13,.74,1.39,"ruff")
    bone("biscuit","face",0,4.41,3.72)
    box(0,4.08,3.94,4.1,.74,.72,"ivory")
    for sign in (-1,1):
        box(sign*2.41,3.73,3.94,.91,1.43,1.17,"bone")
    desc=dict(identifier="geometry.mzc.pup_"+str(coat),texture_width=ATLAS,texture_height=ATLAS,
              visible_bounds_width=2,visible_bounds_height=2,visible_bounds_offset=[0,.25,0])
    return dict(description=desc,bones=bones)


def keys(axis,seq):
    return {str(i*2/(len(seq)-1)):[a if j==axis else 0 for j in range(3)] for i,a in enumerate(seq)}


def clips():
    # Continuous motion is additive to each two-second trick.
    base={"stand":dict(rotation=[0,"180.0 - q.body_y_rotation + 22.5 * q.property('mzc:pose')",0]),
          "tail":dict(rotation=keys(1,[0,46,61,40,0,-44,-61,-41,0,48,64,46,0,-40,-59,-39,0])),
          "face":dict(position=keys(1,[0,.13,0,.13,0]))}
    tilt={"face":dict(rotation=keys(2,[0,-19,-19,-3,16,20,18,7,0])),
          "lf":dict(rotation=keys(0,[0,0,2,34,52,48,48,24,0])),
          "le":dict(rotation=keys(2,[0,26,10,25,0]))}
    fetch={"face":dict(rotation=keys(0,[0,-7,-10,6,16,12,4,-3,0])),
           "re":dict(rotation=keys(2,[0,-12,0,-16,0]))}
    spin={"dog":dict(rotation=keys(1,[0,18,93,179,273,347,360,360,360]),
                     position=keys(1,[0,.14,.51,.66,.51,.14,0,.32,0])),
          "le":dict(rotation=keys(2,[0,-5,-13,-7,0])),
          "re":dict(rotation=keys(2,[0,5,13,7,0]))}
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
