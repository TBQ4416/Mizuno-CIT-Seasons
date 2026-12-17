"""Generate the small, self-contained kitchen effects and attach their hand interaction."""
import argparse
from copy import deepcopy
from common import BP, RP, Image, io, json, read, save

ACTION = "mzc:kitchen"
HINTS = {
    "cauldron_2": "空手翻蛋 · 看到绿色「接！」再点锅 · 潜行退出",
    "heavy_weighted_pressure_plate_0": "空手开始计时 · 3 秒内再点换时长 · 潜行取消",
    "honey_bottle_1": "空手轻点 · 小蜜蜂绕罐采蜜",
    "barrel_2": "空手开龙头 · 水花落下时收水",
    "milk_bucket_7": "空手轻点 · 壶嘴吹出咖啡香圈",
    "milk_bucket_4": "空手问时 · 茶杯报出游戏时间",
    "cauldron_5": "空手轻点 · 浅水槽吹出彩泡",
    "cauldron_6": "空手轻点 · 深水槽卷起泡泡旋涡",
    **{"bowl_"+part: "空手敲左、中、右 · 潜行回放最近 12 音"
       for part in ("0","1","2","2a","3","3a","4","4a","4b","5","5a","5b","5c")},
}

# Honey wings use the pale cream of Mizuno's bee entity. Egg whites follow
# items/egg and CIT egg_0. The notes use the gold ingot's stepped reflection.
# The last three blue-grey shades and glint are shared with ui/bubble.
PALETTE = {
    "k":"271818", "d":"371d11", "b":"4b2813", "t":"7c490c", "o":"a56211",
    "a":"dcac29", "y":"eac255", "l":"ffe9a6", "i":"f8f0ce",
    "s":"6c6143", "c":"8a7f5e", "e":"bdb18e", "r":"dbcda6", "u":"ecdeb9",
    "w":"f2e7cb", "p":"fff3df", "h":"b48a4f", "v":"efdaad",
    "g":"db9c36", "j":"eec640", "f":"fff0a4", "n":"b47624", "m":"986924",
    "x":"4d686c", "q":"799aa0", "B":"a8c9cf", "W":"f6fdff", "G":"d5d5ce",
    ".":"a8c9cf24", "+":"a8c9cf68", ":":"a8c9cfb0",
}
EGG = [
    "      ccc",        "   cccruuccc",    "  ceuwwwwuruc",   " cruwwuwwwuurrc",
    " crwwujjjguurrec", "cuwpujfyyjgurrhc", "cwwpufyffyjgrvec", "crwwwjyfyajgruuc",
    "ceuuujyaagnurrc",  " cruugjagnnvrec",  " cruuvgnnhvrerh",  "  ceuuvvvurreeh",
    "   heruuurreeh",   "    heerreehh",    "      chhhc",
]
# The body, legs and feelers stay on the same pixels through each wingbeat.
BODY = [
    "  k  b  lyt",   "   dd  lyt",     "  ddbbddbbdd",   " kdbbtkyykagdk",
    " kdottkyykaybd", "kdklatkaakgabdk", "kdkkotkaakgobdk"," ktagtbootttbd",
    "  bttbbtbdbdb",  "   dddkddkkk",    "    k k  k",
]
BEE = ["        yy", "      ylilly", "      liiilyll", "      yliylily", "       lyllyy"] + BODY
LOW = ["", "", "            yy", "          yliily", "        yliilly"] + BODY
NOTE = [
    "", "         bbbb", "      bbbgjjb", "   bbbgjffggb", "   bgjffggnnb",
    "   bjgnnmmgjb", "   bjb    bjb", "   bjb    bjb", "   bjb  bbfjb",
    "   bjb bgjfgb", "  bffb bjjgnb", " bjfjb bgnmb", " bjagb  bbb", " bgnmb", "  bbb",
]
BUBBLE = [
    "     qqqqBB",    "   qBGG++++BB",  "  qWWW+.....+B",   " qWW+........+B",
    " B+..W........q", "qG+...........+q","qW+...........+q", "B+............+x",
    "B.............:x","B.............:x","q+...........G:x", " q..........WBx",
    " q+........WBqx", "  q:++....:Bqx", "   xq:++::Bqx",    "     xqBBqx",
]
DROP = [" qq","qGBq","qWBq","qBBx","qBqx"," xx"]


def atlas():
    image = Image.new("RGBA",(32,64))
    for i,rows in enumerate((EGG, BEE, NOTE, LOW, BUBBLE, DROP)):
        w,h=(4,6) if rows is DROP else (16,16)
        assert len(rows)<=h and max(map(len,rows))<=w,(i,max(map(len,rows)))
        for y,row in enumerate(rows):
            for x,p in enumerate(row):
                if p != ' ':
                    rgb=bytes.fromhex(PALETTE[p])
                    image.putpixel((16*(i%2)+(16-w)//2+x,16*(i//2)+(16-h)//2+y),
                                   tuple(rgb if len(rgb)==4 else rgb+b"\xff"))
    buf = io.BytesIO()
    image.save(buf, "PNG")
    return buf.getvalue()


def particle(name, uv, size, life, velocity, acceleration, tint=None, spin=None):
    # Script-emitted particles use dynamic motion. Speed and acceleration are
    # measured in blocks per second and blocks per second squared.
    parts = {
        "minecraft:emitter_lifetime_once": {"active_time": .05},
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_shape_point": {"direction": [0,1,0]},
        "minecraft:particle_initial_speed": velocity,
        "minecraft:particle_lifetime_expression": {"max_lifetime": life},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": acceleration},
        "minecraft:particle_appearance_billboard": {
            "size": size, "facing_camera_mode": "lookat_xyz",
            "uv": {"texture_width": 32, "texture_height": 64, "uv": uv,
                   "uv_size": [4,6] if name=="water" else [16,16]},
        },
    }
    if spin:
        parts["minecraft:particle_initial_spin"] = spin
    if tint:
        parts["minecraft:particle_appearance_tinting"] = {"color":tint}
    return {"format_version":"1.10.0", "particle_effect": {
        "description": {"identifier":"mzc:kitchen_"+name, "basic_render_parameters": {
            "material":"particles_blend" if tint else "particles_alpha",
            "texture":"textures/particle/mzc_kitchen"}},
        "components": parts,
    }}


def effects():
    age = "variable.particle_age"
    phase = "variable.phase+180*"+age
    return {
        "egg": particle("egg", [0,0], [.172, ".13*(.14+.86*math.abs(math.cos(360*variable.particle_age/variable.duration)))"],
                        "variable.duration", [0,"4.4/variable.duration",0],
                        [0,"-8.8/(variable.duration*variable.duration)",0],
                        spin={"rotation":-12,"rotation_rate":"24/variable.duration"}),
        "bee": particle("bee", [16, "16*math.mod(math.floor(variable.particle_age*18),2)"],
                        [.12,.12], 2, [0,1.2,"1.1*math.cos(variable.phase)"],
                        ["-3.45*math.cos("+phase+")",-1.2,"-3.45*math.sin("+phase+")"]),
        "note": particle("note", [0,16], [.090,.090], .65,
                         ["variable.side*.24",.95,0],[0,-.8,0],
                         [1,1,1,"math.min(1,5*(.65-variable.particle_age))"],
                         {"rotation":"variable.side*12","rotation_rate":"-variable.side*36"}),
        "water": particle("water", [22,37], [.027,.039], .25,
                          [0,-.08,0],[0,-4.36,0],[1,1,1,.86]),
        "foam": particle("foam", [0,32], [.076,.076], 1.25,
                         [".24*math.sin(variable.phase)",.52,".24*math.cos(variable.phase)"],[0,.40,0],
                         [".96+.04*math.cos(variable.phase)",".97+.03*math.sin(variable.phase)",1,
                          "math.min(1,4*(1.25-variable.particle_age))"]),
    }


def strip(doc):
    doc["minecraft:block"]["components"].pop(ACTION, None)
    return doc


def generate(check=False):
    for key in HINTS:
        path = BP / "blocks" / (key+".json")
        original = read(path)
        doc = strip(deepcopy(original))
        b = doc["minecraft:block"]
        assert b["description"]["states"] == {"mzc:turn":[0,1,2,3]}, key
        b["components"][ACTION] = {}
        if check:
            assert doc==original, key
        else:
            save(path,doc)
    for name,doc in effects().items():
        path = RP / "particles" / ("kitchen_"+name+".json")
        if check:
            assert read(path)==doc, name
        else:
            save(path,json.dumps(doc,indent=2)+"\n")
    path = RP / "textures/particle/mzc_kitchen.png"
    if check:
        with Image.open(path) as current, Image.open(io.BytesIO(atlas())) as expected:
            assert current.size==expected.size and current.convert("RGBA").tobytes()==expected.tobytes()
    else:
        save(path,atlas())
    print(f"Kitchen: {len(HINTS)} props, {len(effects())} particle types, no added states")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
