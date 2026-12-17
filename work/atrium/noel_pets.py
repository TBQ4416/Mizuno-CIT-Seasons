"""Four small winter companions. Generate the Bedrock client files from scratch."""
import json
from pathlib import Path

from PIL import Image


# Fur, guard hairs, muzzle and mittens, wool, wool shadow. Variant order is
# shared with the behaviour pack. Nothing here replaces a vanilla animal.
COATS = {
    'cat': (
        'c88351 925234 f6e0bd 9c343d 672734',
        '8d8a85 585256 f5e5cf 416f65 244c48',
        '494048 2d292f efd5af b27331 76462d',
    ),
    'rabbit': (
        'f1e5cf cfb9a0 fff0d8 a34c54 723a40',
        'b48b69 825842 f9dfbd 3a7675 285254',
        '887c79 594e4d f4dec6 796585 51455f',
    ),
    'fox': (
        'cd6938 683a30 ffe2bf 446853 314b3e',
        'e2ded4 908b94 fff4db a24446 6e343b',
        '6c6062 3e3336 f2dfc2 4a8384 335058',
    ),
    'wolf': (
        'c9884b 8c532f f5deba 416d65 294d49',
        '50474a 302a2b f0d3af a6353a 6e242e',
        'e4c797 b1875b fff0d6 49617b 324157',
    ),
}
TILE = 128


def _paint(species, role, side, x, y, w, h):
    """Local pixel coordinates. The muzzle and brow markings follow the face."""
    if role == 'face' and side == 'north':
        i = min(x, w-1-x)
        if species == 'fox':
            if y == 6 and 2 <= i <= 4 or (i == 1 and y == 5):
                return 'ink'
            if y >= 7 and (i <= 4 or y >= 9):
                return 'cream'
            if y == 5 and i in (3, 4):
                return 'dark'
        else:
            if i in (3,4) and 5 <= y <= 7:
                return 'light' if y == 5 and x in (3,w-5) else 'ink'
            if y == 8 and i in (1,2):
                return 'pink'
            if species == 'wolf':
                if y in (2,3) and i in (3,4) and (i != 3 or y == 3):
                    return 'cream'
                if y >= 9 or (i < 2 and y >= 6) or (i < 4 and y >= 8):
                    return 'cream'
            if species == 'rabbit' and i >= 6 and y >= 6:
                return 'cream'
            if species == 'cat':
                if i in (4,7) and y < 2+(i == 7):
                    return 'dark'
                if y in (5,8) and i <= 1:
                    return 'dark'
                if y in (9,10) and i in (1,2,3):
                    return 'whisker'
            if y >= h-2 or i >= 6 and y >= 8:
                return 'cream'
    elif role == 'ear':
        if side == 'north' and 0 < x < w-1 and 0 < y < h-1:
            return 'rose' if y > h*.6 else 'pink'
        if species == 'fox' and y <= 1:
            return 'dark'
    elif role in ('collar','wrap'):
        if y == h-1 or role == 'wrap' and x == 0:
            return 'edge'
        if role == 'wrap' and y == h-3 or role == 'collar' and x%6 == 2 and y == 1:
            return 'gold'
        return 'red'
    elif role == 'bell':
        return 'light' if x == 0 and y == 0 else 'brass' if y == h-1 else 'gold'
    elif role == 'muzzle':
        if side == 'north' and (y == h-2 and x in (w//2-1, w//2) or
                                y == h-1 and x in (w//2-2,w//2+1)):
            return 'whisker'
        return 'cream'
    elif role == 'lid':
        return 'ink' if y == h-2 else 'fur'
    elif role in ('flank','face','tail'):
        if species == 'cat' and ((role == 'tail' and y in (1,2,6,7)) or
                                 (role != 'tail' and x in (3,4,w-4) and y < h//2)):
            return 'dark'
        if role == 'flank' and y >= h*.72 and side != 'up':
            return 'cream'
    elif role not in ('fur','dark','cream'):
        return role
    return role if role in ('dark','cream') else 'fur'


class Model:
    def __init__(self, species):
        self.species = species
        self.tiles = {}
        self.x = self.y = self.high = 0
        self.bones = {}
        self.bone('root', [0,0,0], None)

    def bone(self, name, pivot, parent='root'):
        assert name not in self.bones and (not parent or parent in self.bones)
        self.bones[name] = dict(name=name, pivot=pivot)
        if parent:
            self.bones[name]['parent'] = parent

    def uv(self, role, side, width, height):
        w,h = max(1, round(width*2)), max(1, round(height*2))
        key = role, side if side in ('north','up') else 'side', w, h
        if key not in self.tiles:
            if self.x+w+1 > TILE:
                self.x = 0
                self.y += self.high+1
                self.high = 0
            assert self.y+h < TILE, (self.species, key, self.y)
            self.tiles[key] = (self.x, self.y)
            self.high = max(h, self.high)
            self.x += w+1
        return dict(uv=list(self.tiles[key]), uv_size=[w,h])

    def box(self, bone, x, y, z, w, h, d, role='fur'):
        # Centre on x,z and rest on the y plane. The face points north (-z).
        uv = {side:self.uv(role, side, w if j<2 else d if j<4 else w, h if j<4 else d)
              for j,side in enumerate(('north','south','west','east','up','down'))}
        cube = dict(origin=[x-w/2,y,z-d/2], size=[w,h,d], uv=uv)
        self.bones[bone].setdefault('cubes', []).append(cube)

    def texture(self, coat):
        p = dict(zip(('fur','dark','cream','red','edge'),coat.split()))
        p.update(ink='2b2222', light='fff2d4', whisker='805143', rose='ba7064',
                 pink='de9a86', gold='ecb955', brass='a96935')
        atlas = Image.new('RGBA', (TILE,TILE), (0,0,0,0))
        for (role,side,w,h),(u,v) in self.tiles.items():
            for y in range(h):
                for x in range(w):
                    code = _paint(self.species, role, side, x, y, w, h)
                    # Clusters of two or three pixels in the coat, clean eyes.
                    shade = (0,4,0,-4,-6,2,3)[(x//2+5*y+u+v+x*y//5)%7]
                    if code in ('fur','cream','dark'):
                        shade += 3 if y == 0 else -8 if y == h-1 else 0
                    rgb = bytes.fromhex(p[code])
                    atlas.putpixel((u+x,v+y), (*[min(255,max(0,c+shade)) for c in rgb],255))
        return atlas


def _head(m, x, y, z):
    s = m.species
    rabbit, fox, dog = s=='rabbit', s=='fox', s=='wolf'
    depth = 5 if rabbit else 6
    width = 7 if rabbit else 8
    height = 5 if rabbit else 6
    front = z-depth/2
    m.bone('head',[x,y+1,z+.9])
    m.box('head',x,y,z,width,height,depth,'face')
    muzzle = 2 if dog or fox else 1
    m.box('head',x,y+.15,front-muzzle/2,4 if dog or fox else 3,2 if not rabbit else 1.5,muzzle,'muzzle')
    m.box('head',x,y+(.96 if rabbit else 1.49),front-muzzle-.18,
          1.5 if dog or fox else 1,.86 if dog or fox else .59,.48,
          'ink' if dog or fox else 'rose')
    if not fox:
        m.bone('blink',[x,y+2.6,front],'head')
    for side,ear in ((-1,'ear_r'), (1,'ear_l')):
        dx = width/2-2
        if not fox:
            m.box('blink',x+dx*side,y+height-4.1,front+.14,1.38,1.75,.12,'lid')
        ex = x+side*(1.78 if rabbit else 2.42)
        m.bone(ear,[ex,y+height-.28,z+.65],'head')
        if rabbit:
            m.box(ear,ex,y+height-.3,z+.65,2.05,5.45,1.5,'ear')
            m.box(ear,ex,y+height+5.15,z+.65,1.45,.52,1.42)
        else:
            m.box(ear,ex,y+height-.26,z+.65,2.52,2.4,2,'ear')
            m.box(ear,ex+side*.25,y+height+2.14,z+.65,1.58,.74,1.91,'dark' if fox else 'fur')


def _pet(s):
    m = Model(s)
    b = m.box
    if s == 'fox':
        # The head is pillowed on tucked forelegs; the brush curls to the nose.
        b('root',-.4,.2,1.6,10.1,4.81,6.8,'flank')
        b('root',-1.4,0,-2.9,6.6,1.46,4.2,'dark')
        b('root',-3.5,.6,.1,4.35,3.4,6.2)
        _head(m,-1.69,1.28,-2.42)
        m.bone('tail',[3.2,2.5,3.9])
        b('tail',4.49,.3,-.47,3.86,4.36,8.92,'flank')
        b('tail',4.2,.58,-5.93,3.76,3.56,2.22,'cream')
        b('tail',2.63,.87,-6.05,1.93,2.8,2.1,'cream')
        return m
    rabbit, cat = s=='rabbit', s=='cat'
    if rabbit:
        b('root',0,.74,1.12,5.5,5.46,6.22,'flank')
        b('root',0,.83,-1.68,3.52,4.55,1.28,'cream')
        b('root',0,2.12,4.61,2.75,2.62,2.4,'cream')
        for side in (-1,1):
            b('root',side*2.43,.33,1.41,2.41,3.45,3.93)
            b('root',side*2.47,0,.2,2.03,1.24,3.7,'cream')
            b('root',side*1.13,0,-2.36,1.55,1.57,2.01,'cream')
        b('root',0,4.04,-.53,5.9,1.29,4.96,'collar')
        b('root',-2.15,2.17,-3.12,1.48,2.57,.8,'wrap')
        _head(m,0,5.02,-1.57)
        return m
    b('root',0,.88,1,5.97,6.51,6.61,'flank')
    b('root',0,1.8,-2.24,3.7,4.69,1.2,'cream')
    for side in (-1,1):
        b('root',side*2.48,.21,1.72,2.71,4.17,4.58,'flank')
        b('root',side*2.76,0,-.1,2,1.3,3.24,'cream')
        leg = 'arm' if side < 0 else 'leg'
        m.bone(leg,[side*1.48,4.96,-2.2])
        b(leg,side*1.48,1.32,-2.53,1.91,3.84,2.11)
        b(leg,side*1.48,0,-2.8,1.95,1.34,2.58,'cream')
    b('root',0,5.35,-.32,6.54,1.51,5.92,'collar')
    b('root',0,4.45,-3.46,1.35,1.42,.94,'bell')
    if not cat:
        b('root',2.25,2.97,-3.46,1.67,3.16,.76,'wrap')
    _head(m,0,6.58,-1.94)
    m.bone('tail',[-2.05,1.75,3.73])
    if cat:
        b('tail',-3.93,1.18,4.21,4.55,1.92,1.91)
        b('tail',-5.7,2.54,4.24,1.91,5.47,1.98,'tail')
        b('tail',-5.44,8.01,4.21,2.2,1.76,1.93,'cream')
    else:
        b('tail',-3.43,1.63,4.21,4.56,2.4,2.48)
        b('tail',-5.12,3.44,4.32,2.52,4.58,2.56,'tail')
        b('tail',-3.87,7.71,4.31,3.19,2.14,2.48)
        b('tail',-2.65,6.51,4.47,2.27,2.28,2.43,'cream')
    return m


def _idle(s):
    bones = {}

    def keys(bone, action, frames):
        assert frames[0][0]==0 and frames[-1][0]==6 and frames[0][1:]==frames[-1][1:]
        bones.setdefault(bone,{})[action] = {str(round(float(t),3)):[x,y,z] for t,x,y,z in frames}

    keys('head','position',[(t,0,.13*(t%2),0) for t in range(7)])
    if s != 'fox':
        keys('blink','position',[(t,0,0,-.26*on) for t,on in
             ((0,0),(1.29,0),(1.32,1),(1.45,1),(1.48,0),(4.8,0),(4.83,1),(4.97,1),(5,0),(6,0))])
    if s == 'rabbit':
        keys('root','position',[(t,0,height,0) for t,height in
             ((0,0),(2.5,0),(2.62,.93),(2.74,1.32),(2.85,1.04),(2.99,0),(6,0))])
        keys('root','rotation',[(0,0,0,0),(2.25,0,0,0),(2.5,3,0,0),(2.67,-6,0,0),
                                (2.9,4,0,0),(3.14,0,0,0),(6,0,0,0)])
        keys('head','rotation',[(0,0,0,0),(.63,1,13,5),(2,0,0,0),(3.85,-4,-16,-7),(5.2,1,-11,0),(6,0,0,0)])
    elif s == 'fox':
        keys('head','rotation',[(0,0,0,4),(2,2,2,5),(4,0,0,4),(5,1,0,3),(6,0,0,4)])
        keys('tail','rotation',[(0,0,0,0),(2,1,1,0),(3,0,0,0),(3.28,3,-3,2),(3.6,0,0,0),(6,0,0,0)])
    elif s == 'cat':
        keys('head','rotation',[(0,0,0,0),(.88,1,16,3),(1.53,0,3,0),(2.1,10,-11,-9),
                                (2.67,5,-12,-14),(3.12,12,-9,-10),(3.65,4,-13,-14),(4.2,0,0,0),(6,0,0,0)])
        keys('arm','rotation',[(0,0,0,0),(1.65,0,0,0),(2.1,-111,0,0),(2.66,-121,0,0),
                               (3.12,-104,0,0),(3.65,-121,0,0),(4.15,0,0,0),(6,0,0,0)])
        keys('tail','rotation',[(0,0,0,0),(1.5,12,0,9),(3,0,0,0),(4.5,-8,0,-7),(6,0,0,0)])
    else:
        keys('head','rotation',[(0,0,0,0),(.8,0,8,0),(1.53,-8,10,17),(2.63,-8,10,17),
                                (3.12,-6,-8,-13),(4.8,-3,-9,-9),(5.6,0,0,0),(6,0,0,0)])
        keys('tail','rotation',[(i/8,0,(0,18,0,-18)[i%4],(0,6,0,-6)[i%4]) for i in range(49)])
    for sign,ear in ((-1,'ear_r'), (1,'ear_l')):
        k = 1.72 if sign>0 else 3.92
        spread = 12 if s=='rabbit' else 5
        keys(ear,'rotation',[(t,turn,0,sign*(spread+angle)) for t,turn,angle in
             ((0,0,0),(k,0,0),(k+.12,8,16),(k+.29,0,1),(k+.43,5,9),(k+.68,0,0),(6,0,0))])
    return dict(loop=True, animation_length=6, bones=bones)


def _save(path, doc):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(doc,separators=(',',':')),encoding='utf8')


def write_pets(rp:Path):
    for s,coats in COATS.items():
        stem = 'noel_pet_'+s
        geo = 'geometry.seasons.'+stem
        controller = 'controller.render.seasons.'+stem
        motion = 'animation.seasons.'+stem+'.idle'
        model = _pet(s)
        animation = _idle(s)
        assert animation['bones'].keys() <= model.bones.keys()
        shape = dict(description=dict(identifier=geo,texture_width=TILE,texture_height=TILE,
                                     visible_bounds_width=2,visible_bounds_height=2,visible_bounds_offset=[0,.55,0]),
                     bones=list(model.bones.values()))
        _save(rp/'models/entity'/f'{stem}.geo.json',
              {'format_version':'1.12.0','minecraft:geometry':[shape]})
        _save(rp/'animations'/f'{stem}.animation.json',
              {'format_version':'1.8.0','animations':{motion:animation}})
        textures = {}
        for j,coat in enumerate(coats):
            resource = f'textures/entity/seasons/{stem}_{j}'
            path = rp/(resource+'.png')
            path.parent.mkdir(parents=True,exist_ok=True)
            model.texture(coat).save(path)
            textures[f'coat_{j}'] = resource
        desc = dict(identifier='seasons:'+s,materials={'default':'entity_alphatest'},
                    textures=textures,geometry={'default':geo},animations={'idle':motion},
                    scripts={'animate':['idle']},render_controllers=[controller])
        _save(rp/'entity'/f'{stem}.entity.json',
              {'format_version':'1.10.0','minecraft:client_entity':{'description':desc}})
        rc = dict(arrays={'textures':{'Array.coats':['Texture.'+key for key in textures]}},
                  geometry='Geometry.default',materials=[{'*':'Material.default'}],
                  textures=['Array.coats[query.variant]'])
        _save(rp/'render_controllers'/f'{stem}.json',
              {'format_version':'1.10.0','render_controllers':{controller:rc}})


def _preview(folder):
    """Rasterise the emitted meshes, UVs and nested keyframes in a contact sheet."""
    import itertools
    import math
    import numpy as np

    rp = folder/'rp'
    write_pets(rp)
    faces = {'west':[2,3,1,0],'east':[7,6,4,5],'down':[1,5,4,0],
             'up':[2,6,7,3],'north':[6,2,0,4],'south':[3,7,5,1]}
    width,height = 264,226
    yy,xx = np.mgrid[:height,:width]+.5
    base = np.array([234,223,198.])-yy[:,:,None]/height*[13,18,24]
    base -= np.exp(-((xx-width/2)/66)**2-((yy-height+40)/18)**2)[:,:,None]*[47,46,47]
    sheet = Image.new('RGB',(width*3+16,height*4+20),'#63513d')

    def read(path):
        return json.loads(path.read_text('utf8'))

    def transform(verts,bone,anim,t):
        def sample(attr):
            keys = anim.get(bone['name'],{}).get(attr)
            if not keys:
                return [0]*3
            times = [float(i) for i in keys]
            assert times==sorted(times)
            return [np.interp(t,times,a) for a in zip(*keys.values())]
        pivot = np.array(bone['pivot'])*[-1,1,1]
        verts = verts-pivot
        for i,degrees in enumerate(sample('rotation')):
            a = math.radians(degrees*(1 if i==2 else -1))
            j,k = (i+1)%3,(i+2)%3
            verts[:,j],verts[:,k] = (math.cos(a)*verts[:,j]-math.sin(a)*verts[:,k],
                                     math.sin(a)*verts[:,j]+math.cos(a)*verts[:,k])
        return verts+pivot+np.array(sample('position'))*[-1,1,1]

    for row,s in enumerate(COATS):
        stem='noel_pet_'+s
        desc=read(rp/'entity'/f'{stem}.entity.json')['minecraft:client_entity']['description']
        model=read(rp/'models/entity'/f'{stem}.geo.json')['minecraft:geometry'][0]
        anim=read(rp/'animations'/f'{stem}.animation.json')['animations'][desc['animations']['idle']]['bones']
        assert model['description']['identifier']==desc['geometry']['default']
        rc=read(rp/'render_controllers'/f'{stem}.json')['render_controllers'][desc['render_controllers'][0]]
        assert rc['arrays']['textures']['Array.coats']==['Texture.coat_'+str(i) for i in range(3)]
        bones={b['name']:b for b in model['bones']}
        for col in range(3):
            t=(.01,2.68,3.38)[col]
            eye=np.array(((-.37,.13,.5)[col],.31,-1))
            eye/=np.linalg.norm(eye)
            right=np.cross([0,1,0],eye)
            right/=np.linalg.norm(right)
            cam=np.stack((right,-np.cross(eye,right),eye),axis=1)
            tex=np.asarray(Image.open(rp/(desc['textures']['coat_'+str(col)]+'.png')))
            raw=base.copy()
            depth=np.full((height,width),-np.inf)
            for bone in model['bones']:
                for cube in bone.get('cubes',[]):
                    x,y,z=cube['origin']
                    w,h,d=cube['size']
                    xyz=np.array(list(itertools.product((-x-w,-x),(y,y+h),(z,z+d))),float)
                    parent=bone
                    while parent:
                        xyz=transform(xyz,parent,anim,t)
                        parent=bones.get(parent.get('parent'))
                    verts=xyz@cam*(12 if s=='fox' else 10.7)+[width/2,height-(55 if s=='fox' else 36),0]
                    for side,idx in faces.items():
                        p=verts[idx]
                        a,b=p[1]-p[0],p[3]-p[0]
                        n=np.cross(a,b)
                        if n[2]<.001:
                            continue
                        u,v=cube['uv'][side]['uv']
                        du,dv=cube['uv'][side]['uv_size']
                        assert tex[v:v+dv,u:u+du,3].min()==255 and u+du<=TILE and v+dv<=TILE
                        x1,y1=np.maximum(0,np.floor(p[:,:2].min(0))).astype(int)
                        x2,y2=np.minimum([width,height],np.ceil(p[:,:2].max(0))).astype(int)
                        sl=np.s_[y1:y2,x1:x2]
                        q=np.stack((xx[sl],yy[sl]),axis=2)-p[0,:2]
                        l,m=(q@np.linalg.inv(np.array([a[:2],b[:2]]))).transpose(2,0,1)
                        zbuf=p[0,2]+l*a[2]+m*b[2]
                        use=(l>=0)&(m>=0)&(l<1)&(m<1)&(zbuf>depth[sl])
                        shade=.73+.27*abs(n/np.linalg.norm(n)@cam.T@[-.38,.81,-.43])
                        raw[sl][use]=tex[v+(dv*m[use]).astype(int),u+(du*l[use]).astype(int),:3]*shade
                        depth[sl][use]=zbuf[use]
            sheet.paste(Image.fromarray(raw.astype('uint8')),(4+col*(width+4),4+row*(height+4)))
    sheet.save(folder/'companions.png')


if __name__=='__main__':
    _preview(Path(__file__).parent/'build/noel/petsdemo')
