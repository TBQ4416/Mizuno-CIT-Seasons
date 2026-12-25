"""Attach the travelling tools without consuming block permutations."""
import argparse
from copy import deepcopy
from common import BP, RP, Image, ImageDraw, io, json, math, read, save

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

# Pick up the dark metal, brass and linen of cit_compass_0, cit_lifebuoy
# and cit_book_11. Cool blue-green notes follow the tray in cit_barrel_0d.
PALETTE = dict(k="292520", c="465854", s="91b6ad", w="f7edd0", y="eec640",
               d="9e6920", r="c43d32", n="35403e", b="5b6f6a", a="b29a72",
               o="77622d", g="a9914b", h="fff0a4")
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
    # Compass pin. Two shaded steps, inset screw and off-centre highlight.
    for y,row in enumerate(("   kkkk   ","  kghhgk  "," kghhhggk "," kygkkggk ",
                            " kggkwogk "," kggoowok "," kgoooook "," kgoooook ",
                            "  kooook  ","   kkkk   ")):
        for x,c in enumerate(row):
            if c!=" ":
                dot(14,3+x,3+y,c)
    # A brushed metal grain on the needle and the ripples. Light is baked
    # in greyscale so a single sprite can be stained with the script tints.
    for y,row in enumerate(((174,215,215,174),(224,255,246,212),(193,224,212,170),(142,172,165,137))):
        for x,value in enumerate(row):
            image.putpixel((54+x,54+y),(value,)*3+(255,))
    return image


# Preserve the three original constellations in their original order.
CHARTS = [
    [(-7,4),(-4,3),(-2,1),(1,0),(5,1),(4,-3),(1,-3)],
    [(-7,3),(-4,-2),(0,1),(3,-3),(7,3)],
    [(-5,5),(4,4),(2,1),(0,0),(-2,-1),(-4,-5),(5,-4)],
]


def chart_sheet():
    # One camera-facing quad for parchment, stars and ink. The drawing
    # remains registered even when the visitor circles the scroll.
    sheet=Image.new("RGBA",(256,256))
    ink,shadow,rim,shine="#534c35","#917d5b","#c3aa7f","#ebdbb7"
    paper=Image.new("RGBA",(64,48))
    d=ImageDraw.Draw(paper)
    d.rectangle((4,3,59,44),ink)
    d.rectangle((5,4,58,43),shadow)
    # Colour clusters follow the mottled paper of the source scroll.
    tones=["#d0be9d","#d2c1a1","#cdbc9b","#d4c6a5","#d2c2a0"]
    for y in range(5,43):
        for x in range(6,58):
            grain=(x//3*11+y//2*7+(x+y)//4+x//7)%5
            d.point((x,y),tones[grain])
    for x in (3,57):
        d.rectangle((x+1,2,x+2,45),ink)
        d.rectangle((x,3,x+3,44),shadow)
        d.rectangle((x-1,4,x+4,43),ink)
        d.rectangle((x,4,x+3,43),rim)
        d.line((x+1,4,x+1,43),shine)
        d.line((x+3,4,x+3,43),shadow)
        for y in (5,41):
            d.rectangle((x,y,x+3,y+1),"#77622d")
            d.line((x+1,y,x+2,y),"#efc844")
    for y in (7,40):
        for x in range(10,55,4):
            d.line((x,y,x+1,y),shadow)
    d.ellipse((50,36,56,42),"#a01b11",ink)
    d.rectangle((52,37,54,39),"#cd451c")
    d.point((53,38),"#fff0a4")
    # Faded registration lines and a compass rose.
    for u in range(12,55,5):
        for v in range(11,38,5):
            d.point((u,v),"#b29a72")
    d.line((10,35,18,35),shadow)
    d.line((14,30,14,38),shadow)
    d.polygon(((14,30),(12,35),(16,35)),"#a01b11")
    frame=0
    for chart,points in enumerate(CHARTS):
        tile=paper.copy()
        pen=ImageDraw.Draw(tile)
        stars=[(32+3*x,24-3*y) for x,y in points]
        paths=([(0,1),(1,2),(2,3),(3,4),(4,5),(2,6)] if chart==2
               else [(j,j+1) for j in range(len(points)-1)])
        for i in range(len(stars)):
            if i:
                # Orion branches from either end of the belt. Complete the
                # bowl of the Dipper without drawing a line to its handle.
                a,b=paths[i-1]
                pen.line((stars[a],stars[b]),"#77622d")
                if chart==0 and i==len(stars)-1:
                    pen.line((stars[3],stars[6]),"#77622d")
            for u,v in stars[:i+1]:
                pen.line((u-2,v,u+2,v),ink)
                pen.line((u,v-2,u,v+2),ink)
                pen.rectangle((u-1,v-1,u+1,v+1),"#2d5f5d")
                pen.point((u,v),"#fff0a4")
            # Keep neighbouring frames away from the top and bottom finials.
            x0,y0,x1,y1=tile.getbbox()
            assert min(x0,y0,64-x1,48-y1)>=2
            sheet.paste(tile,(64*(frame%4),48*(frame//4)))
            frame+=1
    assert frame==19
    return sheet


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
                  "uv_size":[4,4] if uv==[54,54] else [16,16]},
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
    chart=particle("chart",[],.5,.106,[0,0,0],[0,0,0])
    effect=chart["particle_effect"]
    effect["description"]["basic_render_parameters"]["texture"]="textures/particle/mzc_chart"
    panel=effect["components"]["minecraft:particle_appearance_billboard"]
    panel["size"]=[2/3,.5]
    panel["uv"]={"texture_width":256,"texture_height":256,
                 "uv":["variable.u","variable.v"],"uv_size":[64,48]}
    return {
        "chart":chart,
        "hub":particle("hub",[32,48],.087,.96,[0,.035,0],[0,0,0],[1,1,1,fade]),
        "symbol":particle("symbol",["variable.u","variable.v"],.176,1.35,[0,.52,0],[0,-.54,0],[1,1,1,fade]),
        "bead":particle("bead",[54,54],"variable.radius",.96,[0,.035,0],[0,0,0],
                        ["variable.red","variable.green","variable.blue",fade]),
        "star":particle("star",[16,48],".063+.012*math.sin(720*variable.particle_age)",1.08,
                        [0,.035,0],[0,0,0],[1,1,1,fade]),
        "splash":particle("splash",[54,54],.026,.44,
                          [".85*math.cos"+angle,"1.6+variable.particle_random_2",".85*math.sin"+angle],
                          [0,-9.6,0],[.65,.81,.79,fade],count=8),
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
        expected = {"mzc:turn":[0,1,2,3]}
        if key in ("painting_decor_16", "painting_decor_16a"):
            expected["mzc:surface"] = list(range(6))
        assert b["description"]["states"] == expected, key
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
    for name,art in (("route",atlas()),("chart",chart_sheet())):
        save_atlas(RP/f"textures/particle/mzc_{name}.png",art,check)
    print(f"Wayfinder: {len(HINTS)} decorations, {len(effects())} particles, no new block states")


def save_atlas(path,art,check):
    if check:
        with Image.open(path) as current:
            assert current.size == art.size and current.convert("RGBA").tobytes()==art.tobytes()
    else:
        buf = io.BytesIO()
        art.save(buf,"PNG")
        save(path,buf.getvalue())


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
