"""Render the shipped block bones, UVs and material instances on three supports."""
from common import BP, ROOT, WORK, Image, ImageDraw, ImageFont, read
from viewmesh import custom, textures, tri
import numpy as np

ORDER = ("spruce_leaves_3", "spruce_leaves_3a", "painting_decor_16",
         "painting_decor_16a", "lily_of_the_valley_0", "glowstone_0")
W, H = 296, 204


def unit(v):
    return v / np.linalg.norm(v)


def check_faces():
    """Check the visible quads after resolving actual BP permutations."""
    cases = 0
    for key in ORDER:
        face_count = None
        for i, direction in enumerate(("north", "east", "south", "west")):
            for surface in range(6):
                for turn in range(4):
                    for lit in ((True, False) if key == "glowstone_0" else (True,)):
                        tri.clear()
                        state = {"mzc:surface":surface, "mzc:turn":turn,
                                 "minecraft:cardinal_direction":direction, "mzc:lit":lit}
                        _, light = custom(key, state)
                        if key == "glowstone_0":
                            assert light == (14 if lit else 0)
                        if face_count is None:
                            face_count = len(tri)
                        assert len(tri) == face_count > 0, (key, state)
                        if surface:
                            points = []
                            for q in tri:
                                p, a, b = np.array(q[:9]).reshape(3, 3)
                                points.extend((p, p+a, p+b, p+a+b))
                            x, y, z = np.array(points).T
                            depth = 1-y if surface == 1 else (z, 1-x, 1-z, x)[i]
                            assert abs(min(depth)) < .001, (key, state, min(depth))
                        cases += 1
    print(cases, "surface and light combinations verified")


def render(key, surface):
    tri.clear()
    state = {"mzc:surface":surface, "mzc:turn":0, "minecraft:cardinal_direction":"north", "mzc:lit":True}
    custom(key, state)
    eye = unit([.36, (.95, -.95, .24)[surface], 1.])
    right = unit(np.cross([0,1,0], eye))
    camera = np.stack([right, -np.cross(eye,right), eye], axis=1) * 126
    light = unit([-.4, -.74 if surface == 1 else .74, 1.])
    zbuf = np.full((H,W), -np.inf)
    yy,xx = np.mgrid[:H,:W]
    rgb = np.full((H,W,3), [249,247,241], dtype=np.uint8)
    centre = np.array([.5, (.35,.65,.5)[surface], .22 if surface == 2 else .5])

    def project(p):
        return (p-centre) @ camera + [W/2,H/2,0]

    # A pale, untextured backing tile makes the contact plane visible.
    axis = 2 if surface == 2 else 1
    face = 1 if surface == 1 else 0
    origin = np.array([-.14,-.14,-.14])
    origin[axis] = face
    far = origin.copy()
    far[3-axis] += 1.28
    surface_points = [origin, origin+[1.28,0,0], far+[1.28,0,0], far]
    corners = project(np.array(surface_points))
    u,v = ((np.stack([xx,yy],-1)-corners[0,:2]) @
           np.linalg.inv((corners[[1,3]]-corners[0])[:,:2])).transpose(2,0,1)
    tile = (u>=0)&(v>=0)&(u<=1)&(v<=1)
    rgb[tile] = [224,220,205]
    rgb[tile & (np.minimum.reduce([u,v,1-u,1-v])<.012)] = [205,198,178]
    zbuf[tile] = (corners[0,2]+u*(corners[1,2]-corners[0,2])+v*(corners[3,2]-corners[0,2]))[tile]-.01
    shadow = np.zeros_like(tile)
    for shade in (True,False):
        for q in tri:
            p,a,b = np.array(q[:9]).reshape(3,3)
            normal = unit(np.cross(b,a))
            inside = normal @ eye <= 1e-6
            if not shade and inside and not q[-1]:
                continue
            points = np.array([p,p+a,p+a+b,p+b])
            if shade:
                points -= (points[:,axis:axis+1]-face) * light / light[axis]
            corners = project(points)
            x0,y0 = np.maximum(0,np.floor(corners[:,:2].min(axis=0)).astype(int))
            x1,y1 = np.minimum([W,H],np.ceil(corners[:,:2].max(axis=0)).astype(int))
            axes = corners[[1,3]]-corners[0]
            if x1<=x0 or y1<=y0 or abs(np.linalg.det(axes[:,:2]))<1e-6:
                continue
            box = np.s_[y0:y1,x0:x1]
            delta = np.stack([xx[box]+.5,yy[box]+.5],-1)-corners[0,:2]
            s,t = (delta @ np.linalg.inv(axes[:,:2])).transpose(2,0,1)
            z = corners[0,2]+s*axes[0,2]+t*axes[1,2]
            u,v,du,dv,eu,ev,idx,_ = q[9:]
            texture = textures[idx]
            h,w = texture.shape[:2]
            tx = np.clip(((u+s*du+t*eu)*w).astype(int),0,w-1)
            ty = np.clip(((v+s*dv+t*ev)*h).astype(int),0,h-1)
            rgba = texture[ty,tx]
            use = (s>=0)&(s<1)&(t>=0)&(t<1)&(rgba[:,:,3]>96)
            if shade:
                shadow[box] |= use & tile[box]
                continue
            use &= z>zbuf[box]
            zbuf[box][use] = z[use]
            gain = .76+.31*max(0,normal @ light)
            rgb[box][use] = np.clip(rgba[use,:3]*gain,0,255)
        if shade:
            rgb[shadow] = rgb[shadow]*.80
    return Image.fromarray(rgb)


def preview():
    catalog = read(WORK/"CAT.json")
    version = ".".join(map(str,read(BP/"manifest.json")["header"]["version"]))
    page = Image.new("RGB",(3*W+258,6*H+196),"#f9f7f1")
    pen = ImageDraw.Draw(page)
    def label(x,y,text,size=20,color="#214d41",bold=False,anchor="lm"):
        font = ImageFont.truetype("msyhbd.ttc" if bold else "msyh.ttc",size)
        pen.text((x,y),text,font=font,fill=color,anchor=anchor)
    label(34,45,"水野装饰  /  三面放置",31,bold=True)
    label(page.width-28,45,"生活装饰  "+version+"     ·     模型预览",18,"#80674b",anchor="rm")
    pen.rectangle((26,86,page.width-26,137), fill="#214d41")
    label(44,111,"装饰",21,"white",True)
    for i,tag in enumerate(("平放  ·  点上表面","贴墙  ·  点侧面","贴顶  ·  点底面")):
        label(230+W*(i+.5),111,tag,20,"white",True,"mm")
    for row,k in enumerate(ORDER):
        y = 139+row*H
        label(43,y+H/2-13,catalog[k]["zh"],22,bold=True)
        label(43,y+H/2+21,k,15,"#796c5c")
        for i,mode in enumerate((0,2,1)):
            page.paste(render(k,mode),(230+i*W,y))
        pen.line((26,y+H-1,page.width-26,y+H-1),"#d6d0be",1)
    label(34,page.height-29,"按方块模型、骨骼可见性和原贴图离线渲染。浅色底板标示支撑面，游戏内光照可能不同。",16,"#796c5c")
    page.save(ROOT/"docs/cit-surfaces.png")


if __name__ == "__main__":
    check_faces()
    preview()
