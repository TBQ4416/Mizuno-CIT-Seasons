"""Attach the travelling tools without consuming block permutations."""
import argparse
from copy import deepcopy
from common import BP, RP, Image, io, json, math, read, save

ACTION = "mzc:wayfinder"
HINTS = {
    "cartography_table_0": "空手点亮北针 · 查看当前朝向",
    "cartography_table_0a": "空手查主世界出生点方位与距离",
    "leather_1": "空手记脚下坐标 · 再点测距 · 潜行清除",
    "painting_decor_16": "空手轻点 · 水花与涟漪",
    "painting_decor_16a": "空手轻点 · 小鱼跃圈",
    "shield_0": "空手轻点 · 盾面弹出一簇星火",
    "book_7": "空手查看脚下坐标与区块",
    "book_8": "空手换算主世界与下界坐标",
    "book_9": "空手启动或停止秒表 · 潜行归零",
    "book_11": "空手查看月相 · 距离满月还有几天",
    "book_12": "空手查看游戏时间 · 日月走过天际",
    "book_13": "空手点亮星图 · 三张轮换",
}

# A separate atlas for the moon phases, plus six small traveller's symbols.
PALETTE = dict(k="493732", c="48818b", s="95e0df", w="fff7d6", y="ffd268",
               d="bd643c", r="d94a39", n="444258", b="69647b", a="ddaf68")
ICONS = [
    ["    kk", "   kyykkkkk", "   kykrrrrrkk", "   kkyyrrdddk", "   kkrrrkdkk",
     "   kkyykk", "   kkkk", "   ka", "   ka", "   ka", "   ka", "   ka", "  kkkk", " kkkkkk"],
    ["      kk", "    kkrrkk", "  kksssssskk", " kcswwwwwwsck", " kswkkkkkkwsk",
     "kswkk    kkwsk", "kswk      kwsk", "kswk      kwsk", "kswkk    kkwsk",
     " kswkkkkkkwsk", " kcsswwwwssck", "  kkcccccckk", "    kkkkkk"],
    ["    kkkkk", "   krrryrk", "  kkssskkkk  kk", " kcsswwsscckkyk", "kcwkkwsscssyyrk",
     "kswkkwsccsyrrdk", "kcsssssccykkkrk", " ksyyyrrrk   kk", "  kkkddkk", "     kk"],
    ["    kkkkkkkk", "   kayyyyyyak", "   kkkkkkkkkk", "    kswwwwsk", "    ksyyyysk",
     "     ksyysk", "      kssk", "       kk", "      kssk", "     kswysk", "    kswyyysk",
     "    kyyyyyyk", "   kkkkkkkkkk", "   kayyyyyyak", "    kkkkkkkk"],
    ["       y", "       w", "  y   ywy   y", "   y ywwwy y", "    ywwwwwy", "   ywwwwwwwy",
     "  ywwwwwwwwwy", "ywwwwwwwwwwwwwy", "  ywwwwwwwwwy", "   ywwwwwwwy", "    ywwwwwy",
     "   y ywwwy y", "  y   ywy   y", "       w", "       y"],
    ["       w", "       w", "      ywy", "     ywwwy", "   yywwwwwyy", "ywwwwwwwwwwwwwy",
     "   yywwwwwyy", "     ywwwy", "      ywy", "       w", "       w"],
]


def atlas():
    image = Image.new("RGBA", (64,64))
    def dot(tile, x, y, color):
        image.putpixel((tile%4*16+x, tile//4*16+y), tuple(bytes.fromhex(PALETTE[color]))+(255,))
    for phase in range(8):
        # The rounded terminator follows the illuminated fraction of the disk.
        edge = -math.cos(phase*math.pi/4)
        for y in range(16):
            for x in range(16):
                dx,dy = x-7.5,y-7.5
                r = dx*dx+dy*dy
                if r>50:
                    continue
                lit = dx*(1 if phase>=4 else -1) >= edge*math.sqrt(50-dy*dy)
                crater = (x-5)**2+(y-9)**2 <= 3 or (x-10)**2+(y-5)**2 <= 2
                dot(phase,x,y,("a" if lit else "b") if r>37 or crater else ("w" if lit else "n"))
    for tile,rows in enumerate(ICONS,8):
        width = max(map(len,rows))
        assert width<=16 and len(rows)<=16
        for y,row in enumerate(rows):
            for x,c in enumerate(row):
                if c!=" ":
                    dot(tile,x+(16-width)//2,y+(16-len(rows))//2,c)
    dot(15,8,8,"w")
    return image


def particle(name,uv,size,life,velocity,gravity,tint=None,count=1,spin=None):
    components = {
        "minecraft:emitter_lifetime_once":{"active_time":.05},
        "minecraft:emitter_rate_instant":{"num_particles":count},
        "minecraft:emitter_shape_point":{"direction":[0,1,0]},
        "minecraft:particle_lifetime_expression":{"max_lifetime":life},
        "minecraft:particle_initial_speed":velocity,
        "minecraft:particle_motion_dynamic":{"linear_acceleration":gravity},
        "minecraft:particle_appearance_billboard":{
            "facing_camera_mode":"lookat_xyz","size":[size,size],
            "uv":{"texture_width":64,"texture_height":64,"uv":uv,
                  "uv_size":[1,1] if uv==[56,56] else [16,16]},
        },
    }
    if tint:
        components["minecraft:particle_appearance_tinting"] = {"color":tint}
    if spin:
        components["minecraft:particle_initial_spin"] = {"rotation":spin[0],"rotation_rate":spin[1]}
    return {"format_version":"1.10.0","particle_effect":{
        "description":{"identifier":"mzc:route_"+name,"basic_render_parameters":{
            "material":"particles_blend" if tint else "particles_alpha","texture":"textures/particle/mzc_route"}},
        "components":components}}


def effects():
    angle = "(360*variable.particle_random_1)"
    fade = "math.min(1,5*(variable.particle_lifetime-variable.particle_age))"
    return {
        "symbol":particle("symbol",["variable.u","variable.v"],.176,1.35,[0,.52,0],[0,-.54,0],[1,1,1,fade]),
        "bead":particle("bead",[56,56],"variable.radius",.96,[0,.035,0],[0,0,0],
                        ["variable.red","variable.green","variable.blue",fade]),
        "star":particle("star",[16,48],".063+.012*math.sin(720*variable.particle_age)",1.08,
                        [0,.035,0],[0,0,0],[1,1,1,fade]),
        "splash":particle("splash",[56,56],.026,.44,
                          [".85*math.cos"+angle,"1.6+variable.particle_random_2",".85*math.sin"+angle],
                          [0,-9.6,0],[.49,.92,1,fade],count=8),
        # 16 ticks airborne, ends at the height of the ring.
        "fish":particle("fish",[32,32],.166,.8,[0,3.7,0],[0,-9.25,0],spin=(-70,175)),
    }


def strip(doc):
    doc["minecraft:block"]["components"].pop(ACTION,None)
    return doc


def generate(check=False):
    for key in HINTS:
        path = BP/"blocks"/(key+".json")
        original = read(path)
        doc = strip(deepcopy(original))
        b = doc["minecraft:block"]
        assert b["description"]["states"]=={"mzc:turn":[0,1,2,3]},key
        b["components"][ACTION] = {}
        if check:
            assert doc==original,key
        else:
            save(path,doc)
    for name,doc in effects().items():
        path = RP/"particles"/("route_"+name+".json")
        if check:
            assert read(path)==doc,name
        else:
            save(path,(json.dumps(doc,indent=2)+"\n").encode())
    path = RP/"textures/particle/mzc_route.png"
    art = atlas()
    if check:
        with Image.open(path) as current:
            assert current.size == art.size and current.convert("RGBA").tobytes()==art.tobytes()
    else:
        buf = io.BytesIO()
        art.save(buf,"PNG")
        save(path,buf.getvalue())
    print(f"Wayfinder: {len(HINTS)} decorations, {len(effects())} particles, no new block states")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
