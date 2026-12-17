"""Pocket fair. Two articulated visitors with hand-pixelled coats."""
import argparse
import io
from common import BP, RP, Image, read, save

ID="mzc:peek"
HINTS={
    "barrel_"+str(n)+suffix:"空手开局 · "+("快手" if n else "悠闲")+"捉"+("海獭" if suffix=="d" else "花栗鼠")+" · 点桶左中右 · 潜行退出"
    for n in range(2) for suffix in ("","a","b","c","d")
}
# Each half of the atlas has its own colour ramp. The warm midtones are
# sampled from Mizuno's red tabby, brown rabbit and chestnut wolf. The
# fruit and fish use the CIT apple_0 / barrel_0d colours of their hosts.
RAMP = (
    "463725 755039 945529 b1682f ca7b3e d5904d e7a457 ebd8b5 f2ddbc f9e6c5",
    "362b27 534032 654e3d 735b47 856a53 9e805a af9169 c7ab97 dbd3be e3dccd",
)
DETAIL = dict(zip("xephABCDEFGL", (
    "241c19", "463725", "b97763", "d3b9a1",
    "801207", "9e1709", "b91e0e", "c72d1d", "c45524", "f7e896", "657238", "98a358"
)))
SCALE = dict(zip("abcdjfg", ("262e2d","35403e","465854","5b6f6a","6a867f","a4a998","b1b6a3")))


def patches(otter):
    # Rows read from the top. Both muzzles and eyes sit on a half-unit
    # pixel grid. The stripes continue along the crown, nape and long tail.
    return {
        "brow":[
            "333444444333","344454454443","445554455544",
            "32ex4554ex23","43xx4554xx34","545566665545",
            "654567765456","888988889888","788888888887"
        ] if otter else [
            "345421124543","445531135544","456642246654",
            "42ex4444ex24","53xx4554xx35","545566665545",
            "675567765576","898889988898","788878878887"
        ],
        "crown":[
            "333444444333","344444544443","344554455443",
            "445545545544","455544555554","455555545554",
            "445455555444","344454455443","333444444333"
        ] if otter else [
            "345421124543","445521125544","455621126554",
            "455621126554","454621126454","445621126544",
            "345621126543","334521125433","334521125433"
        ],
        "cheek":[
            "333443333","344444443","454454444",
            "444554443","444444333","554443333",
            "665443322","888654332","788875432"
        ] if otter else [
            "344433443","454444444","554444443",
            "445444433","554433333","433332233",
            "675566554","898876665","788875543"
        ],
        "nape":[
            "333444444333","344444444443","444544445444",
            "444454454444","344444444443","433344444333",
            "333333333333","332332232233","222322223222"
        ] if otter else [
            "334521125433","344521125443","444521125444",
            "444521125444","344521125443","334421124433",
            "544421124445","554321123455","344321123443"
        ],
        "bib":["22577522","35788753","45799874","47898874","47889874","34788743","23477432","22344322"],
        "coat":["334443","344544","444544","444454","344444","334443","233333","222332"],
        "spine":["23444332","34444443","34444443","34445443","34444443","23444432","23343332","22333322"]
                 if otter else ["35211253","35311353","35311353","45311354","35311353","35311353","34311343","23211232"],
        "muzzle":["788887","858858","788887"] if otter else ["899998","889988","788887"],
        "ear":["222","3p3","4h4","344"],
        "paw":["455","564","443"],
        "toe":["344","433","222"],
        "tip":["3334433","3444443","4555454","5556555"] if otter else ["3433343","4555554","5778775","6788876"],
        "tail":["2234432","2334433","3344443","3444443","3344443","3344433","3333333","2333332","2223322","2222222"]
                if otter else ["4554554","4455544","3344433","3334333","3455543","5556655","6778776","5567655","4555554","3444433"],
        "edge":["44434","33443","33333","23332","22332","22222"],
        "apple":["BCBCD","DFEDC","DDDCC","CCCBC","BBBAB"],
        "appleSide":["CBBC","DDCD","CDDC","BCCC","ABBB"],
        "leaf":["GLL","GGG"],
        "fish":["bbccaab","cjjddxc","dfggffj","cffjffd"],
        "fin":["bb","cd","dc","cb"],
        "ink":["xe","xx"],
        "nut":["11","00"],
    }


def layout(otter):
    # Pack the longer patches first. Give each face its own one-pixel
    # gutter so that filtered edges borrow the same colour at a distance.
    x,y,bottom=1,1,0
    result={}
    for name,rows in sorted(patches(otter).items(),key=lambda pair:-len(pair[1])):
        w,h=len(rows[0]),len(rows)
        if x+w>=64:
            x,y=1,bottom+2
        assert y+h<32 and all(len(row)==w for row in rows),name
        result[name]=(x,y+otter*32,rows)
        bottom=max(bottom,y+h)
        x+=w+2
    return result


def atlas():
    tex=Image.new("RGBA",(64,64))
    for otter in (False,True):
        pigments={**dict(zip("0123456789",RAMP[otter].split())),**DETAIL,**SCALE}
        tex.paste("#"+pigments["3"],(0,32*otter,64,32*otter+32))
        for u,v,rows in layout(otter).values():
            for y,row in enumerate([rows[0],*rows,rows[-1]],-1):
                for x,ch in enumerate(row[0]+row+row[-1],-1):
                    tex.putpixel((u+x,v+y),(*bytes.fromhex(pigments[ch]),255))
    return tex


def model(otter):
    tag="otter" if otter else "chip"
    swatches=layout(otter)
    bones=[]

    def joint(name,pivot,parent):
        node=dict(name=name,pivot=pivot)
        if parent:
            node["parent"]=parent
        bones.append(node)

    def part(x,y,z,w,h,d,tone,**sides):
        # +Z faces the player. Face UVs run in opposite directions on
        # opposite cheeks so the light bib meets the muzzle on both sides.
        uv={}
        for side in ("north","south","east","west","up","down"):
            swatch=sides.get(side,tone)
            u,v,rows=swatches[swatch]
            width=len(rows[0])
            if swatch=="cheek" and side=="west":
                u,width=u+width,-width
            uv[side]=dict(uv=[u,v],uv_size=[width,len(rows)])
        bones[-1].setdefault("cubes",[]).append(
            dict(origin=[round(x-w/2,3),y,round(z-d/2,3)],size=[w,h,d],uv=uv))

    joint("turn",[0,0,0],None)
    joint("pop",[0,0,0],"turn")
    part(0,-.35,-.1,4.25,4.4,3.68,"coat",south="bib",north="spine")
    for sign in (-1,1):
        part(1.4*sign,0,1.15,1.5,.76,2.5,"toe")
    joint("tail",[0,.6,-1.6],"pop")
    if otter:
        part(0,.05,-2.6,2.2,1.34,2.4,"edge",up="tail")
        part(0,.12,-4.4,1.46,.94,1.26,"edge")
    else:
        part(0,.05,-2.9,2.45,2.5,2.8,"coat")
        part(0,1,-3.5,3.6,4.75,2.55,"tail")
        part(0,5.71,-3.32,2.75,1.1,2.28,"tip")
    joint("face",[0,3.6,0],"pop")
    part(0,3.43,0,6.1,4.53,4.56,"cheek",up="crown",down="edge",south="brow",north="nape")
    for sign in (-1,1):
        part((2.85 if otter else 2.25)*sign,7.08 if otter else 7.39,-.4,
             1.4,1.57 if otter else 2,1.14,"edge",south="ear")
    part(0,3.72,2.66,3,1.5,1,"muzzle")
    part(0,4.81,3.21,1,.61,.44,"ink")
    part(0,4.33,3.155,.21,.51,.07,"nut")
    joint("paws",[0,1.84,1],"pop")
    if otter:
        part(0,1.42,2.83,3.86,1.92,1.38,"fin",south="fish",north="fish")
        part(-2.18,1.85,2.83,.73,.96,.88,"fin")
        part(-2.78,1.41,2.83,.62,1.94,.75,"fin")
        part(-.34,3.28,2.66,1,.46,.5,"fin")
    else:
        part(0,1,2.74,2.44,2.34,1.94,"appleSide",south="apple")
        part(.1,3.3,3.08,.27,.55,.28,"nut")
        part(.7,3.48,3.12,1.21,.5,.68,"leaf")
    for sign in (-1,1):
        part(1.76*sign,1.58,1.93,1.32,1.42,1.85,"coat")
        part(1.42*sign,1.43,3.05,1.12,.92,1.14,"paw")
    return dict(description=dict(identifier="geometry.mzc.peek_"+tag,texture_width=64,texture_height=64,
                visible_bounds_width=2,visible_bounds_height=2.5,visible_bounds_offset=[0,.25,0]),bones=bones)


def resources():
    actor=read(BP/"entities/chalk.json")
    body=actor["minecraft:entity"]
    props={"mzc:"+k:dict(type="int",range=[0,hi],default=0,client_sync=True)
           for k,hi in (("pose",15),("otter",1),("caught",1))}
    body["description"].update(identifier=ID,properties=props)
    parts=body["components"]
    del parts["minecraft:persistent"]
    parts["minecraft:type_family"]["family"]=["mzc_peek"]
    yield BP/"entities/peek.json",actor
    geo={name:"geometry.mzc.peek_"+name for name in ("chip","otter")}
    client=dict(identifier=ID,materials={"default":"mzc_wall_cutout"},
                textures={"default":"textures/entity/mzc_peek"},geometry=geo,
                animations={"nibble":"animation.mzc.peek"},scripts={"animate":["nibble"]},
                render_controllers=["controller.render.mzc.peek"])
    yield RP/"entity/peek.entity.json",{"format_version":"1.10.0","minecraft:client_entity":{"description":client}}
    yield RP/"models/entity/peek.geo.json",{"format_version":"1.21.0","minecraft:geometry":[model(False),model(True)]}
    ctl=dict(geometry="q.property('mzc:otter') == 1 ? Geometry.otter : Geometry.chip",
             materials=[{"*":"Material.default"}],textures=["Texture.default"])
    yield RP/"render_controllers/peek.json",{"format_version":"1.10.0","render_controllers":{"controller.render.mzc.peek":ctl}}
    rig={
        "turn":{"rotation":[0,"180.0 - q.body_y_rotation + 22.5 * q.property('mzc:pose')",0]},
        "pop":{"position":[0,"-8.0 * math.pow(1.0 - math.min(1.0, q.life_time * 6.0), 2.0) + 0.12 * math.sin(q.life_time * 360) + 0.85 * q.property('mzc:caught')",0]},
        "face":{"rotation":["3.5 * math.sin(q.life_time * 680)",0,"5.0 * math.sin(q.life_time * 195) - 12.0 * q.property('mzc:caught')"]},
        "tail":{"rotation":[0,"14.0 * math.sin(q.life_time * 340)",0]},
        "paws":{"position":[0,"0.18 * math.sin(q.life_time * 680)",0]}
    }
    yield RP/"animations/peek.animation.json",{"format_version":"1.8.0","animations":{"animation.mzc.peek":{"loop":True,"bones":rig}}}


def strip(doc):
    doc["minecraft:block"]["components"].pop(ID,None)
    return doc


def generate(check=False):
    for k in HINTS:
        path=BP/"blocks"/(k+".json")
        doc=read(path)
        doc["minecraft:block"]["components"][ID]={}
        if check:
            assert read(path)==doc,k
        else:
            save(path,doc)
    for path,obj in resources():
        if check:
            assert read(path)==obj,path
        else:
            save(path,obj)
    path=RP/"textures/entity/mzc_peek.png"
    image=atlas()
    if check:
        with Image.open(path) as tex:
            assert tex.convert("RGBA").tobytes()==image.tobytes()
    else:
        buf=io.BytesIO()
        image.save(buf,"PNG")
        save(path,buf.getvalue())
    print("Peek: 10 barrels, 2 animated models, no new block states")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
