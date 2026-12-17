"""Create one reversible motion for each countertop tool in every yaw."""
import argparse
from copy import deepcopy

from common import BP, RP, read, save

MODELS = RP / "models/blocks/mzc"
GEO = "minecraft:geometry"
ACTION = "mzc:stove"
POSE = "mzc:stove_pose"
KNIFE, POT, MILLS = "raw_beef_1", "cauldron_3", "sugar_2"
HINTS = {
    KNIFE: "空手轻点 · 菜刀敲出四拍",
    POT: "空手轻点 · 掀盖看炖菜，热气咕嘟冒",
    MILLS: "空手轻点 · 双瓶对转，撒盐和胡椒",
}


def motion(key, cubes):
    if key == KNIFE:
        # A single pivot keeps the blade, grip and heel together.
        assert len(cubes) == 4 and cubes[0]["size"] == [14, 2, 14]
        for part in cubes[1:]:
            assert part["pivot"] == [-4, 2, -1] and part["rotation"] == [22.5, 0, 0]
            part["origin"][1] += 3.5
            part["pivot"][1] += 3.5
            part["rotation"][0] = 29
    elif key == POT:
        assert len(cubes) == 6 and cubes[1]["size"] == [9, 1, 9]
        # The cooking pot atlas already has a stew and dark rim at lower right.
        # The closed lid originally had no underside.
        cubes[0]["uv"]["up"].update(uv=[15, 15], uv_size=[-6, -6])
        cubes[1]["uv"]["down"] = deepcopy(cubes[1]["uv"]["up"])
        for i in (1, 4, 5):
            part = cubes[i]
            part["origin"][1] += .25
            part.update(pivot=[0, 10, -4.5], rotation=[28, 0, 0])
    else:
        assert key == MILLS and len(cubes) == 8
        for i, side in ((0, 1), (4, -1)):
            pivot = [3*side, 10.5, 2*side]
            assert cubes[i+2]["origin"] == [pivot[0]-2, 7, pivot[2]-2]
            for part in cubes[i:i+4]:
                part["origin"][1] += 3.5
            for part in cubes[i+2:i+4]:
                part.update(pivot=pivot, rotation=[0, 37*side, 0])
            # Twisting uncovers the four corners of each narrow neck.
            cubes[i+1]["uv"]["up"] = deepcopy(cubes[i]["uv"]["up"])


def strip(doc):
    b = doc["minecraft:block"]
    b["components"].pop(ACTION, None)
    b["description"]["states"].pop(POSE, None)
    b["permutations"] = [p for p in b["permutations"] if POSE not in p["condition"]]
    return doc


def generate(check=False):
    for key in HINTS:
        path = BP / "blocks" / (key + ".json")
        original = read(path)
        doc = strip(deepcopy(original))
        block = doc["minecraft:block"]
        states = block["description"]["states"]
        assert states == {"mzc:turn": [0, 1, 2, 3]}, key
        block["components"][ACTION] = {}
        states[POSE] = [0, 1]
        awake = f"q.block_state('{POSE}') == 1"
        block["permutations"].append({
            "condition": awake,
            "components": {"minecraft:tick": {"interval_range": [10, 10], "looping": True},
                           "mzc:stove_reset": {}}})
        shapes = []
        for turn in states["mzc:turn"]:
            src = key + (f"_r{turn}" if turn else "")
            shape, = read(MODELS / (src + ".geo.json"))[GEO]
            name = f"geometry.mzc.stove_{key}_{turn}_1"
            shape["description"]["identifier"] = name
            motion(key, shape["bones"][-1]["cubes"])
            shapes.append(shape)
            block["permutations"].append({
                "condition": f"{awake} && q.block_state('mzc:turn') == {turn}",
                "components": {GEO: name}})
        dest = MODELS / f"stove_{key}.geo.json"
        resources = {"format_version": "1.21.0", GEO: shapes}
        if check:
            assert doc == original and read(dest) == resources, key
        else:
            save(path, doc)
            save(dest, resources)
    print("Stove: 3 tools, 12 native poses, 48 additional permutations")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
