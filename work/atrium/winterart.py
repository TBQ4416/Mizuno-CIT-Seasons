"""Bind the winter ornaments and build their 16-pixel particle animations."""
import argparse
from common import BP, RP, WORK, Image, io, json, read, save

ACTION = "mzc:winter"

HINTS = {
    "snow_block_1": "空手打雪仗 · 小心雪球",
    "snow_block_1a": "空手打雪仗 · 雪球二连发",
    "bamboo_0": "空手摇签 · 抽一支新年签",
    "spruce_sapling_0": "空手轻点 · 从下到上点亮彩灯",
    "spruce_sapling_1": "空手轻点 · 雪景水晶球",
    "spruce_leaves_2": "空手轻点 · 金铃小调",
    "spruce_leaves_2a": "空手轻点 · 红果小调",
    "spruce_leaves_2b": "空手轻点 · 冰晶小调",
    "spruce_leaves_3": "空手解开蝴蝶结 · 礼物开箱",
    "spruce_leaves_3a": "空手轻点 · 松林萤火",
    "snowball_0": "空手轻点 · 唤来一阵飘雪",
    "painting_decor_90": "空手摸一摸 · 圣诞袜里藏着什么",
    "candy_cane": "空手轻点 · 红白糖果双旋",
    "candy_cane_0": "空手轻点 · 薄荷糖喷泉",
    "cookie_2": "空手轻点 · 姜饼人跳舞",
    "cookie_3": "空手轻点 · 姜饼碎屑烟花",
}

# Rows 0 and 1 hold individual sprites. Rows 2 and 3 are eight-frame loops.
COLORS = dict(w="fff9e4", i="c2edf1", b="6da4be", n="344972", k="4a3029",
              r="b93841", p="ff8773", e="df9048", o="a7542c", y="ffd066",
              l="bcdb66", g="419775", d="195958", m="8c465a")
SPRITES = [
    ["   bbbb", "  biiwib", " biwwwiib", " biwwiiib", " biiiiiib", "  bibbbb", "   bbbb"],
    ["    b", "  b i b", "   wiw", " b www b", "iiwwwwwii", " b www b", "   wiw", "  b i b", "    b"],
    ["  i", " iwi", "  i"],
    ["  y", " ywy", "yywyy", " ywy", "  y"],
    ["  r", " rpr", "rpwpr", " rpr", "  r"],
    ["  g", " glg", "glwlg", " glg", "  g"],
    ["   w    w","  rwr  rwr","w  rwrrwr  w","wrwwrrrrwwrw"," wrrrrrrrrw","wrwwrrrrwwrw","w  rwrrwr  w","  rwr  rwr","   w    w"],
    [" ee", "eyoe", " oo"],
    ["   oo oo","  oyoyoyo","   oywyo"," oooooooo","oywwyyyyyo","oyyooyyyyo","oyyooyyyyo","oyyooyyyyo","oyyooyyyyo"," oooooooo","    yy"],
    ["   y","   w  y","  ywy","   w","  krrrk"," krprrrk"," krwwwwk"," kyyyyrk"," krwwwwk","  krrrk","   kk","   rr"],
    ["   m     m","  mwm   mwm","  mpprrrppm","   rrrrrrr","  rrwrrrwrr","  rwwrrrwwr","  rpwwkwwpr","   pwwwwwp","    mpppm"],
    ["   kk  kk","   kgkkgk","   kglggk","  kggllggk"," kggggggggk"," kggwggwggk"," kggggggggk","  kggwwggk","   kkkkkk"],
    ["  mmm mmm", " mpppmpppm"," mpwrrrrrm"," mprrrrrrm","  mrrrrrm","   mrrrm","    mrm","     m"],
    ["    y","   ywy","yyywwwyyy"," ywyywyw","  ywwwy","  yywyy"," yyy yyy"],
    ["  kk   kk", " keyk keyk","  keyyyek","kkkkkkkkkkk","krprryrrprk","kkkkkkkkkkk"," krpryrrrk"," krrryrrrk"," krrryrrrk"," kkkkkkkkk"],
    [" kk     kk","kekk   kkek"," kkekkkekk","   kyyyk","  kyywyyk"," kyyyyyyyk","koyyyyyyyok","kkkkkkkkkkk","    ee"],
]


def atlas():
    sheet = Image.new("RGBA", (256, 128))

    def paint(col, row, lines, x=None, y=None):
        if x is None:
            x = (16-max(map(len, lines)))//2
            y = (16-len(lines))//2
        for v, line in enumerate(lines, y):
            for u, ch in enumerate(line, x):
                if ch != " ":
                    assert 0 <= u < 16 and 0 <= v < 16
                    sheet.putpixel((col*32+8+u, row*32+8+v), bytes_to_rgba[ch])

    bytes_to_rgba = {key: tuple(bytes.fromhex(rgb))+(255,) for key,rgb in COLORS.items()}
    for index, lines in enumerate(SPRITES):
        paint(index%8, index//8, lines)
    for frame in range(8):
        # Falling snow behind a cabin. The windows keep their warm glow.
        paint(frame,2,[
            "     iiiiii", "   iinbnnbnii", "  iwnnnnnnnnnb", " iwinnnnnnnnnnb",
            " iwnnnnnnnnnnnb", "ibnnnnnnnnnnnnnb", "ibnnnnnnnnnnnnnb",
            "ibnnnnnnnnnnnnnb", "ibnnnnnnnnnnnnnb", "ibnnnnnnnnnnnnnb",
            " bwwwwwwwwwwwwb", " biiiwwwwiiiibb", "  bbbbbbbbbbbb", "  koeeeeeeeook",
            "  koyyyyyyyook", " kkkkkkkkkkkkkk"
        ],0,0)
        for start, height in [(5,1),(8,0),(11,2),(3,4),(13,4),(7,5),(10,7),(12,8)]:
            y=2+(height+frame)%8
            if y>3 or 4<=start<=11:
                paint(frame,2,["w" if y%2 else "i"],start,y)
        paint(frame,2,["   w  k","  wiw k"," wiriwk","wirrrwiw"," kyykkk"," koekkk"],6,5)
        paint(frame,2,["  w"," wig","  i"," wggd","  i","wgggdd","  k"],2,5)
        # The gingerbread dancer bends each elbow and kicks alternating feet.
        u = [4,5,5,4,3,2,2,3][frame]
        y = [2,1,0,1,2,1,0,1][frame]
        paint(frame,3,["  oooo"," oeyyyeo"," oeekeko"," oewwweo","  oeeeo",
                       "  grrrg","  eeyeo","  eereo","  eeyeo","  oeeeo"],u,y)
        for side in (0,1):
            lift = (frame+4*side)%8 < 4
            x = u+(6 if side else 0)
            paint(frame,3,["ew","ee","eo"] if lift else ["ee","ee","wo"],x,y+(4 if lift else 6))
            x = u+(4 if side else 2)
            paint(frame,3,["ee","ew","oo"] if lift else ["ee","ee","we","oo"],x,y+10)
    return sheet


def effect(key, uv, life, radius, speed=(0,0,0), gravity=0, spin=0):
    tail = "math.min(1,7*(variable.particle_lifetime-variable.particle_age))"
    size = f"({radius})*{tail}"
    return {"format_version":"1.10.0","particle_effect":{
        "description":{"identifier":"mzc:winter_"+key,"basic_render_parameters":{
            "material":"particles_alpha","texture":"textures/particle/winter_fair"}},
        "components":{
            "minecraft:emitter_lifetime_once":{"active_time":.05},
            "minecraft:emitter_rate_instant":{"num_particles":1},
            "minecraft:emitter_shape_point":{"direction":[0,1,0]},
            "minecraft:particle_lifetime_expression":{"max_lifetime":life},
            "minecraft:particle_initial_speed":list(speed),
            "minecraft:particle_initial_spin":{"rotation_rate":spin},
            "minecraft:particle_motion_dynamic":{"linear_acceleration":[0,gravity,0]},
            "minecraft:particle_appearance_billboard":{"size":[size,size],"facing_camera_mode":"lookat_xyz",
                "uv":{"texture_width":256,"texture_height":128,"uv":uv,"uv_size":[16,16]}}
        }
    }}


def effects():
    col="8+32*variable.col"
    frame="8+32*math.mod(math.floor(variable.particle_age*8),8)"
    return {
        "ball":effect("ball",[8,8],.5,.235,["variable.vx","variable.vy","variable.vz"],-8,240),
        "light":effect("light",[col,8],.69,".19+.04*math.sin(480*variable.particle_age)"),
        "snow":effect("snow",[40,8],1.3,.14,["variable.vx",-.48,"variable.vz"],-.24,95),
        "burst":effect("burst",[col,8],.68,.175,["variable.vx","variable.vy","variable.vz"],-6,305),
        "gift":effect("gift",[col,40],1.4,.31,[0,1.1,0],-1.44),
        "globe":effect("globe",[frame,72],2,.42,[0,.1,0]),
        "dance":effect("dance",[frame,104],2,.41,[0,.02,0]),
    }


def strip(doc):
    doc["minecraft:block"]["components"].pop(ACTION,None)
    return doc


def generate(check=False):
    for key in HINTS:
        path = BP/"blocks"/(key+".json")
        doc = read(path)
        components = doc["minecraft:block"]["components"]
        if check:
            assert components[ACTION] == {}, key
        else:
            components[ACTION] = {}
            save(path,doc)
    for name,doc in effects().items():
        path = RP/"particles"/("winter_"+name+".json")
        if check:
            assert read(path)==doc, name
        else:
            save(path,(json.dumps(doc,indent=2)+"\n").encode())
    path = RP/"textures/particle/winter_fair.png"
    art = atlas()
    if check:
        with Image.open(path) as current:
            assert current.size == art.size and current.convert("RGBA").tobytes()==art.tobytes()
    else:
        buf = io.BytesIO()
        art.save(buf,"PNG")
        save(path,buf.getvalue())
        save(WORK/"winterhints.json",HINTS)
    print(f"Winter fair: {len(HINTS)} decorations, {len(effects())} particles, no new block states")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
