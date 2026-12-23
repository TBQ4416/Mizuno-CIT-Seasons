"""Measure the shipped CIT projections independently of the model generators."""
import json
import re
import sys
from collections import Counter, defaultdict
from itertools import product

import numpy as np
from PIL import Image

from common import BP, RP, ROOT, bp, read
from viewdata import rotate
from viewmesh import readgeo, turn
import wallcheck as wall

sys.path.insert(0, str(ROOT / "tools"))
from cit_size_audit import ANGLES, audit, block_points

PRINTS = {"painting_3", "painting_3a", "painting_3b", "painting_3c"}
FERN = "fern_0_wall"
YAW = "180.0 - q.body_y_rotation + 22.5 * q.property('mzc:pose')"
ROLL = "-22.5 * q.property('mzc:roll')"
PIVOT = (0, 8, 0)


def close(actual, expected, label):
    # Bedrock meshes use six decimal places and the audit rounds scales to nine.
    if not np.allclose(actual, expected, rtol=0, atol=1e-5):
        raise ValueError(f"{label}: maximum error {np.max(np.abs(np.subtract(actual, expected)))} px")


def script_data(name, field):
    text = (BP / f"scripts/{name}_data.js").read_text("utf8")
    return json.loads(text.split(f"export const {field}=")[1].strip().rstrip(";"))


def entity(name, animation):
    client = read(RP / f"entity/{name}.entity.json")["minecraft:client_entity"]["description"]
    actor = read(BP / f"entities/{name}.json")["minecraft:entity"]["description"]
    assert actor["identifier"] == client["identifier"] == "mzc:" + name
    assert animation in client["scripts"]["animate"]
    rig = read(RP / f"animations/{name}.animation.json")["animations"][client["animations"][animation]]
    assert rig["loop"] and client["materials"]["default"] == "mzc_wall_cutout"
    meshes = read(RP / f"models/entity/{name}.geo.json")["minecraft:geometry"]
    models = {m["description"]["identifier"]: m for m in meshes}
    assert len(models) == len(meshes)
    controllers = read(RP / f"render_controllers/{name}.json")["render_controllers"]
    return client, actor["properties"], rig["bones"], models, controllers


def full_routes(forms):
    client, props, rig, models, rc = entity("full_model", "orient")
    assert rig == {"hang": {"rotation": [0, YAW, 0]}}
    for key, end in (("kind", len(forms)-1), ("pose", 15)):
        prop = props["mzc:" + key]
        assert prop["range"] == [0, end] and prop["client_sync"] and prop["type"] == "int"
    result = defaultdict(list)
    seen = set()
    for rule in client["render_controllers"]:
        (key, test), = rule.items()
        kind = int(re.fullmatch(r"q\.property\('mzc:kind'\) == (\d+)", test)[1])
        layer = rc[key]
        assert key not in seen and layer["materials"] == [{"*": "Material.default"}]
        seen.add(key)
        name = client["geometry"][layer["geometry"].removeprefix("Geometry.")]
        ref, = layer["textures"]
        texture = client["textures"][ref.removeprefix("Texture.")]
        result[kind].append((models[name], texture, client["materials"]["default"]))
    assert seen == rc.keys() and set(result) == set(range(len(forms)))
    assert {g["description"]["identifier"] for parts in result.values() for g, _, _ in parts} == models.keys()
    return result


def face_points(records):
    """Pair face winding and texture coordinates with all eight transformed cube corners."""
    groups = defaultdict(list)
    for bone, shape, side, uv, material in records:
        cube = json.loads(shape)
        assert bone == "root" and not cube.get("inflate")
        x, y, z = cube["origin"]
        a, b, c = cube["size"]
        points = np.array(list(product((-x-a, -x), (y, y+b), (z, z+c))), float)
        groups[material, side, uv].append(turn(points, cube))
    assert groups
    return groups


def source_faces(key, height):
    block = bp(key)
    states = {name: values[0] for name, values in block["description"]["states"].items()}
    records = []
    for i in range(abs(height)):
        state = {**states, wall.DIR: "north", wall.PART: i}
        current = wall.components(block, state)
        geo = readgeo(current[wall.GEO])
        assert all(not b.get("rotation") for b in geo["bones"]), key
        offset = i*(16 if height > 0 else -16)
        records.extend(wall.faces(geo, mats=current["minecraft:material_instances"], offset=offset))
        hidden = wall.components(block, {**state, **({wall.TURN: 4} if key == FERN else {"mzc:full": True})})
        assert hidden[wall.GEO] == {"identifier": "geometry.mzc.wall.anchor", "bone_visibility": {"hidden": False}}
    return face_points(records)


def compare_layers(key, layers, source, factor, animated_scale=1):
    records = []
    for geom, tex, shader in layers:
        desc = geom["description"]
        assert desc["texture_width"] == desc["texture_height"] == 16
        with Image.open(RP / (tex + ".png")) as image:
            image.verify()
        hang, paper, root = geom["bones"]
        assert hang == {"name": "hang", "pivot": list(PIVOT)}
        assert paper["name"] == "paper" and paper["parent"] == "hang"
        assert root["parent"] == "paper" and not root.get("rotation") and not paper.get("rotation")
        if key in PRINTS or key == FERN:
            assert paper["pivot"] == list(PIVOT) and root["pivot"] == [0, 0, 0]
        records.extend(wall.faces(geom, layer=(tex, shader)))
    actual = face_points(records)
    assert source.keys() == actual.keys(), (key, source.keys() ^ actual.keys())
    for signature, expected in source.items():
        assert len(expected) == len(actual[signature]), (key, signature)
        uv = json.loads(signature[2])
        assert all(0 <= u <= 16 and 0 <= u+d <= 16 for u, d in zip(uv["uv"], uv["uv_size"]))
        close(np.array(actual[signature])*animated_scale, np.array(expected)*factor, (key, signature))
    return np.concatenate([points for sig in source for points in actual[sig]]) * animated_scale


def wall_scale():
    rig = read(RP / "animations/wall_art.animation.json")["animations"][wall.client["animations"]["orient"]]["bones"]
    assert rig["hang"]["rotation"] == [0, YAW.replace("+ 22.5", "+ 180.0 * q.property('mzc:reverse') + 22.5"), 0]
    assert rig["paper"]["rotation"] == [0, 0, "(q.property('mzc:reverse') == 1 ? 22.5 : -22.5) * q.property('mzc:roll')"]
    targets = {wall.views[k]["frames"][0] for k in PRINTS}
    scale = []
    for expr in rig["root"]["scale"]:
        cond, value = expr.split(" ? ")
        assert {int(n) for n in re.findall(r"q\.property\('mzc:view'\) == (\d+)", cond)} == targets
        scale.append(float(value.split(" : ")[0]))
    assert len(scale) == 3
    return np.array(scale)


def canvas_faces():
    client, props, rig, models, rc = entity("canvas", "turn")
    assert rig == {"hang": {"rotation": [0, YAW, 0]}, "paper": {"rotation": [0, 0, ROLL]}}
    name, = client["render_controllers"]
    ctrl = rc[name]
    assert ctrl["geometry"] == "Array.pictures[q.property('mzc:picture')]"
    assert ctrl["textures"] == ["Texture.default"] and ctrl["materials"] == [{"*": "Material.default"}]
    catalog = script_data("canvas", "prints")
    entries = ctrl["arrays"]["geometries"]["Array.pictures"]
    assert len(entries) == len(catalog) == props["mzc:picture"]["range"][1]+1
    with Image.open(RP / (client["textures"]["default"]+".png")) as sheet:
        alpha = sheet.convert("RGBA").getchannel("A")
    result = {}
    for i, item in enumerate(catalog):
        key = item["key"]
        if key not in PRINTS:
            continue
        geo = models[client["geometry"][entries[i].removeprefix("Geometry.")]]
        desc = geo["description"]
        assert (desc["texture_width"], desc["texture_height"]) == alpha.size
        hang, paper, *cels = geo["bones"]
        assert hang == {"name": "hang", "pivot": list(PIVOT)}
        assert paper == {"name": "paper", "parent": "hang", "pivot": list(PIVOT)}
        assert len(cels) == len(ctrl["part_visibility"]) == 30
        for t, cel in enumerate(cels):
            assert ctrl["part_visibility"][t] == {cel["name"]: f"math.floor(q.life_time * 10.0) == {t}"}
            assert cel["parent"] == "paper" and not cel.get("rotation")
            c, = cel["cubes"]
            n = i*30+t
            x, y = 2+n%56*36, 2+n//56*36
            assert c["uv"] == {"south": {"uv": [x, y], "uv_size": [32, 32]}}
            assert bool(alpha.crop((x, y, x+32, y+32)).getbbox()) == (0 < t < 29), (key, t)
            ox, oy, oz = c["origin"]
            w, h, d = c["size"]
            assert not c.get("rotation") and 0 < d < .05
            corners = np.array(list(product((-ox-w, -ox), (oy, oy+h), (oz+d,))))
            close(corners, result.setdefault(key, corners), (key, t))
    assert result.keys() == PRINTS
    return result


def check_rolls(key, rolled, model, pose, yaw, reverse, canvases, counts):
    # Measure along the picture's own axes, not the larger axis-aligned world
    # bounding box. Derive the axes analytically, independently of rotate().
    cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    normal = np.array([sy, 0, cy])
    for roll in range(16):
        z = (22.5 if reverse else -22.5)*roll
        cz, sz = np.cos(np.radians(z)), np.sin(np.radians(z))
        right, up = [cy*cz, sz, -sy*cz], [-cy*sz, cz, sy*sz]
        axes = np.column_stack((right, up, normal))
        current = rotate(rotate(rolled, (0, 0, z), PIVOT), (0, yaw, 0), PIVOT)
        close((current-PIVOT) @ axes + PIVOT, model, (key, pose, roll))
        counts["wall_poses"] += 1
        if key in PRINTS:
            # The canvas and front panel must be congruent with only a small
            # positive normal offset between them, even for a tilted picture.
            front = np.unique(model[model[:, 2] == model[:, 2].max()], axis=0)
            overlay = rotate(rotate(canvases[key], (0, 0, z), PIVOT), (0, yaw, 0), PIVOT)
            close((overlay-PIVOT) @ axes + PIVOT, front+[0, 0, .085], (key, pose, roll))
            counts["canvas_poses"] += 1


def verify():
    report = audit(BP.parent)
    forms = script_data("full", "forms")
    assert set(forms) == set(report["groups"]["any_downscaled"]) - {"mzc:"+FERN}
    assert sorted(v["kind"] for v in forms.values()) == list(range(len(forms)))
    routes, wall_routes = full_routes(forms), wall.routes()
    scale, canvases = wall_scale(), canvas_faces()
    counts = Counter()
    for name in report["groups"]["any_downscaled"]:
        key = name.removeprefix("mzc:")
        info = report["blocks"][name]
        factor = 1/info["base_scale"]
        height = info["parts"] * (-1 if info["mount"] == "吊挂" else 1)
        source = source_faces(key, height)
        reverse = bool(wall.views.get(key, {}).get("reverse"))
        assert reverse == (key == FERN)
        if key != FERN:
            spec = forms[name]
            assert spec["height"] == height and spec["always"] == (factor > 1)
            layers = routes[spec["kind"]]
            model = compare_layers(key, layers, source, factor)
            counts["full_layers"] += len(layers)
        if key == FERN or key in PRINTS:
            idx, = wall.views[key]["frames"]
            layers = [(wall.models[g], tex, mat) for g, tex, mat in wall_routes[idx]]
            rolled = compare_layers(key, layers, source, factor, scale if key in PRINTS else 1)
            if key == FERN:
                model = rolled
            else:
                close(rolled, model, key)
                counts["canvas_frames"] += 30
            counts["wall_layers"] += len(layers)
        counts["faces"] += sum(len(values) for values in source.values())
        target = info.get("trimmed_java_size", info["java_size"])
        close(np.ptp(model, axis=0), target, key)
        print(key, "x".join(f"{v:.5f}" for v in np.ptp(model, axis=0)))
        # Compare every yaw with the measured block at the same angle, undoing
        # both historical scales. The fourth subangle uses the next cardinal.
        for t, angle in enumerate(ANGLES):
            suffix = "" if not t else f"_r{t}"
            native = []
            for part in range(abs(height)):
                stem = key + (f"_part{part+1}" if part else "") + suffix
                native.extend(block_points(RP / "models/blocks/mzc", stem, part*16*(1 if height > 0 else -1)))
            multiplier = info["angles"][str(angle)].get("restore_multiplier", 1)
            pivot = np.array([0, 16 if height < 0 else 0, 0])
            original = (np.asarray(native)-pivot)*multiplier+pivot
            for j, direction in enumerate(("north", "east", "south", "west")):
                pose = (j*4 + (t if t != 3 else -1)) % 16
                yaw = -22.5*pose + 180*reverse
                actual = rotate(model, (0, yaw, 0), PIVOT)
                state = {wall.TURN:t, wall.DIR:direction, wall.PART:0, "mzc:full":False}
                block = wall.components(bp(key), state)
                assert block[wall.GEO] == "geometry.mzc."+key+suffix
                transform = block.get("minecraft:transformation", {}).get("rotation", [0, 0, 0])
                native_pose = rotate(original, transform, PIVOT)
                for measure in (np.min, np.max, np.ptp):
                    close(measure(actual, axis=0), measure(native_pose, axis=0), (key, pose, measure.__name__))
                counts["poses"] += 1
                if key in PRINTS or key == FERN:
                    check_rolls(key, rolled, model, pose, yaw, reverse, canvases, counts)
    print(json.dumps(dict(models=len(forms)+1, **counts)))


if __name__ == "__main__":
    verify()
