"""Render the market's particle animations over the packaged tabletop meshes."""
from functools import lru_cache
import json
import subprocess
import numpy as np
from PIL import Image
from common import ROOT, RP, D, read
from creekpreview import frame, unit, SIZE
from pocketshelf import shelf

# World height of centre, zoom, start offset (ticks).
SHOTS=[
    ("spruce_sapling_1",.96,.89,3), ("cookie_2",.59,1.31,4),
    ("sugar_6",.87,.97,9), ("water_bottle_7",.68,1.22,11),
    ("painting_decor_20",.78,1.05,2), ("gunpowder_0",.88,.84,0),
    ("blaze_powder_0",.79,1.04,5), ("painting_decor_20a",.78,1.05,2),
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


@lru_cache(None)
def backdrop(key,height,zoom):
    # Evening light on the same spruce counter as the other previews.
    lit=np.asarray(frame("pocket",key,TILT,height,0,zoom=zoom))
    y=(np.arange(SIZE)/SIZE)[:,None,None]
    cool=lit*(np.array([.22,.29,.46])+.18*y)+[12,16,28]
    warm=lit*[.91,.81,.73]
    mix=np.clip((y-.6)*2.5,0,1)
    wood=Image.fromarray(shelf(SIZE,TILT,height,zoom)).resize((SIZE,SIZE),Image.Resampling.LANCZOS)
    model=np.max(np.abs(lit.astype(float)-np.asarray(wood)),axis=2,keepdims=True)
    mask=np.clip((model-3)/18,0,1)
    rgb=(cool*(1-mix)+warm*mix)*(1-mask)+lit*[.92,.87,.82]*mask
    return Image.fromarray(rgb.astype("uint8"))


def tile(log,key,height,zoom,t):
    img=backdrop(key,height,zoom).copy()
    scale=SIZE*zoom/2

    def stamp(name,u,v,side,x,y,r,spin=0):
        # Look-at billboards remain parallel to the screen throughout the shot.
        size=max(1,round(2*r*scale))
        sprite=sheet(name).crop((u,v,u+side,v+side)).resize((size,size),Image.Resampling.NEAREST)
        if spin:
            sprite=sprite.rotate(-spin,Image.Resampling.NEAREST,expand=True)
            size=sprite.width
        img.paste(sprite,(round((SIZE-size)/2+x*scale),round((SIZE-size)/2-(y-height)*UP[1]*scale)),sprite)

    if key=="spruce_sapling_1" and 0<=t<40:
        stamp("winter_globe",4+32*(int(t*.4)%8),68,24,0,23/16+t*.005,.42*min(1,7*(40-t)/20))
        for start in range(0,21,4):
            age=(t-start)/20
            if 0<=age<1.3:
                for side in [-1,1]:
                    stamp("winter_snow",40,8,16,side*(.5+.16*age),1.5-.48*age-.12*age**2,.14,95*age)
    if key=="cookie_2" and 0<=t<40:
        x=RIGHT[2]*5/16
        y=UP[2]/UP[1]*5/16
        stamp("winter_dance",8+32*(int(t*.4)%8),104,16,x,9/16+y+t*.001,.41*min(1,7*(40-t)/20))
        for j in range(6):
            age=(t-j*4)/20
            if 0<=age<.69:
                dx=5/16 if j%2 else -5/16
                r=(.19+.04*np.sin(np.deg2rad(480*age)))*min(1,7*(.69-age))
                stamp("winter_light",104,8,16,x+dx*RIGHT[0],.25+y+dx*UP[0]/UP[1],r)
    if key=="water_bottle_7":
        x=(RIGHT[2]-RIGHT[0])*2.5/16
        y=10/16+(UP[2]-UP[0])/UP[1]*2.5/16
        for j in range(6):
            age=(t-j*4)/20
            side=1 if j%2 else -1
            if j in (0,3) and 0<=age<.95:
                stamp("soda_fruit",8,104,16,x+side*.29*age,y+.05+2.65*age-2.85*age**2,
                      .23*min(1,6*(.95-age)),side*330*age)
            if 0<=age<.78:
                stamp("soda_icon",104,136,16,x+side*(.035-.13*age),y+.03+.87*age-.25*age**2,
                      (.09+j%3*.025)*min(1,6*(.78-age)))
    if key=="sugar_6" and 0<=t<29:
        stamp("soda_latte",8+32*min(7,t//2),8,16,0,13/16+.4,.32*min(1,6*(29-t)/20))
        for start,side in [(16,-1),(20,1)]:
            age=(t-start)/20
            if 0<=age<.78:
                stamp("soda_icon",232,136,16,side*(.24+age*.06),13/16+.49+.87*age-.25*age**2,.16*min(1,6*(.78-age)))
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
        canvas=Image.new("RGB",(SIZE*4+9,SIZE*2+3),(205,166,105))
        for i,(key,h,z,delay) in enumerate(SHOTS):
            canvas.paste(tile(log,key,h,z,t-delay),((i%4)*(SIZE+3),(i//4)*(SIZE+3)))
        frames.append(canvas)
    frames=frames[30:]+frames[:30]
    # Share the palette to keep stationary pixels stationary during playback.
    samples=Image.new("RGB",(frames[0].width,frames[0].height*6))
    for index in range(6):
        samples.paste(frames[index*9],(0,index*frames[0].height))
    palette=samples.quantize(colors=256)
    frames=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
    path=ROOT/"docs/fair-preview.gif"
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=50,loop=0,disposal=1)
    print(path)


if __name__=="__main__":
    main()
