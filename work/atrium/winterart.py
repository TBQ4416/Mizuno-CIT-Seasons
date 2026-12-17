"""Build 16-pixel winter ornaments and a little snowy scene inside glass."""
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

# Colours from Mizuno's cookie_2 icing / crust, spruce planks, winter
# sapling, snow, diamond and the gold of a lamp shining through a window.
COLORS = dict(w="f4efe8", i="b7d0d2", b="6b90ab", n="384f61", k="342519",
              r="ad382c", p="e98b67", e="cc833b", o="844620", y="f5c567",
              l="9dad58", g="3c8072", d="1d3839", m="742626",
              c="a05f31", t="563e2a", f="fff0a4", s="decec2", a="e6e8ea",
              h="946334", v="326967", u="6a9e98")
SPRITES = [
    ["   bbbb", "  biiwib", " biwwwiib", " biwwiiib", " biiiiiib", "  bibbbb", "   bbbb"],
    ["    b", "  b i b", "   wiw", " b www b", "iiwwwwwii", " b www b", "   wiw", "  b i b", "    b"],
    ["  i", " iwi", "  i"],
    ["  y", " ywy", "yywyy", " ywy", "  y"],
    ["  r", " rpr", "rpwpr", " rpr", "  r"],
    ["  g", " glg", "glwlg", " glg", "  g"],
    ["   w    w","  rwr  rwr","w  rwrrwr  w","wrwwrrrrwwrw"," wrrrrrrrrw","wrwwrrrrwwrw","w  rwrrwr  w","  rwr  rwr","   w    w"],
    [" ce", "oyec", " tc"],
    ["   oo oo","  oyoyoyo","   oywyo"," oooooooo","oywwyyyyyo","oyyooyyyyo","oyyooyyyyo","oyyooyyyyo","oyyooyyyyo"," oooooooo","    yy"],
    ["   y","   w  y","  ywy","   w","  krrrk"," krprrrk"," krwwwwk"," kyyyyrk"," krwwwwk","  krrrk","   kk","   rr"],
    ["   m     m","  mwm   mwm","  mpprrrppm","   rrrrrrr","  rrwrrrwrr","  rwwrrrwwr","  rpwwkwwpr","   pwwwwwp","    mpppm"],
    ["   kk  kk","   kgkkgk","   kglggk","  kggllggk"," kggggggggk"," kggwggwggk"," kggggggggk","  kggwwggk","   kkkkkk"],
    ["  mmm mmm", " mpppmpppm"," mpwrrrrrm"," mprrrrrrm","  mrrrrrm","   mrrrm","    mrm","     m"],
    ["    y","   ywy","yyywwwyyy"," ywyywyw","  ywwwy","  yywyy"," yyy yyy"],
    ["  kk   kk", " keyk keyk","  keyyyek","kkkkkkkkkkk","krprryrrprk","kkkkkkkkkkk"," krpryrrrk"," krrryrrrk"," krrryrrrk"," kkkkkkkkk"],
    [" kk     kk","kekk   kkek"," kkekkkekk","   kyyyk","  kyywyyk"," kyyyyyyyk","koyyyyyyyok","kkkkkkkkkkk","    ee"],
]


def globe(frame):
    # One glass shell around an opaque diorama. A 24px viewport leaves
    # four pixels of transparent gutter inside the original 32px cell.
    image=Image.new("RGBA",(24,24))
    def dot(x,y,tone,alpha=255):
        image.putpixel((x,y),(*bytes.fromhex(COLORS[tone]),alpha))

    def stamp(x,y,rows):
        for j,row in enumerate(rows):
            for i,ch in enumerate(row):
                if ch!=" ":
                    dot(x+i,y+j,ch)

    for y in range(20):
        for x in range(24):
            r=(x-11.5)**2+(y-10.5)**2
            if r>119:
                continue
            if r>100:
                dot(x,y,"i" if x+y<17 else "b")
            elif r>78:
                dot(x,y,"u" if x<12 else "i",177)
            else:
                dot(x,y,"n" if y<9 else "v",177 if y<9 else 146)
    # Eight snowflakes fall behind the roof, some swaying to the side.
    for i,(x,phase) in enumerate([(4,6),(6,2),(9,7),(11,0),(15,3),(18,1),(19,7),(12,5)]):
        y=3+(frame+phase)%8
        x+=int((frame+i)%8 in (2,3,4))
        if (x-11.5)**2+(y-10.5)**2<79:
            dot(x,y,"a" if i%3 else "i")

    stamp(3,15,["  aawwwwwaaiiaaa"," awwwaaiiiiaawwwa",
                "  iaaaaaawwwaaai","   biiiaaaaaiib","    bbbiiibbbb"])
    # Chimney, staggered snow on roof tiles, gabled spruce cabin.
    stamp(8,6,["        ht","     w  ht","    waw ht","   waiiaat",
               "  waormbiia"," waremrrmaba","  tomyymoht",
               "  thckcchht","  tfytftkot","  tyetytkot","  ttttttttt"])
    stamp(4,7,["   a","  wid","  vgd"," wiaag","  gvdd",
               " wiivgg","   vgd","wiiaagvd"," gvvgdd","   t"])
    stamp(2,2,["       iii","    wa","   aw","  wa","  w"," w"," w"])
    stamp(18,11,["  w","  i"," a"," i"])
    # Honey coloured inlay follows the edge of the carved wooden plinth.
    stamp(2,19,["   kttttttttttttk","  kthhhhheehhhhttk",
                " kchheeehyyehhhcctk"," kttthhttttttthhttk","kkkkkkkkkkkkkkkkkkkk"])
    return image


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
        sheet.paste(globe(frame),(frame*32+4,68))
        # Biscuit edges, chocolate eyes, icing cuffs and a red neck bow.
        # The two feet take turns pointing outward on the beat.
        u = [3,4,4,3,2,1,1,2][frame]
        y = [2,1,0,1,2,1,0,1][frame]
        paint(frame,3,["    toot","   oyyyeo","  oeyyeeet","  oekecket",
                       "  occwwcct","   toeeot","   romrro","   eeyec",
                       "   cewect","   oeyect","   oooooo"],u,y)
        for side in (0,1):
            lift = (frame+4*side)%8 < 4
            sleeve=[" oc"," wo"," occe","  tc"] if lift else ["   e","  ec"," wo"," ot"]
            toe=[" ee"," wo","too"] if lift else ["ec","ww","eo","ot"]
            if side:
                sleeve=[line.ljust(4)[::-1] for line in sleeve]
                toe=[line.ljust(3)[::-1] for line in toe]
            paint(frame,3,sleeve,u+(8 if side else 0),y+(5 if lift else 7))
            paint(frame,3,toe,u+(6 if side else 3),y+10)
    return sheet


def effect(key, uv, life, radius, speed=(0,0,0), gravity=0, spin=0):
    tail = "math.min(1,7*(variable.particle_lifetime-variable.particle_age))"
    size = f"({radius})*{tail}"
    return {"format_version":"1.10.0","particle_effect":{
        "description":{"identifier":"mzc:winter_"+key,"basic_render_parameters":{
            "material":"particles_blend" if key=="globe" else "particles_alpha","texture":"textures/particle/winter_fair"}},
        "components":{
            "minecraft:emitter_lifetime_once":{"active_time":.05},
            "minecraft:emitter_rate_instant":{"num_particles":1},
            "minecraft:emitter_shape_point":{"direction":[0,1,0]},
            "minecraft:particle_lifetime_expression":{"max_lifetime":life},
            "minecraft:particle_initial_speed":list(speed),
            "minecraft:particle_initial_spin":{"rotation_rate":spin},
            "minecraft:particle_motion_dynamic":{"linear_acceleration":[0,gravity,0]},
            "minecraft:particle_appearance_billboard":{"size":[size,size],"facing_camera_mode":"lookat_xyz",
                "uv":{"texture_width":256,"texture_height":128,"uv":uv,"uv_size":[24,24] if key=="globe" else [16,16]}}
        }
    }}


def effects():
    col="8+32*variable.col"
    frame="32*math.mod(math.floor(variable.particle_age*8),8)"
    return {
        "ball":effect("ball",[8,8],.5,.235,["variable.vx","variable.vy","variable.vz"],-8,240),
        "light":effect("light",[col,8],.69,".19+.04*math.sin(480*variable.particle_age)"),
        "snow":effect("snow",[40,8],1.3,.14,["variable.vx",-.48,"variable.vz"],-.24,95),
        "burst":effect("burst",[col,8],.68,.175,["variable.vx","variable.vy","variable.vz"],-6,305),
        "gift":effect("gift",[col,40],1.4,.31,[0,1.1,0],-1.44),
        "globe":effect("globe",["4+"+frame,68],2,.42,[0,.1,0]),
        "dance":effect("dance",["8+"+frame,104],2,.41,[0,.02,0]),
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
