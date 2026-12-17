"""Render the packaged pot and three independent topiary bones offline."""
from functools import partial, lru_cache
from itertools import product

import numpy as np
from PIL import Image
from common import ROOT, RP, read
from creekpreview import frame, mesh, SIZE, faces, quad
from viewdata import reg

with Image.open(RP/'textures/entity/mzc/topiary.png') as png:
    ATLAS=reg(np.asarray(png.convert('RGBA')))
GEO=read(RP/'models/entity/topiary.geo.json')['minecraft:geometry']


def overlay(levels,key,shape):
    triangles=mesh(key,shape)
    geo=GEO[int(key[-1])-4]
    active={k+str(n) for k,n in zip(('left','middle','right'),levels)}
    for bone in geo['bones']:
        if bone['name'] not in active:
            continue
        for part in bone['cubes']:
            x,y,z=part['origin']
            y+=8
            a,h,d=part['size']
            v=np.array(list(product((-x-a,-x),(y,y+h),(z,z+d))),float)
            for side,f in part['uv'].items():
                u,w=f['uv']
                du,dw=f['uv_size']
                # quad takes 16-unit UVs, entity UVs refer to a 32px atlas.
                uv=(u+du,w+dw,u,w) if side in ('up','down') else (u,w,u+du,w+dw)
                quad(v[faces[side]]/16,ATLAS,tuple(t/2 for t in uv))
    return triangles


@lru_cache(None)
def tile(index,stages):
    height,zoom=[(.58,1.27),(.47,1.42),(.39,1.49),(.66,1.22),(.56,1.28)][index]
    return frame('topiary','oak_sapling_'+str(index+4),.32,height,0,
                 zoom=zoom,overlay=partial(overlay,stages))


def preview():
    shots=[]
    delays=[]
    levels=[3]*3
    for i in range(18):
        canvas=Image.new('RGB',(5*SIZE+12,SIZE),(167,136,99))
        for k in range(5):
            canvas.paste(tile(k,tuple(levels)),((SIZE+3)*k,0))
        shots.append(canvas)
        delays.append(1550 if i==0 else 800 if i==9 else 315)
        if i<9:
            levels[(1,0,2)[i//3]]-=1
        else:
            levels[(i-9)//3]+=1
    path=ROOT/'docs/topiary-preview.gif'
    # Keep the shadows, pots and backdrop stable when a flower changes colour.
    swatches=Image.fromarray(np.vstack([np.asarray(s) for s in shots]))
    palette=swatches.quantize(colors=255,dither=Image.Dither.NONE)
    shots=[s.quantize(palette=palette,dither=Image.Dither.NONE) for s in shots]
    shots[0].save(path,save_all=True,append_images=shots[1:],duration=delays,loop=0,disposal=1)
    with Image.open(path) as gif:
        assert gif.n_frames==len(shots)
        for f in range(gif.n_frames):
            gif.seek(f)
            gif.load()
    print(path)


if __name__=='__main__':
    preview()
