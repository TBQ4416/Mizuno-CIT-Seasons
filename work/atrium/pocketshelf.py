"""Ray-cast a counter like room.js with the supplied 16 Craft textures.

Used only for the four offline previews. The room itself respects the
player's active terrain pack.
"""
from functools import lru_cache
from io import BytesIO
from zipfile import ZipFile

import numpy as np
from PIL import Image
from common import SOURCE


@lru_cache(None)
def materials():
    def load(key):
        with Image.open(BytesIO(pack.read("textures/blocks/"+key+".png"))) as im:
            assert im.size==(16,16)
            return np.asarray(im.convert("RGB"))
    with ZipFile(SOURCE) as pack:
        return tuple(load(k) for k in ("stripped_oak_log_top","planks_spruce",
                                       "sandstone_top","stripped_spruce_log"))


@lru_cache(16)
def shelf(size,elevation,height,zoom):
    """Intersect orthographic camera rays with the wall, oak and spruce."""
    oak,planks,sandstone,post=materials()
    eye=np.array([.38,elevation,1])
    right=np.array([1,0,-.38])
    right/=np.linalg.norm(right)
    up=np.cross(eye,right)/np.linalg.norm(eye)
    v,u=(np.mgrid[:2*size,:2*size]+.5-size)/(size*zoom)
    x,y,z=(u*right[i]-v*up[i] for i in range(3))
    y+=height

    def sample(tile,s,t):
        return tile[np.floor(t*16).astype(int)%16,np.floor(s*16).astype(int)%16]

    # At z = -1.5 the back wall is visible above the row of stripped oak.
    xw,yw=x-(z+1.5)*.38,y-(z+1.5)*elevation
    xf,yf=x-(z-.5)*.38,y-(z-.5)*elevation
    xt,zt=x-y*.38/elevation,z-y/elevation
    pillar=(xw< -1.5) | (xw>1.5)
    wall=np.where(pillar[:,:,None],sample(post,xw+.5,-yw),sample(sandstone,xw+.5,-yw))
    desk=np.where((zt<-.5)[:,:,None],sample(oak,xt+.5,zt+.5),sample(planks,xt+.5,zt+.5))
    front=sample(planks,xf+.5,-yf)
    # Contact shadows from the back rail, and a small warm pool of light.
    light=.84+.14*np.exp(-.7*(xw+.65)**2-.4*(yw-1.3)**2)-.15*np.exp(-9*np.abs(yw))
    occlusion=np.exp(-6*xt**2-5*zt**2)
    table=1.06-.28*occlusion-.21*np.exp(-5*np.abs(zt+1.5))
    surface=np.where((yf<0)[:,:,None],front*.73,desk*table[:,:,None])
    scene=np.where((yw>=0)[:,:,None],wall*light[:,:,None],surface)
    return np.clip(scene,0,255).astype("uint8")
