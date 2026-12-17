"""Build the five animated tabletop models from their unmodified resting poses."""
import argparse
import copy
import math
from common import BP, RP, read, save

SHOW = "mzc:show"
GEOMETRY = "minecraft:geometry"
SCALE = "light_weighted_pressure_plate_0"
LAPTOP = "book_and_quill_4"
COUNTS = {"gold_block_0": 2, "gold_block_1": 2, SCALE: 4, LAPTOP: 3, "chest_0": 4}
ACTIONS = {
    "mzc:teatime": ("cauldron_1", "cauldron_1a", "cauldron_4", "cauldron_4a", "cauldron_4b",
                    "cauldron_4c", "cauldron_4d", "milk_bucket_3", "milk_bucket_5"),
    "mzc:alchemy": ("potion_0", "splash_potion_0", "lingering_potion_0", "cauldron_0a", "enchanted_book_1"),
}
HANDLERS = {k: action for action, keys in ACTIONS.items() for k in keys}
MODELS = RP / "models/blocks/mzc"


def lift(cube, dx, dy):
    for key in ("origin", "pivot"):
        if key in cube:
            cube[key][0] = round(cube[key][0] + dx, 5)
            cube[key][1] = round(cube[key][1] + dy, 5)


def box(at, size, m, u, v):
    # Sample opaque pixels of the existing gift wrap for the coin and screen accents.
    uv = {side: dict(uv=[u + .125, v + .125], uv_size=[.75, .75], material_instance=m)
          for side in ("north", "south", "east", "west", "up", "down")}
    return dict(origin=at, size=size, uv=uv)


def treasure(cubes, step):
    body, lock = cubes
    lid = copy.deepcopy(body)
    lid["origin"][1], lid["size"][1], body["size"][1] = 6, 4, 6
    for side in ("north", "south", "east", "west"):
        lid["uv"][side]["uv_size"][1] = 2
        face = body["uv"][side]
        face["uv"][1] += 2
        face["uv_size"][1] = 3
    # A dark inset and a small stack of coins only appear while the lid is up.
    body["uv"]["up"] = copy.deepcopy(body["uv"]["down"])
    cubes.append(lid)
    for c in (lid, lock):
        c.update(pivot=[0, 6, -5], rotation=[[19, 41, 63, 81][step-1], 0, 0])
    for x, z, h in [(-3, -1, .5), (-.5, -2.5, 1), (1, .25, .5), (-1.25, .75, 1.5)]:
        cubes.append(box([x, 6, z], [2, h, 2], "ribbon", 11, 0))


def game(cubes, step):
    # Keep the original rim, hinge and keyboard. Three cream keys light in turn.
    panel = cubes[2]
    def patch(x, y, w, h, offset, u, v):
        c = box([x, y, -3 + offset], [w, h, 0], "ribbon", u, v)
        c["uv"] = {"south": c["uv"]["south"]}
        c.update(pivot=panel["pivot"], rotation=panel["rotation"])
        cubes.append(c)
    patch(-6, 2, 12, 8, .025, 10, 2)
    for i in (1, 2, 3):
        # Bedrock model +X points to screen left when viewed from the south.
        x = (2-i)*4
        active = i == step
        patch(x-1.5, 3.5, 3, 4.5, .055, 11 if active else 9, 0 if active else 1)
        for j in range(i):
            patch(x-.5*(i-1)+j-.3, 5.4, .6, .7, .085, 4 if active else 3, 1)
        if active:
            patch(x-.5, 8.4, 1, .65, .085, 3, 1)


def pose(k, cubes, step):
    if k == LAPTOP:
        game(cubes, step)
    elif k == SCALE:
        # Rotate the beam, but translate the suspension points so pans stay level.
        angle = (8, 19, -8, -19)[step-1]
        cubes[4].update(pivot=[0, 12.5, 0], rotation=[0, 0, angle])
        a = math.radians(angle)
        for i, c in enumerate(cubes[5:]):
            x = 5.5 if i < 3 else -5.5
            lift(c, x*(math.cos(a)-1) - 1.5*math.sin(a), -x*math.sin(a)+1.5*(1-math.cos(a)))
    elif k == "chest_0":
        treasure(cubes, step)
    else:
        for i, c in enumerate(cubes):
            # The long parcel tucked beside the red box answers a beat later.
            height = (1.35, 3.5) if k == "gold_block_1" or i < 5 else (1.75, .25)
            lift(c, 0, height[step-1])


def strip(doc):
    b = doc["minecraft:block"]
    k = b["description"]["identifier"].split(":")[1]
    if k in HANDLERS:
        b["components"].pop(HANDLERS[k], None)
        return doc
    b["description"]["states"].pop(SHOW, None)
    b["components"].pop("mzc:tabletop", None)
    b["permutations"] = [p for p in b["permutations"] if SHOW not in p["condition"]]
    if k in (LAPTOP, "chest_0"):
        b["components"]["minecraft:material_instances"].pop("ribbon", None)
    return doc


def generate(check=False):
    for k, action in HANDLERS.items():
        path = BP / "blocks" / (k+".json")
        doc = read(path)
        if check:
            assert doc["minecraft:block"]["components"][action] == {}, k
        else:
            doc["minecraft:block"]["components"][action] = {}
            save(path, doc)
    for k, count in COUNTS.items():
        path = BP / "blocks" / (k+".json")
        original = read(path)
        doc = strip(copy.deepcopy(original))
        b = doc["minecraft:block"]
        b["description"]["states"][SHOW] = list(range(count+1))
        b["components"]["mzc:tabletop"] = {}
        if k in (LAPTOP, "chest_0"):
            mats = b["components"]["minecraft:material_instances"]
            mats["ribbon"] = dict(mats["*"], texture="mzc_cit_gold_block_1")
        b["permutations"].append({
            "condition": "q.block_state('mzc:show') != 0",
            "components": {"minecraft:tick": {"interval_range": [10,10], "looping": True},
                           "mzc:show_reset": {}}})
        shapes = []
        for turn in range(4):
            src = k + (f"_r{turn}" if turn else "")
            base, = read(MODELS / (src+".geo.json"))[GEOMETRY]
            for step in range(1, count+1):
                g = copy.deepcopy(base)
                name = f"geometry.mzc.show_{k}_{turn}_{step}"
                g["description"]["identifier"] = name
                pose(k, g["bones"][-1]["cubes"], step)
                shapes.append(g)
                b["permutations"].append({
                    "condition": f"q.block_state('mzc:show') == {step} && q.block_state('mzc:turn') == {turn}",
                    "components": {GEOMETRY: name}})
        dest = MODELS / ("show_"+k+".geo.json")
        geo = {"format_version": "1.21.0", GEOMETRY: shapes}
        if check:
            assert doc == original and read(dest) == geo, k
        else:
            save(dest, geo)
            save(path, doc)
    print("Tabletop poses:", 4*sum(COUNTS.values()), "additional permutations:", 16*sum(COUNTS.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
