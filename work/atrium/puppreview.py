"""Render the three packaged puppy rigs and their keyframes in front view."""
from functools import partial
from itertools import product
import numpy as np
from PIL import Image
from common import ROOT, RP, read
from creekpreview import frame, mesh, SIZE, faces, quad, turn
from viewdata import reg

with Image.open(RP/"textures/entity/mzc/pup.png") as png:
    TILE=png.width
    assert png.height==TILE
    ATLAS=reg(np.asarray(png.convert("RGBA")))
MODELS=read(RP/"models/entity/pup.geo.json")["minecraft:geometry"]
CLIPS=read(RP/"animations/pup.animation.json")["animations"]
HOSTS=("bone_0","bone_1","bone_1a")


def pose(time,coat):
    current={}
    for name in ("idle",("tilt","fetch","spin")[coat]):
        clip=CLIPS["animation.mzc.pup."+name]
        for joint,channels in clip["bones"].items():
            if joint=="stand":continue
            rot,pos=current.setdefault(joint,(np.zeros(3),np.zeros(3)))
            for key,curve in channels.items():
                knots=np.array(list(map(float,curve.keys())))
                values=np.array(list(curve.values()))
                for i in range(3):
                    (rot if key=="rotation" else pos)[i]+=np.interp(time,knots,values[:,i])
    return current


def overlay(coat,time,key,shape):
    triangles=mesh(key,shape)
    desc=MODELS[coat]["description"]
    assert desc["texture_width"]==desc["texture_height"]==TILE
    bones={b["name"]:b for b in MODELS[coat]["bones"]}
    anim=pose(time,coat)
    for name,bone in bones.items():
        if name=="biscuit" and coat!=1:continue
        for part in bone.get("cubes",[]):
            x,y,z=part["origin"]
            a,h,d=part["size"]
            v=np.array(list(product((-x-a,-x),(y,y+h),(z,z+d))),float)
            p=bone
            while p:
                if p["name"] in anim:
                    rot,pos=anim[p["name"]]
                    v=turn(v,dict(p,rotation=rot))+pos
                p=bones.get(p.get("parent"))
            v[:,1]+=8
            # Radial clearance holds even at diagonal wand angles.
            assert np.hypot(v[:,0],v[:,2]).max()<8
            assert v[:,1].min()>=-1e-6 and v[:,1].max()<16
            for side,f in part["uv"].items():
                u,w=f["uv"]
                du,dw=f["uv_size"]
                uv=(u+du,w+dw,u,w) if side in ("up","down") else (u,w,u+du,w+dw)
                assert 0<=min(uv)<max(uv)<=TILE and du and dw
                quad(v[faces[side]]/16,ATLAS,tuple(t*16/TILE for t in uv))
    return triangles


def shot(time):
    canvas=Image.new("RGB",(3*SIZE+6,SIZE),"#b0987b")
    for i,key in enumerate(HOSTS):
        tile=frame("pup",key,.28,.4 if not i else .49,0,
                   zoom=1.63 if not i else 1.44,overlay=partial(overlay,i,time))
        canvas.paste(tile,((SIZE+3)*i,0))
    return canvas


def preview():
    shots=[shot(i/15) for i in range(30)]
    palette=Image.fromarray(np.vstack([np.asarray(s) for s in shots])).quantize(colors=255,dither=Image.Dither.NONE)
    shots=[s.quantize(palette=palette,dither=Image.Dither.NONE) for s in shots]
    path=ROOT/"docs/pup-preview.gif"
    shots[0].save(path,save_all=True,append_images=shots[1:],duration=[70,60,70]*10,loop=0,disposal=1)
    with Image.open(path) as gif:
        assert gif.n_frames==len(shots)
        for i in range(gif.n_frames):
            gif.seek(i)
            gif.load()
    print(path)


if __name__=="__main__":
    preview()
