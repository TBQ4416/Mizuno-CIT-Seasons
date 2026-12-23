"""Disable ambient occlusion only on the floral faces of CIT tulip boxes."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COLORS = ("red", "orange", "pink", "white")
FLOWERS = {f"mzc_block_{color}_tulip" for color in COLORS} | {"mzc_cit_purple_tulip"}
PLANTER = {"mzc_cit_tulip_planter", "mzc_cit_tulip_planter_01"}


def check_mesh(rp, geometry, materials):
    """The two crossed, double-sided planes of each flower must use a flower texture."""
    stem = geometry.removeprefix("geometry.mzc.")
    path = rp / "models/blocks/mzc" / (stem + ".geo.json")
    shape, = json.loads(path.read_bytes())["minecraft:geometry"]
    if shape["description"]["identifier"] != geometry:
        raise ValueError(f"Wrong model in {path}")
    used = set()
    for bone in shape["bones"]:
        for cube in bone.get("cubes", []):
            for face in cube["uv"].values():
                texture = materials[face.get("material_instance", "*")]["texture"]
                expected = FLOWERS if 0 in cube["size"] else PLANTER
                if texture not in expected:
                    raise ValueError(f"{stem}: unexpected face material {texture}")
                used.add(texture)
    if used != {m["texture"] for m in materials.values()}:
        raise ValueError(f"{stem}: unused tulip or planter material")


def update(pack, check):
    folder = pack / "BP/blocks"
    keys = {f"{c}_tulip_0{s}{wall}" for c in COLORS for s in ("", "a") for wall in ("", "_wall")}
    if {p.stem for p in folder.glob("*_tulip_*.json")} != keys:
        raise ValueError("Check the list of tulip planters")
    edits = {}
    total = 0
    for key in sorted(keys):
        path = folder / (key + ".json")
        doc = json.loads(path.read_bytes())
        block = doc["minecraft:block"]
        base = block["components"]
        mats = base["minecraft:material_instances"]
        flowers = [m for m in mats.values() if m["texture"] in FLOWERS]
        if len(flowers) != (2 if key.removesuffix("_wall").endswith("a") else 1):
            raise ValueError(f"{key}: wrong number of flower textures")
        # All four yaw meshes and the inventory share these materials. A tilted
        # wall projection uses an invisible anchor and the existing entity shader.
        variants = [p["components"] for p in block["permutations"]]
        if any("minecraft:material_instances" in v for v in variants) or "minecraft:item_visual" in base:
            raise ValueError(f"{key}: review separate material overrides")
        models = {v["minecraft:geometry"] for v in [base, *variants] if isinstance(v.get("minecraft:geometry"), str)}
        if models != {"geometry.mzc." + key + suffix for suffix in ("", "_r1", "_r2", "_r3")}:
            raise ValueError(f"{key}: incomplete rotation set")
        for model in models:
            check_mesh(pack / "RP", model, mats)
        for material in mats.values():
            if material["texture"] in PLANTER and material.get("ambient_occlusion") != 0.5:
                raise ValueError(f"{key}: planter shading changed")
        total += len(flowers)
        for material in flowers:
            value = material.get("ambient_occlusion")
            if type(value) is not float or value != 0.0:
                material["ambient_occlusion"] = 0.0
                edits[path] = doc
    if check and edits:
        raise ValueError(f"Flower AO still enabled: {[p.stem for p in edits]}")
    for path, doc in edits.items():
        temp = path.with_suffix(".writing")
        temp.write_bytes(json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode())
        temp.replace(path)
    print(f"Tulips: {len(keys)} blocks, {len(keys)*4} models, {total} flower materials, {len(edits)} updated")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--pack", type=Path, help="Verify a built BP/RP pair")
    args = parser.parse_args()
    if args.pack and not args.check:
        parser.error("--pack is read-only and requires --check")
    update(args.pack or ROOT / "packs", args.check)
