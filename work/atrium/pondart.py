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
    "bucket_of_cod_0": (9, 8.5, [(0, 4), (0, 19), (0, 70)]),
    "bucket_of_salmon_0": (9, 8.4, [(20, 8), (17, 17), (6, 73)]),
    "bucket_of_pufferfish_0": (11, 6.25, [(0, 0), (0, -9), (0, 12)]),
    "bucket_of_tropical_fish_0": (9, 9.5, [(0, -22), (0, -9), (0, 24)]),
    "bucket_of_tropical_fish_1": (9, 8, [(3, -5), (8, -14), (0, 15)]),
}
HINTS = {k: "空手轻点 · 小鱼跃出水面" for k in FISH}
HINTS[ROD] = "空手轻点 · 钓竿扬起，铃铛轻响"


def salmon(parts, step):
    # The bucket only contains what pokes out of the water. Adapt the rear
    # segment of the hanging salmon to the bucket's head-up UV orientation.
    head, front, dorsal, fin = parts
    hanging = read(MODELS / "raw_salmon_2_part2.geo.json")[GEO][0]["bones"][-1]["cubes"]
    rear, tail = deepcopy(hanging[3]), deepcopy(hanging[5])
    assert rear["size"] == [5, 8, 3] and tail["size"] == [5, 5, 0.01]
    for part in (rear, tail):
        for face in part["uv"].values():
            face.update(material_instance="mat2", uv_rotation=90)
    sides = rear["uv"]
    sides["east"], sides["west"] = sides["west"], sides["east"]
    sides["down"] = sides.pop("up")
    # The sixth column of the forked fin is in the next block of the hanging model.
    for face in tail["uv"].values():
        face["uv_size"][0] = 6
    for part in parts:
        part.pop("pivot", None)
        part.pop("rotation", None)
    def fit(part, origin, size):
        part.update(origin=origin, size=size)
        return part
    # Keep the fish the same size throughout its arc. The two pectoral fins
    # stay attached and the tail flicks about its base, not the bucket centre.
    shoulder = fit(fin, [1.3, 4, 1.35], [.02, 1.75, 1.7])
    other = deepcopy(shoulder)
    other["origin"][2] = -3.05
    for face in other["uv"].values():
        face["uv"][0] += face["uv_size"][0]
        face["uv_size"][0] *= -1
    tail.update(pivot=[0, -5, 0], rotation=[(15, -14, 12)[step-1], 0, 0])
    return [
        fit(head, [-1.8, 5.75, -.9], [3.6, 2.75, 1.8]),
        fit(front, [-2.25, -.25, -1.35], [4.5, 6, 2.7]),
        fit(rear, [-2.25, -5, -1.35], [4.5, 4.75, 2.7]),
        fit(tail, [-2.25, -8.8, -.02], [4.5, 3.9, .04]),
        fit(dorsal, [-3.95, -2.5, -.02], [1.7, 4, .04]),
        shoulder, other,
    ]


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
    progress = (.29, .68, 1) if key == "bucket_of_salmon_0" else (.36, .78, 1)
    rise = round(peak * progress[step-1], 4)
    pitch, roll = tilt[step-1]
    if key == "bucket_of_salmon_0":
        fish = salmon(fish, step)
    elif key == "bucket_of_tropical_fish_0":
        # The two faces must agree on which end of the fin attaches to the body.
        fish[3]["uv"]["north"].update(uv=[16, 2], uv_size=[-4, 3])
        fish[3]["origin"][0] = -6.9
    elif key == "bucket_of_cod_0":
        # Fold towards broadside at the apex so the entire tail clears the lip.
        for cube in fish:
            cube["rotation"][0] = (32, 24, 8)[step-1]
    for cube in fish:
        for field in ("origin", "pivot"):
            if field in cube:
                cube[field][1] = round(cube[field][1] + rise +
                                      (centre if key == "bucket_of_salmon_0" else 0), 5)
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
