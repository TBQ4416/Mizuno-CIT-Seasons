"""Pocket fair. Two articulated visitors sharing a tiny flat-colour atlas."""
import argparse
import io
from common import BP, RP, Image, ImageDraw, read, save

ID="mzc:peek"
HINTS={
    "barrel_"+str(n)+suffix:"空手开局 · "+("快手" if n else "悠闲")+"捉"+("海獭" if suffix=="d" else "花栗鼠")+" · 点桶左中右 · 潜行退出"
    for n in range(2) for suffix in ("","a","b","c","d")
}
PALETTE=["40282a","743f32","af5632","d88044","f3a95e","ffdc9d","fff1c9","241c25",
         "fefff3","e37f67","ac313c","ee5350","749a49","785446","a67659","c59167",
         "5687a4","93d6cb","eacc84","4d3937","865540","deb985","f9ce72","fff5aa"]


def model(otter):
    tag="otter" if otter else "chip"
    bones=[]
    def joint(name,pivot,parent):
        node=dict(name=name,pivot=pivot)
        if parent:
            node["parent"]=parent
        bones.append(node)
    def part(x,y,z,w,h,d,tone):
        # Centre in X/Z, base in Y. +Z is the face towards the visitor.
        uv={side:dict(uv=[2*(tone%8),2*(tone//8)],uv_size=[2,2])
            for side in ("north","south","east","west","up","down")}
        bones[-1].setdefault("cubes",[]).append(dict(origin=[x-w/2,y,z-d/2],size=[w,h,d],uv=uv))
    coat,shade,light,cream=(14,13,15,21) if otter else (3,2,4,5)
    joint("turn",[0,0,0],None)
    joint("pop",[0,0,0],"turn")
    # Back, waistcoat, and the two feet on the rim.
    part(0,-.45,-.45,4.3,4.6,3.5,shade)
    part(0,.4,.35,4.48,3.6,2.95,coat)
    part(0,.3,1.64,3.05,3.45,.54,cream)
    for sign in (-1,1):
        part(1.55*sign,0,1.15,1.5,.72,2.5,shade)
    joint("tail",[0,.6,-1.6],"pop")
    if otter:
        part(0,.05,-2.7,2.2,1.36,2.6,shade)
        part(0,.12,-4.5,1.4,.9,1.25,13)
    else:
        part(0,.05,-2.9,2.45,2.5,2.8,shade)
        part(0,1,-3.5,3.6,4.75,2.55,coat)
        part(0,2.25,-3.5,3.72,1.15,2.64,cream)
        part(0,4.7,-3.5,3.7,1.1,2.6,shade)
        part(0,5.8,-3.32,2.75,1,2.28,light)
    joint("face",[0,3.6,0],"pop")
    part(0,3.4,0,6.35,4.55,4.7,coat)
    part(0,3.04,.47,5.4,.95,4.1,cream)
    if not otter:
        part(0,7.79,.0,1.14,.29,4.8,1)
        part(0,6.73,2.31,1.14,1.24,.18,1)
    for sign in (-1,1):
        def pair(x,*args):
            part(sign*x,*args)
        # Ears, soft cheek tuft, brow, glossy eye and muzzle.
        pair(3 if otter else 2.45,6.65 if otter else 7.45,-.54,1.46,1.54 if otter else 2,1.18,shade)
        pair(3 if otter else 2.45,6.92 if otter else 7.82,.08,.88,.75 if otter else 1.15,.14,9)
        pair(2.57,3.57,1.23,1.75,1.56,2.52,light if otter else cream)
        pair(2.57,4.36,2.5,1,.45,.18,9)
        pair(1.78,5.14,2.4,.98,1.39,.32,7)
        pair(1.61,5.94,2.58,.4,.44,.12,8)
        pair(1.85,6.74,2.36,1.1,.32,.16,light if otter else 5)
        pair(.71,3.94,2.58,1.55,1.25,1.04,6)
        if otter:
            pair(1.41,4.37,3.05,.29,.25,.21,19)
            pair(.97,4.18,3.13,.25,.22,.19,19)
    part(0,4.87,3.07,1.04,.68,.49,7)
    part(-.17,5.3,3.34,.43,.17,.08,15)
    part(0,3.8,3,.59,.28,.34,1)
    joint("paws",[0,1.84,1],"pop")
    if otter:
        part(0,1.5,2.65,3.65,1.63,1.31,16)
        part(0,1.42,2.65,3.5,.52,1.38,17)
        part(-2.14,1.77,2.65,.74,.95,.88,17)
        part(-2.73,1.34,2.65,.52,1.9,.75,16)
        part(1.21,2.3,3.32,.39,.4,.12,7)
        part(-.34,2.97,2.56,1,.57,.5,17)
    else:
        part(0,1.2,2.79,2.33,2.1,1.75,10)
        part(0,1.49,3.06,2.43,1.72,1.36,11)
        part(-.56,2.54,3.79,.54,.45,.17,6)
        part(.15,3.25,2.89,.26,.71,.25,0)
        part(.78,3.46,2.92,1.18,.54,.54,12)
    for sign in (-1,1):
        part(1.76*sign,1.6,1.9,1.33,1.33,1.79,shade)
        part(1.42*sign,1.63,2.92,1.14,1.04,1.13,light)
    return dict(description=dict(identifier="geometry.mzc.peek_"+tag,texture_width=16,texture_height=16,
                visible_bounds_width=2,visible_bounds_height=2.5,visible_bounds_offset=[0,.25,0]),bones=bones)


def resources():
    actor=read(BP/"entities/chalk.json")
    body=actor["minecraft:entity"]
    props={"mzc:"+k:dict(type="int",range=[0,hi],default=0,client_sync=True)
           for k,hi in (("pose",15),("otter",1),("caught",1))}
    body["description"].update(identifier=ID,properties=props)
    parts=body["components"]
    del parts["minecraft:persistent"]
    parts["minecraft:type_family"]["family"]=["mzc_peek"]
    yield BP/"entities/peek.json",actor
    geo={name:"geometry.mzc.peek_"+name for name in ("chip","otter")}
    client=dict(identifier=ID,materials={"default":"mzc_wall_cutout"},
                textures={"default":"textures/entity/mzc_peek"},geometry=geo,
                animations={"nibble":"animation.mzc.peek"},scripts={"animate":["nibble"]},
                render_controllers=["controller.render.mzc.peek"])
    yield RP/"entity/peek.entity.json",{"format_version":"1.10.0","minecraft:client_entity":{"description":client}}
    yield RP/"models/entity/peek.geo.json",{"format_version":"1.21.0","minecraft:geometry":[model(False),model(True)]}
    ctl=dict(geometry="q.property('mzc:otter') == 1 ? Geometry.otter : Geometry.chip",
             materials=[{"*":"Material.default"}],textures=["Texture.default"])
    yield RP/"render_controllers/peek.json",{"format_version":"1.10.0","render_controllers":{"controller.render.mzc.peek":ctl}}
    rig={
        "turn":{"rotation":[0,"180.0 - q.body_y_rotation + 22.5 * q.property('mzc:pose')",0]},
        "pop":{"position":[0,"-8.0 * math.pow(1.0 - math.min(1.0, q.life_time * 6.0), 2.0) + 0.18 * math.sin(q.life_time * 520) + 1.2 * q.property('mzc:caught')",0]},
        "face":{"rotation":["5.0 * math.sin(q.life_time * 900)",0,"8.0 * math.sin(q.life_time * 230) - 14.0 * q.property('mzc:caught')"]},
        "tail":{"rotation":[0,"18.0 * math.sin(q.life_time * 420)",0]},
        "paws":{"position":[0,"0.23 * math.sin(q.life_time * 900)",0]}
    }
    yield RP/"animations/peek.animation.json",{"format_version":"1.8.0","animations":{"animation.mzc.peek":{"loop":True,"bones":rig}}}


def strip(doc):
    doc["minecraft:block"]["components"].pop(ID,None)
    return doc


def generate(check=False):
    for k in HINTS:
        path=BP/"blocks"/(k+".json")
        doc=read(path)
        doc["minecraft:block"]["components"][ID]={}
        if check:
            assert read(path)==doc,k
        else:
            save(path,doc)
    for path,obj in resources():
        if check:
            assert read(path)==obj,path
        else:
            save(path,obj)
    path=RP/"textures/entity/mzc_peek.png"
    image=Image.new("RGBA",(16,16))
    draw=ImageDraw.Draw(image)
    for i,color in enumerate(PALETTE):
        x,y=2*(i%8),2*(i//8)
        draw.rectangle([x,y,x+1,y+1],"#"+color)
    if check:
        with Image.open(path) as tex:
            assert tex.convert("RGBA").tobytes()==image.tobytes()
    else:
        buf=io.BytesIO()
        image.save(buf,"PNG")
        save(path,buf.getvalue())
    print("Peek: 10 barrels, 2 animated models, no new block states")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
