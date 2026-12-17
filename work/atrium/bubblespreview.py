"""Show the three perfect-pop rounds using the game's actual particle trace."""
import json
import subprocess
import numpy as np
from PIL import Image
from common import D, ROOT, RP, read
from creekpreview import frame, unit, SIZE

TILT=.22
EYE=unit([.38,TILT,1])
RIGHT=unit(np.cross([0,1,0],EYE))
UP=np.cross(EYE,RIGHT)
ATLAS=Image.open(RP/"textures/particle/mzc_bubbles.png").convert("RGBA")
LIFE={k:read(RP/f"particles/bubbles_{k}.json")["particle_effect"]["components"]
      ["minecraft:particle_lifetime_expression"]["max_lifetime"] for k in ("float","burst")}
# Five flight patterns, staggered so the gold and ordinary outlines can be compared.
SHOTS=[("0",.85,1.02,0),("3",.94,.95,20),("4",.94,.95,37),("8",.82,1.04,6),("10",1.03,.83,26)]


def tile(log,suffix,height,zoom,t):
    key="glass_bottle_"+suffix
    img=frame("pocket",key,TILT,height,0,zoom=zoom).copy()
    scale=SIZE*zoom/2
    for e in log[key]:
        kind=e["id"].split("_")[-1]
        age=(t-e["t"])/20
        if not 0<=age<LIFE[kind]:
            continue
        v=e["vars"]
        x=e["pos"]["x"]-.5+v["vx"]*age
        y=e["pos"]["y"]-1+v["vy"]*age
        z=e["pos"]["z"]-.5+v["vz"]*age
        r=v["radius"]
        if kind=="burst":
            y-=1.425*age**2
            r*=min(1,5*(LIFE[kind]-age))
        pt=np.array([x,y-height,z])
        u,w=v["col"]*32,v["row"]*32
        size=max(1,round(scale*r*2))
        sprite=ATLAS.crop((u,w,u+32,w+32)).resize((size,size),Image.Resampling.NEAREST)
        img.paste(sprite,(round((SIZE-size)/2+scale*(pt@RIGHT)),round((SIZE-size)/2-scale*(pt@UP))),sprite)
    return img


def main():
    snapshots=json.loads(subprocess.check_output(
        ["node","--experimental-vm-modules",str(D/"bubblescheck.mjs"),"--preview"]))
    frames=[]
    for t in range(0,80,2):
        row=Image.new("RGB",(len(SHOTS)*(SIZE+3)-3,SIZE),(188,146,94))
        for i,(n,h,z,delay) in enumerate(SHOTS):
            row.paste(tile(snapshots,n,h,z,(t-delay)%80),(i*(SIZE+3),0))
        frames.append(row)
    frames=frames[27:]+frames[:27]
    # Weight the tiny motifs during GIF quantization. Otherwise a large
    # background can turn the red heart brown or hide a kitten's eye.
    paints=sorted(rgb[:3] for _,rgb in ATLAS.getcolors(65536) if rgb[3]==255)
    strip=Image.new("RGB",(len(paints),1))
    strip.putdata(paints)
    w,h=frames[0].size
    scene=Image.new("RGB",(w,h+24))
    scene.paste(strip.resize((w,24),Image.Resampling.NEAREST),(0,h))
    for i,f in enumerate(frames):
        scene.paste(f)
        frames[i]=scene.quantize().crop((0,0,w,h))
    path=ROOT/"docs/bubbles-preview.gif"
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=100,loop=0,disposal=1)
    with Image.open(path) as gif:
        for i in range(gif.n_frames):
            gif.seek(i)
            gif.load()
        print(path,gif.n_frames)


if __name__=="__main__":
    main()
