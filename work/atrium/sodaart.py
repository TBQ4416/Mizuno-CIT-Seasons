"""Build Snow Market drink particles, check them and bind their empty-hand hook."""
import argparse
from common import BP, RP, WORK, Image, io, json, read, save

HINTS = {
    "sugar_6": "空手冲咖啡 · 三款奶泡拉花",
    "sugar_7": "空手轻点 · 方糖翻跟斗",
    "milk_bucket_1": "空手轻点 · 奶泡小猫",
    "water_bottle_0": "空手轻点 · 听泉水叮咚",
    "water_bottle_1": "空手轻点 · 紫葡萄圆舞曲",
    "water_bottle_1a": "空手轻点 · 青葡萄小调",
    "water_bottle_1b": "空手轻点 · 琥珀风铃",
    "water_bottle_2": "空手接冰 · 冰块进金框再点 · 潜行退出",
    "water_bottle_3": "空手轻点 · 玻璃杯冒泡",
    "water_bottle_3a": "空手轻点 · 木杯打节拍",
    "water_bottle_4": "空手轻点 · 菠萝跳跳冰",
    "water_bottle_5": "空手轻点 · 双杯合奏",
    "water_bottle_6": "空手轻点 · 青柠苏打",
    "water_bottle_7": "空手轻点 · 鲜橙苏打",
    "water_bottle_7a": "空手轻点 · 蜜桃苏打",
    "water_bottle_7b": "空手轻点 · 蓝莓苏打",
}
# Match amber to cit_water_bottle_7, the porcelain shadows to cit_sugar_6.
COLORS = dict(d="391e0c", m="805035", c="a8754d", t="d7b791", f="f2e3cf",
              w="fff7e3", o="ac581a", a="e09630", y="ffd387", b="3e5965",
              i="75a0b8", s="c0d8d5", g="435623", l="879529", n="c3c776",
              p="993d49", r="d28a7d", h="f4b7a2", v="3f315a", u="746495", j="ad9cce",
              q="eec640", z="fff0a4", k="63544b", e="a69e8f", x="b97c2b")
# Draw the foam from the far edge of the cup towards the handle.
FOAM = [
    ["  ww  ww", " wwwfwwww", "wwwwwwwwww", "fwwwwwwwwf", " fwwwwwwf",
     "  fwwwwf", "   fwwf", "    ff"],
    ["  ww  ww", "  fw  fw", "w        w", "f   ww   f", "   wwww",
     "  wwwwww", " fwwwwwwf", " fwwffwwf"],
    ["    ww", "  w ww w", "  fwwwwf", " w  ww  w", "  ffwwff",
     " w  ww  w", "  ffwwff", "    ww", "    ff"],
]
ORANGE = ["   ooooo", " oayyyyyao", " oyffyffyo", "oyfyafaayyo", "oyayafayayo",
          "oyyyfffyyyo", "oyaayfayayo", "oyayafaaaao", " oyaafaayo", " oayyyyyao","   ooooo"]
GRAPE = ["      dgggg","     dgllg","   vvdlgg","  vjjvvv"," vjuuvjuv","  vvvvuuv",
         " vjuuvvv"," vuuuvuv","  vvvuv","   vjv","    v"]
FRUIT = [
    ORANGE, [x.translate(str.maketrans("oay","gln")) for x in ORANGE],
    ["    gg  gg","    glgglg","     gglg","  ppp gppp"," phhhpphhhp","phfhhhrhhhhp",
     "phhhhhrhhhhrp","phhhhhhrhhhrp"," prhhhhrrhrp","  prrrrrrrp","    prrrp","      p"],
    ["     gg gg","  vv glglg"," vjjv ggg","vjuuuvvv","vuuuvjjjv"," vu vjuuuv","  vvvuuuv","     vvv"],
    ["   g  g","  glgglg"," gglnllgg","   gllg","  oooooo"," oyyaayyao"," oayyayayo"," oyayyayao",
     " oayyayayo"," oyayyayao","  oaaaaao","   ooooo"],
    GRAPE, [x.translate(str.maketrans("vju","gnl")) for x in GRAPE],
    ["   ooo","  oyyyo","  oywyo"," oayyyyo"," oayyyyo","oayyyyyao","ooayayaoo","   ooo"],
]
ICONS = [
    ["   bbbbbb","  bwwsssib"," bwswwwwsib","bwwssssibbb","bsbbbbbiib","bisssssiib","biswsssiib",
     "biwsssiiib","bisssiibb","biiiiiib"," bbbbbb"],
    ["  xxzzzzqqqqxx"," xqqzzqqqqqqqqx","xqz          qqx"]+
    ["xz            qx"]*3+["xq            qx"]*7+["xqq          qqx"," xqqqqqqqqqqqqx","  xxqqqqqqqqxx"],
    ["  eeeee"," ewffffe","ewwwwwwte","effffftee","etffftete"," etfftee","  eeeee"],
    ["   bbbb","  bwsisb"," bw   sib","bw     ib","bs     sb"," is   ib","  bisib","   bib"],
    ["   eee","  ewwfe","  ewffe"," etfffet","twwwtwwwt"," eetttee"],
    ["  ee      ee","  ehe    ehe","  ewwteeeffe"," ettwwwwwwtfe"," ewdwwwwwwdfe",
     "ewwdwwhhwwdwfe","ewhhwwddwwhhfe"," ewwffwwwwwfe","  effffffffte","   eeeeeeee"],
    ["      dd","     dyydd","    dyyyyd","    dxayad","    dad dd","    dad",
     "  dddad"," dyyqad","dyyyaad","daaaad"," dddd"],
    ["   x","   y","  ywy","xywwwyx","  yfy","   x","   x"],
]


def atlas():
    image = Image.new("RGBA", (256, 256))

    def draw(col, row, lines):
        width=max(map(len,lines))
        assert width<=16 and len(lines)<=16
        for y,line in enumerate(lines):
            for x,ch in enumerate(line):
                if ch!=" ":
                    xy=(32*col+8+(16-width)//2+x,32*row+8+(16-len(lines))//2+y)
                    image.putpixel(xy,tuple(bytes.fromhex(COLORS[ch]))+(255,))

    for row,shape in enumerate(FOAM):
        for col in range(8):
            cup=[]
            for y in range(16):
                line=""
                for x in range(16):
                    value=(x-7)**2+(y-7.5)**2
                    lit=x+y<15
                    color=(" " if value>54 else ("e" if lit else "k") if value>44 else
                           ("w" if lit else "t") if value>35 else
                           ("c" if lit else "d") if value>26 else "m")
                    if x>=13 and 5<=y<=10:
                        color="t" if y in (5,10) or x==15 else color
                    sy,sx=y-4,x-3
                    if 0<=sy<min(len(shape), (col*9+7)//7) and 0<=sx<len(shape[sy]):
                        if shape[sy][sx]!=" ":
                            color=shape[sy][sx]
                    line+=color
                cup.append(line)
            draw(col,row,cup)
    for col,shape in enumerate(FRUIT):
        draw(col,3,shape)
    for col,shape in enumerate(ICONS):
        draw(col,4,shape)
    return image


def effect(name,uv,size,life,velocity=(0,0,0),gravity=0,spin=0):
    radius=size if name in ("ice","goal") else f"{size}*math.min(1,6*(variable.particle_lifetime-variable.particle_age))"
    desc={"identifier":"mzc:soda_"+name,"basic_render_parameters":{
        "material":"particles_alpha","texture":"textures/particle/soda_market"}}
    comp={
        "minecraft:emitter_lifetime_once":{"active_time":.05},
        "minecraft:emitter_rate_instant":{"num_particles":1},
        "minecraft:emitter_shape_point":{"direction":[0,1,0]},
        "minecraft:particle_lifetime_expression":{"max_lifetime":life},
        "minecraft:particle_initial_speed":list(velocity),
        "minecraft:particle_initial_spin":{"rotation_rate":spin},
        "minecraft:particle_motion_dynamic":{"linear_acceleration":[0,gravity,0]},
        "minecraft:particle_appearance_billboard":{
            "size":[radius,radius],"facing_camera_mode":"lookat_xyz",
            "uv":{"texture_width":256,"texture_height":256,"uv":uv,"uv_size":[16,16]}
        }
    }
    return {"format_version":"1.10.0","particle_effect":{"description":desc,"components":comp}}


def effects():
    return {
        "latte":effect("latte",["8+32*math.min(7,math.floor(variable.particle_age*10))",
                               "8+32*variable.row"],.32,1.45),
        "fruit":effect("fruit",["8+32*variable.col",104],.23,.95,
                        ["variable.vx",2.65,"variable.vz"],-5.7,"variable.spin"),
        "icon":effect("icon",["8+32*variable.col",136],"variable.radius",.78,
                      ["variable.vx",.87,"variable.vz"],-.5,"variable.spin"),
        "ice":effect("ice",[8,136],.17,.10,["variable.vx",0,"variable.vz"]),
        "goal":effect("goal",[40,136],.20,.5),
    }


def strip(doc):
    doc["minecraft:block"]["components"].pop("mzc:soda",None)
    return doc


def generate(check=False):
    for key in HINTS:
        path=BP/"blocks"/(key+".json")
        doc=read(path)
        block=doc["minecraft:block"]
        assert block["description"]["states"]["mzc:turn"]==[0,1,2,3]
        comp=block["components"]
        if "mzc:glazed" in block["description"]["states"]:
            assert "mzc:glass" in comp
        if check:
            assert comp["mzc:soda"]=={},key
        else:
            comp["mzc:soda"]={}
            save(path,doc)
    image=atlas()
    png=RP/"textures/particle/soda_market.png"
    if check:
        with Image.open(png) as source:
            assert source.size==image.size and source.convert("RGBA").tobytes()==image.tobytes()
    else:
        blob=io.BytesIO()
        image.save(blob,"PNG")
        save(png,blob.getvalue())
        save(WORK/"sodahints.json",HINTS)
    for key,obj in effects().items():
        path=RP/"particles"/("soda_"+key+".json")
        if check:
            assert read(path)==obj,key
        else:
            save(path,json.dumps(obj,indent=2)+"\n")
    print(f"Soda: {len(HINTS)} drinks, {len(effects())} effects")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
