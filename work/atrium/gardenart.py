"""Add four native poses per moving garden ornament. Reuse Mizuno's wing flipbook."""
import argparse
from copy import deepcopy

from common import BP, RP, read, save

MODELS = RP / "models/blocks/mzc"
GEOMETRY = "minecraft:geometry"
ACTION = "mzc:garden"
POSE = "mzc:garden_pose"
CAN = "water_bucket_3"
FLIERS = ("blue_orchid_1", "dandelion_1", "dandelion_2")
FLOWERS = (
    "azure_bluet_0", "blue_orchid_0", "cornflower_0", "dandelion_0", "oxeye_daisy_0",
    "poppy_0", "lilac_0", "peony_0", "rose_bush_0", "sunflower_0", "allium_0",
    "lily_of_the_valley_0", "wither_rose_0", "cactus_2",
    *(color + "_tulip_0" + suffix for color in ("red", "orange", "pink", "white") for suffix in ("", "a"))
)
HINTS = {
    **{k: "空手轻点 · 蝴蝶起舞" for k in FLIERS},
    CAN: "空手轻点 · 壶嘴洒水",
    **{k: "空手轻点 · 花瓣飘落，蝴蝶飞来" for k in FLOWERS},
}


def shift(cube, offset):
    for field in ("origin", "pivot"):
        if field in cube:
            cube[field] = [round(a + b, 5) for a, b in zip(cube[field], offset)]


def pose(k, bone, step):
    cubes = bone["cubes"]
    if k == CAN:
        # Lift first, then rotate the entire can around its front foot. Retain
        # the 45-degree bends in the two cubes forming the neck and rose.
        assert len(cubes) == 6 and cubes[1]["pivot"] == [6.5, 7, 0]
        dx, dy, tilt = ((-.5, 1.8, 6), (-1.5, 3.2, 23), (-2.25, 4.2, 42), (-3, 4.6, 58))[step-1]
        for c in cubes:
            shift(c, (dx, dy, 0))
        bone.update(pivot=[2.5 + dx, dy, 0], rotation=[0, 0, tilt])
        return

    # Each of the five flipbook frames has a separate pair of wing meshes.
    # Move all ten together, so a texture frame change never splits a body.
    assert len(cubes) == (20 if k == "dandelion_1" else 10)
    x, y, z = ((2.5, 1.75, -.75), (2, 4, -3), (-2, 4.25, -3.5), (-2.5, 1.75, -1))[step-1]
    if k == "dandelion_1":
        # The upper yellow butterfly starts at 22.25 px. Send it down and its
        # companion up to keep the entire figure within the 24 px ceiling.
        for c in cubes[:10]:
            shift(c, (x, -y, z))
        for c in cubes[10:]:
            shift(c, (-x, y, -z))
    else:
        # The lowest single wing starts at y=11.75. Keep 1.75 pixels
        # inside the block even at the top of the flight, in every yaw.
        lift = (1.25, 2.25, 2.5, 1.25)[step-1]
        for c in cubes:
            shift(c, (-x if k == "dandelion_2" else x, lift, z))


def strip(doc):
    b = doc["minecraft:block"]
    b["components"].pop(ACTION, None)
    b["description"]["states"].pop(POSE, None)
    b["permutations"] = [p for p in b["permutations"] if POSE not in p["condition"]]
    return doc


def generate(check=False):
    for k in HINTS:
        path = BP / "blocks" / (k+".json")
        original = read(path)
        doc = strip(deepcopy(original))
        b = doc["minecraft:block"]
        expected = {"mzc:turn": [0, 1, 2, 3]}
        if k == "lily_of_the_valley_0":
            expected["mzc:surface"] = list(range(6))
        assert b["description"]["states"] == expected, k
        b["components"][ACTION] = {}
        if k not in FLOWERS:
            b["description"]["states"][POSE] = list(range(5))
            b["permutations"].append({
                "condition": f"q.block_state('{POSE}') != 0",
                "components": {"minecraft:tick": {"interval_range": [10, 10], "looping": True},
                               "mzc:garden_reset": {}}})
            shapes = []
            for turn in range(4):
                src = k + (f"_r{turn}" if turn else "")
                base, = read(MODELS / (src+".geo.json"))[GEOMETRY]
                for step in range(1, 5):
                    g = deepcopy(base)
                    name = f"geometry.mzc.garden_{k}_{turn}_{step}"
                    g["description"]["identifier"] = name
                    pose(k, g["bones"][-1], step)
                    shapes.append(g)
                    b["permutations"].append({
                        "condition": f"q.block_state('{POSE}') == {step} && q.block_state('mzc:turn') == {turn}",
                        "components": {GEOMETRY: name}})
            dest = MODELS / ("garden_"+k+".geo.json")
            geo = {"format_version": "1.21.0", GEOMETRY: shapes}
            if check:
                assert read(dest) == geo, k
            else:
                save(dest, geo)
        if check:
            assert doc == original, k
        else:
            save(path, doc)
    print(f"Garden: {len(FLOWERS)} flowers, 64 native poses, 256 additional permutations")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
