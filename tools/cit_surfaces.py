"""Compile native floor, ceiling and wall bones for six single-block ornaments."""
import argparse
import json
import math
from copy import deepcopy
from itertools import product
from pathlib import Path

from cit_size_audit import ANGLES, block_points, limits, read, rotate

ROOT = Path(__file__).resolve().parents[1]
GEO = "minecraft:geometry"
SEL = "minecraft:selection_box"
TURN = "mzc:turn"
SURFACE = "mzc:surface"
MOUNTS = ("spruce_leaves_3", "spruce_leaves_3a", "painting_decor_16",
          "painting_decor_16a", "lily_of_the_valley_0", "glowstone_0")
NAMES = ("floor", "ceiling", "wall_0", "wall_90", "wall_180", "wall_270")


def transform(points, obj, inverse=False):
    x, y, z = obj.get("pivot", (0, 0, 0))
    angles = obj.get("rotation", (0, 0, 0))
    for axis in (range(2, -1, -1) if inverse else range(3)):
        sign = (1 if axis == 2 else -1) * (-1 if inverse else 1)
        rotate(points, axis, sign * angles[axis], (-x, y, z))
    return points


def vertices(bone, parent=None):
    result = []
    for cube in bone["cubes"]:
        x, y, z = cube["origin"]
        w, h, d = cube["size"]
        assert not cube.get("inflate")
        corners = list(map(list, product((-x-w, -x), (y, y+h), (z, z+d))))
        result.extend(transform(corners, cube))
    transform(result, bone)
    return transform(result, parent) if parent else result


def shift(cubes, offset):
    for cube in cubes:
        for field in ("origin", "pivot"):
            if field in cube:
                cube[field] = [round(x + dx, 7) for x, dx in zip(cube[field], offset)]


def bounds(points):
    return [(min(v), max(v)) for v in zip(*points)]


def box(points):
    # Round outwards and clip only the hit box to the selectable grid cell.
    edges = []
    for (a, b), low in zip(bounds(points), (-8, 0, -8)):
        edges.append((max(low, math.floor(a*1024)/1024), min(low+16, math.ceil(b*1024)/1024)))
    assert all(a < b for a, b in edges)
    return dict(origin=[a for a, _ in edges], size=[b-a for a, b in edges])


def align(name, cubes, mode):
    bone = dict(name=NAMES[mode], pivot=[0, 8, 0], cubes=deepcopy(cubes))
    if mode == 0:
        return bone
    if mode == 1:
        # Turn the front of the bow and the lantern toward someone looking
        # up. A simple vertical offset would hide the bow behind the foliage.
        upright = name in ("spruce_leaves_3", "glowstone_0")
        bone["rotation"] = [-90, 0, 0] if upright else [0, 0, 180]
    elif name not in ("spruce_leaves_3", "glowstone_0"):
        # Floor normal +Y becomes +Z. The life ring's -Z clasp points up.
        bone["rotation"] = [-90, 0, 0]
    (x0, x1), (y0, y1), (z0, z1) = bounds(vertices(bone))
    delta = [-(x0+x1)/2, 8-(y0+y1)/2, -(z0+z1)/2]
    if mode == 1:
        delta[1] = 16-y1
    else:
        delta[2] = -8-z0
    # Move origins AND cube pivots in local space before the bone rotation.
    x, y, z = transform([delta], {"rotation":bone.get("rotation", [0]*3)}, inverse=True)[0]
    shift(bone["cubes"], (-x, y, z))
    return bone


def make_model(folder, name, turn):
    source, = read(folder / (name+".geo.json"))[GEO]
    root, = source["bones"]
    assert root.get("pivot") == [0, 0, 0] and not root.get("rotation")
    stem = f"{name}_surface_{turn}"
    geometry = "geometry.mzc."+stem
    bones, visibility, boxes, union = [], {}, {}, []
    for mode, label in enumerate(NAMES):
        item = align(name, root["cubes"], mode)
        angle = [0, ANGLES[turn], 0] if mode < 2 else [0, 0, -22.5*((mode-2)*4+turn)]
        parent = dict(name=label+"_axis", pivot=[0, 8, 0], rotation=angle)
        item["parent"] = parent["name"]
        bones.extend([parent, item])
        visibility[label] = f"q.block_state('{SURFACE}') == {mode}"
        pts = vertices(item, parent)
        union.extend(pts)
        if mode == 0:
            # Floor angles must exactly reproduce the unmodified authored models.
            original = block_points(folder, name+(f"_r{turn}" if turn else ""), 0)
            assert len(pts) == len(original)
            assert all(math.dist(a, b) < 1e-5 for a, b in zip(pts, original)), stem
        else:
            face = bounds(pts)[1][1] if mode == 1 else bounds(pts)[2][0]
            assert abs(face - (16 if mode == 1 else -8)) < 1e-5, (stem, face)
            boxes[mode] = box(pts)
    assert not limits(union), (stem, limits(union))
    model = dict(description=dict(source["description"], identifier=geometry), bones=bones)
    document = {"format_version":"1.21.0", GEO:[model]}
    return folder/(stem+".geo.json"), document, dict(identifier=geometry, bone_visibility=visibility), boxes


def compile_pack(bp, rp, check):
    updates = {}

    def emit(path, document):
        if not path.exists() or read(path) != document:
            updates[path] = json.dumps(document, ensure_ascii=False, separators=(",", ":")).encode()

    # These assemblies have always been locked to cardinal placement. Keep
    # the state key and the legal value used by beds, shutters and old saves.
    script = (bp/"scripts/rotate.js").read_text("utf8")
    fixed = json.JSONDecoder().raw_decode(script.split("const fixed = new Set(")[1])[0]
    assert len(set(fixed)) == len(fixed) == 18
    for name in fixed:
        path = bp/"blocks"/(name+".json")
        doc = read(path)
        block = doc["minecraft:block"]
        desc = block["description"]
        assert "mzc:panel" in desc["states"] or desc["traits"]["minecraft:multi_block"]["direction"] in ("east", "north")
        assert desc["states"][TURN] in ([0], [0, 1, 2, 3])
        desc["states"][TURN] = [0]
        block["permutations"] = [p for p in block["permutations"]
                                 if not any(p["condition"].startswith(f"q.block_state('{TURN}') == {t}") for t in (1, 2, 3))]
        assert all(TURN not in p["condition"] for p in block["permutations"])
        emit(path, doc)

    for name in MOUNTS:
        path = bp/"blocks"/(name+".json")
        doc = read(path)
        block = doc["minecraft:block"]
        props = block["description"]["states"]
        assert props[TURN] == [0,1,2,3] and block["components"]["minecraft:collision_box"] is False
        props[SURFACE] = list(range(len(NAMES)))
        # The lamp used its terrain mesh as an icon. Keep the original
        # single-pose geometry even in inventory contexts without block states.
        if name == "glowstone_0":
            block["components"]["minecraft:item_visual"] = {
                "geometry":"geometry.mzc."+name,
                "material_instances":deepcopy(block["components"]["minecraft:material_instances"])}
        variants = block["permutations"] = [p for p in block["permutations"] if SURFACE not in p["condition"]]
        for turn in range(4):
            mesh, model, binding, boxes = make_model(rp/"models/blocks/mzc", name, turn)
            emit(mesh, model)
            turn_test = f"q.block_state('{TURN}') == {turn}"
            native = block["components"]
            if turn:
                native, = [p["components"] for p in variants if p["condition"] == turn_test]
            native[GEO] = binding
            for mode, selection in boxes.items():
                condition = f"q.block_state('{SURFACE}') == {mode} && {turn_test}"
                variants.append(dict(condition=condition, components={SEL:selection}))
        emit(path, doc)
    if updates and check:
        raise ValueError(f"Outdated surface assets: {list(updates)[:5]}")
    for path, data in updates.items():
        temp = path.with_suffix(".writing")
        with temp.open("xb") as f:
            f.write(data)
        temp.replace(path)
    print(f"Six mounts, 24 geometries, 144 bone groups, 18 fixed assemblies, {len(updates)} updated")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, default=ROOT/"packs")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    compile_pack(args.pack/"BP", args.pack/"RP", args.check)
