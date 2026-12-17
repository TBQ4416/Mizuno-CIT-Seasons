"""Project a real alchemy.js trace onto the small room's wooden counter."""
import json
import math
import subprocess
import numpy as np
from PIL import Image
from common import D, ROOT, RP, read
from creekpreview import frame, unit, SIZE

TILT=.3
EYE=unit([.38,TILT,1])
RIGHT=unit(np.cross([0,1,0],EYE))
UP=np.cross(EYE,RIGHT)
EFFECT=read(RP/"particles/alchemy_star.json")["particle_effect"]
ATLAS=Image.open(RP/(EFFECT["description"]["basic_render_parameters"]["texture"]+".png")).convert("RGBA")
LIFE=EFFECT["components"]["minecraft:particle_lifetime_expression"]["max_lifetime"]
SPEED=EFFECT["components"]["minecraft:particle_initial_speed"]
SHOTS=[
    ("potion_0","potion_0",.58,1.33),
    ("cauldron_0a","spell0",.94,.86),
    ("splash_potion_0","splash_potion_0",.76,1.06),
    ("cauldron_0a","spell5",.8,.96),
    ("enchanted_book_1","enchanted_book_1",.46,1.52),
]


def tile(log,key,spell,height,zoom,t):
    # The book glints and bubbling cauldron both use a six-frame flipbook.
    def base(i):
        return frame("pocket",key,TILT,height,0,i%6,zoom=zoom)
    if key in ("cauldron_0a","enchanted_book_1"):
        n,blend=divmod(t,3)
        img=Image.blend(base(n),base(n+1),blend/3)
    else:
        img=base(0).copy()
    scale=SIZE*zoom/2
    for event in log[spell]:
        age=(t-event["tick"])/20
        if not 0<=age<LIFE:
            continue
        at=event["at"]
        pt=np.array([at["x"]-.5,at["y"]+SPEED*age-height,at["z"]-.5])
        r=event["radius"]*math.sin(math.radians(30+150*age/LIFE))
        size=max(1,round(scale*r*2))
        gem=event["gem"]
        u,v=3+16*(gem%4),3+16*(gem//4)
        sprite=ATLAS.crop((u,v,u+9,v+9)).resize((size,size),Image.Resampling.NEAREST)
        x=round((SIZE-size)/2+scale*(pt@RIGHT))
        y=round((SIZE-size)/2-scale*(pt@UP))
        assert x>=0 and y>=0 and max(x,y)+size<=SIZE,(key,t,x,y,size)
        img.paste(sprite,(x,y),sprite)
    return img


def main():
    log=json.loads(subprocess.check_output(["node","--experimental-vm-modules",str(D/"alchemycheck.mjs"),"--preview"]))
    frames=[]
    for t in range(36):
        row=Image.new("RGB",(len(SHOTS)*(SIZE+3)-3,SIZE),(188,146,94))
        for i,shot in enumerate(SHOTS):
            row.paste(tile(log,*shot,t),(i*(SIZE+3),0))
        frames.append(row)
    frames=frames[20:]+frames[:20]
    # Keep the tiny star colours in a shared palette across the whole loop.
    w,h=frames[0].size
    samples=Image.new("RGB",(w,h+24))
    samples.paste(frames[0])
    inks=[c[:3] for _,c in ATLAS.getcolors() if c[3]]
    strip=Image.new("RGB",(len(inks),1))
    strip.putdata(inks)
    samples.paste(strip.resize((w,24),Image.Resampling.NEAREST),(0,h))
    palette=samples.quantize()
    frames=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
    path=ROOT/"docs/alchemy-preview.gif"
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=50,loop=0,disposal=1)
    print(path)


if __name__=="__main__":
    main()
