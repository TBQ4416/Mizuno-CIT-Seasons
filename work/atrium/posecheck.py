"""Check every resting and moving model selected by the interactive displays."""
from itertools import product

import numpy as np
from PIL import Image
import gardenart
import momentart
import pondart
import postart
import stoveart
from common import RP, bp, read
from viewmesh import turn
from wallcheck import DIR, GEO, TURN, components, rotate

FAMILIES = {
    'garden': (*gardenart.FLIERS, gardenart.CAN),
    'pond': pondart.HINTS,
    'post': postart.COUNTS,
    'show': momentart.COUNTS,
    'stove': stoveart.HINTS,
}


def vertices(model):
    bones = {bone["name"]: bone for bone in model["bones"]}
    points = []
    for bone in bones.values():
        for cube in bone.get("cubes", []):
            x, y, z = cube["origin"]
            w, h, d = cube["size"]
            pad = cube.get("inflate", 0)
            coords = product((-x-w-pad, -x+pad), (y-pad, y+h+pad), (z-pad, z+d+pad))
            v = turn(np.array(list(coords), float), cube)
            parent = bone
            while parent:
                v = turn(v, parent)
                parent = bones[parent["parent"]] if "parent" in parent else None
            points.extend(v)
    return np.array(points)


def check_bounds(v):
    # https://learn.microsoft.com/minecraft/creator/documents/customblockoversized
    # Check the overlap as well as the absolute limits. A small model can fly
    # entirely out of its block and still pass the size test.
    low, high = v.min(axis=0), v.max(axis=0)
    overlap = np.minimum(high, [8,16,8]) - np.maximum(low, [-8,0,-8])
    # A flat prop such as the resting rod can be thinner than a pixel.
    # In that case the entire thin axis must stay inside the block.
    required = np.minimum(1, high-low)
    return (np.all(low >= -30) and np.all(high <= 30) and
            np.all(high-low <= 30) and np.all(overlap >= required)), overlap


def check_wings(block, model):
    """Each butterfly needs exactly one visible pair on every flipbook frame."""
    tile = block["components"]["minecraft:material_instances"]["mat0"]["texture"]
    atlas = read(RP/"textures/flipbook_textures.json")
    anim, = [entry for entry in atlas if entry["atlas_tile"] == tile]
    with Image.open(RP/(anim["flipbook_texture"]+".png")) as image:
        alpha = np.asarray(image.convert("RGBA"))[:,:,3].reshape(5,16,16)
    cubes = model["bones"][-1]["cubes"]
    for start in range(0, len(cubes), 10):
        wings = []
        for cube in cubes[start:start+10]:
            sides = []
            for face in cube["uv"].values():
                u, v = face["uv"]
                du, dv = face["uv_size"]
                crop = alpha[:,min(v,v+dv):max(v,v+dv),min(u,u+du):max(u,u+du)]
                sides.append((crop > 127).any(axis=(1,2)))
            front, back = sides
            assert np.array_equal(front, back) and front.sum() == 1
            wings.append(front)
        pairs = np.array(wings).reshape(5,2,5)
        assert np.array_equal(pairs[:,0], pairs[:,1])
        assert (pairs[:,0].sum(axis=0) == 1).all(), model["description"]


def verify():
    checks = 0
    failures = []
    for family, keys in FAMILIES.items():
        for key in keys:
            block = bp(key)
            states = block["description"]["states"]
            action, = set(states) - {TURN}
            stems = [key, *(f"{key}_r{i}" for i in (1,2,3)), f"{family}_{key}"]
            models = {}
            for name in stems:
                for g in read(gardenart.MODELS / (name+".geo.json"))[GEO]:
                    identifier = g["description"]["identifier"]
                    assert identifier not in models, identifier
                    if key in gardenart.FLIERS:
                        check_wings(block, g)
                    models[identifier] = vertices(g)
            used = set()
            for t, step, facing in product(states[TURN], states[action], ("north","east","south","west")):
                cfg = components(block, {DIR:facing, TURN:t, action:step})
                name = cfg[GEO]
                used.add(name)
                transform = cfg.get("minecraft:transformation", {})
                assert not set(transform) - {"rotation"}, name
                v = rotate(models[name], transform.get("rotation", [0,0,0]), (0,8,0))
                valid, overlap = check_bounds(v)
                if not valid:
                    failures.append((name, facing, overlap.round(4).tolist()))
                checks += 1
            assert used == models.keys(), (key, used ^ models.keys())
    assert not failures, (len(failures), failures[:5])
    print("Interactive model bounds:", checks, "facing, turn and pose combinations OK")


if __name__ == "__main__":
    verify()
