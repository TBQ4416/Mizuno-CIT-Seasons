"""Offline turntable samples of the shipped Bedrock meshes. No particle or UI mockups."""
from functools import lru_cache
from itertools import product

import numpy as np
from PIL import Image
from common import ROOT, RP, bp, read
from pondart import FISH
from viewmesh import faces, quad, tex, textures, tri, turn

SIZE = 242
MODELS = RP/'models/blocks/mzc'
# Each sample uses the same poses and key times as the block. Stagger the starts.
LEAP = [(1,2),(2,2),(3,6),(2,2),(1,2)]
POND = [('pond', k, .33, .715, 4 + i*4, LEAP) for i,k in enumerate(FISH)]
FLIGHT = [(p,3) for p in (1,2,3,4,0)]*2
BUTTERFLIES = [
    ('garden','blue_orchid_1',.95,.86, 4,FLIGHT),
    ('garden','dandelion_2',.95,.86, 8,FLIGHT),
    ('garden','dandelion_1',.95,.96, 12,FLIGHT),
]
STOVE = [
    ('stove','raw_beef_1',.59,.39, 5,[(1,5),(0,3),(1,4),(0,3),(1,3),(0,4),(1,4)]),
    ('stove','sugar_2',.47,.41, 15,[(1,5),(0,4),(1,5),(0,4),(1,6)]),
    ('stove','cauldron_3',.61,.41, 26,[(1,4),(0,4),(1,5),(0,5),(1,8)]),
]
SHOTS = [
    ('garden','water_bucket_3',.41,.46, 4,[(1,2),(2,2),(3,2),(4,18),(3,2),(2,2),(1,2)]),
    ('pond','bucket_of_salmon_0',.33,.715, 49,LEAP),
    ('post','book_and_quill_1',.62,.39, 64,[(1,4),(2,3),(3,3),(4,3),(3,3),(2,3),(3,3),(4,4),(1,4)]),
    ('post','book_10',.94,.12, 8,[(1,3),(2,3),(3,80),(2,3),(1,3)]),
]


def unit(x):
    return x/np.linalg.norm(x)


def mesh(key, shape):
    # Render all per-cube pivots followed by parent pivots, exactly as in viewmesh.
    tri.clear()
    mats = bp(key)['components']['minecraft:material_instances']
    bones = {b['name']:b for b in shape['bones']}
    for bone in bones.values():
        for part in bone.get('cubes',[]):
            x,y,z = part['origin']
            a,h,d = part['size']
            points = np.array(list(product((-x-a,-x),(y,y+h),(z,z+d))),float)
            v = turn(points,part)
            node = bone
            while node:
                v = turn(v,node)
                node = bones.get(node.get('parent'))
            for side,f in part['uv'].items():
                m = mats.get(f.get('material_instance','*'),mats['*'])
                u,w = f['uv']
                du,dw = f['uv_size']
                uv = (u+du,w+dw,u,w) if side in ('up','down') else (u,w,u+du,w+dw)
                quad(v[faces[side]]/16,tex(m['texture']),uv,f.get('uv_rotation',0)//90)
    return tri


@lru_cache(None)
def frame(family,key,elevation,height,pose,texture_frame=None,zoom=None,overlay=None):
    name = family+'_'+key if pose else key
    geo = read(MODELS/(name+'.geo.json'))['minecraft:geometry']
    shape = next(s for s in geo if s['description']['identifier'] ==
                 'geometry.mzc.'+name+(f'_0_{pose}' if pose else ''))
    eye = unit([1.55 if key == 'raw_beef_1' else .38,elevation,1])
    right = unit(np.cross([0,1,0],eye))
    scale = {'blue_orchid_1':1.94, 'dandelion_2':2.18, 'dandelion_1':1.46,
             'raw_beef_1':1.31, 'sugar_2':1.59, 'cauldron_3':1.49}.get(key,1.18)
    camera = np.stack((right,-np.cross(eye,right),eye),axis=1)*SIZE*(zoom or scale)
    light = unit([-.36,.9,.67])
    dim=SIZE*2
    yy,xx = np.mgrid[:dim,:dim]+.5
    zbuf=np.full((dim,dim),-np.inf)
    def screen(p):
        return (p-[0,height,0])@camera+[SIZE,SIZE,0]
    if family in ("peek","pup","pocket"):
        from pocketshelf import shelf
        rgb=shelf(SIZE,elevation,height,zoom or scale).copy()
    else:
        ground=dim*.88 if texture_frame is not None else screen(np.zeros(3))[1]
        shade=np.exp(-((xx-SIZE)/124)**2-((yy-ground)/43)**2)
        base = [191,213,199] if texture_frame is not None else [250,246,233]
        rgb = (np.array(base)-(yy[:,:,None]/dim)*[8,11,15]-shade[:,:,None]*[42,45,44]).astype('uint8')
        if family=="fair":
            sky=np.array([39,38,66])+(yy[:,:,None]/dim)*[56,64,72]
            rgb=np.where((yy<ground-38)[:,:,None],sky,rgb).astype("uint8")
    for q in (overlay or mesh)(key,shape):
        pt,a,b = np.array(q[:9]).reshape(3,3)
        n=unit(np.cross(b,a))
        if n@eye<1e-6:
            continue
        v=screen(np.array([pt,pt+a,pt+b,pt+a+b]))
        x0,y0=np.maximum(0,np.floor(v[:,:2].min(axis=0)).astype(int))
        x1,y1=np.minimum(dim,np.ceil(v[:,:2].max(axis=0)).astype(int))
        if x1<=x0 or y1<=y0:
            continue
        box=np.s_[y0:y1,x0:x1]
        axes=v[1:3]-v[0]
        s,t=((np.stack([xx[box],yy[box]],-1)-v[0,:2])@np.linalg.inv(axes[:,:2])).transpose(2,0,1)
        z=v[0,2]+s*axes[0,2]+t*axes[1,2]
        u,w,du,dw,eu,ew,idx,_=q[9:]
        pixels=textures[idx]
        # quad() normalizes a 16-unit UV square. The cooking pot uses a
        # 32-pixel atlas in that square. Preserve the earlier sample crops.
        tile=pixels.shape[1] if family in ('stove','topiary','peek','pup','pocket') else 16
        col=np.clip(((u+du*s+eu*t)*tile).astype(int),0,tile-1)
        row=np.clip(((w+dw*s+ew*t)*tile).astype(int),0,tile-1)
        # Animated overlays share a mesh with static materials (book pages,
        # cauldron feet). Advance only the current texture's available tiles.
        index=texture_frame % (pixels.shape[0]//tile) if texture_frame else 0
        rgba=pixels[row+tile*index,col]
        use=(s>=0)&(s<1)&(t>=0)&(t<1)&(z>zbuf[box])&(rgba[:,:,3]>96)
        zbuf[box][use]=z[use]
        rgb[box][use]=np.clip(rgba[use,:3]*(.69+.43*max(0,n@light)),0,255)
    return Image.fromarray(rgb).resize((SIZE,SIZE),Image.Resampling.LANCZOS)


def preview(shots, length, name, flipbook=False):
    tracks=[]
    for *_,delay,steps in shots:
        track=[0]*delay+[k for k,n in steps for _ in range(n)]
        assert len(track) < length
        tracks.append(track+[0]*(length-len(track)))
    frames=[]
    durations=[]
    prev=None
    for tick,states in enumerate(zip(*tracks,strict=True)):
        # The wing flipbook continues through both flight and resting poses.
        tile = tick//2%5 if flipbook else None
        if (states,tile)==prev:
            durations[-1]+=50
            continue
        prev=states,tile
        frames.append(Image.fromarray(np.hstack([np.asarray(frame(*shot[:4],k,tile)) for shot,k in zip(shots,states,strict=True)])))
        durations.append(50)
    dest=ROOT/'docs'/name
    frames[0].save(dest,save_all=True,append_images=frames[1:],loop=0,duration=durations,disposal=1)
    print(dest,len(frames),sum(durations))


if __name__=='__main__':
    preview(SHOTS, 106, "creek-preview.gif")
    preview(POND, 42, "pond-preview.gif")
    preview(BUTTERFLIES, 50, "butterfly-preview.gif", flipbook=True)
    preview(STOVE, 61, "stove-preview.gif")
