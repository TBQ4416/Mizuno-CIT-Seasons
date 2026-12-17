"""Bind square pictures to a six-by-six drawing board or a three-by-three game."""
import argparse
from common import BP, RP, Image, ImageDraw, io, json, read, save

ID="mzc:chalk"
HINTS={
    "painting_0":"空手打开画板 · 潜行恢复上次画作",
    "painting_0d":"空手画左右镜像 · 潜行恢复上次画作",
    "painting_0b":"空手画四向窗花 · 潜行恢复上次画作",
    "painting_0a":"空手开局 · 与画中猫下井字棋",
    "painting_0c":"空手开局 · 十字熄灯六关",
}


def atlas():
    # Tile size 8 with a one-pixel transparent gutter on all sides.
    tex=Image.new("RGBA",(128,64))
    draw=ImageDraw.Draw(tex)
    for i,(base,lit,dim) in enumerate([
        ("ebe1bb","fffae1","cfba91"), ("dc736b","fb9e82","ab4a4a"),
        ("69ad9a","abe1bb","45847b"), ("e9b957","ffdf92","be7738")
    ]):
        x=2+12*i
        draw.rectangle((x,2,x+7,9),"#"+base)
        draw.line((x,2,x+7,2),"#"+lit)
        draw.line((x,9,x+7,9),"#"+dim)
        draw.point((x+1,3),"#"+lit)
    for col,shape in enumerate([
        ["........",".xx..xx.",".xxxxxx.","..xxxx..","..xxxx..",".xxxxxx.",".xx..xx.","........"],
        ["........","..xxxx..",".xxxxxx.",".xx..xx.",".xx..xx.",".xxxxxx.","..xxxx..","........"],
        ["...xx...","..xxxx..",".xxxxxx.","xxxxxxxx","xxxxxxxx",".xxxxxx.","..xxxx..","...xx..."]
    ]):
        for y,row in enumerate(shape):
            for x,c in enumerate(row):
                if c=='x':
                    color=("#f59885","#83d6bd","#ffda7c")[col]
                    if col==2 and 2<=x<=5 and 2<=y<=5:
                        color="#fff3be"
                    draw.point((56+col*12+x,2+y),color)
    # Backing tiles have the same 42px inner dimensions on both boards.
    for n in (0,1):
        x=2+n*56
        draw.rectangle((x,14,x+48,62),"#392c29" if n else "#4a392f")
        draw.rectangle((x+1,15,x+47,61),outline="#e1b86b")
        draw.rectangle((x+2,16,x+46,60),fill="#233536")
        w=14 if n else 7
        for i in range(42//w):
            for j in range(42//w):
                u=x+3+i*w
                v=17+j*w
                draw.rectangle((u,v,u+w-2,v+w-2),["#395756","#354f4c"][(i+j)%2])
        for a,b in ((1,1),(46,46),(46,1),(1,46)):
            draw.rectangle((x+a,14+b,x+a+1,15+b),"#fae0a3")
    return tex


def resources():
    # One persistent actor only after activation. Six base-5 rows are exact
    # even in Molang's single-precision arithmetic. A game uses three rows.
    prop={**{f"row{i}":15624 for i in range(6)},"style":4,"pose":15,"roll":15,"level":5}
    props={"mzc:"+k:dict(type="int",range=[0,end],default=0,client_sync=True) for k,end in prop.items()}
    actor=read(BP/"entities/wall_art.json")
    body=actor["minecraft:entity"]
    body["description"].update(identifier=ID,properties=props)
    body["components"]["minecraft:type_family"]["family"]=["mzc_chalk"]
    yield BP/"entities/chalk.json",actor
    client=dict(identifier=ID,materials={"default":"mzc_wall_cutout"},
                textures={"default":"textures/entity/mzc_chalk"},
                geometry={"default":"geometry.mzc.chalk"},
                animations={"turn":"animation.mzc.chalk"},scripts={"animate":["turn"]},
                render_controllers=["controller.render.mzc.chalk"])
    yield RP/"entity/chalk.entity.json",{"format_version":"1.10.0","minecraft:client_entity":{"description":client}}
    rig={"hang":{"rotation":[0,"180.0 - q.body_y_rotation + 22.5 * q.property('mzc:pose')",0]},
         "paper":{"rotation":[0,0,"-22.5 * q.property('mzc:roll')"]}}
    yield RP/"animations/chalk.animation.json",{"format_version":"1.8.0","animations":{
        "animation.mzc.chalk":{"loop":True,"bones":rig}}}
    bones=[dict(name="hang",pivot=[0,8,0]),dict(name="paper",pivot=[0,8,0],parent="hang")]
    visibility=[]
    def panel(name,x,y,z,size,uv,width,condition):
        # Bedrock geometry X is mirrored. Texture the front of each tile only.
        face=dict(uv=uv,uv_size=[width,width])
        cube=dict(origin=[-x-size/2,y-size/2,z],size=[size,size,.025],uv={"south":face})
        bones.append(dict(name=name,pivot=[0,8,0],parent="paper",cubes=[cube]))
        visibility.append({name:condition})
    style="q.property('mzc:style')"
    for game,n in enumerate((6,3)):
        test=style+(" >= 3" if game else " < 3")
        panel("base"+str(n),0,8,-6.94,14,[2+56*game,14],49,test)
        for y in range(n):
            for x in range(n):
                digit=f"math.mod(math.floor(q.property('mzc:row{y}') / {5**x}), 5)"
                step=12/n
                for value in range(1,4 if game else 5):
                    panel(f"t{n}_{x}_{y}_{value}",-6+(x+.5)*step,14-(y+.5)*step,
                          -6.87,step-.23,[2+54*game+12*(value-1),2],8,
                          f"{test} && {digit} == {value}")
    desc=dict(identifier="geometry.mzc.chalk",texture_width=128,texture_height=64,
              visible_bounds_width=2.5,visible_bounds_height=2.5,visible_bounds_offset=[0,.5,0])
    yield RP/"models/entity/chalk.geo.json",{"format_version":"1.21.0","minecraft:geometry":[dict(description=desc,bones=bones)]}
    controller=dict(geometry="Geometry.default",materials=[{"*":"Material.default"}],textures=["Texture.default"],
                    part_visibility=visibility)
    yield RP/"render_controllers/chalk.json",{"format_version":"1.10.0","render_controllers":{
        "controller.render.mzc.chalk":controller}}


# The old slanted outlines miss cells on the opposite side, especially
# for rolled paintings. Keep collision disabled and let the ray pick the tile.
ANGLE="q.block_state('mzc:turn') > 0"
def selection(b):
    items=b["permutations"]
    items[:]=[v for v in items if v["condition"]!=ANGLE]
    items.append(dict(condition=ANGLE,components={
        "minecraft:selection_box":dict(origin=[-8,0,-8],size=[16,16,10])
    }))


def strip(doc):
    assert doc["minecraft:block"]["permutations"].pop()["condition"]==ANGLE
    doc["minecraft:block"]["components"].pop(ID,None)
    return doc


def generate(check=False):
    for k in HINTS:
        path=BP/"blocks"/(k+".json")
        doc=read(path)
        shape=read(RP/"models/blocks/mzc"/(k+".geo.json"))["minecraft:geometry"][0]
        cube=shape["bones"][0]["cubes"][0]
        assert cube["origin"]==[-8,0,-8] and cube["size"]==[16,16,1]
        doc["minecraft:block"]["components"][ID]={}
        selection(doc["minecraft:block"])
        if check:
            assert read(path)==doc,k
        else:
            save(path,doc)
    for path,data in resources():
        if check:
            assert read(path)==data,path
        else:
            save(path,data)
    pic=atlas()
    path=RP/"textures/entity/mzc_chalk.png"
    if check:
        with Image.open(path) as tex:
            assert tex.size==pic.size and tex.convert("RGBA").tobytes()==pic.tobytes()
    else:
        buf=io.BytesIO()
        pic.save(buf,"PNG")
        save(path,buf.getvalue())
    print("Chalk: 5 pictures, 36 drawing tiles, 9 game tiles, no new block states")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
