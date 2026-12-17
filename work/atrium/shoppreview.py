"""Render the four shop interactions against Mizuno's warm wooden counter."""
import json
import subprocess
from functools import lru_cache

import numpy as np
from PIL import Image

from common import D, ROOT, RP, read
from creekpreview import SIZE, MODELS, frame, mesh, unit

TILT=.22
EYE=unit([.38,TILT,1])
RIGHT=unit(np.cross([0,1,0],EYE))
UP=np.cross(EYE,RIGHT)
ATLAS=Image.open(RP/"textures/particle/mzc_shop.png").convert("RGBA")
SHOTS=[
    ("oak_sign_2",.61,1.25,("","_closed")),
    ("oak_sign_bakery",.63,1.27,("_closed","")),
    ("egg_3",1.08,.8,("","_2")),
    ("painting_decor_91",.79,.95,("","")),
]


def parts(key,shape):
    if key=="egg_3":
        # The rooster lives on the second block, directly above the post.
        top=read(MODELS/"egg_3_part2.geo.json")["minecraft:geometry"][0]
        upper=list(mesh(key,top))
        upper=[(*q[:1],q[1]+1,*q[2:]) for q in upper]
        return upper+list(mesh(key,shape))
    if key=="oak_sign_bakery":
        # The shop signs face sideways along a street.
        shape=dict(shape,bones=[dict(shape["bones"][0],rotation=[0,-90,0],pivot=[0,0,0])])
    return mesh(key,shape)


@lru_cache(None)
def sprite(name,icon):
    if name=="plaque":
        u,v,w,h=8+64*icon,0,48,32
    elif name=="sky":
        u,v,w,h=(icon%4)*32,32+32*(icon//4),32,32
    elif name=="leaf":
        u,v,w,h=40+32*icon,72,16,16
    else:
        assert name=="bat"
        u,v,w,h=8+32*icon,104,16,16
    pic=ATLAS.crop((u,v,u+w,v+h))
    assert pic.getbbox() is not None
    return pic


def render(events,key,height,zoom,t):
    out=frame("pocket",key,TILT,height,0,zoom=zoom,overlay=parts).copy()
    scale=SIZE*zoom/2
    for e in events:
        if e["t"]!=t:
            continue
        params=e["params"]
        pic=sprite(e["id"][9:],params["icon"])
        size=2*params["radius"]*scale
        target=(max(1,round(size*params["width"])),max(1,round(size*pic.height/pic.width)))
        pic=pic.resize(target,Image.Resampling.NEAREST).rotate(-params["tilt"],expand=True)
        at=e["pos"]
        pos=[at["x"]-.5,at["y"]-height,at["z"]-.5]
        x=round((SIZE-pic.width)/2+scale*(pos@RIGHT))
        y=round((SIZE-pic.height)/2-scale*(pos@UP))
        out.paste(pic,(x,y),pic)
    return out


def main():
    traces=json.loads(subprocess.check_output(["node","--experimental-vm-modules",str(D/"shopcheck.mjs"),"--preview"]))
    frames=[]
    for half in (0,1):
        for t in range(0,48,2):
            row=Image.new("RGB",(len(SHOTS)*(SIZE+3)-3,SIZE),"#b09470")
            for i,(key,height,zoom,choice) in enumerate(SHOTS):
                view=render(traces[key+choice[half]],key,height,zoom,t)
                row.paste(view,(i*(SIZE+3),0))
            frames.append(row)
    frames=frames[9:]+frames[:9]
    w,h=frames[0].size
    samples=Image.new("RGB",(w,h*3))
    for i,n in enumerate([0,13,24]):
        samples.paste(frames[n],(0,i*h))
    palette=samples.quantize()
    frames=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
    path=ROOT/"docs/shop-preview.gif"
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=100,loop=0,disposal=1)
    print(path)


if __name__=="__main__":
    main()
