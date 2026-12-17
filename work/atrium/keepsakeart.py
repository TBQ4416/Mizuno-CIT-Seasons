"""Add independent construction aids to the five small boxes."""
import argparse
import io
from math import hypot
from zipfile import ZipFile

from common import BP, RP, SOURCE, ROOT, Image, ImageDraw, read, save

ACTION = "mzc:keepsake"
HINTS = {
    "chest_1": "空手起量 · 走到对角潜行算铺地和边框",
    "chest_2": "空手看圆形图纸 · 再点放大 · 潜行缩小",
    "chest_2a": "空手清点背包 · 潜行查装饰件数",
    "chest_3": "个人计数器 · 点左减右加 · 潜行归零",
    "chest_4": "空手翻看建筑配色 · 潜行上一组",
}

# Read the side faces in the exact order of keepsake.js, including the first
# animation frame of rough prismarine. Do not recolour the 16x16 samples.
TRIOS = (
    ("planks_birch", "prismarine_rough", "hardened_clay_stained_white"),
    ("planks_spruce", "pumpkin_side", "hardened_clay_stained_yellow"),
    ("cherry_planks", "calcite", "planks_big_oak"),
    ("planks_oak", "moss_block", "mud_bricks"),
    ("deepslate/deepslate", "copper_block", "amethyst_block"),
    ("snow", "ice_packed", "planks_spruce"),
    ("sandstone_normal", "red_sandstone_normal", "lapis_block"),
    ("stonebrick", "prismarine_dark", "mangrove_planks"),
)
# Spruce, oak, birch, copper and prismarine pigments from original.mcpack.
INK, WOOD, OAK, LINEN, BRASS = "#342519", "#563e2a", "#9e794b", "#e4d5b4", "#efc184"


def swatches(pack, trio):
    tile = Image.new("RGBA", (64, 64))
    draw = ImageDraw.Draw(tile)
    # A pair of hinged brass links behind the three wooden sample frames.
    for y in (26, 35):
        draw.rectangle((15, y, 48, y+2), INK)
        draw.line((15, y+1, 48, y+1), BRASS)
    for i, name in enumerate(trio):
        x = 1 + i*21
        draw.rounded_rectangle((x,22,x+19,42), radius=2, fill=WOOD, outline=INK)
        draw.rectangle((x+1,23,x+18,40), OAK)
        draw.line((x+2,23,x+17,23), LINEN)
        draw.line((x+1,24,x+1,39), BRASS)
        for end in (x+1,x+18):
            draw.point((end,40), BRASS)
            draw.point((end,23), BRASS)
        with Image.open(io.BytesIO(pack.read(f"textures/blocks/{name}.png"))) as src:
            assert src.size in ((16,16),(16,64)), name
            tile.paste(src.convert("RGBA").crop((0,0,16,16)), (x+2,24))
        # Leather binding and a copper eyelet on the back of the sample.
        draw.rounded_rectangle((x+7,18,x+12,23), radius=1, fill=OAK, outline=INK)
        draw.rectangle((x+9,19,x+10,20), WOOD)
        draw.line((x+9,21,x+10,21), BRASS)
    return tile


def plan(radius):
    tile = Image.new("RGBA", (64,64))
    draw = ImageDraw.Draw(tile)
    d = 2*radius+1
    step = 60//d
    middle = 32 - step//2
    # Dashed tailor's thread through the four verdigris studs. The same
    # four-neighbour rule as blueprint() decides which cells get a stitch.
    for k in range(32-radius*step, 32+radius*step, 4):
        for x,y in [(k,32),(32,k)]:
            draw.rectangle((x-1,y-1,x,y), "#34251990")
            draw.point((x-1,y-1), "#e4d5b4dc")
    for z in range(-radius,radius+1):
        for x in range(-radius,radius+1):
            if x*x+z*z <= (radius+.5)**2 < x*x+z*z+2*max(abs(x),abs(z))+1:
                shadow, base, glint = ((WOOD,BRASS,LINEN) if x*z else
                                       ("#223936","#418d90","#8dc9c3"))
            else:
                continue
            u,v = middle+x*step, middle+z*step
            s = step-2
            draw.rectangle((u,v,u+s,v+s), shadow)
            draw.rectangle((u,v,u+s-1,v+s-1), base)
            draw.line((u,v,u+s-2,v), glint)
            if s>=4:
                draw.line((u,v+1,u,v+s-3), glint)
                draw.point((u+s-2,v+s-2), shadow)
    # A red enamel pin in the apple palette stays visible at diameter 15.
    draw.rounded_rectangle((28,28,35,35),radius=3,fill=INK)
    draw.rounded_rectangle((29,29,34,34),radius=2,fill="#801207")
    draw.rounded_rectangle((29,29,33,33),radius=2,fill="#c12c1c")
    draw.line((30,30,32,30),"#f37b5c")
    draw.point((30,31),LINEN)
    return tile


def atlas():
    result = Image.new("RGBA", (256,256))
    with ZipFile(SOURCE) as pack:
        for i, trio in enumerate(TRIOS):
            result.paste(swatches(pack,trio), (64*(i%4),64*(i//4)))
    for i in range(6):
        result.paste(plan(i+2), (64*(i%4),128+64*(i//4)))
    return result


def verify_atlas(texture):
    # Validate the final atlas pixels, including tile offsets, not just the
    # fact that the generator produced the same file twice.
    with ZipFile(SOURCE) as pack:
        for i,trio in enumerate(TRIOS):
            for j,name in enumerate(trio):
                u,v = 64*(i%4)+3+21*j, 64*(i//4)+24
                sample = texture.crop((u,v,u+16,v+16))
                with Image.open(io.BytesIO(pack.read(f"textures/blocks/{name}.png"))) as src:
                    assert sample.tobytes() == src.convert("RGBA").crop((0,0,16,16)).tobytes(), name
    # Compare the studs to an independent distance test for the exposed rim.
    for i in range(6):
        r = i+2
        step = 60//(2*r+1)
        u,v = 64*(i%4)+32-step//2, 128+64*(i//4)+32-step//2
        for x in range(-r,r+1):
            for z in range(-r,r+1):
                edge = round(hypot(x,z))<=r and any(
                    round(hypot(x+a,z+b))>r for a,b in ((0,1),(0,-1),(1,0),(-1,0)))
                pixel = texture.getpixel((u+x*step,v+z*step))
                glint = "#"+bytes(pixel[:3]).hex() if pixel[3]==255 else None
                expected = LINEN if x*z else "#8dc9c3"
                assert (glint==expected if edge else glint not in (LINEN,"#8dc9c3")), (r,x,z)


def particle():
    # A stationary billboard lasts one four-tick refresh plus a small margin.
    # Its alpha comes from the atlas, preserving the source block colours.
    doc = read(RP/"particles/route_bead.json")
    effect = doc["particle_effect"]
    effect["description"]["identifier"] = ACTION
    effect["description"]["basic_render_parameters"]["texture"] = "textures/particle/mzc_keepsake"
    parts = effect["components"]
    parts["minecraft:particle_appearance_billboard"]["uv"] = {
        "texture_width":256, "texture_height":256,
        "uv":["64*variable.col","64*variable.row"], "uv_size":[64,64]
    }
    parts["minecraft:particle_lifetime_expression"]["max_lifetime"] = .22
    parts["minecraft:particle_initial_speed"] = [0,0,0]
    del parts["minecraft:particle_appearance_tinting"]
    return doc


def preview(texture):
    from creekpreview import SIZE, frame
    row = Image.new("RGB", (4*(SIZE+3)-3,SIZE), (188,146,94))
    for i,n in enumerate((0,10,4,13)):
        key,y,r = ("chest_4",1.26,.51) if n<8 else ("chest_2",1.32,.59)
        h,zoom = .965,.94
        scene = frame("pocket",key,.22,h,0,zoom=zoom).copy()
        x,t = n%4*64,n//4*64
        dim = round(SIZE*zoom*r)
        sprite = texture.crop((x,t,x+64,t+64)).resize((dim,dim),Image.Resampling.NEAREST)
        scene.paste(sprite,((SIZE-dim)//2,round((SIZE-dim-SIZE*zoom*(y-h)*.98)/2)),sprite)
        row.paste(scene,(i*(SIZE+3),0))
    row.save(ROOT/"docs/keepsake-preview.png")


def strip(doc):
    doc["minecraft:block"]["components"].pop(ACTION, None)
    return doc


def generate(check=False, show=False):
    for k in HINTS:
        path = BP/"blocks"/(k+".json")
        doc = read(path)
        block = doc["minecraft:block"]
        assert block["description"]["states"] == {"mzc:turn": [0,1,2,3]}, k
        components = block["components"]
        assert not any(c.startswith("mzc:") and c != ACTION for c in components), k
        if check:
            assert components[ACTION] == {}, k
        else:
            components[ACTION] = {}
            save(path, doc)
    tex, definition = atlas(), particle()
    path = RP/"textures/particle/mzc_keepsake.png"
    spec = RP/"particles/keepsake.json"
    if check:
        with Image.open(path) as shipped:
            data = shipped.convert("RGBA")
            assert data.size == tex.size and data.tobytes() == tex.tobytes()
            verify_atlas(data)
        assert read(spec) == definition
    else:
        buf = io.BytesIO()
        tex.save(buf,"PNG")
        save(path,buf.getvalue())
        save(spec,definition)
    if show:
        preview(tex)
    print(f"Pocket tools: {len(HINTS)} boxes, 24 Mizuno samples, 6 stitched plans, one particle")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    generate(args.check,args.preview)
