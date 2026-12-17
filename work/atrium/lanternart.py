"""Build the night market's pixel theatre, fireworks and twelve interaction hooks."""
import argparse
from common import BP, RP, Image, ImageDraw, io, json, read, save

ACTION = "mzc:lantern"
HINTS = {
    "glowstone_dust_0": "空手放飞萤火虫", "redstone_0": "空手点亮心跳",
    "gunpowder_0": "空手放烟花 · 连点三次看压轴花火", "blaze_powder_0": "空手唤出火鸟",
    "nether_wart_0": "空手放飞小蝙蝠", "nether_wart_1": "空手研磨 · 蘑菇冒头",
    "totem_of_undying_0": "空手查看当前生命值", "cauldron_0": "空手煮一锅极光",
    "painting_decor_20": "空手放映 · 落日缆车", "painting_decor_20a": "空手放映 · 月夜列车",
    "pumpkin_0": "空手轻点 · 南瓜夜游", "pumpkin_1": "空手轻点 · 小幽灵捉迷藏",
}
# Oxidized copper, spruce and amber. Keep hot highlights for the sparks.
C = dict(k="31282a", d="58413c", n="304049", b="587683", i="a2c2ca", w="ffe8b0",
         y="eec640", o="e09630", a="ac5824", r="823429", p="bf5442", h="e99775",
         v="917986", t="97c7ab", g="446552", l="c4cf71", f="fff7dd", m="896447")
C = {k: "#" + s for k,s in C.items()}


def sprite(im,x,y,lines):
    for j,line in enumerate(lines):
        for i,c in enumerate(line):
            if c != " " and 0 <= x+i < im.width and 0 <= y+j < im.height:
                im.putpixel((x+i,y+j),tuple(bytes.fromhex(C[c][1:]))+(255,))


def actor(kind,step):
    im=Image.new("RGBA",(16,16))
    draw=ImageDraw.Draw(im)
    wing=[0,1,2,3,4,3,2,1][step]
    if kind==0:
        sprite(im,1,2,["  rrr    rrr"," rhhhp  rpppr","rhwwhppppppppr","rhwhpppppppppr",
                       "rhpppppppppppr","rppppppppppprr"," rppppppppprr","  rppppppprr",
                       "   rppppprr","    rppprr","     rprr","      rr"])
        side=[10,12,14,16,14,12,12,10][step]
        buf=im.resize((side,side),Image.Resampling.NEAREST)
        im=Image.new("RGBA",(16,16))
        im.paste(buf,((16-side)//2,)*2)
    elif kind in (1,2):
        for dx in range(6):
            y=7-round((5-wing*2)*dx/5)
            for x in (dx,15-dx):
                draw.line((x,y,x,y+1+dx%3),C["a" if kind==1 else "k"])
                draw.point((x,y),C["y" if kind==1 else "v"])
                if dx>0:
                    draw.point((x,y+1),C["o" if kind==1 else "d"])
        if kind==1:
            sprite(im,5,3,["    y","  yooy"," yoykooy"," owwy","oywyyo"," ywyyo",
                           "  yyo"," ooyo"," oo y"," y  o"," o"])
        else:
            sprite(im,5,4,["k    k","kk  kk","kvvvvk","kykkyk"," kddk","  kk"])
    elif kind==3:
        sprite(im,2,1,["    rrrr","  rrhhpprr"," rhwwppwwpr"," rpwwppwwpr","rppppwwppppr",
                       "rwwppppppwwr","rrrrrrrrrrrr","  mwwwwwwm","   wkkkkw" if step==6 else "   wkkwkw",
                       "   wwwwym","  mwwwyym","  mmmmmmm"])
    elif kind==4:
        for x in range(16):
            y=[1,1,2,3,4,4,3,2][(x+step)%8]+x//4
            for i,color in enumerate("lvbtlg"):
                draw.point((x,y+i),C[color])
        sprite(im,1+step,1,[" f","fwf"," f"])
    elif kind==5:
        sprite(im,1,3+wing//2,[" ww        ww","wiiw      wiiw","  wwwkkkkwww","    kdkddk","     kyyk",
                                "     kffk","      yy"])
        if wing>1:
            sprite(im,6,10,[" yy","yffy"," yy"])
    elif kind==6:
        sprite(im,2,1,["    iiii","  iiwwwwii"," iwwfffffwi"," iwwfffffwi"," iwnnffnnwi"," iwnnffnnwi",
                       " iwphwwhpwi","iwwwwwwwwwwi","iwwwwwiiwwwi","iwiiwwi iwwi","ii iwwi  iii","    ii"])
    else:
        sprite(im,1,1,["      ggl","    gglg","   aaaaaaa"," aoooyyoooaa","aooyoyooyoooa","aokkoooookkoa",
                       "aokkoyoyokkoa","aoyookkoyoooa","aookkkkkkoooa",
                       " aoaooooaooa","  aaaaaaaaa"])
    if kind in (6,7) and step in (3,4):
        draw.rectangle((4,5,10,6),fill=C["w" if kind==6 else "o"])
        draw.line((4,6,5,6),C["k"])
        draw.line((9,6,10,6),C["k"])
    return im


def film(night,step):
    # Sixteen 32px frames. Foreground trees cross the slower distant skyline.
    im=Image.new("RGBA",(32,32))
    draw=ImageDraw.Draw(im)
    for y in range(1,31):
        shade=("knnbiv" if night else "vhhoyw")[min(5,(y-1)//4)]
        draw.line((1,y,30,y),C[shade])
    draw.ellipse((20,4,26,10),C["w"])
    if night:
        draw.ellipse((18,3,24,9),C["k"])
        for x,y in [(6,6),(11,3),(9,10),(28,12),(16,8),(3,11)]:
            draw.point((x,y),C["y" if (x+step)%5 else "f"])
    for x in range(1,31):
        h=13+abs((x+step//4)%16-8)
        draw.line((x,h,x,29),C["b" if night else "m"])
        if h<17:
            draw.line((x,h,x,h+int(h<15 or (x+step//4)%3==0)),C["i" if night else "w"])
        draw.line((x,22-abs((x+step//2)%11-5)//2,x,30),C["n" if night else "d"])
    if night:
        draw.line((1,24,30,24),C["k"])
        x=step*2-2
        for offset in [20,11]:
            sprite(im,x-offset,18,["kkkkkkkkk","arrrrrrra","ayyyayyya","arrrrrrra","kaaaaaaak"," k    k"])
        sprite(im,x-2,15,["kkk  kk","ryr  kk","ryr  kk","arrraaak","arrraaay","kkkkkkkk"," wkwwkw "," kk  kk "])
        for i in range(3):
            y=11-3*i-(step%2)
            sprite(im,x+2-3*i,y,[" ii","iwwi"," ii"])
    else:
        for x in range(1,31):
            draw.point((x,5+x//4),C["d"])
        x=1+step
        sprite(im,x,6+x//4,["    k","    k","  kkkkk"," raaarrr"," riwiwir"," riwiwir"," aryrrra","  rrrrr"])
    for x in range(4):
        sprite(im,((x*13+step*2)%44)-8,20+x%3,["   w","  wwg","  ggg"," wiigg"," ggggg","wiiiggg","ggggggg","   k"])
    for i in range(2):
        draw.rectangle((i,i,31-i,31-i),outline=C["k" if not i else "m"])
    draw.line((2,1,29,1),C["i" if night else "w"])
    draw.line((1,2,1,29),C["b" if night else "o"])
    for x in (1,30):
        for y in (1,30):
            draw.point((x,y),C["w"])
            draw.point((x,2 if y==1 else 29),C["y"])
            draw.point((2 if x==1 else 29,y),C["y"])
    return im


def atlas():
    sheet=Image.new("RGBA",(512,512))
    for row in range(8):
        for step in range(8):
            sheet.paste(actor(row,step),(8+step*32,8+row*32))
    # Each colour has its own silhouette, even on the smaller finale sparks.
    sparks=[
        ["   o","   y","  ywy","oywfwyo","  ywy","   y","   o"],
        ["  h h"," hhhhh"," hpwph","  wfw"," hpwph","  hhh","   p"],
        ["   i"," i i i","  iwi","iiwfwii","  iwi"," i i i","   b"],
        ["   l","  tlt"," tlwlt","glwfwlg"," tlwlt","  tlt","   g"],
    ]
    for col,spark in enumerate(sparks):
        sprite(sheet,12+32*col,268,spark)
    for row in range(2):
        for step in range(16):
            sheet.paste(film(row,step),(8+48*(step%8),296+48*(row*2+step//8)))
    return sheet


def effect(name):
    phase="math.mod(math.floor(variable.particle_age*10),8)"
    frame="math.min(15,math.floor(variable.particle_age*20/3))"
    uv={"spark":["8+32*variable.col",264],
        "actor":["8+32*"+phase,"8+32*variable.col"],
        "reel":["8+48*math.mod("+frame+",8)","296+96*variable.col+48*math.floor("+frame+"/8)"]}[name]
    edge=32 if name=="reel" else 16
    size="variable.radius*math.min(1,8*(variable.particle_lifetime-variable.particle_age))"
    params={"material":"particles_alpha","texture":"textures/particle/mzc_lantern"}
    return {"format_version":"1.10.0","particle_effect":{
        "description":{"identifier":"mzc:lantern_"+name,"basic_render_parameters":params},
        "components":{
            "minecraft:emitter_lifetime_once":{"active_time":.05},
            "minecraft:emitter_rate_instant":{"num_particles":1},
            "minecraft:emitter_shape_point":{"direction":[0,1,0]},
            "minecraft:particle_lifetime_expression":{"max_lifetime":"variable.life"},
            "minecraft:particle_initial_speed":["variable.vx","variable.vy","variable.vz"],
            "minecraft:particle_motion_dynamic":{"linear_acceleration":[0,"variable.ay",0]},
            "minecraft:particle_appearance_billboard":{
                "size":[size,size],"facing_camera_mode":"lookat_xyz",
                "uv":{"texture_width":512,"texture_height":512,"uv":uv,"uv_size":[edge,edge]}
            }
        }
    }}


def strip(doc):
    doc["minecraft:block"]["components"].pop(ACTION,None)
    return doc


def generate(check=False):
    for key in HINTS:
        path=BP/"blocks"/(key+".json")
        doc=read(path)
        block=doc["minecraft:block"]
        assert block["description"]["states"]=={"mzc:turn":[0,1,2,3]}
        if check:
            assert block["components"][ACTION]=={},key
        else:
            block["components"][ACTION]={}
            save(path,doc)
    image=atlas()
    png=RP/"textures/particle/mzc_lantern.png"
    if check:
        with Image.open(png) as old:
            assert image.size==old.size and image.tobytes()==old.convert("RGBA").tobytes()
    else:
        buf=io.BytesIO()
        image.save(buf,"PNG")
        save(png,buf.getvalue())
    for name in ("spark","actor","reel"):
        doc=effect(name)
        path=RP/"particles"/("lantern_"+name+".json")
        if check:
            assert read(path)==doc,path
        else:
            save(path,json.dumps(doc,indent=2)+"\n")
    print(f"Lantern theatre: {len(HINTS)} props, two 16-frame films, 3 particle definitions")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
