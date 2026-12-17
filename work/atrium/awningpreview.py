"""Render the folded wall meshes at their nine in-game steps."""
from functools import partial
import numpy as np
from PIL import Image
from common import ROOT, RP, read
from creekpreview import frame, mesh, SIZE, faces, quad
from drawerpreview import box, SUPPORT
from homeart import AWNINGS

SAMPLES=("red_carpet_0a","green_carpet_0a","cyan_carpet_0")
anim=read(RP/"animations/wall_art.animation.json")["animations"]["animation.mzc.wall"]["bones"]["root"]
assert anim["scale"]==[1,"1.0 - 0.085 * q.property('mzc:fold')","1.0 - 0.1 * q.property('mzc:fold')"]
assert anim["position"]==[0,"1.36 * q.property('mzc:fold')","-0.8 * q.property('mzc:fold')"]


def folded(step,key,shape):
    parts=mesh(key,shape)
    out=[]
    anchor=np.array([0,1,-.5])
    scale=np.array([1,1-.085*step,1-.1*step])
    for q in parts:
        v=np.array(q[:9]).reshape(3,3)
        v*=scale
        v[0]+=anchor*(1-scale)
        out.append((*v.ravel(),*q[9:]))
    parts.clear()
    support=box([-8,0,-24],[16,16,16])
    for f in faces.values():
        quad(support[f]/16,SUPPORT)
    return out+parts


def main():
    for k in AWNINGS:
        shape=read(RP/"models/blocks/mzc"/(k+".geo.json"))["minecraft:geometry"][0]
        assert [(b["name"],b["pivot"]) for b in shape["bones"]]==[("root",[0,0,0])],k
    tiles=[[frame("pocket",k,.42,.96,0,zoom=1.22,overlay=partial(folded,n))
            for n in range(9)] for k in SAMPLES]
    frames=[]
    for t in range(52):
        image=Image.new("RGB",(SIZE*3+6,SIZE),"#b0987b")
        for i,shots in enumerate(tiles):
            n=t-3*i
            step=max(0,min(8,n-5,37-n))
            image.paste(shots[step],(i*(SIZE+3),0))
        frames.append(image)
    palette=Image.fromarray(np.vstack([np.asarray(im) for im in frames[::4]])).quantize()
    frames=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
    path=ROOT/"docs/awning-preview.gif"
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=50,loop=0,disposal=1)
    with Image.open(path) as gif:
        length=0
        for i in range(gif.n_frames):
            gif.seek(i)
            gif.load()
            length+=gif.info["duration"]
        assert length==2600
        print(path,gif.n_frames,length)


if __name__=="__main__":
    main()
