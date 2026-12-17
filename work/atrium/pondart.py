"""Animate only the fish in each bucket, and hinge the rod at its handle."""
import argparse
from copy import deepcopy
from common import BP, RP, read, save

ROD = "fishing_rod_1"
POSE = "mzc:leap"
GEO = "minecraft:geometry"
MODELS = RP / "models/blocks/mzc"
# Each fish keeps its own model, UVs and fins. The tilt is applied above
# the original cube pivots and below the block's 22.5-degree yaw bone.
# Body centre, peak height above rest, successive pitch/roll offsets.
FISH = {
    "bucket_of_cod_0": (9, 8, [(-10, 0), (-17, -6), (13, -15)]),
    "bucket_of_salmon_0": (10, 7.5, [(-6, 3), (-12, 9), (15, 16)]),
    "bucket_of_pufferfish_0": (11, 6, [(0, -4), (0, -9), (0, 12)]),
    "bucket_of_tropical_fish_0": (9, 9.5, [(0, -7), (0, -16), (0, 18)]),
    "bucket_of_tropical_fish_1": (9, 8, [(3, -5), (8, -14), (0, 15)]),
}
HINTS = {k: "空手逗鱼 · 先点平放钓鱼竿可垂钓" for k in FISH}
HINTS[ROD] = "空手拿竿 · 再点鱼桶 · 铃响时点桶收线"


def animate(model, key, step):
    root = model["bones"][-1]
    assert root["name"] == "root"
    if key == ROD:
        # The source rod cubes already have a half-turn. The grip lies at -Z.
        root.update(pivot=[0, 0, -5.95], rotation=[(10, 27, 48)[step-1], 0, 0])
        return
    stationary, fish = [], []
    for cube in root["cubes"]:
        materials = {v["material_instance"] for v in cube["uv"].values()}
        assert len(materials) == 1 and materials <= {"mat0", "mat1", "mat2"}
        (fish if "mat2" in materials else stationary).append(cube)
    assert fish and len(stationary) == 11
    root["cubes"] = stationary
    centre, peak, tilt = FISH[key]
    rise = round(peak * (.36, .78, 1)[step-1], 4)
    pitch, roll = tilt[step-1]
    for cube in fish:
        for field in ("origin", "pivot"):
            if field in cube:
                cube[field][1] = round(cube[field][1] + rise, 5)
    model["bones"].append(dict(name="fish", parent="root", pivot=[0, centre+rise, 0],
                               rotation=[pitch, 0, roll], cubes=fish))


def strip(doc):
    b = doc["minecraft:block"]
    b["description"]["states"].pop(POSE, None)
    b["components"].pop("mzc:pond", None)
    b["permutations"] = [p for p in b["permutations"] if POSE not in p["condition"]]
    return doc


def generate(check=False):
    for key in HINTS:
        path = BP / "blocks" / (key+".json")
        original = read(path)
        doc = strip(deepcopy(original))
        b = doc["minecraft:block"]
        assert b["description"]["states"] == {"mzc:turn": [0, 1, 2, 3]}
        b["description"]["states"][POSE] = [0, 1, 2, 3]
        b["components"]["mzc:pond"] = {}
        b["permutations"].append({
            "condition": "q.block_state('mzc:leap') != 0",
            "components": {"minecraft:tick": {"interval_range": [16, 16], "looping": True},
                           "mzc:pond_reset": {}}})
        shapes = []
        for yaw in range(4):
            name = key + (f"_r{yaw}" if yaw else "")
            base, = read(MODELS / (name + ".geo.json"))[GEO]
            for step in (1, 2, 3):
                model = deepcopy(base)
                identifier = f"geometry.mzc.pond_{key}_{yaw}_{step}"
                model["description"]["identifier"] = identifier
                animate(model, key, step)
                shapes.append(model)
                b["permutations"].append({
                    "condition": f"q.block_state('mzc:leap') == {step} && q.block_state('mzc:turn') == {yaw}",
                    "components": {GEO: identifier}})
        dest = MODELS / ("pond_"+key+".geo.json")
        geo = {"format_version": "1.21.0", GEO: shapes}
        if check:
            assert doc == original and read(dest) == geo, key
        else:
            save(dest, geo)
            save(path, doc)
    print("Pond poses:", len(HINTS)*12, "additional permutations:", len(HINTS)*48)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
