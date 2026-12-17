"""Sample the actual six drawer meshes and the short slide animation."""
from functools import lru_cache, partial
from itertools import product
from math import cos, pi
import numpy as np
from PIL import Image
from common import ROOT, RP, read
from creekpreview import frame, mesh, SIZE, faces, quad
from drawerart import HINTS, TILE
from pocketshelf import materials
from viewdata import reg

MODELS=read(RP/"models/entity/drawer_slide.geo.json")["minecraft:geometry"]
with Image.open(RP/"textures/entity/mzc_drawer.png") as png:
    assert png.size==(TILE,TILE)
    ATLAS=reg(np.asarray(png.convert("RGBA")))
SUPPORT=reg(np.asarray(Image.fromarray(materials()[3]).convert("RGBA")))


def box(origin,size):
    x,y,z=origin
    w,h,d=size
    return np.array(list(product((-x-w,-x),(y,y+h),(z,z+d))),float)


def overlay(wood,slot,tick,key,shape):
    triangles=mesh(key,shape)
    # Mount the wall decoration on a block of stripped spruce.
    v=box([-8,0,-24],[16,16,16])
    for face in faces.values():
        quad(v[face]/16,SUPPORT)
    if tick<24:
        t=tick/20
        slide=.5-.5*cos(pi*max(0,min(1,t/.30,(1.15-t)/.35)))
        for bone in MODELS[wood]["bones"]:
            name=bone["name"]
            if name=="back" and slide<=.16:
                continue
            for part in bone.get("cubes",[]):
                v=box(part["origin"],part["size"])
                v[:,1]-=8*slot
                if name=="front":
                    v[:,2]+=.04+7.30*slide
                if name=="tray":
                    v[:,2]=(v[:,2]+7)*(.005+slide)-7
                for side,f in part["uv"].items():
                    u,w=f["uv"]
                    du,dw=f["uv_size"]
                    uv=(u+du,w+dw,u,w) if side in ("up","down") else (u,w,u+du,w+dw)
                    quad(v[faces[side]]/16,ATLAS,tuple(x*16/TILE for x in uv))
    # Offset the virtual camera so the cabinet and its extending tray both fit.
    return [(q[0]-.21,*q[1:]) for q in triangles]


@lru_cache(None)
def tile(wood,slot,tick):
    return frame("pocket",list(HINTS)[wood],.69,1,0,zoom=1.025,
                 overlay=partial(overlay,wood,slot,tick))


def shot(t):
    image=Image.new("RGB",(3*SIZE+6,2*SIZE+3),"#b0987b")
    for i in range(6):
        slot,tick=divmod((t+28*(i%2))%56,28)
        if 6<tick<=16:
            tick=6
        if tick>=24:
            slot,tick=0,24
        image.paste(tile(i,slot,tick),((i%3)*(SIZE+3),(i//3)*(SIZE+3)))
    return image


if __name__=="__main__":
    images=[shot(t+8) for t in range(56)]
    palette=Image.fromarray(np.vstack([np.asarray(im) for im in images[::4]])).quantize()
    images=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in images]
    path=ROOT/"docs/drawer-preview.gif"
    images[0].save(path,save_all=True,append_images=images[1:],duration=50,loop=0,disposal=1)
    with Image.open(path) as gif:
        length=0
        for i in range(gif.n_frames):
            gif.seek(i)
            gif.load()
            length+=gif.info["duration"]
        assert length==2800
        print(path,gif.n_frames,length)
