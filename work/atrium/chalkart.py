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


# Palette anchors: Mizuno's cyan terracotta, dark prismarine, oxidized
# copper, pink dye, paper and the brass on the CIT gift boxes.
CHALKS=(
    "aa9a78 cdc3a5 e9e2d6 f3e7c0", # moon white
    "8d4142 b95c60 d17372 f2abab", # coral
    "316553 498b72 6bb093 adceb1", # pine green
    "97612c c18a3d e0b65e f5d88f", # wheat
)


def stamp(tex,u,v,rows,inks):
    colors=inks.split()
    assert len(rows)==8 and all(len(row)==8 for row in rows)
    for y,row in enumerate(rows):
        for x,ch in enumerate(row):
            if ch!=".":
                tex.putpixel((u+x,v+y),(*bytes.fromhex(colors[int(ch)]),255))


def slate(game):
    # The 42-pixel playable square has a 3.5-pixel reveal on either side.
    # Key the hairline guides to the hit-test positions, leaving the plate
    # uninterrupted under them (no holes when the board is wall-rotated).
    board=Image.new("RGBA",(49,49),"#241e1e")
    pen=ImageDraw.Draw(board)
    timber=("#563e2a","#695036","#765634","#88643e","#936e42","#a78250")
    for i in range(1,48):
        k=(i//4+i//7)%3
        for edge in range(3):
            pen.point((i,edge),timber[2-edge+k])
            pen.point((i,48-edge),timber[edge+k])
            pen.point((edge,i),timber[2-edge+(i//5)%3])
            pen.point((48-edge,i),timber[edge+(i//3+i//11)%3])
    pen.rectangle((2,2,46,46),outline="#342519")
    # Low-contrast mineral bands and interrupted chalk streaks, still
    # distinguishable from a filled square at a shallow angle.
    grain=("#2d4443","#304847","#344b48","#374d4b","#394e4c","#3d514f")
    for y in range(3,46):
        for x in range(3,46):
            fade=min(2,min(x-3,y-3,45-x,45-y))
            band=((x//5+2*(y//3)+y//9)%3)
            flick=(x+7*y)%17==0
            pen.point((x,y),grain[fade+band+flick])
    step=14 if game else 7
    for t in range(3+step,46-step+1,step):
        for j in range(4,45):
            ink="#60716a" if (j+t)%9<3 else "#52655f"
            pen.point((t,j),ink)
            pen.point((j,t),ink)
        for j in range(3+step,46-step+1,step):
            pen.point((t,j),"#899080" if game else "#697870")
    # Bent brass corners with a light top edge, a rivet and one dark fold.
    for u,s in ((0,1),(48,-1)):
        for v,t in ((0,1),(48,-1)):
            for j,row in enumerate(("32221","2410","210","20","1")):
                for i,shade in enumerate(row):
                    pen.point((u+s*i,v+t*j),("#563e2a","#87602c","#bc923e","#d9b348","#f3e7c0")[int(shade)])
    return board


def atlas():
    tex=Image.new("RGBA",(128,64))
    # A continuous core lets adjacent painted cells read as a single petal.
    for i,colors in enumerate(CHALKS):
        stamp(tex,2+12*i,2,[
            ".122223.","12223332","23332221","22222212",
            "22221222","21222221","22222111",".111101.",
        ],colors)
    # The player uses burnt coral chalk, the cat uses a celadon ring.
    stamp(tex,56,2,[
        "........",".31..23.",".231231.","..2321..",
        "..1221..",".231221.",".21..12.","........",
    ],CHALKS[1])
    stamp(tex,68,2,[
        "........","..2332..",".32..22.",".2....2.",
        ".2....1.",".22..21.","..1211..","........",
    ],CHALKS[2])
    # A lit cell is a fluted brass lantern with a milk-glass centre.
    stamp(tex,80,2,[
        "...11...","..2321..",".134432.",".234543.",
        ".134443.",".123321.","..1110..","...00...",
    ],"68432a 996132 cb8e39 eec640 fbe098 fff3d7")
    for game in (0,1):
        tex.paste(slate(game),(2+56*game,14))
    return tex


def resources():
    # One persistent actor only after activation. Six base-5 rows are exact
    # even in Molang's single-precision arithmetic. A game uses three rows.
    prop={**{f"row{i}":15624 for i in range(6)},"style":4,"pose":15,"roll":15,"level":5}
    props={"mzc:"+k:dict(type="int",range=[0,end],default=0,client_sync=True) for k,end in prop.items()}
    actor=read(BP/"entities/glass_shell.json")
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
