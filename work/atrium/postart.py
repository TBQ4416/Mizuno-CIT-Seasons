"""Compile the writing desk's temporary poses from the original tabletop models."""
import argparse
from copy import deepcopy
import math

from common import BP, RP, read, save

PAGE = "mzc:page"
GEO = "minecraft:geometry"
MODELS = RP / "models/blocks/mzc"
COUNTS = {"book_and_quill_1": 4, "book_and_quill_2": 3, "book_1": 3, "paper_2": 3, "book_10": 3}


def quill(cubes, i):
    # Pivot at the centre of the lowest opaque texel on the nib.
    sheet, _, _, feather = cubes
    x, y, z, angle = [(0, 3.7, -.8, 7), (3.5, .17, 2.5, -9),
                      (2, .17, 2.5, 8), (-.5, .17, 2.5, -5)][i]
    feather.update(origin=[x-5.5, y, z], pivot=[x, y, z], rotation=[angle, 0, 0])
    # The signature uses an existing pale ink pixel on blank row 7.
    for a, width in [(3, 1), (1.7, .7), (-.7, 1.5)][:i]:
        ink = deepcopy(sheet["uv"]["up"])
        ink.update(uv=[3.875, 6.875], uv_size=[-.75, -.75])
        cubes.append(dict(origin=[a, .15, 2.15], size=[width, 0, .7], uv={"up": ink}))


def letter(cubes, i):
    # The letter slides out behind the envelope. Rotate both around the same
    # lower fold so the two layers keep a consistent gap in every frame.
    envelope = cubes[2]
    x, y, z, pitch, yaw = [(2.9, 2.55, -.3, -25, -15),
                           (2.2, 3.15, 1, -46, -7), (1.5, 3.5, 2, -66, 0)][i]
    pivot = [x, y, z]
    envelope.update(origin=[x-3.5, y, z-5], rotation=[pitch, yaw, 0], pivot=pivot)
    if i:
        page = deepcopy(cubes[1])
        page.update(origin=[x-3.5, y-.08, z-(7 if i==1 else 9.5)],
                    rotation=[pitch, yaw, 0], pivot=pivot)
        cubes.append(page)


def book(cubes, i):
    # Two connected strips make the far edge trail as the page crosses the
    # spine. Reverse the back UVs so it lands on the opposite page.
    inner, outer = [(58, 28), (116, 80), (171, -149)][i]
    x, y = 0, 2.04
    for width, angle, start in [(4, inner, 0), (3, outer, 4)]:
        up = dict(uv=[7+start+width, 13], uv_size=[-width, -10], material_instance="mat1")
        down = dict(uv=[7-start-width, 3], uv_size=[width, 10], material_instance="mat1")
        cubes.append(dict(origin=[x-width, y, -5], size=[width, 0, 10],
                          pivot=[x, y, 0], rotation=[0, 0, angle], uv=dict(up=up, down=down)))
        x -= width*math.cos(math.radians(angle))
        y += width*math.sin(math.radians(angle))
        assert y > 1


def scraps(cubes, i):
    # Move each wad's crossed planes and their individual pivots together.
    for group, h, sway in [(cubes[1:5], [4, 2.6, .2][i], .22), (cubes[5:9], [.3, 4.8, 3][i], -.18)]:
        for part in group:
            for k in ("origin", "pivot"):
                part[k][0] = round(part[k][0] + h*sway, 4)
                part[k][1] = round(part[k][1] + h, 4)


def scroll(cubes, i):
    # The loosened ribbon falls beside the sheet. Reveal a wider crop of the
    # illustration in the original texture, keeping each roller on its rod.
    a, axle, b, other, sheet, ribbon, knot = cubes
    dx = (1.15, 2.75, 3.95)[i]
    for part in (a, axle):
        part["origin"][0] += dx
    for part in (b, other):
        part["origin"][0] -= dx
    sheet["origin"][0] = -dx
    sheet["size"][0] = 1+2*dx
    w = (2, 4, 6)[i]
    for side, v, dv in (("up", 13, -10), ("down", 3, 10)):
        sheet["uv"][side].update(uv=[9+w/2, v], uv_size=[-w, dv])
    ribbon.update(origin=[-5, .015, 6.1], size=[11, .12, 1.02])
    knot.update(origin=[-.5, .18, 4.6], pivot=[.5, .18, 6.6])


POSE = dict(book_and_quill_1=quill, book_and_quill_2=letter, book_1=book,
            paper_2=scraps, book_10=scroll)


def strip(doc):
    b = doc["minecraft:block"]
    b["description"]["states"].pop(PAGE, None)
    b["components"].pop("mzc:post", None)
    b["permutations"] = [p for p in b["permutations"] if PAGE not in p["condition"]]
    return doc


def generate(check=False):
    for key, count in COUNTS.items():
        path = BP / "blocks" / f"{key}.json"
        original = read(path)
        doc = strip(deepcopy(original))
        b = doc["minecraft:block"]
        states = b["description"]["states"]
        assert states == {"mzc:turn": [0, 1, 2, 3]}
        states[PAGE] = list(range(count+1))
        b["components"]["mzc:post"] = {}
        b["permutations"].append({
            "condition": "q.block_state('mzc:page') != 0",
            "components": {"minecraft:tick": {"interval_range": [50, 50], "looping": True},
                           "mzc:post_reset": {}}})
        poses = []
        for turn in range(4):
            src = key + (f"_r{turn}" if turn else "")
            base, = read(MODELS / (src+".geo.json"))[GEO]
            for step in range(1, count+1):
                model = deepcopy(base)
                name = f"geometry.mzc.post_{key}_{turn}_{step}"
                model["description"]["identifier"] = name
                POSE[key](model["bones"][-1]["cubes"], step-1)
                poses.append(model)
                b["permutations"].append({
                    "condition": f"q.block_state('mzc:page') == {step} && q.block_state('mzc:turn') == {turn}",
                    "components": {GEO: name}})
        geo = {"format_version": "1.21.0", GEO: poses}
        out = MODELS / f"post_{key}.geo.json"
        if check:
            assert doc == original and read(out) == geo, key
        else:
            save(path, doc)
            save(out, geo)
    print("Writing desk poses:", 4*sum(COUNTS.values()), "additional permutations:", 16*sum(COUNTS.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
