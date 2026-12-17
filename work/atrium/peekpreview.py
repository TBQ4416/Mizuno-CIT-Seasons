"""Offline preview. Sample two peek animations on their real barrel meshes."""
from functools import partial
from itertools import product
import math
import numpy as np
from PIL import Image
from common import ROOT, RP, read
from creekpreview import frame, mesh, SIZE, faces, quad, turn
from viewdata import reg

with Image.open(RP/"textures/entity/mzc_peek.png") as png:
    ATLAS=reg(np.asarray(png.convert("RGBA")))
MODELS=read(RP/"models/entity/peek.geo.json")["minecraft:geometry"]


def overlay(tick,lane,key,shape):
    triangles=mesh(key,shape)
    if tick>=22:
        return triangles
    bones={b["name"]:b for b in MODELS[int(key.endswith("d"))]["bones"]}
    t=tick/20
    wave=lambda speed: math.sin(math.radians(t*speed))
    caught=tick>=16
    for name,bone in bones.items():
        for part in bone.get("cubes",[]):
            x,y,z=part["origin"]
            a,h,d=part["size"]
            v=np.array(list(product((-x-a,-x),(y,y+h),(z,z+d))),float)
            if name=="face":
                v=turn(v,dict(bone,rotation=[5*wave(900),0,8*wave(230)-14*caught]))
            elif name=="paws":
                v[:,1]+=.23*wave(900)
            elif name=="tail":
                v=turn(v,dict(bone,rotation=[0,18*wave(420),0]))
            v[:,0]+=lane*4.75
            v[:,1]+=(8 if key.startswith("barrel_1") else 16)-8*(1-min(1,t*6))**2+.18*wave(520)+1.2*caught
            for side,f in part["uv"].items():
                u,w=f["uv"]
                du,dw=f["uv_size"]
                uv=(u+du,w+dw,u,w) if side in ("up","down") else (u,w,u+du,w+dw)
                quad(v[faces[side]]/16,ATLAS,uv)
    return triangles


def shot(t):
    tiles=[]
    for i,key in enumerate(("barrel_0","barrel_1d","barrel_1b","barrel_0d")):
        tick=(t+5+i*3)%81
        lane=[0,1,-1][tick//27]*(1 if i%2==0 else -1)
        half=key.startswith("barrel_1")
        tiles.append(frame("peek",key,.32,.55 if half else .78,0,zoom=1.27 if half else .99,
                           overlay=partial(overlay,tick%27,lane)))
    return Image.fromarray(np.hstack([np.asarray(im) for im in tiles]))


if __name__=="__main__":
    shots=[shot(t) for t in range(0,81,2)]
    palette=Image.fromarray(np.vstack([np.asarray(s) for s in shots])).quantize(colors=255,dither=Image.Dither.NONE)
    shots=[s.quantize(palette=palette,dither=Image.Dither.NONE) for s in shots]
    path=ROOT/"docs/peek-preview.gif"
    shots[0].save(path,save_all=True,append_images=shots[1:],duration=[100]*40+[50],loop=0,disposal=1)
    print(path)
