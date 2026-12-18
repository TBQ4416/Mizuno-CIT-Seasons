"""Five short animations inside the original painting frames. No new block states."""
import argparse
from street import project_interaction, remove_interaction
from common import BP, RP, Image, ImageDraw, io, math, read, save

ID="mzc:canvas"
HINTS={
    "painting_3b":"空手轻点 · 风车迎风",
    "painting_2c":"空手轻点 · 白鹿望月",
    "painting_5c":"空手轻点 · 暖窗落雪",
    "painting_3c":"空手轻点 · 飞鸟过境",
    "painting_8":"空手轻点 · 身后幽影",
}
FRAMES=30
# Original painting sizes and inner edges of their frames, in source texels.
AREAS=[(4,4,28,28),(3,3,13,29),(4,4,26,22),(6,6,26,26),(1,1,23,31)]


def mill(base,pen,t):
    # A short gust fills the four linen sails at the tower's blue cap.
    r=min(6,t*2,(29-t)*2)
    a=.16+math.pi*1.15*(1-(1-t/29)**2)
    # Clip timber spars and ochre cloth at the original one-texel scale.
    for i in range(4):
        h=a+i*math.pi/2
        c,s=math.cos(h),math.sin(h)
        for x in range(-6,7):
            for y in range(-6,7):
                d=x*c+y*s
                v=y*c-x*s
                if d<0 or d>=r+.35:continue
                if abs(v)<.55:
                    pen.point((18+x,10+y),"#503a26")
                elif d>2.5 and abs(v)<1.41:
                    pen.point((18+x,10+y),"#ab7433" if v>0 else "#f8da8b")
    pen.point((18,10),"#f6d984")
    # Flecks on the water travel in the wind direction.
    for j in range(3):
        x=5+(2*t//3+7*j)%21
        pen.line((x,25+j,x+1,25+j),"#fcf6a4" if (t+j)%5 else "#aaa57d")


def deer(base,pen,t):
    # Raise the existing antlers and muzzle while the hooves stay in the pond.
    rise=min(2,t//4,(29-t)//4)
    if rise:
        antlers=[]
        for y in range(9,15):
            for x in range(7,12):
                rgb=base.getpixel((x,y))
                if rgb[:3] in ((230,241,208),(195,227,132)):
                    antlers.append((x,y,rgb))
                    pen.point((x,y),"#070f22" if y<12 else "#11212d")
        pen.line((9,13-rise,9,16),"#e6f1d0")
        for x,y,rgb in antlers:
            pen.point((x,y-rise),rgb)
        if rise==2:
            pen.point((7,11),"#e6f1d0")
            pen.point((8,11),"#347c76")
    moon=min(2,(t+2)//4,(31-t)//4)
    y=7-moon
    if moon:
        pen.line((4,y-1,4,y+1),"#9ee3ca")
        pen.line((4,y+1,6,y+1),"#e6f1d0")
        if moon==2:pen.point((5,y-1),"#e6f1d0")
    for j in range(5):
        k=(t+6*j)%30
        if k>=18:continue
        x=4+j%2*7+round(math.sin(.32*k+j))
        y=21-j*2-k//3
        if 3<=x<=12 and (x<7 or x>10 or y>15):
            pen.point((x,y),("#347c76","#9ee3ca","#eee8a5","#9ee3ca","#347c76")[min(k//3,4)])
    for j in range(2):
        x=5+((t//3+3*j)%6)
        pen.point((x,25+j*2),"#347c76" if t%5 else "#9ee3ca")


def winter(base,pen,t):
    # The path between the two trees leads to a little cabin in the snow.
    if 3<=t<=26:
        cabin=[
            "       h ", "    s sh ", "   swswb ", "  swbwsw ", " swbwbwbs",
            "  bbbbbb ", "  byybob ", "  byybob ", "  hhhohh ",
        ]
        inks=dict(s="#dfd4c5",w="#fff3d7",b="#79553e",o="#684c3b",
                  y="#684c3b" if t<9 or t>23 else "#fff8a9" if t%8 else "#f9c879",h="#bba281")
        for j,line in enumerate(cabin):
            for i,c in enumerate(line):
                if c==" ":continue
                # A moving veil of snow uncovers the roof and closes again.
                if j+min(t-3,26-t)*2<8:continue
                pen.point((9+i,8+j),inks[c])
        if 9<=t<=23:
            pen.line((12,17,13,17),"#f9c879")
            pen.point((13,18),"#f2df92")
            for i in range(2):
                u=(t+i*4)%8
                pen.point((16+u//3,7-u//2),"#ebdfce")
    for j in range(min(18,t*3,(29-t)*3)):
        age=(t+7*j)%27
        x=4+(j*7+age//5+round(math.sin(age*.42+j)))%22
        y=4+age*(2+j%2)//3
        if y<=21 and 0<age<26:
            pen.point((x,y),"#fff6df" if j%3 else "#eee6d8")


def birds(base,pen,t):
    # Two flocks pass across the paired panels at different heights.
    for j,(delay,y0,drift) in enumerate([(0,22,5),(5,24,4),(8,8,0),(12,21,6)]):
        k=t-delay
        if not 0<=k<=19:continue
        x=4+round(k*1.30)
        y=y0-round(drift*math.sin(k*.106))-int(j==2 and k>13)
        r=(2,2,1,-1,-1,1)[(k+j)%6]
        body="#332536" if j%2 else "#4c2630"
        for u,v in [(-3,-r),(-2,-r),(-1,-1 if r==2 else 0),(0,0),
                    (1,-1 if r==2 else 0),(2,-r),(3,-r)]:
            if 6<=x+u<26 and 6<=y+v<26:
                pen.point((x+u,y+v),body)
        if 6<=x<26 and r==2:
            pen.point((x,y+1),body)


def shadow(base,pen,t):
    # Use the original little mask and leave the separate inscription untouched.
    # It slides out of its place, looks back, blinks and settles into the print.
    shift=(0,-1,-2,-3,-4,-4,-4,-3,-2,0,2,4,4,4,4,3,2,1,0)
    dx=shift[min(len(shift)-1,max(0,t-5))]
    dy=1 if t in (3,4,5,6,7,22,23) else -1 if 11<=t<=18 else 0
    if dx or dy:
        for y in range(22,30):
            for x in range(8,16):
                pen.point((x,y),base.getpixel((x-8,y)))
    for y in range(22,30):
        for x in range(8,16):
            pen.point((x+dx,y+dy),base.getpixel((x,y)))
    if t in (4,5,19,20):
        pen.line((9+dx,24+dy,14+dx,24+dy),"#c8b796")
    elif 6<t<26:
        for x in (9,13):
            pen.point((x+dx+int(t<15),25+dy),"#e6bd78" if t%8 else "#fff3df")
    if 8<=t<=20:
        # Blunt ochre fingers reach around the lower edges.
        h=min(4,t-7,21-t)
        for x,sgn in ((1,1),(22,-1)):
            for j in range(3):
                pen.line((x,22+2*j,x+sgn*max(0,h-1-abs(j-1)),22+2*j),"#766655")


PAINTERS=(mill,deer,winter,birds,shadow)


def source(i):
    k=list(HINTS)[i]
    with Image.open(RP/f"textures/blocks/mzc/cit_{k}.png") as im:
        return im.convert("RGBA").crop(im.getbbox())


def stroke(base,i,t):
    layer=Image.new("RGBA",base.size)
    if t==0 or t==FRAMES-1:
        return layer
    painted=base.copy()
    PAINTERS[i](base,ImageDraw.Draw(painted),t)
    l,u,r,b=AREAS[i]
    # The moving head and mask replace existing artwork. Equal-colour texels
    # still need to be opaque: the block and the slightly nearer actor have
    # different lighting and separate projections. Keep the frame and the
    # ghost's raised lettering on the block, outside this continuous panel.
    if PAINTERS[i] in (deer,shadow):
        if PAINTERS[i] is shadow:
            u=20
        panel=(l,u,r,b)
        layer.paste(painted.crop(panel),(l,u))
        return layer
    # The other scenes only add details over the stationary print.
    for y in range(u,b):
        for x in range(l,r):
            ink=painted.getpixel((x,y))
            if ink!=base.getpixel((x,y)):
                layer.putpixel((x,y),ink)
    return layer


def uv(i,t):
    tile=FRAMES*i+t
    return [2+36*(tile%14),2+36*(tile//14)]


def check_coverage(page):
    # Sample the actual cels through the shipped UVs. An aligned composite
    # cannot detect transparent holes where old and new ink happen to match.
    models=read(RP/"models/entity/canvas.geo.json")["minecraft:geometry"]
    for i,panel in [(1,(3,3,13,29)),(4,(1,20,23,31))]:
        base=source(i)
        for t in range(FRAMES):
            face=models[i]["bones"][2+t]["cubes"][0]["uv"]["south"]
            x,y=face["uv"]
            w,h=face["uv_size"]
            assert (w,h)==base.size
            cel=page.crop((x,y,x+w,y+h))
            if t in (0,FRAMES-1):
                assert cel.getbbox() is None,(i,t,"end frame")
                continue
            assert cel.getbbox()==panel,(i,t,"frame or lettering")
            assert cel.crop(panel).getchannel("A").getextrema()==(255,255),(i,t,"exposed print")
            expected=base.copy()
            PAINTERS[i](base,ImageDraw.Draw(expected),t)
            assert Image.alpha_composite(base,cel).tobytes()==expected.tobytes(),(i,t,"colour")


def atlas():
    page=Image.new("RGBA",(512,512))
    for i in range(5):
        base=source(i)
        for t in range(FRAMES):
            layer=stroke(base,i,t)
            page.paste(layer,uv(i,t))
        assert stroke(base,i,0).getbbox() is None and stroke(base,i,29).getbbox() is None
    return page


def geometry(i,k):
    b=read(BP/f"blocks/{k}.json")["minecraft:block"]
    two="minecraft:multi_block" in b["description"]["traits"]
    pivot=16 if two else 8
    shape=read(RP/f"models/blocks/mzc/{k}.geo.json")["minecraft:geometry"][0]
    cube=shape["bones"][0]["cubes"][0]
    x,y,z=cube["origin"]
    width,height,depth=cube["size"]
    if two:
        upper=read(RP/f"models/blocks/mzc/{k}_part2.geo.json")["minecraft:geometry"][0]
        top=upper["bones"][0]["cubes"][0]
        assert (x,y,z)==tuple(top["origin"]) and top["size"]==cube["size"] and height==16
        height*=2
    assert y==0 and x==-width/2
    surface=source(i)
    assert surface.width*height==surface.height*width
    assert (width,height,depth)==[(30,30,.9375),(16,32,1),(30,26,1),(30,30,.9375),(24,32,1)][i]
    bones=[dict(name="hang",pivot=[0,8,0]),dict(name="paper",pivot=[0,pivot,0],parent="hang")]
    # Use the same pivots as wallart.split, including large single-block prints
    # whose rotation pivot sits eight units above the block base.
    for t in range(FRAMES):
        face=dict(uv=uv(i,t),uv_size=list(surface.size))
        ink=dict(origin=[x,y,z+depth+.060],size=[width,height,.025],uv={"south":face})
        bones.append(dict(name=f"cel{t}",pivot=[0,pivot,0],parent="paper",cubes=[ink]))
    desc=dict(identifier=f"geometry.mzc.canvas_{i}",texture_width=512,texture_height=512,
              visible_bounds_width=4,visible_bounds_height=4,visible_bounds_offset=[0,pivot/16,0])
    return dict(description=desc,bones=bones)


def resources():
    actor=read(BP/"entities/wall_art.json")
    body=actor["minecraft:entity"]
    props={"mzc:"+k:dict(type="int",range=[0,m],default=0,client_sync=True)
           for k,m in [("pose",15),("roll",15),("picture",4)]}
    body["description"].update(identifier=ID,properties=props)
    body["components"].pop("minecraft:persistent",None)
    body["components"]["minecraft:type_family"]["family"]=["mzc_canvas"]
    yield BP/"entities/canvas.json",actor
    shapes=[geometry(i,k) for i,k in enumerate(HINTS)]
    yield RP/"models/entity/canvas.geo.json",{"format_version":"1.21.0","minecraft:geometry":shapes}
    geos={f"art{i}":shape["description"]["identifier"] for i,shape in enumerate(shapes)}
    client=dict(identifier=ID,materials={"default":"mzc_wall_cutout"},geometry=geos,
                textures={"default":"textures/entity/mzc_canvas"},
                animations={"turn":"animation.mzc.canvas"},scripts={"animate":["turn"]},
                render_controllers=["controller.render.mzc.canvas"])
    yield RP/"entity/canvas.entity.json",{"format_version":"1.10.0","minecraft:client_entity":{"description":client}}
    rig={"hang":{"rotation":[0,"180.0 - q.body_y_rotation + 22.5 * q.property('mzc:pose')",0]},
         "paper":{"rotation":[0,0,"-22.5 * q.property('mzc:roll')"]}}
    yield RP/"animations/canvas.animation.json",{"format_version":"1.8.0","animations":{
        "animation.mzc.canvas":{"loop":True,"bones":rig}}}
    # One actor for the whole animation. A client advances its own cels
    # locally, avoiding a property update to every observer every other tick.
    visibility=[{f"cel{t}":f"math.floor(q.life_time * 10.0) == {t}"} for t in range(FRAMES)]
    controller=dict(arrays={"geometries":{"Array.pictures":["Geometry."+name for name in geos]}},
                    geometry="Array.pictures[q.property('mzc:picture')]",
                    materials=[{"*":"Material.default"}],textures=["Texture.default"],
                    part_visibility=visibility)
    yield RP/"render_controllers/canvas.json",{"format_version":"1.10.0","render_controllers":{
        "controller.render.mzc.canvas":controller}}


def strip(doc):
    return remove_interaction(doc,ID)


def generate(check=False):
    for k in HINTS:
        path=BP/f"blocks/{k}.json"
        doc=read(path)
        doc["minecraft:block"]["components"][ID]={}
        project_interaction(doc["minecraft:block"])
        if check:assert read(path)==doc,k
        else:save(path,doc)
    for path,obj in resources():
        if check:assert read(path)==obj,path
        else:save(path,obj)
    path=RP/"textures/entity/mzc_canvas.png"
    page=atlas()
    if check:
        with Image.open(path) as pic:
            actual=pic.convert("RGBA")
            check_coverage(actual)
            assert page.size==actual.size and page.tobytes()==actual.tobytes()
    else:
        data=io.BytesIO()
        page.save(data,"PNG")
        save(path,data.getvalue())
    print("Canvas: 5 paintings, 150 overlay frames, no new block states")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
