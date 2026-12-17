"""Compare actual packaged interactive textures at matching scale, before and after 1.2.28."""
from io import BytesIO
from zipfile import ZipFile
from PIL import Image
import chalkpreview
from common import OUT, ROOT

NEAREST=Image.Resampling.NEAREST
# At the same display size, a 5px star, 9px gem, 16px icon or 24px
# globe should fill an integer number of screen pixels per texel.
WIDTH=240
HALF=WIDTH//2


def row(rev):
    with ZipFile(OUT/f"Mizuno_CIT_1.2.{rev}.mcaddon") as addon:
        rp=ZipFile(BytesIO(addon.read("mizuno_cit_rp.mcpack")))
    def sprite(path,x,y,w):
        with Image.open(BytesIO(rp.read(f"textures/{path}.png"))) as atlas:
            return atlas.convert("RGBA").crop((x,y,x+w,y+w))
    image=Image.new("RGBA",(6*WIDTH,WIDTH),"#3e4949")
    def place(tile,idx,size,dx=0,dy=0):
        image.alpha_composite(tile.resize((size,size),NEAREST),
                              (WIDTH*idx+HALF-size//2+dx,HALF-size//2+dy))
    with rp:
        board=Image.open(BytesIO(rp.read("textures/entity/mzc_chalk.png"))).convert("RGBA")
        place(chalkpreview.board(chalkpreview.frames[-1][0],"",board),0,224)
        globe=(8,72,16) if rev==27 else (4,68,24)
        place(sprite("particle/winter_fair",*globe),1,192)
        place(sprite("particle/mzc_route",32,32,16),2,192)
        place(sprite("particle/mzc_kitchen",16,0,16),3,192)
        place(sprite("particle/mzc_kitchen",0,0,16),4,192)
        # Reproduce the old colour multiplier for moon, firework and firefly.
        for gem,dx,dy,tint in [(0,0,-51,(.40,.87,1)),(1,-50,43,(1,.39,.29)),(3,50,43,(.57,1,.38))]:
            if rev==27:
                star=sprite("blocks/mzc/cit_enchanted_book_1",8,4,5)
                red,green,blue,alpha=star.split()
                rgb=[c.point(lambda p:p*m) for c,m in zip((red,green,blue),tint)]
                star=Image.merge("RGBA",(*rgb,alpha))
            else:
                star=sprite("particle/mzc_alchemy",3+gem*16,3,9)
            place(star,5,90,dx,dy)
    return image.convert("RGB")


if __name__=="__main__":
    view=Image.new("RGB",(WIDTH*6,WIDTH*2+3),"#b5946a")
    view.paste(row(27))
    view.paste(row(28),(0,WIDTH+3))
    view.save(ROOT/"docs/interactive-colours.png")
