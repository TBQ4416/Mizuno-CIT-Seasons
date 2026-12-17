"""Check actual pose geometry, including the tail the resting salmon lacks."""
from itertools import product

import numpy as np
from common import bp, read
from pondart import FISH, GEO, MODELS, POSE
from viewmesh import turn


def fish_vertices(model):
    bones = {bone["name"]: bone for bone in model["bones"]}
    assert bones["fish"]["parent"] == "root"
    assert len(bones["root"]["cubes"]) == 11
    parts = bones["fish"]["cubes"]
    vertices = []
    for cube in parts:
        assert all(face["material_instance"] == "mat2" for face in cube["uv"].values())
        x,y,z = cube["origin"]
        a,b,c = cube["size"]
        corners = np.array(list(product((-x-a,-x), (y,y+b), (z,z+c))), float)
        v = turn(turn(corners,cube),bones["fish"])
        vertices.extend(v)
    local = np.array(vertices)
    # Check the lip in bucket space. Both the bucket and the fish yaw together.
    below = local[local[:,1] <= 11]
    if len(below):
        assert abs(below[:,[0,2]]).max() <= 5.001, model["description"]
    v = turn(local,bones["root"])
    if "mzc_rotate" in bones:
        v = turn(v,bones["mzc_rotate"])
    return parts, v


def check_tail(parts):
    assert len(parts) == 7
    head, front, rear, tail, dorsal, left, right = parts
    assert rear["size"][1] >= 4 and tail["size"][1] >= 3
    assert "down" in rear["uv"]
    for top, base in ((head,front),(front,rear),(rear,tail)):
        joint = base["origin"][1]+base["size"][1]-top["origin"][1]
        assert -.001 <= joint <= .11
    assert abs(tail["pivot"][1]-rear["origin"][1]) < .001
    assert left["origin"][2] > 0 > right["origin"][2]
    for side in ("north","south"):
        face = tail["uv"][side]
        # Include both forks, including the column from the next hanging-fish part.
        assert face["uv_rotation"] == 90 and face["uv"][0] == 10
        assert face["uv_size"][0] == 6
        assert {face["uv"][1],face["uv"][1]+face["uv_size"][1]} == {11,16}


def verify():
    count = 0
    for key in FISH:
        blocks = bp(key)["permutations"]
        shapes = read(MODELS/f"pond_{key}.geo.json")[GEO]
        by_name = {g["description"]["identifier"]:g for g in shapes}
        assert len(by_name) == len(shapes) == 12
        for yaw,step in product(range(4),range(1,4)):
            condition = f"q.block_state('{POSE}') == {step} && q.block_state('mzc:turn') == {yaw}"
            name, = [p["components"][GEO] for p in blocks if p["condition"] == condition]
            assert name == f"geometry.mzc.pond_{key}_{yaw}_{step}"
            parts,v = fish_vertices(by_name[name])
            if key == "bucket_of_salmon_0":
                check_tail(parts)
            for angle in (0,90,180,-90):
                points = turn(v, {"rotation":[0,angle,0]})
                assert np.abs(points[:,[0,2]]).max() < 15 and points[:,1].max() < 24, name
                if step == 3:
                    assert points[:,1].min() > 11, name
                count += 1
    assert count == 240
    print("Fish models: 5 species/colours x 3 poses x 16 directions, full salmon tails and clear apex")


if __name__ == "__main__":
    verify()
