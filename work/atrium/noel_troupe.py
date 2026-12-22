"""Project the map’s animated box models into the theatre and street previews."""
from functools import lru_cache
import math
from common import OUT
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation
from noel_cast import Tailor, sample
from noel_spots import DANCERS

EYE = (.5, 10.85, -155.95)
AIM = (.5, 11.85, -172)
FOV = 74
W,H = 960,540
FORWARD = np.subtract(AIM,EYE)
FORWARD /= np.linalg.norm(FORWARD)
FOCUS = H/(2*math.tan(math.radians(FOV/2)))
AA = 3


def panels(cube, cloth):
    """Expand the six box-UV faces into textured quads at pixel boundaries."""
    w,h,d=cube['size']
    u,v=cube['uv']
    grow=cube.get('inflate',0)
    start=np.array(cube['origin'])-grow
    unit=(np.array(cube['size'])+2*grow)/cube['size']
    for p,du,dv,a,b,s,t,shade in [
        ((0,h,0),(1,0,0),(0,-1,0),w,h,u+d,v+d,1.10),
        ((w,h,d),(-1,0,0),(0,-1,0),w,h,u+2*d+w,v+d,.72),
        ((0,h,d),(0,0,-1),(0,-1,0),d,h,u,v+d,.82),
        ((w,h,0),(0,0,1),(0,-1,0),d,h,u+d+w,v+d,.92),
        ((0,h,d),(1,0,0),(0,0,-1),w,d,u+d,v,1.12),
        ((0,0,0),(1,0,0),(0,0,1),w,d,u+d+w,v,.72)]:
        y,x=np.indices((b,a)).reshape(2,-1)
        tl=p+x[:,None]*du+y[:,None]*dv
        points=np.stack([tl,tl+du,tl+du+dv,tl+dv],axis=1)*unit+start
        color=cloth[t+y,s+x]
        ok=color[:,3]>0
        yield points[ok],np.uint8(np.clip(color[ok,:3]*[shade,shade*.96,shade*.90],0,255))


@lru_cache(None)
def suit(i):
    t=Tailor(i)
    model=t.make()
    cloth=np.asarray(t.img.convert("RGBA"))
    parts={}
    for bone in model['bones']:
        cells=[pair for cube in bone.get('cubes',[]) for pair in panels(cube,cloth)]
        if cells:
            parts[bone['name']]=[np.concatenate(c) for c in zip(*cells)]
    return model['bones'],parts


def draw(i,mode,tick):
    return project(i, DANCERS[i-18][:3], sample(i,mode,tick/20))


def project(i,point,pose,yaw=0,eye=EYE,forward=FORWARD,right=np.array([1.,0.,0.]),focus=FOCUS):
    bones,parts=suit(i)
    pos=np.array(point,float)
    pos[1]-=63
    up=np.cross(right,forward)
    orient=Rotation.from_euler("y",-yaw,degrees=True).as_matrix()
    matrices={None:np.eye(4)}
    faces,colors=[],[]
    for bone in bones:
        k=bone['name']
        move=pose.get(k,{})
        pivot=np.array(bone['pivot'])
        local=np.eye(4)
        r=Rotation.from_euler('xyz',move.get('rotation',[0,0,0]),degrees=True).as_matrix()
        local[:3,:3]=r
        local[:3,3]=pivot+move.get('position',[0,0,0])-r@pivot
        mat=matrices[k]=matrices[bone.get('parent')]@local
        if k not in parts:
            continue
        points,cloth=parts[k]
        rel=(points@mat[:3,:3].T+mat[:3,3])*[1/16,1/16,-1/16]
        rel=rel@orient.T+(pos-eye)
        depth=rel@forward
        sx=W/2+(rel@right)*focus/depth
        sy=H/2-(rel@up)*focus/depth
        visible=(sx[:,1]-sx[:,0])*(sy[:,3]-sy[:,0])>(sy[:,1]-sy[:,0])*(sx[:,3]-sx[:,0])
        faces.append(np.column_stack((depth[visible].mean(axis=1),
                                      np.stack((sx[visible],sy[visible]),axis=-1).reshape(-1,8))))
        colors.append(cloth[visible])
    rows=np.concatenate(faces)
    colors=np.concatenate(colors)
    lo=np.floor(rows[:,1:].reshape(-1,2).min(axis=0)).astype(int)-1
    hi=np.ceil(rows[:,1:].reshape(-1,2).max(axis=0)).astype(int)+1
    # A dancing couple may pass through the edge of a wide camera shot.
    if (hi<=0).any() or (lo>=[W,H]).any():
        return Image.new("RGBA",(1,1)),(0,0)
    art=Image.new("RGBA",tuple((hi-lo)*AA))
    painter=ImageDraw.Draw(art)
    polys=((rows[:,1:].reshape(-1,4,2)-lo)*AA).round().astype(int).reshape(-1,8)
    for n in np.argsort(-rows[:,0]):
        painter.polygon(polys[n].tolist(),fill=tuple(colors[n]))
    return art.resize(tuple(hi-lo),Image.Resampling.LANCZOS),tuple(lo)


@lru_cache(None)
def cast(mode,tick):
    return [draw(i,mode,tick) for i in range(18,22)]


_CUES = ((2752,2),(1984,4),(1216,3),(448,1),(0,0))


def perform(frame,tick):
    if not 0<=tick<2880:
        return
    start,mode=next((t,m) for t,m in _CUES if tick>=t)
    mode={3:0,4:1}.get(mode,mode)
    delta=tick-start
    step=min(delta,128) if mode==2 else delta%(64 if mode==0 else 32)
    for player,where in cast(mode,step):
        frame.paste(player,where,player)


def couples(job):
    tick,line=job
    if not 0<=tick<2880:
        return []
    start,mode=next((t,m) for t,m in _CUES if tick>=t)
    def draw_one(i):
        x,y,z,yaw=line[i]
        return project(58+i, (x,y,z), sample(58+i,mode,(tick-start)/20), yaw)
    return [draw_one(i) for i in sorted(range(len(line)),key=lambda j:line[j][2])]


def street():
    # The west pair pass each other in front of the square on their first
    # straight stretch. Use their route clock, lanes and walk keyframes.
    from noel_spots import WALK
    import noel_views as nv
    eye,aim,fov=(-29,2.48,-3.3),(-16,4.2,-.7),58
    forward=np.subtract(aim,eye)
    forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0,1,0])
    right/=np.linalg.norm(right)
    focus=H/(2*math.tan(math.radians(fov/2)))
    base=nv.frame(eye,aim,fov,width=W,aa=3,quality=1,daylight=.12,exp=1.12,fog=.0005)
    path=WALK[0]
    length=sum(math.dist(a,b) for a,b in zip(path,path[1:]))
    walk=round(length*20/1.5)
    half=walk+58
    tick=576
    queue=[]
    for side in range(2):
        t=(tick+side*.85*half)%(2*half)
        delta=length*min(1,(t%half)/walk)
        distance=length-delta if t>=half else delta
        assert distance<path[1][0]-path[0][0]
        x,y,z=path[0]
        point=(x+distance,y,z+.48-side*.96)
        yaw=90 if t>=half else -90
        phase=math.tau*t/20
        a,b=math.sin(phase),math.cos(phase)
        pose={'root':{'position':[0,.43*abs(a),0]},
              'body':{'rotation':[2,3.5*b,0]}, 'head':{'rotation':[0,-3.5*b,0]}}
        for name,sign in [('right',-1),('left',1)]:
            pose[name+'Leg']={'rotation':[sign*28*a,0,0]}
            pose[name+'Arm']={'rotation':[-sign*21*a,0,sign*5]}
        sprite,xy=project(22+side,point,pose,yaw,eye,forward,right,focus)
        rel=np.subtract(point,eye)-[0,63,0]
        scale=focus/(rel@forward)
        cx=W/2+rel@right*scale
        cy=H/2-rel@np.cross(right,forward)*scale
        queue.append((scale,sprite,xy,cx,cy))
    for scale,art,xy,cx,cy in sorted(queue):
        shadow=Image.new('RGBA',base.size)
        ImageDraw.Draw(shadow).ellipse((cx-.42*scale,cy-.11*scale,cx+.42*scale,cy+.11*scale),fill=(46,24,13,86))
        base.paste(shadow,mask=shadow)
        base.paste(art,xy,art)
    base.save(OUT/'Christmas_street.jpg',quality=94,subsampling=0)


if __name__=='__main__':
    street()
