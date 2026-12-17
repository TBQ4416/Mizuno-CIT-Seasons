"""Render the market's particle animations over the packaged tabletop meshes."""
from functools import lru_cache
import json
import subprocess
import numpy as np
from PIL import Image
from common import ROOT, RP, D, read
from creekpreview import frame, unit, SIZE

# World height of centre, zoom, start offset (ticks).
SHOTS=[
    ("spruce_sapling_1",.99,.9,3), ("sugar_6",.77,1.09,9), ("blaze_powder_0",.79,1.04,5),
    ("painting_decor_20",.78,1.05,2), ("gunpowder_0",.88,.84,0), ("painting_decor_20a",.78,1.05,2)
]
TILT=.34
EYE=unit([.38,TILT,1])
RIGHT=unit(np.cross([0,1,0],EYE))
UP=np.cross(EYE,RIGHT)


@lru_cache(None)
def sheet(name):
    doc=read(RP/("particles/"+name+".json"))["particle_effect"]
    texture=doc["description"]["basic_render_parameters"]["texture"]
    return Image.open(RP/(texture+".png")).convert("RGBA")


def tile(log,key,height,zoom,t):
    img=frame("fair",key,TILT,height,0,zoom=zoom).copy()
    scale=SIZE*zoom/2

    def stamp(name,u,v,side,x,y,r):
        # Look-at billboards remain parallel to the screen throughout the shot.
        size=max(1,round(2*r*scale))
        sprite=sheet(name).crop((u,v,u+side,v+side)).resize((size,size),Image.Resampling.NEAREST)
        img.paste(sprite,(round((SIZE-size)/2+x*scale),round((SIZE-size)/2-(y-height)*UP[1]*scale)),sprite)

    if key=="spruce_sapling_1" and 0<=t<40:
        stamp("winter_globe",8+32*(int(t*.4)%8),72,16,0,23/16+t*.005,.42*min(1,7*(40-t)/20))
        for start in range(0,21,4):
            age=(t-start)/20
            if 0<=age<1.3:
                for side in [-1,1]:
                    stamp("winter_snow",40,8,16,side*(.5+.16*age),1.5-.48*age-.12*age**2,.14)
    if key=="sugar_6" and 0<=t<29:
        stamp("soda_latte",8+32*min(7,t//2),8,16,0,13/16+.4,.32)
        for start,side in [(16,-1),(20,1)]:
            age=(t-start)/20
            if age>=0:
                stamp("soda_icon",232,136,16,side*(.24+age*.06),13/16+.49+.87*age-.25*age**2,.16)
    for event in log.get(key,[]):
        name=event["id"][4:]
        age=(t-event["t"])/20
        v=event["vars"]
        if not 0<=age<v["life"]:
            continue
        col=v["col"]
        edge=16
        if name=="lantern_reel":
            n=min(15,(t-event["t"])//3)
            u,w,edge=8+48*(n%8),296+96*col+48*(n//8),32
        elif name=="lantern_spark":
            u,w=8+32*col,264
        else:
            u,w=8+32*(int(age*10)%8),8+32*col
        x=event["at"]["x"]-.5+v["vx"]*age
        y=event["at"]["y"]+v["vy"]*age+.5*v["ay"]*age**2
        stamp(name,u,w,edge,x,y,v["radius"]*min(1,8*(v["life"]-age)))
    return img


def main():
    log=json.loads(subprocess.check_output(["node","--experimental-vm-modules",str(D/"lanterncheck.mjs"),"--preview"]))
    frames=[]
    for t in range(54):
        canvas=Image.new("RGB",(SIZE*3+6,SIZE*2+3),(205,166,105))
        for i,(key,h,z,delay) in enumerate(SHOTS):
            canvas.paste(tile(log,key,h,z,t-delay),((i%3)*(SIZE+3),(i//3)*(SIZE+3)))
        frames.append(canvas)
    frames=frames[29:]+frames[:29]
    path=ROOT/"docs/fair-preview.gif"
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=50,loop=0,disposal=1)
    print(path)


if __name__=="__main__":
    main()
