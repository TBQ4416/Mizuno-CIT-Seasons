"""Small sprites for the island stories, tabletop dice and pearl-shell game."""
import argparse
from copy import deepcopy
from common import BP, RP, Image, io, json, read, save

ACTION = "mzc:voyage"
HINTS = {
    "chest_10": "空手追踪蓝宝石 · 对调两次后点箱子左、中、右 · 潜行退出",
    "book_1a": "空手翻页 · 读四幕海岛故事",
    "paper_4": "空手抽一张旅行签 · 纸鸟送行",
    "enchanted_book_2": "空手唤出三色流星雨",
    "enchanted_book_0": "空手点亮双螺旋星光",
    "book_0": "空手轻点 · 听《晚灯》",
    "book_0a": "空手轻点 · 听《归帆》",
    "book_2": "空手掷一颗骰子",
    "book_2a": "空手掷双骰 · 看总点数",
    "paper_0": "空手放飞纸飞机",
    "paper_1": "空手放飞一群纸鸟",
    "paper_3": "空手读海边明信片",
    "paper_5": "空手打开纸花礼炮",
}
# A private 4 x 4 sheet. Use dark outlines on the game pieces so the
# silhouettes remain readable against both plaster and dark wooden walls.
PALETTE = {
    "k":"403225", "b":"956222", "o":"c98d22", "g":"eec640", "s":"fff0a4",
    "w":"eeeac9", "c":"d2c1a1", "t":"a08b67", "p":"742626", "r":"c43d32",
    "d":"172e44", "n":"23486c", "a":"346b91", "l":"68acbb", "i":"cce9d9",
}
def mirror(*rows):
    return [half+half[::-1] for half in rows]


SHELL = mirror(
    "      kk", "   kkkgs", "  ksgogw", " kgwsogs", " kgwsbgw", "kgwsobgs", "kgssobgs", "kogsobgs",
    "kobsobgs", " kbogbos", "  koboog", "   kkobg", "     kbo", "    kbgg", "    kkkk"
)
GEM = mirror(
    "     ddd", "   ddlii", "  dliwwl", " dliiwai", " daiiail", "daalllai", "dnnnaall", " dnaalna",
    "  dnaaia", "   dnnal", "    dnaa", "     dna", "      dn", "       d"
)
BOAT = [
    "       k", "      wk", "     wwk", "    wwwk r", "   wwwwk rr", "  wwwwwk rrr",
    " wwwwwwk rrrr", " cccccck ppppp", "       k", "bggggggggggggggb", " booooooobbbbbo",
    "  kbbbbbbbbbbk", "   kkkkkkkkkk", "  llliilliiill"
]
PLANE = [
    "              kk", "           kkkck", "        kkkwwwtk", "     kkkwwwccwk",
    "  kkkwwwwccwwck", "kkwwwwwctwwwck", "  kkkctwwwwwck", "     ktwwwwck", "     kktwwwck",
    "     ktkcwck", "     kk kcck", "     k   kck", "          kk"
]
BIRD = [
    "k", "kwk", "kcwwk        kk", " cwwwk    kkwck", " kcwwwkkkwccck", "  kcwccwccttk",
    "   kcwccctkwkk", "   kwwwwwcwk  b", "  kwwcctttk", " kwctkkkkk", "kck", "k"
]
STAR = ["       ww","       ww","       ww","      wwww","      wwww","     wwwwww","   wwwwwwwwww",
        "wwwwwwwwwwwwwwww","wwwwwwwwwwwwwwww","   wwwwwwwwww","     wwwwww","      wwww","      wwww","       ww","       ww","       ww"]


def atlas():
    im = Image.new("RGBA",(64,64))
    def put(n,x,y,p):
        im.putpixel((16*(n%4)+x,16*(n//4)+y),tuple(bytes.fromhex(PALETTE[p]))+(255,))
    for n,rows in enumerate([SHELL,GEM,BOAT,PLANE,BIRD,STAR]):
        for y,row in enumerate(rows):
            assert len(row)<=16, row
            for x,p in enumerate(row):
                if p!=" ":
                    put(n,x,y,p)
    for i,centers in enumerate([[4],[0,8],[0,4,8],[0,2,6,8],[0,2,4,6,8],[0,2,3,5,6,8]]):
        for y in range(16):
            for x in range(16):
                edge = min(x,y,15-x,15-y,x+y-1,29-x-y,14+x-y,14+y-x)
                if edge>=0:
                    put(8+i,x,y,"k" if edge==0 else "t" if y>=13 else "c" if x>=13
                        or (x,y) in {(3,1),(8,1),(12,12),(1,11),(2,11),(7,12)} else "w")
        for center in centers:
            for y in range(2):
                for x in range(2):
                    put(8+i,3+4*(center%3)+x,3+4*(center//3)+y,"r" if i==0 else "k")
    buf=io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def effect(name, index, size, life, velocity, gravity, *, spin=0, tint=None):
    x,y=(16*(index%4),16*(index//4)) if isinstance(index,int) else index
    parts={
        "minecraft:emitter_lifetime_once":{"active_time":.05},
        "minecraft:emitter_rate_instant":{"num_particles":1},
        "minecraft:emitter_shape_point":{"direction":[0,1,0]},
        "minecraft:particle_lifetime_expression":{"max_lifetime":life},
        "minecraft:particle_initial_speed":velocity,
        "minecraft:particle_motion_dynamic":{"linear_acceleration":[0,gravity,0]},
        "minecraft:particle_appearance_billboard":{
            "facing_camera_mode":"lookat_xyz","size":[size,size],
            "uv":{"texture_width":64,"texture_height":64,"uv":[x,y],"uv_size":[16,16]}},
    }
    if spin:
        parts["minecraft:particle_initial_spin"]={"rotation_rate":spin}
    if tint:
        parts["minecraft:particle_appearance_tinting"]={"color":tint}
    return {"format_version":"1.10.0","particle_effect":{"description":{
        "identifier":"mzc:voyage_"+name,"basic_render_parameters":{
            "material":"particles_blend" if tint else "particles_alpha","texture":"textures/particle/mzc_voyage"}},
        "components":parts}}


def effects():
    t="variable.particle_age"
    fixed=[0,0,0]
    return {
        "shell": effect("shell",0,.125,"variable.life",["variable.vx","variable.vy","variable.vz"],"variable.ay"),
        "gem": effect("gem",1,.135,"variable.life",fixed,0),
        "boat": effect("boat",2,.18,1.6,[.15,.83,0],-.72),
        "plane": effect("plane",3,.134,1.52,["variable.vx",1.6,"variable.vz"],-1.8,spin=12),
        "bird": effect("bird",4,.12,1.45,["variable.vx",1.28,"variable.vz"],-.63,spin=-13),
        "star": effect("star",5,".052*math.sin(180*"+t+"/.78)",.78,[0,-.04,0],0,
                       tint=["variable.r","variable.g","variable.b",1]),
        "die": effect("die",["math.mod(variable.face,4)*16","32+16*math.floor(variable.face/4)"],.12,
                      1.25,[0,1.65,0],-2.35,spin=288),
    }


def strip(doc):
    doc["minecraft:block"]["components"].pop(ACTION,None)
    return doc


def generate(check=False):
    for key in HINTS:
        path=BP/"blocks"/(key+".json")
        previous=read(path)
        doc=strip(deepcopy(previous))
        block=doc["minecraft:block"]
        assert block["description"]["states"]=={"mzc:turn":[0,1,2,3]}
        block["components"][ACTION]={}
        if check:
            assert previous==doc,key
        else:
            save(path,doc)
    for name,doc in effects().items():
        path=RP/"particles"/("voyage_"+name+".json")
        if check:
            assert read(path)==doc,name
        else:
            save(path,json.dumps(doc,indent=2)+"\n")
    path=RP/"textures/particle/mzc_voyage.png"
    if check:
        with Image.open(path) as a, Image.open(io.BytesIO(atlas())) as b:
            assert a.size==b.size and a.convert("RGBA").tobytes()==b.tobytes()
    else:
        save(path,atlas())
    print(f"Voyage: {len(HINTS)} decorations, {len(effects())} particles")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
