"""Preview the kitchen particle sheet with real launch positions and times."""
import json
import math
import subprocess

import numpy as np
from PIL import Image

from common import D, ROOT, RP, read
from creekpreview import frame, mesh, unit, SIZE
from kitchenart import effects


SCENES = [
    ("cauldron_2", .79, 1.10, 18),
    ("honey_bottle_1", .58, .79, 10),
    ("cauldron_6", .87, .98, 28),
    ("bowl_5c", .36, 1.14, 11),
    ("barrel_2", .42, 1.18, 8),
]
TILT = .29
EYE = unit([.38,TILT,1])
RIGHT = unit(np.cross([0,1,0],EYE))
UP = np.cross(EYE,RIGHT)
ATLAS = Image.open(RP/"textures/particle/mzc_kitchen.png").convert("RGBA")
EFFECTS = {k:read(RP/f"particles/kitchen_{k}.json")["particle_effect"]["components"]
           for k in effects()}


def particle(event,tick,scale):
    # Integrate the kitchen's constant and rotating accelerations in seconds.
    age=(tick-event["tick"])/20
    name=event["name"]
    params=event["params"]
    c=EFFECTS[name]
    duration=params.get("variable.duration",c["minecraft:particle_lifetime_expression"]["max_lifetime"])
    if not 0<=age<duration:
        return
    face=c["minecraft:particle_appearance_billboard"]
    u,v=face["uv"]["uv"]
    w,h=face["uv"]["uv_size"]
    rx,ry=face["size"]
    x,y,z=event["origin"]
    theta=math.radians(params.get("variable.phase",0))
    tint=np.ones(4)
    angle=0
    if name=="egg":
        t=age/duration
        y+=4.4*t*(1-t)
        ry=.13*(.14+.86*abs(math.cos(t*math.tau)))
        angle=24*t-12
    elif name=="bee":
        v=16*(int(age*18)%2)
        phase=theta+math.pi*age
        r=3.45/math.pi**2
        x+=r*(math.cos(phase)-math.cos(theta))
        z+=r*math.sin(phase)+(1.1-r*math.pi)*age*math.cos(theta)
        y+=1.2*age-.6*age**2
    elif name=="foam":
        x+=age*.24*math.sin(theta)
        z+=age*.24*math.cos(theta)
        y+=.52*age+.2*age**2
        tint[:2]=[.96+.04*math.cos(theta),.97+.03*math.sin(theta)]
        tint[3]=min(1,4*(duration-age))
    elif name=="note":
        side=params["variable.side"]
        x+=age*.24*side
        y+=age*.95-.4*age**2
        angle=side*(12-36*age)
        tint[3]=min(1,5*(duration-age))
    else:
        assert name=="water"
        y-=.08*age+2.18*age**2
        tint[3]=.86
    data=ATLAS.crop((u,v,u+w,v+h))
    pixels=Image.fromarray(np.rint(np.asarray(data)*tint).astype("uint8"))
    sprite=pixels.resize((round(rx*2*scale),round(ry*2*scale)),Image.Resampling.NEAREST)
    if angle:
        sprite=sprite.rotate(angle,expand=True)
    return np.array([x,y,z]),sprite


def models(key,shape):
    # The flip originates at the centre. Show the east-facing pan so its
    # handle can be seen against the tabletop rather than the pan wall.
    if key=="cauldron_2":
        shape=dict(shape,bones=[dict(shape["bones"][0],rotation=[0,-90,0])])
    return mesh(key,shape)


def main():
    trace=json.loads(subprocess.check_output(["node","--experimental-vm-modules",
                                             str(D/"kitchencheck.mjs"),"--preview"]))
    frames=[]
    for t in range(60):
        canvas=Image.new("RGB",(len(SCENES)*(SIZE+3)-3,SIZE),"#b0987b")
        for i,(key,height,zoom,offset) in enumerate(SCENES):
            image=frame("pocket",key,TILT,height,0,zoom=zoom,overlay=models).copy()
            scale=SIZE*zoom/2
            for event in trace[key]:
                shot=particle(event,(t+offset)%60,scale)
                if not shot:
                    continue
                pos,sprite=shot
                pos[1]-=height
                x=round((SIZE-sprite.width)/2+scale*(pos@RIGHT))
                y=round((SIZE-sprite.height)/2-scale*(pos@UP))
                image.paste(sprite,(x,y),sprite)
            canvas.paste(image,(i*(SIZE+3),0))
        frames.append(canvas)
    palette=Image.fromarray(np.vstack([np.asarray(s) for s in frames[::5]])).quantize(255)
    frames=[s.quantize(palette=palette,dither=Image.Dither.NONE) for s in frames]
    path=ROOT/"docs/kitchen-preview.gif"
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=50,loop=0,disposal=1)
    with Image.open(path) as gif:
        duration=0
        for i in range(gif.n_frames):
            gif.seek(i)
            gif.load()
            duration+=gif.info["duration"]
        assert duration==3000
        print(path,gif.n_frames,duration)


if __name__=="__main__":
    main()
