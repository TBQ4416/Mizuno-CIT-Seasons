"""Bottle soap bubbles. A 32 px tile grid holds normal, gold and released motifs."""
import argparse
from common import BP, RP, Image, ImageDraw, io, read, save

SUFFIXES="0 1 1a 2 2a 3 4 5 6 7 8 9 10 11 12".split()
NAMES="星星 弯月 太阳 橡果 樱桃 雏菊 小猫 兔兔 小熊 金鱼 贝壳 鲸鱼 爱心 宝石 音符".split()
HINTS={"glass_bottle_"+k:"空手吹"+n+"泡泡 · 金边亮起再点 · 潜行退出" for k,n in zip(SUFFIXES,NAMES)}
# Swatches from Mizuno's 16 Craft oxeye daisy, pink tulip, diamond, apple,
# nautilus, nether star and amethyst, with intermediate shadow shades.
COLORS=dict(
    x="30271e", t="665345", c="926d41", k="c5a160", s="b4ab9b",
    h="e0d5c0", w="fff3df", f="f9eaa9", y="eec640", o="dca442", b="b47624",
    l="8d9c3e", g="687714", d="3f4f02",
    m="e6aea5", p="cd7d6f", r="c72d1d", a="83271d", n="742626",
    j="c5abef", v="8f76c1", u="6a568d", z="3f315a",
    D="1d3839", B="326967", I="3c9186", A="7db8b2", W="ccede2",
    H="344653", N="516e80", L="799aa0", S="a8c9cf",
)
# Each motif uses clusters of one material, with highlights on the top left.
# A space is transparent. Stamps are on the same grid in every round.
ICONS=[
    # Gilt star, moon and sun
    ["      b","     bfb","     bwb","    bfyyb","bbbbyfyybbbbb"," owffyyoooob",
     "  ofyyyooob","   fyyyoob","   fyyyoob","  ofyobboob","  yob   bob","  bb     bb"],
    ["     oooo","   offyb","  owfyb   f"," ofwyb   fwf"," ffyob    f","ofyyob","oyyyoob",
     "byyyyoob    b"," oyyyyooobbo","  oyyyyyyyb","   boyyoob","     bbb"],
    ["      o"," o    y    o","  y       y","     ooo","    offyb",
     "   yfwyyyo","bo yyyyyoo ob","   yyyyoob","    oyyob","     bbb",
     "  o       o"," b    o    b","      b"],
    # Acorn, cherries, daisies
    ["        d","  lgg  d","   gddc","    cckct","  ckckckct"," tkcckccctt",
     " tctcctctct"," xttttttttx","  cffkyooc","  cfkkkocc","   kykooc","    occc","     t"],
    ["   lgdd","  glggdc"," dgggd cc","  dd c  c","    c    t","   t     t",
     "  aaa   naa"," amrra arrrn","arrrranrmrran"," arraanarran","  aan  arran","        ann"],
    ["       hww","   g  whwww","  lgg wfywh","  ggd  howh","   dd   hd"," hw  d  g  lg",
     "hwww  d g ggd","wyowh  gg dd"," whhgd dg","  h  dgdhwh","      gwwwfh","   gg dgoyw","    ddd wh"],
    # Calico, rabbit, bear
    [" t         t"," kct     tck"," kmcooccccmc"," kowockcokoc","coooohwccccct","cokkkwwhckkkt",
     "kkkxkwwwhxkkc","kkkxwwwwwxkkc"," hhwwwnwwwhs","  hwwwhwwwh","   hhhwhhs","     sts"],
    ["  tt     tt"," swwh   hwws"," swmh   hmws"," swmh   hmws","  swwhwhwws"," hwwwwwwwwwh",
     " swwwwwwwwws","hwwxwwwwwxwwh","swwxwwwwwxwws"," hwmwwpwwmwh","  hwwwhwwws","   shhwhhs","     sts"],
    [" cc       cc","ckkct   tckkc","cktcctttcctkc"," tckkkkccccx"," ckkkkccccct"," cckkcccccct",
     "tckxkccckxkcx","tckxkhwhkxtcx"," tcchxxxhcct"," tcchwxwhcct","  ttcwhwctt","    ttttt"],
    # Koi, scallop, whale
    ["    oo","    oyoob","  ahwwwho  b"," owwrrowhb wo","bwxwrroyhbwoy","owwwrrowwhwob",
     " ohhorohhobwo","  bbhhobb  b","    oyob","    bb"],
    ["    hwhwh","  hwsmwmwhs"," hwmwmwmwmwh","swhpwmpwphwhs","hpmhwmpwhmhph","sphmpwmwpmhps",
     " sphmpwmpmhp","  smpmwmpms","   hpmwmph","   tsmhmst","  thhhphhht","   ttttttt"],
    ["  S    S","   W  S","    L    L  L","  HNNNH  LNNL"," NSSLNNN  NN","HWLSLNNNN NH",
     "NLLLSLLNNNH","NLxSLLNNNH"," NSWWSNNH","  WWWWHH","   HHH"],
    # Garnet heart, sea-glass gem, a pair of notes
    ["  aaa   aaa"," appra arrrn","apwmrraarrran","amwrrrrrrraan","aprrrrrrrraan","arrrrrrrraaan",
     " arrrrrraaan","  arrrraaan","   arraaan","    aaaan","     aan","      n"],
    ["      D","     BWD","    IWWAD","   IWWAAID","  IAWWAIIBD"," BAWAIIIBIBD","DAAIIIBIIAABD",
     " BIIIBBIAABD","  BIBBBBIBD","   DBBBBBD","    DBBBD","     DBD","      D"],
    ["        zzzu","     zuuvvju","  zuvvvjuuuz","  uvjuuz  zz","  uz      uz","  uz      uz",
     "  uz      uz","  uz     uuz","  uz    ujvu"," uuz    vvuz","ujvu     zz","vvuz"," zz"],
]


def glint(d,x,y,r,halo,light):
    d.line((x-r+1,y,x+r-1,y),fill=halo)
    d.line((x,y-r,x,y+r),fill=halo)
    d.rectangle((x-1,y-1,x+1,y+1),fill=light)
    d.point((x,y),fill="#fff9e7")


def shell(gold):
    # Cold rim follows Mizuno's ui/bubble and the pale CIT glass_bottle_8.
    # Gold uses the dark and light facets of gold_ingot. Keep both legible
    # against plaster and dark wood, with an extra silhouette cue for timing.
    tile=Image.new("RGBA",(32,32))
    d=ImageDraw.Draw(tile)
    shade,edge,lit,glaze,gleam=(
        ("#915a24","#d39737","#efc844","#f9eaa9","#fff3df") if gold else
        ("#4d686c","#799aa0","#a8c9cf","#d5d5ce","#f6fdff"))
    # Vary opacity in stepped bands like blown glass. Keep the centre clear.
    for x in range(2,30):
        for y in range(2,30):
            r2=(x-15.5)**2+(y-15.5)**2
            if r2>196:
                continue
            spot=x+y
            if r2>=166:
                color=shade if spot>=34 else edge
            elif r2>=140:
                color=edge if 25<=spot<37 else lit
            elif r2>=112:
                color=lit if spot>=42 or spot<22 else lit+"72"
            else:
                color=lit+("42" if spot>=39 or spot<=22 else "21")
            d.point((x,y),fill=color)
    # Squarish reflections broken into separate runs instead of concentric rings.
    for x,y,w,c in [
        (12,3,6,glaze),(10,4,4,gleam),(8,5,4,gleam),(7,6,4,gleam),(6,7,3,gleam),
        (6,8,2,glaze),(5,9,2,glaze),(9,8,1,gleam),(4,12,2,glaze),(4,13,2,gleam),
        (4,14,1,glaze),(21,5,2,lit),(25,10,1,glaze),(26,11,1,glaze),
        (7,23,2,lit),(9,25,3,glaze),(12,26,3,glaze),(15,27,5,lit),
        (20,26,2,glaze),(22,25,2,gleam),(23,24,2,gleam),(24,23,2,glaze),
        (26,20,1,gleam),(26,19,1,lit)
    ]:
        d.line((x,y,x+w-1,y),fill=c)
    if gold:
        glint(d,26,5,4,edge,glaze)
        glint(d,6,25,3,lit,gleam)
        d.point((28,9),fill=glaze)
        d.point((23,3),fill=lit)
    return tile


def atlas():
    im=Image.new("RGBA",(256,256))
    panes=[shell(False),shell(True)]
    assert len(ICONS)==len(NAMES)==15
    for i,icon in enumerate(ICONS):
        w=max(map(len,icon))
        assert max(w,len(icon))<=13,(i,w,len(icon))
        sprite=Image.new("RGBA",(w,len(icon)))
        for y,row in enumerate(icon):
            for x,ch in enumerate(row):
                if ch!=" ":
                    sprite.putpixel((x,y),tuple(bytes.fromhex(COLORS[ch]))+(255,))
        for stage in range(3):
            tile=panes[stage].copy() if stage<2 else Image.new("RGBA",(32,32))
            # Double whole pixels for the released motif. A fractional resample
            # would make one eye wider or let a petal disappear.
            stamp=sprite if stage<2 else sprite.resize((2*w,2*len(icon)),Image.Resampling.NEAREST)
            tile.alpha_composite(stamp,((32-stamp.width)//2,(32-stamp.height)//2))
            im.alpha_composite(tile,((i%8)*32,(i//8+2*stage)*32))
    for i,c in enumerate("omAlh"):
        x=32*i+15
        d=ImageDraw.Draw(im)
        pigment="#"+COLORS[c]
        d.rectangle((x-1,197,x+1,217),fill=pigment)
        d.rectangle((x-8,206,x+8,208),fill=pigment)
        d.rectangle((x-3,204,x+3,210),fill=pigment)
        d.rectangle((x-2,205,x+2,209),fill="#fff3df")
    return im


def effect(name):
    burst=name=="burst"
    r="variable.radius"
    if burst:r+="*math.min(1,5*(variable.particle_lifetime-variable.particle_age))"
    desc=dict(identifier="mzc:bubbles_"+name,basic_render_parameters={
        "material":"particles_blend","texture":"textures/particle/mzc_bubbles"})
    c={
        "minecraft:emitter_lifetime_once":{"active_time":.05},
        "minecraft:emitter_rate_instant":{"num_particles":1},
        "minecraft:emitter_shape_point":{"direction":[0,1,0]},
        "minecraft:particle_lifetime_expression":{"max_lifetime":.68 if burst else .10},
        "minecraft:particle_initial_speed":["variable.vx","variable.vy","variable.vz"],
        "minecraft:particle_motion_dynamic":{"linear_acceleration":[0,-2.85 if burst else 0,0]},
        "minecraft:particle_appearance_billboard":{"size":[r,r],"facing_camera_mode":"lookat_xyz",
            "uv":{"texture_width":256,"texture_height":256,
                  "uv":["32*variable.col","32*variable.row"],"uv_size":[32,32]}}
    }
    return {"format_version":"1.10.0","particle_effect":{"description":desc,"components":c}}


def strip(doc):
    doc["minecraft:block"]["components"].pop("mzc:bubbles",None)
    return doc


def generate(check=False):
    for key in HINTS:
        path=BP/"blocks"/(key+".json")
        doc=read(path)
        comp=doc["minecraft:block"]["components"]
        if "mzc:glazed" in doc["minecraft:block"]["description"]["states"]:
            assert "mzc:glass" in comp
        comp["mzc:bubbles"]={}
        if check:
            assert doc==read(path),key
        else:
            save(path,doc)
    pic=atlas()
    png=RP/"textures/particle/mzc_bubbles.png"
    if check:
        with Image.open(png) as data:
            assert data.convert("RGBA").tobytes()==pic.tobytes() and data.size==pic.size
    else:
        buf=io.BytesIO()
        pic.save(buf,"PNG")
        save(png,buf.getvalue())
    for name in ["float","burst"]:
        path=RP/"particles"/("bubbles_"+name+".json")
        if check:
            assert read(path)==effect(name)
        else:
            save(path,effect(name))
    print("Bubbles: 15 motifs, two particles, no new states")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
