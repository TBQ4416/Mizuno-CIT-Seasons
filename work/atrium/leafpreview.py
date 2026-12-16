"""Orthographic comparison from the pack's models, Mizuno atlas and live visibility masks.
Run after tools/project.py textures. Uses the same face order and UVs as the museum renderer.
"""
import itertools
import json
import re
import numpy as np
from common import BP, ROOT, Image, ImageDraw, ImageFont, bp
from viewmesh import cube, faces, quad, readgeo, tex, textures, tri, turn
from leafart import FORMS, SIDES


OFFSETS = ((-1,0,0), (1,0,0), (0,-1,0), (0,1,0), (0,0,-1), (0,0,1))
# Position -> decoration, yaw and roll in 22.5 degree steps. Both panels use identical poses.
SCENE = {(0,1,0):(1,0,0), (0,0,0):(0,0,0), (1,0,0):(1,2,14), (2,0,0):(2,0,0)}
W, H = 860, 650


def geometry(masks):
    tri.clear()
    for pos, (form, yaw, roll) in SCENE.items():
        origin = np.asarray(pos, dtype=float)
        neighbours = [tuple(origin+d) in SCENE for d in OFFSETS]
        start = len(tri)
        cube({side:'leaves_oak' for side, covered in zip(SIDES, neighbours) if not covered})
        for i in range(start, len(tri)):
            tri[i] = (*(origin + tri[i][:3]), *tri[i][3:-1], True)
        hidden = 0
        if masks is not None:
            for covered, bits in zip(neighbours, masks[form][roll*16+yaw], strict=True):
                if covered:
                    hidden |= bits
        key = FORMS[form]
        mats = bp(key)['components']['minecraft:material_instances']
        model = readgeo('geometry.mzc.'+key)
        root, = model['bones']
        for index, c in enumerate(root['cubes']):
            if hidden & (1 << index):
                continue
            x,y,z = c['origin']
            w,h,d = c['size']
            vertices = np.array(list(itertools.product((-x-w,-x), (y,y+h), (z,z+d))), float)
            for rotation in ([0,0,-22.5*roll], [0,22.5*yaw,0]):
                vertices = turn(vertices, {'rotation':rotation, 'pivot':[0,8,0]})
            vertices = vertices/16 + origin + [.5,0,.5]
            for side, face in c['uv'].items():
                texture = tex(mats[face.get('material_instance','*')]['texture'])
                u,v = face['uv']
                du,dv = face['uv_size']
                uv = (u+du,v+dv,u,v) if side in ('up','down') else (u,v,u+du,v+dv)
                quad(vertices[faces[side]], texture, uv, face.get('uv_rotation',0)//90)
    return tri


def unit(v):
    return v / np.linalg.norm(v)


def render(masks):
    eye = unit([.36,.30,1])
    right = unit(np.cross([0,1,0], eye))
    camera = np.stack([right, -np.cross(eye,right), eye], axis=1) * 222
    sunlight = unit([-.55,1,.61])
    zbuf = np.full((H,W), -np.inf)
    yy,xx = np.mgrid[:H,:W]
    rgb = np.zeros((H,W,3),np.uint8)
    rgb[:] = np.array([250,246,233]) - (yy/H)[:,:,None]*[8,11,15]
    def project(p):
        return (p-[1.5,1,.5]) @ camera + [W/2,H*.48,0]
    for p in SCENE:
        if p[1] != 0:
            continue
        x,y,_ = project(np.array(p)+[.53,0,.53])
        density = np.exp(-((xx-x)/153)**2-((yy-y)/53)**2)
        rgb[:] = rgb * (1-.19*density[:,:,None])
    for q in geometry(masks):
        point,a,b = np.array(q[:9]).reshape(3,3)
        normal = unit(np.cross(b,a))
        inside = normal @ eye <= 1e-6
        if inside and not q[-1]:
            continue
        corners = project(np.array([point, point+a, point+a+b, point+b]))
        x0,y0 = np.maximum(0,np.floor(corners[:,:2].min(axis=0)).astype(int))
        x1,y1 = np.minimum([W,H],np.ceil(corners[:,:2].max(axis=0)).astype(int))
        if x0>=x1 or y0>=y1:
            continue
        box = np.s_[y0:y1,x0:x1]
        offsets = np.stack([xx[box]+.5,yy[box]+.5],-1)-corners[0,:2]
        axes = corners[[1,3]]-corners[0]
        s,t = (offsets @ np.linalg.inv(axes[:,:2])).transpose(2,0,1)
        z = corners[0,2]+s*axes[0,2]+t*axes[1,2]
        use = (s>=0)&(s<1)&(t>=0)&(t<1)&(z>zbuf[box])
        if not np.any(use):
            continue
        u,v,du,dv,eu,ev,idx,_ = q[9:]
        texels = textures[idx]
        h,w = texels.shape[:2]
        tx = np.clip(((u+s*du+t*eu)*w).astype(int),0,w-1)
        ty = np.clip(((v+s*dv+t*ev)*h).astype(int),0,h-1)
        rgba = texels[ty,tx]
        use &= rgba[:,:,3]>96
        zbuf[box][use] = z[use]
        light = .52 if inside else .66+.47*max(0,normal @ sunlight)
        rgb[box][use] = np.clip(rgba[use,:3]*light,0,255)
    return rgb


def preview(masks):
    page = Image.fromarray(np.hstack([render(None),render(masks)]))
    pen = ImageDraw.Draw(page)
    title = ImageFont.truetype('msyhbd.ttc',39)
    caption = ImageFont.truetype('msyh.ttc',26)
    for start,label,note,color in [
            (0,'全部显示','相接处的彩球穿入树叶','#8a3928'),
            (W,'自动隐藏','外侧彩球保持原位','#2c5537')]:
        center = start+W-265
        pen.text((center,104),label,color,font=title,anchor='mm')
        pen.text((center,164),note,'#68573d',font=caption,anchor='mm')
    pen.line((W,35,W,H-68),'#d7c8ae',width=2)
    for sign in (-1,1):
        pen.line((W+sign*170,H-37,W+sign*372,H-37),'#ccb895',width=2)
    pen.text((W,H-37),'圣诞彩球 · 离线模型预览','#746247',font=caption,anchor='mm')
    page.save(ROOT/'docs/leaf-preview.png')


if __name__ == '__main__':
    raw = (BP/'scripts/leaf_data.js').read_text('utf8')
    masks = json.loads(re.search(r'export const masks\s*=\s*(\[.*?\]);',raw,re.S)[1])
    preview(masks)
