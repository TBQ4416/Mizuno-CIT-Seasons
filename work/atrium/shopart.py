"""Swing signs, a weather vane and bats, without additional block states."""
import argparse
import json
from street import project_interaction, remove_interaction
from common import BP, RP, Image, ImageDraw, io, read, save

ACTION="mzc:shop"
WOODS=("oak","spruce","birch","jungle","acacia","dark_oak")
SHOPS=("armorer bakery bar blacksmith butcher cleric coffee enchant farmer fisherman "
       "fletcher inn library map open potion shepherd shop stonemason tannery tavern "
       "toolsmith weaponsmith welcome xp_farm").split()
SIGNS=["oak_sign_2",*(f"{w}_sign_{s}" for w in WOODS for s in SHOPS)]
HINTS={
    "egg_3":"空手看主世界天色与时刻",
    "painting_decor_91":"空手轻点 · 小蝙蝠飞出又归巢",
    **dict.fromkeys(SIGNS,"空手切换营业与打烊 · 潜行空手查看"),
}

# Wood tones from the CIT oak sign and iron from the weather vane.
INK="#241c12"
BRASS="#cfa762"
LIGHT="#ffe4a2"
CREAM="#f5edd1"
# Painted lettering kept the same height on the 4- and 6-letter faces.
LETTER={
    "O":("01110","11011","11011","11011","11011","11011","01110"),
    "P":("11110","11011","11011","11110","11000","11000","11000"),
    "E":("11111","11000","11000","11110","11000","11000","11111"),
    "N":("11001","11001","11101","10101","10111","10011","10011"),
    "C":("01111","11000","11000","11000","11000","11000","01111"),
    "L":("11000","11000","11000","11000","11000","11000","11111"),
    "S":("01111","11000","11000","01110","00011","00011","11110"),
    "D":("11110","11011","11011","11011","11011","11011","11110"),
}


def plaque(opened):
    tile=Image.new("RGBA",(48,32))
    d=ImageDraw.Draw(tile)
    for side in (0,1):
        x=23+side
        d.line((x,3,9+29*side,11),INK,width=2)
        d.line((x,3,9+29*side,11),"#a07e52")
    d.rectangle((22,2,25,5),INK)
    d.rectangle((23,2,24,4),BRASS)
    d.point((23,2),LIGHT)
    for i,tone in enumerate([INK,"#735330","#8f6b45",INK]):
        d.rounded_rectangle((2+i,10+i,45-i,29-i),radius=max(0,3-i),fill=tone)
    d.line((6,11,41,11),"#a07e52")
    for x in (4,40):
        for y in (12,25):
            d.rectangle((x,y,x+3,y+2),"#60412b")
            d.rectangle((x,y,x+2,y+1),BRASS)
            d.point((x,y),LIGHT)
    colours=("#2a4943","#2d5149","#31554c","#375c52") if opened else (
        "#642f2c","#773d36","#84453a","#884b41")
    for y in range(14,26):
        for x in range(6,42):
            k=0 if y==14 else 1+(x//5+y*5+y//3)%3
            d.point((x,y),colours[k])
    text="OPEN" if opened else "CLOSED"
    for i,letter in enumerate(text):
        x=(48-(6*len(text)-1))//2+i*6
        for off in (1,0):
            for y,row in enumerate(LETTER[letter]):
                for j,ch in enumerate(row):
                    if ch=="1":
                        d.point((x+j,16+y+off),INK if off else ("#e6cda0" if y==6 else CREAM))
    if opened:
        for x in (9,37):
            d.line((x,17,x,21),LIGHT)
            d.line((x-1,19,x+1,19),BRASS)
            d.point((x,19),CREAM)
    return tile


def stamp(tile,x,y,rows,palette):
    for j,row in enumerate(rows):
        for i,ch in enumerate(row):
            if ch!=" ":
                tile.putpixel((x+i,y+j),tuple(bytes.fromhex(palette[ch]))+(255,))


def sky(icon):
    tile=Image.new("RGBA",(32,32))
    d=ImageDraw.Draw(tile)
    # A brass-framed dial with a dark lip, four rivets and glass highlight.
    faces=("#6b97a0","#5c7886","#414761","#373752","#f0dfb7")
    for i,tone in enumerate((INK,"#956734",BRASS,"#473722",faces[icon])):
        d.ellipse((2+i,2+i,29-i,29-i),tone)
    for x,y in ((15,3),(27,15),(15,27),(3,15)):
        d.rectangle((x,y,x+1,y+1),LIGHT)
        d.point((x,y),CREAM)
    d.line((10,7,13,6),"#c1d0c1" if icon<2 else "#967f60")
    if icon==0:
        for x,y in ((15,7),(15,22),(7,15),(22,15),(9,9),(9,21),(21,9),(21,21)):
            d.rectangle((x,y,x+1,y+1),LIGHT)
        d.ellipse((10,10,21,21),"#b87129")
        d.ellipse((10,10,21,20),"#eec640")
        d.ellipse((11,11,19,18),"#ffdc74")
        d.line((13,12,15,12),CREAM)
        d.point((12,13),CREAM)
    elif icon in (1,2):
        stamp(tile,8,9,[
            "      cccc","     cwcccb","   ccccccbbb","  cwccccccbbc",
            " cccccccccccbc","cbbccccccccbbb","bbbbbbbbbbbbbb"," mmmmmmmmmmmm",
        ],dict(c="e3e0cf",w="fff3df",b="a7c1bf",m="43596c"))
        if icon==1:
            for x,y in ((11,18),(15,19),(20,18)):
                d.line((x,y,x-1,y+2),"#c4e5e0")
        else:
            stamp(tile,13,16,["  hyy"," hyy"," hhhh","  yy"," yyg"," yg"," g"],
                  dict(h="fff0a4",y="eec640",g="cfa762"))
    elif icon==3:
        d.ellipse((9,9,21,21),BRASS)
        d.ellipse((9,9,20,20),LIGHT)
        d.ellipse((13,8,22,17),faces[icon])
        d.line((20,10,20,14),CREAM)
        d.line((19,12,21,12),CREAM)
        d.point((16,10),CREAM)
        d.point((22,15),BRASS)
    else:
        for x,y in ((15,8),(15,22),(8,15),(22,15)):
            d.rectangle((x,y,x+1,y+1),"#8f6b45")
        d.line((15,11,15,16),INK,width=2)
        d.line((15,16,19,19),INK,width=2)
        d.rectangle((15,15,16,16),"#ac4737")
    return tile


def bat(frame):
    tile=Image.new("RGBA",(16,16))
    wing=[
        [" bbb"," bvbb"," bvvbb"," bbvmbb"," b bmmb","    bbb"],
        ["","", " bbbbb","  bvvbb","  bvvmb","  b bmb","     bb"],
        ["","","","     bb","    bmb","   bvvb","  bvbb","  bb"],
    ][frame]
    palette=dict(b="231f1c",m="463444",v="674458",w="ffe4a2")
    for side in (0,1):
        stamp(tile,9 if side else 0,3,[row.ljust(7)[::-1] if side else row for row in wing],palette)
    stamp(tile,6,4,["b  b","bbbb","bmbb","wbbw","bmmb"," bb"," bb"],palette)
    return tile


def atlas():
    sheet=Image.new("RGBA",(128,128))
    for i in range(2):
        sheet.paste(plaque(i==0),(64*i+8,0))
    for i in range(5):
        sheet.paste(sky(i),(i%4*32,32+(i//4)*32))
    for i,tones in enumerate([("344524","7a8f42","c4bd6a"),
                              ("763e26","c47832","eec640"),("324b3c","628369","a7b986")]):
        tile=Image.new("RGBA",(16,16))
        stamp(tile,3,4,["      kkk","    kkmgk","  kkmmggk"," kmmmggk",
                        " kmmggmk"," kggmkk"," gkkk","k"],dict(zip("kmg",tones)))
        sheet.paste(tile,(32*(i+1)+8,72))
        sheet.paste(bat(i),(32*i+8,104))
    return sheet


def effects():
    def effect(name,uv,side):
        return {"format_version":"1.10.0","particle_effect":{
            "description":{"identifier":"mzc:shop_"+name,"basic_render_parameters":{
                "material":"particles_alpha","texture":"textures/particle/mzc_shop"}},
            "components":{
                "minecraft:emitter_lifetime_once":{"active_time":.05},
                "minecraft:emitter_rate_instant":{"num_particles":1},
                "minecraft:emitter_shape_point":{"direction":[0,1,0]},
                "minecraft:particle_lifetime_expression":{"max_lifetime":.106},
                "minecraft:particle_initial_speed":[0,0,0],
                "minecraft:particle_initial_spin":{"rotation":"variable.tilt"},
                "minecraft:particle_motion_dynamic":{},
                "minecraft:particle_appearance_billboard":{
                    "size":["variable.radius*variable.width","variable.radius*"+str(side[1]/side[0])],
                    "facing_camera_mode":"lookat_xyz",
                    "uv":{"texture_width":128,"texture_height":128,"uv":uv,"uv_size":side}}
            }}}
    return {
        "plaque":effect("plaque",["8+64*variable.icon",0],[48,32]),
        "sky":effect("sky",["32*math.mod(variable.icon,4)","32+32*math.floor(variable.icon/4)"],[32,32]),
        "leaf":effect("leaf",["40+32*variable.icon",72],[16,16]),
        "bat":effect("bat",["8+32*variable.icon",104],[16,16]),
    }


def strip(doc):
    return remove_interaction(doc,ACTION)


def generate(check=False):
    assert len(HINTS)==153
    for key in HINTS:
        path=BP/"blocks"/(key+".json")
        doc=read(path)
        b=doc["minecraft:block"]
        b["components"][ACTION]={}
        project_interaction(b)
        if check:
            assert read(path)==doc,key
        else:
            save(path,doc)
    for key,spec in effects().items():
        path=RP/"particles"/("shop_"+key+".json")
        if check:
            assert read(path)==spec,key
        else:
            save(path,(json.dumps(spec,indent=2)+"\n").encode())
    path=RP/"textures/particle/mzc_shop.png"
    art=atlas()
    for i in range(5):
        x0,y0,x1,y1=sky(i).getbbox()
        assert min(x0,y0,32-x1,32-y1)>=2
    if check:
        with Image.open(path) as current:
            assert current.size==art.size and current.convert("RGBA").tobytes()==art.tobytes()
    else:
        buf=io.BytesIO()
        art.save(buf,"PNG")
        save(path,buf.getvalue())
    print(f"Shop: {len(SIGNS)} signs, weather vane and bat, 4 particles, no new block states")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
