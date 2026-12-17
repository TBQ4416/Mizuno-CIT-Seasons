"""Bottle soap bubbles. A 32 px tile grid holds normal, gold and released motifs."""
import argparse
from common import BP, RP, Image, ImageDraw, io, read, save

SUFFIXES="0 1 1a 2 2a 3 4 5 6 7 8 9 10 11 12".split()
NAMES="星星 弯月 太阳 橡果 樱桃 雏菊 小猫 兔兔 小熊 金鱼 贝壳 鲸鱼 爱心 宝石 音符".split()
HINTS={"glass_bottle_"+k:"空手吹"+n+"泡泡 · 金边亮起再点 · 潜行退出" for k,n in zip(SUFFIXES,NAMES)}
COLORS=dict(x="5a3943",w="fffbee",f="fff1bf",y="ffd06c",o="ea8b42",t="b15939",l="c3e985",
            g="58a372",d="30665c",m="edabb3",r="eb6468",a="af3356",p="dcabbf",v="975e9d",
            u="644977",s="b7f6ee",i="5bc6dc",b="327caf",h="425375",c="ae734d",k="f2c485")
# Each row is a tiny original sprite. Shared outlines keep the tint readable
# both against the cream wall and against a bright sky.
ICONS=[
["      o","     oyo","     oyo","    ofyyo","oooofyyyooooo","oyfyyyyyyyyo"," oyyyyyyyyo",
 "  oyyyyyyo","   oyyyyo","  oyyyyyyo","  oyyooyyo"," oyo    oyo"," oo      oo"],
["     ooooo","   oofyyyo","  ofyyyoo"," ofyyyyo"," ofyyyo","ofyyyyo","oyyyyyo",
 "oyyyyyyo"," oyyyyyyo   o"," oyyyyyyyoofo","  oyyyyyyyyo","   ooyyyyoo","     oooo"],
["      y","  y   o   y","   o     o","    ooooo","   offyyyo","   ofyyyyo","yo oyyyyyo oy",
 "   oyyyyyo","   oyyyyyo","    ooooo","   o     o","  y   o   y","      y"],
["       xx","      xcxx","   xxxcxxx","  xcctttccx"," xcctcctttcx"," xttctttcttx"," xxxxttxxxxx",
 "  xfykkkct","  xfkkkcct","  xkkkcctt","   xccctt","    xttt","     xx"],
["     dd","    dggdddd","   dlgdgggld","   dgd gdgggd","   dd  g ddd","  d     g",
 " aaaa   g","arrrra  aaaa","awrraa arrrra","arrraa awrrra"," aaaa  arrraa","        aaaa"],
["     ggg","    gwfwg"," gg gwfwg gg","gwfgwfffwgfwg","gfwwoyyyowwfg"," gffyfffyffg","  gfyfyfyfg",
 " gffyfffyffg","gfwwoyyyowwfg","gwfgwfffwgfwg"," gg gwfwg gg","    gwfwg","     ggg"],
[" x         x"," xkx     xkx"," xmoxxxxxomx"," xkyooyyyokx","xkkyyoyoyyykx","xkkkyyyyyyykx",
 "xkyxkyyykxykx","xyyxfwwwfxyyx","xyywwmxmwwyyx"," xffwwxwwffx","  xxfffffxx","    xxxxx"],
["  xx     xx"," xwwx   xwwx"," xwmx   xmwx"," xwmx   xmwx"," xwxxxxxxxwx"," xwwwwwwwwwx","xwwwwwwwwwwwx",
 "xwwxwwwwwxwwx","xwwxwwwwwxwwx","xmmwwmxmwwmmx"," xwwwfxfwwwx","  xxfffffxx","    xxxxx"],
[" xxx     xxx","xkkcx   xckkx","xcmccxxxccmcx"," xcckkkccccx"," xcckkkccccx","xcccccccccccx",
 "xccxcccccxccx","xccxkfffkxccx","xcckffxffkccx"," xckffxffkcx","  xxkkkkkxx","    xxxxx"],
["   tt","  toottt","  tooot    tt"," tffffot  tot","tfwfyooottfot","tfxyooyyoyyot","tfyyooyyoyyot",
 " tffyyoottoot","  ttttot  tot","   toot    tt","   ttt"],
["     vvv","  vvvwfwvvv"," vwfwfwfwfwv","vwwmwwfwwmwwv","vfmwmwfwmwmfv","vmfmwmwmwmfmv",
 " vfmwmwmwmfv","  vfmwwwmfv","   vmwwwmv","  vmmpmpmmv","   vvvvvvv"],
["   si si","     s","  hhhhh    hh"," hisiiih  hih","hsiiiiiihhih","hiiiiiiiiiih","hixiiiiiiih",
 "hiisssssiih"," hwwwwwwwh","  hhhhhhh"],
["  aaa   aaa"," arrra arrra","arwrrrarrmrra","arwrrrrrrrrra","arrrrrrrrrrra","arrrrrrrrraaa","arrrrrrrrraaa",
 " arrrrrrraaa","  arrrrraaa","   arrrraa","    arraa","     aaa","      a"],
["   bbbbbbb","  bswwsissb"," bsswssiisib","bsswsssiisiib","bbbbbbbbbbbbb"," bssiiibbibb","  bsiibbibb",
 "   biibbib","    bibbb","     bib","      b"],
["        uuuu","    uuuuvvvu","   upvvvvvvu","   uvvvuuuuv","   uvuu   uv","   uv     uv","   uv    uuv",
 "   uv   upvv","  uuv   uvvv"," upvv    uu"," upvv","  uu"],
]


def atlas():
    im=Image.new("RGBA",(256,256))
    for i,icon in enumerate(ICONS):
        w=max(map(len,icon))
        assert max(w,len(icon))<=13,i
        sprite=Image.new("RGBA",(32,32))
        for y,row in enumerate(icon):
            for x,ch in enumerate(row):
                if ch!=" ":
                    sprite.putpixel((x+(32-w)//2,y+(32-len(icon))//2),tuple(bytes.fromhex(COLORS[ch]))+(255,))
        for stage in range(3):
            tile=Image.new("RGBA",(32,32))
            if stage<2:
                d=ImageDraw.Draw(tile)
                hue=["#c6bfff","#ffc2d9","#b0ffd8","#a9ecff","#ffa3c1"][i//3]
                d.ellipse((2,2,29,29), fill="#fff1b34a" if stage else "#a7f4ff47",
                          outline="#e5822a" if stage else "#467ca3")
                d.ellipse((3,3,28,28),outline="#ffce5b" if stage else "#83ecf9")
                d.ellipse((4,4,27,27),outline="#fff9ba" if stage else hue)
                d.arc((5,5,26,26),25,130,fill="#fffcc3" if stage else "#fff4eb",width=2)
                d.arc((5,5,26,26),202,264,fill="#ffffff",width=2)
                for x,y in [(6,10),(10,6),(23,22),(15,27)]:
                    d.rectangle((x,y,x+1,y+1),fill="#fffdfa")
                if stage:
                    for x,y in [(25,5),(5,24)]:
                        d.line((x-3,y,x+3,y),fill="#fffcd9")
                        d.line((x,y-3,x,y+3),fill="#fffcd9")
                        d.rectangle((x-1,y-1,x+1,y+1),fill="#ffffff")
            elif stage==2:
                sprite=sprite.resize((56,56),Image.Resampling.NEAREST).crop((12,12,44,44))
            tile.alpha_composite(sprite)
            im.alpha_composite(tile,((i%8)*32,(i//8+2*stage)*32))
    for i,c in enumerate("ymslw"):
        x=32*i+15
        d=ImageDraw.Draw(im)
        d.polygon([(x,196),(x+3,204),(x+10,207),(x+3,210),(x,218),(x-3,210),(x-10,207),(x-3,204)],
                  fill="#"+COLORS[c])
        d.rectangle((x-2,205,x+2,209),fill="#fffffa")
    return im


def effect(name):
    burst=name=="burst"
    r="variable.radius"
    if burst:r+="*math.min(1,5*(variable.particle_lifetime-variable.particle_age))"
    desc=dict(identifier="mzc:bubbles_"+name,basic_render_parameters={
        "material":"particles_blend","texture":"textures/particle/mzc_bubbles"})
    c={
        "minecraft:emitter_lifetime_once":{"active_time":.05},
        "minecraft:emitter_rate_instant":{"num_particles":1},
        "minecraft:emitter_shape_point":{"direction":[0,1,0]},
        "minecraft:particle_lifetime_expression":{"max_lifetime":.68 if burst else .10},
        "minecraft:particle_initial_speed":["variable.vx","variable.vy","variable.vz"],
        "minecraft:particle_motion_dynamic":{"linear_acceleration":[0,-2.85 if burst else 0,0]},
        "minecraft:particle_appearance_billboard":{"size":[r,r],"facing_camera_mode":"lookat_xyz",
            "uv":{"texture_width":256,"texture_height":256,
                  "uv":["32*variable.col","32*variable.row"],"uv_size":[32,32]}}
    }
    return {"format_version":"1.10.0","particle_effect":{"description":desc,"components":c}}


def strip(doc):
    doc["minecraft:block"]["components"].pop("mzc:bubbles",None)
    return doc


def generate(check=False):
    for key in HINTS:
        path=BP/"blocks"/(key+".json")
        doc=read(path)
        comp=doc["minecraft:block"]["components"]
        if "mzc:glazed" in doc["minecraft:block"]["description"]["states"]:
            assert "mzc:glass" in comp
        comp["mzc:bubbles"]={}
        if check:
            assert doc==read(path),key
        else:
            save(path,doc)
    pic=atlas()
    png=RP/"textures/particle/mzc_bubbles.png"
    if check:
        with Image.open(png) as data:
            assert data.convert("RGBA").tobytes()==pic.tobytes() and data.size==pic.size
    else:
        buf=io.BytesIO()
        pic.save(buf,"PNG")
        save(png,buf.getvalue())
    for name in ["float","burst"]:
        path=RP/"particles"/("bubbles_"+name+".json")
        if check:
            assert read(path)==effect(name)
        else:
            save(path,effect(name))
    print("Bubbles: 15 motifs, two particles, no new states")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
