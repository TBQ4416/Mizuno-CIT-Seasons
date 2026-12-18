"""Preview the actual atlas over the source painting at the client's 10 fps."""
from common import ROOT, RP, D, Image, ImageFont, ImageDraw, read, json
from canvasart import HINTS, FRAMES, source, uv

MODELS=read(RP/"models/entity/canvas.geo.json")["minecraft:geometry"]
SHEET=Image.open(RP/"textures/entity/mzc_canvas.png").convert("RGBA")
SCALE=7


def picture(i,t,scale=SCALE):
    base=source(i)
    cubes=MODELS[i]["bones"][2+t]["cubes"]
    x,y=uv(i,t)
    w,h=base.size
    base.alpha_composite(SHEET.crop((x,y,x+w,y+h)))
    if len(cubes)>1:
        # Read the actual panel UVs, including the third panel on row two.
        width=16*len(cubes)
        wide=Image.new("RGBA",(width,16))
        for cube in cubes:
            face=cube["uv"]["south"]
            u,v=face["uv"]
            a,b=face["uv_size"]
            cut=base.crop((u-x,v-y,u-x+a,v-y+b))
            wide.alpha_composite(cut,(int(width/2-cube["origin"][0]-a),0))
        base=wide
        w,h=base.size
    elif i!=4:
        w,h=cubes[0]["uv"]["south"]["uv_size"]
    pic=base.resize((int(base.width*scale),int(base.height*scale)),Image.Resampling.NEAREST,box=(0,0,w,h))
    if i==4:
        # The ghost's separate original inscription sits in front of the ink.
        with Image.open(RP/"textures/blocks/mzc/cit_painting_8_01.png") as raw:
            words=raw.convert("RGBA").crop((6,3,27,20))
            words=words.resize((round(18.9*scale),round(15.3*scale)),Image.Resampling.NEAREST)
            pic.alpha_composite(words,(round(2.55*scale),round(3.7*scale)))
    return pic


def frame(t):
    pictures=[picture(i,t) for i in range(5)]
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


def write(frames,path):
    # Give the printed artwork one shared palette so unchanged colours hold.
    strip=Image.new("RGB",(frames[0].width,frames[0].height*6))
    for j,t in enumerate(range(0,FRAMES,5)):
        strip.paste(frames[t],(0,frames[t].height*j))
    palette=strip.quantize()
    frames=[p.quantize(palette=palette,dither=Image.Dither.NONE) for p in frames]
    frames[0].save(path,loop=0,save_all=True,append_images=frames[1:],duration=100,disposal=1)
    print(path)


def gallery():
    order=(D/"room.js").read_text("utf8").split("const PAINTINGS=",1)[1].split(".map(",1)[0]
    keys=["painting_"+k for k in json.loads(order)]
    assert len(keys)==len(HINTS) and set(keys)==set(HINTS)
    font=ImageFont.truetype("msyhbd.ttc",18)
    for page in range(3):
        group=keys[page*15:page*15+15]
        positions=[]
        board=Image.new("RGB",(1120,700),"#f2e6cf")
        draw=ImageDraw.Draw(board)
        for row in range(3):
            y=12+row*228
            draw.rectangle((0,y+178,1119,y+181),fill="#b98659")
            draw.rectangle((0,y+182,1119,y+187),fill="#855538")
            draw.line((0,y+188,1119,y+188),fill="#553424")
            draw.rectangle((0,y+189,1119,y+191),fill="#ddc7a5")
            line=group[row*5:row*5+5]
            for col,k in enumerate(line):
                i=list(HINTS).index(k)
                scale=4 if k in ("painting_7","painting_7a") else 5
                im=picture(i,0,scale)
                cx=560+224*col-112*(len(line)-1)
                x=cx-im.width//2
                bottom=y+178
                draw.rectangle((x+4,bottom-im.height+5,x+4+im.width,bottom-1),fill="#dcc9ae")
                draw.text((cx,y+209),HINTS[k].split(" · ")[1],fill="#553b2a",font=font,anchor="mm")
                positions.append((i,scale,x,bottom-im.height))
        frames=[]
        for t in range(FRAMES):
            row=board.copy()
            for i,scale,x,y in positions:
                im=picture(i,t,scale)
                row.paste(im,(x,y),im)
            frames.append(row)
        write(frames,ROOT/f"docs/canvas-page-{page+1}.gif")


if __name__=="__main__":
    frames=[frame(t) for t in range(FRAMES)]
    write(frames[14:]+frames[:14],ROOT/"docs/canvas-preview.gif")
    gallery()
