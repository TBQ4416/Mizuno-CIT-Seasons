"""Build the short slide-out overlay for the original double drawer fronts."""
import argparse
from chalkart import ANGLE, selection
from street import project_interaction, remove_interaction
from common import BP, RP, Image, io, read, save

ID="mzc:drawer"
ACTOR="mzc:drawer_slide"
HINTS={"painting_decor_51"+s:"分上下层 · 持物存入 · 空手取回" for s in ("","a","b","c","d","e")}
TILE=128


def source(k):
    return read(RP/f"models/blocks/mzc/{k}.geo.json")["minecraft:geometry"][0]["bones"][0]["cubes"]


def atlas():
    # Preserve all six timber swatches, all four pulls, and the original UVs.
    # Two extra swatches provide shadowed inner wood and a checked cloth liner.
    chart=read(RP/"textures/terrain_texture.json")["texture_data"]
    tex=Image.new("RGBA",(TILE,TILE))
    for i,k in enumerate(HINTS):
        mats=read(BP/f"blocks/{k}.json")["minecraft:block"]["components"]["minecraft:material_instances"]
        def image(name):
            path=chart[mats[name]["texture"]]["textures"]
            if isinstance(path,list):
                path=path[0]
            with Image.open(RP/(path+".png")) as im:
                assert im.size==(16,16)
                return im.convert("RGBA")
        wood,handle=image("mat0"),image("mat1")
        lining=Image.new("RGBA",(16,16))
        shadow=Image.new("RGBA",(16,16))
        for x in range(16):
            for y in range(16):
                grain=wood.getpixel((x,y))
                shadow.putpixel((x,y),tuple(round(c*.54) for c in grain[:3])+(255,))
                check=int(x%5==0)+int(y%5==0)
                edge=.72 if min(x,15-x,y,15-y)<1 else 1
                rgb=bytes.fromhex(("947559","b59a74","ddc49a")[check])
                lining.putpixel((x,y),tuple(round((c*.72+w*.28)*edge) for c,w in zip(rgb,grain))+(255,))
        # Repeat the outer texels so small, filtered details retain their edges.
        for j,im in enumerate((wood,handle,shadow,lining)):
            for x in range(-2,18):
                for y in range(-2,18):
                    u=max(0,min(15,x))
                    v=0 if j==1 else max(0,min(15,y))
                    tex.putpixel((2+i*20+x,2+j*20+y),im.getpixel((min(u,3) if j==1 else u,v)))
    return tex


def model(i,k):
    original=source(k)
    assert [(p["origin"],p["size"]) for p in original]==[
        ([-8,9,-8],[16,6,1]),([-8,1,-8],[16,6,1]),([-2,13,-7],[4,1,1]),([-2,5,-7],[4,1,1])]
    # The drawer begins on the top row. A child of the roll bone drops it
    # eight model pixels for the bottom compartment, even after a wall turn.
    bones=[dict(name="hang",pivot=[0,8,0]),
           dict(name="paper",parent="hang",pivot=[0,8,0]),
           dict(name="row",parent="paper",pivot=[0,8,0])]
    def bone(name):
        bones.append(dict(name=name,parent="row",pivot=[0,9,-7],cubes=[]))
        return bones[-1]["cubes"]
    def uv(row,u,v,w,h):
        assert 0<=min(u,u+w)<max(u,u+w)<=16 and 0<=min(v,v+h)<max(v,v+h)<=16
        return dict(uv=[2+20*i+u,2+20*row+v],uv_size=[w,h])
    def box(parts,origin,size,swatch,top=None):
        w,h,d=[max(1,round(n)) for n in size]
        front=uv(swatch,0,1,w,h)
        side=uv(swatch,5,2,d,h)
        lid=uv(swatch,w,d,-w,-d)
        parts.append(dict(origin=origin,size=size,uv=dict(north=front,south=front,
            east=side,west=side,up=lid if top is None else top,down=lid)))
    moving=bone("front")
    for row,(part,origin,size) in enumerate((
        (original[0],[-7.97,9.03,-7.62],[15.94,5.94,.62]),
        (original[2],[-2,13,-7],[4,1,1]),
    )):
        faces={side:uv(row,*f["uv"],*f["uv_size"]) for side,f in part["uv"].items()}
        moving.append(dict(origin=origin,size=size,uv=faces))
    inside=bone("tray")
    # Side runners and cloth-lined floor extend from the old face to the
    # moving drawer. They do not project through the supporting wall.
    for x in (-7.4,6.65):
        box(inside,[x,9.58,-6.98],[.75,4.68,7.14],0)
    box(inside,[-6.65,9.58,-6.98],[13.3,.62,7.14],2,uv(3,16,16,-16,-16))
    # Cover the static pull with the deep rear board while the tray is out.
    box(bone("back"),[-6.65,10.2,-6.96],[13.3,4.18,1.08],2)
    desc=dict(identifier="geometry.mzc.drawer_"+str(i),texture_width=TILE,texture_height=TILE,
              visible_bounds_width=2.5,visible_bounds_height=2.5,visible_bounds_offset=[0,.5,0])
    return dict(description=desc,bones=bones)


def resources():
    actor=read(BP/"entities/glass_shell.json")
    body=actor["minecraft:entity"]
    props={"mzc:"+k:dict(type="int",range=[0,end],default=0,client_sync=True)
           for k,end in (("pose",15),("roll",15),("wood",5),("slot",1))}
    body["description"].update(identifier=ACTOR,properties=props)
    body["components"].pop("minecraft:persistent")
    body["components"]["minecraft:type_family"]["family"]=["mzc_drawer_slide"]
    yield BP/"entities/drawer_slide.json",actor
    geo={"drawer_"+str(i):"geometry.mzc.drawer_"+str(i) for i in range(len(HINTS))}
    # 0.30 s out, 0.50 s at full extension, 0.35 s to close. Smooth the
    # end points while keeping the handle and the tray locked together.
    step="math.clamp(math.min(q.life_time / 0.30, (1.15 - q.life_time) / 0.35), 0.0, 1.0)"
    slide="(0.5 - 0.5 * math.cos(180.0 * "+step+"))"
    client=dict(identifier=ACTOR,materials={"default":"mzc_wall_cutout"},
                textures={"default":"textures/entity/mzc_drawer"},geometry=geo,
                animations={"slide":"animation.mzc.drawer_slide"},scripts={"animate":["slide"]},
                render_controllers=["controller.render.mzc.drawer_slide"])
    yield RP/"entity/drawer_slide.entity.json",{"format_version":"1.10.0","minecraft:client_entity":{"description":client}}
    yield RP/"models/entity/drawer_slide.geo.json",{"format_version":"1.21.0",
        "minecraft:geometry":[model(i,k) for i,k in enumerate(HINTS)]}
    ctl=dict(arrays={"geometries":{"Array.drawers":["Geometry."+k for k in geo]}},
             geometry="Array.drawers[q.property('mzc:wood')]",materials=[{"*":"Material.default"}],
             textures=["Texture.default"],part_visibility=[{"back":slide+" > 0.16"}])
    yield RP/"render_controllers/drawer_slide.json",{"format_version":"1.10.0","render_controllers":{
        "controller.render.mzc.drawer_slide":ctl}}
    rig={
        "hang":{"rotation":[0,"180.0 - q.body_y_rotation + 22.5 * q.property('mzc:pose')",0]},
        "paper":{"rotation":[0,0,"-22.5 * q.property('mzc:roll')"]},
        "row":{"position":[0,"-8.0 * q.property('mzc:slot')",0]},
        "front":{"position":[0,0,"0.04 + 7.30 * "+slide]},
        "tray":{"scale":[1,1,"0.005 + "+slide]},
    }
    yield RP/"animations/drawer_slide.animation.json",{"format_version":"1.8.0","animations":{
        "animation.mzc.drawer_slide":{"loop":True,"bones":rig}}}


def strip(doc):
    b=doc["minecraft:block"]
    assert b["permutations"].pop()["condition"]==ANGLE
    return remove_interaction(doc,ID)


def generate(check=False):
    for k in HINTS:
        path=BP/f"blocks/{k}.json"
        doc=read(path)
        b=doc["minecraft:block"]
        b["components"][ID]={}
        project_interaction(b)
        # A rolled drawer can extend beyond the old 2-pixel deep hitbox.
        # Resolve exact hits from the view ray, as for the studio boards.
        selection(b)
        if check:
            assert read(path)==doc,k
        else:
            save(path,doc)
    for path,data in resources():
        if check:
            assert read(path)==data,path
        else:
            save(path,data)
    image=atlas()
    path=RP/"textures/entity/mzc_drawer.png"
    if check:
        with Image.open(path) as tex:
            assert tex.size==image.size and tex.convert("RGBA").tobytes()==image.tobytes()
    else:
        buf=io.BytesIO()
        image.save(buf,"PNG")
        save(path,buf.getvalue())
    print("Drawers: 6 original wood and handle pairs, 2 slides, no new block states")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
