"""Bind the fourteen workbench props and generate their private particle sheet."""
import argparse
from copy import deepcopy
from common import BP, RP, Image, io, json, read, save

ACTION = "mzc:handcraft"
HINTS = {
    **{"crafting_table_"+n+suffix: "空手轻点 · "+text for n,text in [
        ("0","木锤三连敲"), ("1","拉锯飞木屑"), ("5","工具箱到脚下 · 算矩形铺地用料")
    ] for suffix in ("","a")},
    "crafting_table_6": "空手挥笔 · 四叶草",
    "crafting_table_6a": "空手挥笔 · 樱花",
    "crafting_table_7": "空手挥笔 · 红鱼与蓝浪",
    "crafting_table_7a": "空手挥笔 · 星月夜",
    "brick_0": "空手轻点 · 砌一座小屋",
    "nether_brick_0": "空手轻点 · 砌一座下界堡垒",
    "gold_ingot_0": "空手轻点 · 金币喷泉",
    "iron_ingot_0": "空手轻点 · 齿轮咬合",
}

# Each motif is drawn in its own 16px frame. Warm outlines and cream highlights
# keep the art legible above dark wood and next to the birch table.
COLORS = dict(k="4c352a", w="fff5d3", p="994362", f="e18497", h="ffc0bb",
              l="b2c356", g="779333", d="415f20", y="f8c84d", o="cf792f",
              r="c73e36", a="f18052", b="3a5184", u="64b7cc", v="644084",
              t="9979bd", x="422735", n="723c42", m="a3542a", e="db9157",
              s="736755", j="b4ae99", i="efe2c7")
PAINT = [
    [
        "    dd    dd", "   dllgd dgld", "  ddlggddgggdd", " dlgdlggddgggld",
        " dlggdlggggdggd", " dggggdlgddgggd", "  ddgggdygggdd",
        "    dddywddd", "  ddglgdygggdd", " dlgllgdggdgggd", " dlggdggddgdggd",
        " dggdgggddggdgd", "  ddgggd dgddd", "   dggd  ddgd", "    dd     dd",
        "            dd",
    ],
    [
        "     pp  pp", "    phhpphhp", "    phhhhhfp", "    phhhhffp",
        " ppp pfffpfpppp", "phhhpffyffphhhhp", "pfhhhhfyfhhhhffp",
        " pfffywyywyfffp", "phhhffyyyyffhhhp", "pffffwyoywfffffp",
        " ppppffyffppppp", "   phffpffhp", "  phhhfpffhhp", "  phhffpfffhp",
        "   pppp pppp",
    ],
    [
        "             uu", "         u  u  u", "             uu", "     rr   uu",
        "     rarr", " r  rrraaarrr", " rarrrwwwraaar", " rarrwwwwrawkr",
        "  rrrawwwaawwr", " rarrraaaawwr", " rr  rrrrwrr", "        rr    b",
        "   uuu    uubb", "bbu   ubuubb", " bbb   bbb",
    ],
    [
        "      yy", "  t  ywy    y", "    ywyo   ywy", "   ywyo     y",
        "  ywyyo", "  yyyyyo       t", "  yyyyyo  y", "  oyyyyyo   oo",
        "   oyyyyyoooyo", "    oyyyyyyyo", "  tt  ooooo   t",
        " tvvt    ttt tvt", "tvvvvttttvvvtvvt", " vvvvvvvvvvvvvv", "    vvvvvvvv",
    ],
]
HOUSES = [
    [
        "       kk  kk", "      krrkmek", "     krarkmek", "    krarrkrk",
        "   krarrmrrrk", "  krarrmemrrrk", " krarrmeiemrrrk", "krrrrmiiyiemrrrk",
        " kkkkiieeeiikkk", "   kieiiiiiik", "   kywikmkiwyk", "   koyikmkiyok",
        "   kiiekokiik", "   kmmmkokmmmk", "  ggggkkkkgggg", " kkkkkkkkkkkkkk",
    ],
    [
        " x x x    x x x", " xnxnx    xnxnx", " xxxxx    xxxxx", " xnxnx    xnxnx",
        " xxoxx    xxoxx", " xxyxx    xxyxx", " xnxxnxxxxnxxnx", " xxxxxxxxxxxxxx",
        " xnxxnxnnxnxxnx", " xxoxxxxxxxxxox", " xxyxxx  xxxyxx", " xnxnx    xnxnx",
        " xxoxx    xxoxx", " xnyxx    xxyxx", " xxxxx    xxxxx", "xxxxxxxxxxxxxxxx",
    ],
]
TOOLS = [
    ["     kk","    kiik","   kjiijk","   kkjjjjk","     ksjkk","    kekk  k",
     "   kek  kk","  kek"," kmk","  k"],
    ["      kkk","     kmmmk","    kmk kmk","    kjmkmk","   kijjmk","  kijjjk",
     " kijjk","kijjk"," kjk","  k"],
    ["     kk","    kjk  k","    kjkkjk","    kjjjsk","   kjjssk","  kjjkk",
     " kjjk","kjjk","ksk"," k"],
    ["     sss","  ss sjjs ss"," sjjssjjssjjs"," sjjjjiijjjjs","  sjjsjjjsjs",
     "ssjjs    sjjss","sijjs    sjjjs","sijjs    sjjjs","ssjjs    sjjss",
     "  sjjsjjjsjs"," sjjjjjjjjjjs"," sjjssjjssjjs","  ss sjjs ss","     sss"],
    ["   w","   w","  wyw","wwyyyww","  wyw","   w","   w"],
    ["  eee"," eemm","mm"],
    ["  iii"," iiee","ee"],
]


def atlas():
    # Leave transparent gutters around every frame, including the two towers.
    sheet=Image.new("RGBA",(256,256))
    def tile(col,row,lines,reveal=16):
        width=max(map(len,lines))
        assert width<=16 and len(lines)<=16, (col,row,width)
        for y,line in enumerate(lines):
            v=y+(16-len(lines))//2
            if v<16-reveal:
                continue
            for x,ch in enumerate(line):
                if ch!=" ":
                    sheet.putpixel((32*col+8+x+(16-width)//2,32*row+8+v),
                                   tuple(bytes.fromhex(COLORS[ch]))+(255,))
    for row,lines in enumerate(PAINT+HOUSES):
        for col in range(8):
            tile(col,row,lines,2*(col+1))
    for col,width in enumerate([10,8,5,2,5,8,10,10]):
        # Turning gold disc, with its glint travelling across the face.
        rows=[]
        for i in range(12):
            n=max(2,width-(4 if i in (0,11) else 2 if i in (1,10) else 0))
            rows.append(" "*((width-n)//2)+"o"+"".join(
                "w" if j==(col+i//3)%width else "y" for j in range(1,n-1))+"o")
        tile(col,6,rows)
    for col,lines in enumerate(TOOLS):
        tile(col,7,lines)
    return sheet


def effect(name,uv,life,radius,velocity=(0,0,0),gravity=0,spin=0):
    edge="math.min(1,6*(variable.particle_lifetime-variable.particle_age))"
    size=f"({radius})*{edge}"
    parts={
        "minecraft:emitter_lifetime_once":{"active_time":.05},
        "minecraft:emitter_rate_instant":{"num_particles":1},
        "minecraft:emitter_shape_point":{"direction":[0,1,0]},
        "minecraft:particle_lifetime_expression":{"max_lifetime":life},
        "minecraft:particle_initial_speed":list(velocity),
        "minecraft:particle_initial_spin":{"rotation":"variable.tilt" if name=="gear" else 0,"rotation_rate":spin},
        "minecraft:particle_motion_dynamic":{"linear_acceleration":[0,gravity,0]},
        "minecraft:particle_appearance_billboard":{
            "size":[size,size],"facing_camera_mode":"lookat_xyz",
            "uv":{"texture_width":256,"texture_height":256,"uv":uv,"uv_size":[16,16]}
        }
    }
    desc={"identifier":"mzc:craft_"+name,"basic_render_parameters":{
        "material":"particles_alpha","texture":"textures/particle/mzc_craft"}}
    return {"format_version":"1.10.0","particle_effect":{"description":desc,"components":parts}}


def effects():
    return {
        "picture":effect("picture",["8+32*math.min(7,math.floor(variable.particle_age*10))","8+32*variable.row"],
                         1.5,.44),
        "coin":effect("coin",["8+32*math.mod(math.floor(variable.particle_age*19),8)",200],
                      .75,.13,["variable.vx",3.3,"variable.vz"],-9),
        "tool":effect("tool",["8+32*variable.col",232],.68,.2,[0,3.4,0],-10,"variable.spin"),
        "gear":effect("gear",[104,232],1.25,"variable.radius",[0,.08,0],0,"variable.spin"),
        "chip":effect("chip",["8+32*variable.col",232],.45,.11,
                      ["variable.vx","1.0+variable.particle_random_1","variable.vz"],-8,"variable.spin"),
        "glint":effect("glint",[136,232],.4,.125,[0,.32,0]),
    }


def strip(doc):
    doc["minecraft:block"]["components"].pop(ACTION,None)
    return doc


def generate(check=False):
    for key in HINTS:
        path=BP/"blocks"/(key+".json")
        original=read(path)
        doc=strip(deepcopy(original))
        block=doc["minecraft:block"]
        assert block["description"]["states"]=={"mzc:turn":[0,1,2,3]},key
        block["components"][ACTION]={}
        if check:
            assert doc==original,key
        else:
            save(path,doc)
    sheet=atlas()
    png=RP/"textures/particle/mzc_craft.png"
    if check:
        with Image.open(png) as current:
            assert current.size==sheet.size and current.convert("RGBA").tobytes()==sheet.tobytes()
    else:
        blob=io.BytesIO()
        sheet.save(blob,"PNG")
        save(png,blob.getvalue())
    for name,data in effects().items():
        path=RP/"particles"/("craft_"+name+".json")
        if check:
            assert read(path)==data,name
        else:
            save(path,json.dumps(data,indent=2)+"\n")
    print(f"Handcraft: {len(HINTS)} props, {len(effects())} particles, no new block states")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
