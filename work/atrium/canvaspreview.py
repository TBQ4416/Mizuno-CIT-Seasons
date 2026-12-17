"""Preview the actual atlas over the source painting at the client's 10 fps."""
from common import ROOT, RP, Image, read
from canvasart import HINTS, FRAMES, source

MODELS=read(RP/"models/entity/canvas.geo.json")["minecraft:geometry"]
SHEET=Image.open(RP/"textures/entity/mzc_canvas.png").convert("RGBA")
SCALE=7


def picture(i,t):
    base=source(i)
    layer=MODELS[i]["bones"][2+t]["cubes"][0]["uv"]["south"]
    x,y=layer["uv"]
    w,h=layer["uv_size"]
    base.alpha_composite(SHEET.crop((x,y,x+w,y+h)))
    pic=base.resize((w*SCALE,h*SCALE),Image.Resampling.NEAREST)
    if i==4:
        # The ghost's separate original inscription sits in front of the ink.
        with Image.open(RP/"textures/blocks/mzc/cit_painting_8_01.png") as raw:
            words=raw.convert("RGBA").crop((6,3,27,20))
            words=words.resize((round(18.9*SCALE),round(15.3*SCALE)),Image.Resampling.NEAREST)
            pic.alpha_composite(words,(round(2.55*SCALE),round(3.7*SCALE)))
    return pic


def frame(t):
    pictures=[picture(i,t) for i in range(len(HINTS))]
    margin=16
    width=sum(p.width for p in pictures)+(len(pictures)+1)*margin
    height=32*SCALE+2*margin
    row=Image.new("RGB",(width,height),"#e5d6b9")
    x=margin
    for p in pictures:
        y=(height-p.height)//2
        row.paste("#bea27e",(x+3,y+4,x+p.width+3,y+p.height+4))
        row.paste(p,(x,y),p)
        x+=p.width+margin
    return row


if __name__=="__main__":
    frames=[frame(t) for t in range(FRAMES)]
    frames=frames[14:]+frames[:14]
    # Give the printed artwork one shared palette so unchanged colours hold.
    strip=Image.new("RGB",(frames[0].width,frames[0].height*6))
    for j,t in enumerate(range(0,FRAMES,5)):
        strip.paste(frames[t],(0,frames[t].height*j))
    palette=strip.quantize()
    frames=[p.quantize(palette=palette,dither=Image.Dither.NONE) for p in frames]
    path=ROOT/"docs/canvas-preview.gif"
    frames[0].save(path,loop=0,save_all=True,append_images=frames[1:],duration=100,disposal=1)
    print(path)
