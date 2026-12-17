"""Render six independent craft interactions from the shipped meshes and UV strip."""
import numpy as np
from PIL import Image
from common import ROOT, RP, read
from creekpreview import frame, unit, SIZE

# Camera and transforms from the unrotated room preview.
ELEVATION = .31
HEIGHT = .677
EYE = unit([.38, ELEVATION, 1])
RIGHT = unit(np.cross([0, 1, 0], EYE))
CAMERA = np.stack((RIGHT, -np.cross(EYE, RIGHT)), axis=1)
SCALE = SIZE*1.18/2
SHOTS = [("crafting_table_6",0), ("crafting_table_7",2), ("crafting_table_6a",1),
         ("brick_0",4), ("crafting_table_7a",3), ("nether_brick_0",5)]


def tile(sheet, key, row, tick):
    image = frame("craft", key, ELEVATION, HEIGHT, 0).copy()
    if not 0<=tick<30:
        return image
    # Billboard dimensions are half-extents. Each UV frame lasts two ticks.
    def stamp(u, v, pos, radius, remaining):
        point = ((np.array(pos)/16-[0,HEIGHT,0])@CAMERA)*SCALE+SIZE/2
        size = max(1, round(radius*2*SCALE*min(1,6*remaining/20)))
        sprite = sheet.crop((u,v,u+16,v+16)).resize((size,size), Image.Resampling.NEAREST)
        image.paste(sprite, tuple(round(a-size/2) for a in point), sprite)
    x,z = (2.5,-2.5) if row<2 else (0,0)
    stamp(8+32*min(7,tick//2),8+32*row,(x,15 if row<4 else 14,z),.44,30-tick)
    if 15<=tick<23:
        stamp(136,232,(x-5,20,z+1),.125,23-tick)
    return image


def main():
    doc=read(RP/'particles/craft_picture.json')['particle_effect']
    texture=doc['description']['basic_render_parameters']['texture']
    with Image.open(RP/(texture+'.png')) as sheet:
        images=[]
        for t in range(46):
            canvas=Image.new('RGB',(3*SIZE+6,2*SIZE+3),(154,117,80))
            for index,(key,row) in enumerate(SHOTS):
                x,y=index%3,index//3
                canvas.paste(tile(sheet,key,row,t-3*x-4*y),((SIZE+3)*x,(SIZE+3)*y))
            images.append(canvas)
    # Enter the loop with the completed pictures visible in static previews.
    images=images[24:]+images[:24]
    target=ROOT/'docs/travel-preview.gif'
    images[0].save(target,save_all=True,append_images=images[1:],duration=50,loop=0,disposal=1)
    print(target)


if __name__=='__main__':
    main()
