"""Trace CIT size changes from Java sources to the pack's resting block geometries.

One row per block ID (including wall/ceiling alternatives). This reads the
archived conversion metadata, not executable code from the source archives.
Run with Python 3.11+ and Pillow from anywhere in the checkout.
"""
import argparse
import csv
import io
import json
import math
from collections import Counter
from itertools import product
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LEGACY = ROOT / "outputs/1.2.5"
JAVA = ROOT / "sources/java"
ANGLES = (0, 22.5, 45, -22.5)
# Mirrors work/atrium/posecheck.py. Geometry files round to six decimals.
LIMIT = 30
EPS = 1e-5
STEPS = {"up": (0, 16, 0), "down": (0, -16, 0), "north": (0, 0, -16), "east": (16, 0, 0)}


def read(path):
    return json.loads(path.read_bytes())


def rotate(points, axis, degrees, pivot=(0, 0, 0), rescale=False):
    if not degrees:
        return points
    angle = math.radians(degrees)
    co, si = math.cos(angle), math.sin(angle)
    if rescale:
        co, si = 1, si / co
    a, b = (axis + 1) % 3, (axis + 2) % 3
    for p in points:
        x, y = p[a] - pivot[a], p[b] - pivot[b]
        p[a], p[b] = pivot[a] + x * co - y * si, pivot[b] + x * si + y * co
    return points


def size(points):
    return [max(coords) - min(coords) for coords in zip(*points)]


def rounded(values):
    return [round(v, 6) for v in values]


def limits(points):
    """Check per-cell boxes. Absolute coordinates use the cell bottom centre."""
    failures = []
    for axis, coords, low, high in zip("xyz", zip(*points), (-8, 0, -8), (8, 16, 8)):
        a, b = min(coords), max(coords)
        if b - a > LIMIT + EPS:
            failures.append("span_" + axis)
        if a < -LIMIT - EPS or b > LIMIT + EPS:
            failures.append("position_" + axis)
        if min(b, high) - max(a, low) < min(1, b - a) - EPS:
            failures.append("overlap_" + axis)
    return failures


def java_sources():
    models, rules = {}, {}
    for name in ("Mizunos 16 Craft JE CIT_1.20.1-1.0_230720.zip", "Mizunos_16_Craft_JE_CIT_1.20.1_Chest10.zip"):
        with ZipFile(JAVA / name) as z:
            for file in z.namelist():
                if not file.startswith("assets/minecraft/optifine/cit/"):
                    continue
                stem = Path(file).stem
                if file.endswith(".json"):
                    models[stem] = json.loads(z.read(file).decode("utf-8-sig"), strict=False)
                elif file.endswith(".properties"):
                    rule = dict(line.strip().split("=", 1) for line in z.read(file).decode("utf-8-sig").splitlines()
                                if "=" in line)
                    rules[stem] = Path(rule.get("model", stem)).stem
                elif file.endswith("/grass_5.png"):
                    alpha = Image.open(io.BytesIO(z.read(file))).convert("RGBA").getchannel("A")
                    # checkref/sliceje.py cuts 2 fully transparent pixels off each end.
                    left, _, right, _ = alpha.getbbox()
                    if alpha.size != (32, 32) or left < 2 or right > 30:
                        raise ValueError("Recheck grass_5 transparent margins and UVs")

    def inherited(key):
        m = models[key]
        if not m.get("parent", "").startswith("./"):
            return m
        parent = inherited(m["parent"][2:])
        return parent | m | {"textures": parent.get("textures", {}) | m.get("textures", {})}

    return {key: (stem, inherited(stem) if stem in models else {}) for key, stem in rules.items()}


def java_points(model, trim=False):
    """Convert inherited Java elements including true rotation pivots and rescale."""
    points = []
    for el in model.get("elements", []):
        for face in el["faces"].values():
            texture = face["texture"]
            while texture.startswith("#") and texture != "#missing":
                texture = model["textures"][texture[1:]]
            if texture not in ("null", "#missing"):
                break
        else:
            continue
        bounds = list(zip(el["from"], el["to"]))
        if trim and set(el["faces"]) == {"up", "down"}:
            for axis in (0, 2):
                low, high = bounds[axis]
                if high - low == 32:
                    bounds[axis] = low + 2, high - 2
        corners = list(map(list, product(*bounds)))
        rot = el.get("rotation")
        if rot:
            rotate(corners, "xyz".index(rot["axis"]), rot["angle"], rot["origin"], rot.get("rescale"))
        points.extend(corners)
    return points


def block_points(folder, stem, dy):
    """Apply Bedrock cube and bone transforms in world axes, as in viewmesh.py."""
    model, = read(folder / (stem + ".geo.json"))["minecraft:geometry"]
    if model["description"]["identifier"] != "geometry.mzc." + stem:
        raise ValueError(stem)
    bones = {b["name"]: b for b in model["bones"]}
    points = []
    for bone in bones.values():
        for cube in bone.get("cubes", []):
            x, y, z = cube["origin"]
            w, h, d = cube["size"]
            pad = cube.get("inflate", 0)
            corners = list(map(list, product((-x-w-pad, -x+pad), (y-pad, y+h+pad), (z-pad, z+d+pad))))
            obj = cube
            while obj:
                px, py, pz = obj.get("pivot", (0, 0, 0))
                for axis, deg in enumerate(obj.get("rotation", ())):
                    rotate(corners, axis, -deg if axis != 2 else deg, (-px, py, pz))
                obj = bone if obj is cube else bones.get(obj.get("parent"))
            for point in corners:
                point[1] += dy
            points.extend(corners)
    if not points:
        raise ValueError("Empty base mesh " + stem)
    return points


def measure(packs, key, item, source, recipes, special):
    bp = read(packs / "BP/blocks" / (key + ".json"))["minecraft:block"]
    rp = packs / "RP/models/blocks/mzc"
    traits = bp["description"]["traits"]
    multi = traits.get("minecraft:multi_block", {})
    shutter = "mzc:shutters" in bp["components"]
    parts = 2 if shutter else multi.get("parts", 1)
    step = (32, 0, 0) if shutter else STEPS[multi.get("direction", "up")]
    fixed = parts > 1 and not step[1]
    dy = 16 * bp["components"].get("minecraft:transformation", {}).get("translation", [0, 0, 0])[1]
    stems = [key] + [f"{key}_part{i}" for i in range(2, parts + 1)]
    base = [block_points(rp, stem, dy) for stem in stems]
    overall = size([[v + i * shift for v, shift in zip(pt, step)] for i, group in enumerate(base) for pt in group])

    stem, model = source
    raw = java_points(model)
    original = size(raw)
    trim = key == "grass_5"
    if trim and rounded(size(java_points(model, trim=True))) != rounded(overall):
        raise ValueError("grass_5 no longer matches the transparent-edge crop")
    oversized = max(original, default=0) > LIMIT + EPS
    base_scale = 1
    if oversized and parts == 1 and not trim:
        # prepare.py reserves a 0.001 px rounding margin on fern_4.
        base_scale = (29.999 if key == "fern_4" else LIMIT) / max(original)
        if any(abs(a * base_scale - b) > 0.05 for a, b in zip(original, overall)):
            raise ValueError((key, "recheck base fit", original, overall, base_scale))
    if (base_scale < 1) != bool(item["原尺寸拼装指令"]) or (base_scale < 1) != (key in special):
        raise ValueError("Original-size catalog mismatch " + key)
    record = dict(name=item["中文名称"], main=item["主款 ID"], mount=item["放置方式"],
                  java_model=stem if raw else None, java_size=rounded(original) if raw else None,
                  source_exceeds_limit=oversized, parts=parts, assembled_size=rounded(overall),
                  base_scale=round(base_scale, 9), trimmed_transparent_edges=trim,
                  rotation_steps=4 if fixed else 16)
    if key in special:
        record["archived_full_size_cells"] = special[key]
    if trim:
        record["trimmed_java_size"] = rounded(size(java_points(model, trim=True)))
    record["angles"] = {}
    for t, angle in enumerate(ANGLES[:1] if fixed else ANGLES):
        measured = base if not t else [block_points(rp, s + f"_r{t}", dy) for s in stems]
        scales = {recipes[s][t-1]["scale"] for s in stems} if t else {1}
        factor, = scales
        runs = {str(i): limits(cell) for i, cell in enumerate(measured)}
        info = dict(max_cell_span=round(max(max(size(cell)) for cell in measured), 6),
                    angle_scale=round(factor, 9))
        if factor < 1:
            raw_cells = [rotate([p[:] for p in cell], 1, -angle) for cell in base]
            required = max(max(size(cell)) for cell in raw_cells)
            # gen108.py:139-156 scaled the whole assembly around ground or ceiling.
            if required <= LIMIT or abs(29.995 / required - factor) > 1e-5:
                raise ValueError((key, angle, "rotation recipe changed", required, factor))
            if any(abs(a * factor - b) > 0.05 for raw_cell, cell in zip(raw_cells, measured)
                   for a, b in zip(size(raw_cell), size(cell))):
                raise ValueError((key, angle, "current diagonal no longer matches recipe"))
            info["unscaled_max_cell_span"] = round(required, 6)
        if factor * base_scale < 1:
            info["restore_multiplier"] = round(1 / (factor * base_scale), 9)
        if any(runs.values()):
            info["violations_by_part"] = {i: v for i, v in runs.items() if v}
        record["angles"][str(angle)] = info
    return record


def audit(packs):
    rows = csv.DictReader((LEGACY / "Mizuno_Catalog.csv").read_text("utf-8-sig").splitlines())
    catalog = {r["方块 ID"].removeprefix("mzc:"): r for r in rows if "Java CIT" in r["功能与标签"]}
    recipes = read(LEGACY / "Blockbench/rotation.json")
    special = read(ROOT / "work/atrium/build/SPECIAL.json")
    sources = java_sources()
    if catalog.keys() != sources.keys():
        raise ValueError(f"Java rule/catalog mismatch {sources.keys() ^ catalog.keys()}")
    records = {"mzc:" + k: measure(packs, k, row, sources[k], recipes, special) for k, row in catalog.items()}
    grouped = {}
    for key, row in records.items():
        def flag(label, enabled):
            if enabled:
                grouped.setdefault(label, []).append(key)
        angles = row["angles"].values()
        base = row["base_scale"] < 1
        angled = any(a["angle_scale"] < 1 for a in angles)
        flag("java_oversized", row["source_exceeds_limit"])
        flag("split", row["parts"] > 1)
        flag("transparent_crop", row["trimmed_transparent_edges"])
        flag("base_downscaled", base)
        flag("angle_downscaled", angled)
        flag("any_downscaled", base or angled)
        flag("angle_only", angled and not base)
        flag("current_bounds_violations", any("violations_by_part" in a for a in angles))
    counts = {label: len(ids) for label, ids in grouped.items()}
    counts.update(ids=len(records), sprites=sum(r["java_model"] is None for r in records.values()),
                  creative_ids=len({v["main"] for v in records.values()}),
                  checked_cell_poses=sum(v["parts"] * len(v["angles"]) for v in records.values()),
                  current_bounds_ok=len(records)-counts.get("current_bounds_violations", 0))
    return dict(scope="Resting CIT block meshes, including redirects and per-cell splits. "
                      "Quarter-turn symmetry covers the 16 directions. Excludes projected entities, "
                      "animation states and locked horizontal diagonals. Units are model pixels.",
                limits="https://learn.microsoft.com/minecraft/creator/documents/customblockoversized",
                counts=counts, groups=grouped, blocks=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packs", type=Path, default=ROOT / "packs", help="Pack root containing BP and RP")
    parser.add_argument("--out", type=Path, default=ROOT / "dist/audit/cit_size.json")
    args = parser.parse_args()
    result = audit(args.packs)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", "utf8")
    print(json.dumps(result["counts"], ensure_ascii=False))
