"""Rebuild the original one-room Bedrock gallery with the current CIT packs."""
import argparse
import io
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from project import ROOT, RELEASE, ATRIUM, DIST, ADDON, load_packs, write, require

BASE = ROOT / "outputs/1.2.5/Mizuno_Gallery_1.2.5.mcworld"
GUIDE = "behavior_packs/guide/"
BP = "behavior_packs/mzc/"
RP = "resource_packs/mzc/"
RETIRED_MODELS = {
    "je_cake", "je_coarse_dirt", "je_cracked_stone_bricks", "je_grass_block", "je_gravel",
    "je_kelp_plant", "je_large_fern", "je_mossy_stone_bricks", "je_seagrass", "je_tall_grass",
    "je_tall_seagrass", "je_stone", "je_deepslate", "je_sculk", "je_dirt_path", "je_lily_pad",
}
# Place the most useful demonstrations at the centre of the front counter.
VASE_ORDER = [
    "flower_pot_1", "terracotta_1", "terracotta_0", "terracotta_1a", "bowl_6",
    "water_bucket_1", "bucket_1", "bowl_7", "water_bucket_1a",
    "terracotta_4", "terracotta_4a", "terracotta_4b",
]
FIRST = [
    "torch_5_wall", "spruce_leaves_2a", "painting_2c", "poppy_0_wall", "red_tulip_0_wall",
    "white_banner_1", "oak_sign_1", "oak_sapling_1_wall", "item_frame_1a", "acacia_sign_coffee",
    "painting_decor_32", "painting_decor_32a", "painting_decor_32b", "torch_3a_wall", "orange_carpet_0a",
]


def encode(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf8")


def catalog(old, bp, version):
    data = {k: json.loads((ATRIUM / "build" / (k + ".json")).read_bytes())
            for k in ("CAT", "HINTS", "TAKE")}
    # Preserve the original visitor categories and their handcrafted ordering.
    source = old.read(GUIDE + "scripts/main.js").decode("utf8")
    groups = next(l for l in source.splitlines() if l.startswith("const G="))
    data["G"] = json.loads(groups.removeprefix("const G=").rstrip(";"))
    cat = data["CAT"]
    # Frozen map indices share CAT and HINTS. Drop only the JE variants now
    # supplied by vanilla textures, without hiding unrelated missing blocks.
    for key in list(cat):
        if f"blocks/{key}.json" in bp:
            continue
        require(re.sub(r"_\d+$", "", key) in RETIRED_MODELS, f"Missing gallery block {key}")
        del cat[key]
        data["HINTS"].pop(key, None)
    # The old whole-cake category has no exhibits left.
    for group in data["G"]:
        group["keys"] = [k for k in group["keys"] if k in cat]
    data["G"] = [group for group in data["G"] if group["keys"]]
    require(set(cat) == {k for group in data["G"] for k in group["keys"]}, "Gallery categories")
    for k, base in data["TAKE"].items():
        require(k in cat and base in cat, k)
    wraps = json.loads(bp["scripts/leaf_data.js"].decode("utf8").split("export const forms=")[1].split(";", 1)[0])
    for name in wraps:
        data["HINTS"][name.removeprefix("mzc:")] = "持装饰点树叶或反向装入 · 双杖可转 · 剪刀取叶 · 生存挖回两件"
    for k in cat:
        states = json.loads(bp[f"blocks/{k}.json"])["minecraft:block"]["description"].get("states", {})
        if "mzc:surface" in states:
            data["HINTS"][k] = "可平放、贴墙、贴顶 · " + data["HINTS"].get(k, "贴墙可用双杖微调")
    vase_data = bp["scripts/vase_data.js"].decode("utf8")
    vessels = json.loads(vase_data.split("export const VASES=")[1].split(";", 1)[0])
    flowers = json.loads(vase_data.split("export const FLOWERS=")[1].split(";", 1)[0])
    require(len(vessels) == len(VASE_ORDER) and set(vessels) == set(VASE_ORDER), "Vase display list")
    require({"poppy", "red_tulip", "cornflower"} <= set(flowers), "Sample flowers")
    data["VASES"] = VASE_ORDER
    for k in vessels:
        require(cat[k]["mount"] == "floor" and cat[k]["count"] == 1, f"Expected a tabletop vase for {k}")
        data["HINTS"][k] = ("两盆可分插 · " if k == "flower_pot_1" else "") + "持花插入或换花 · 空手取回"
    views = json.loads(bp["scripts/wall_data.js"].decode("utf8").split("export const views=")[1].strip().rstrip(";"))
    eligible = {k for k, v in cat.items() if v["mount"] == "wall" and not v["shutters"]
                and (v["count"] == 1 or v["direction"] in ("up", "down"))}
    require(eligible == set(views) and len(set(FIRST)) == 15 and set(FIRST) <= eligible, "Wall list")
    data["WALL"] = FIRST + [k for k in cat if k in eligible and k not in FIRST]
    # The room sets only the facing. A fresh display must render the original block.
    for k in data["WALL"]:
        desc = json.loads(bp[f"blocks/{k}.json"])["minecraft:block"]["description"]
        require(desc["states"]["mzc:turn"][0] == 0, f"Expected upright wall display for {k}")
    data["VERSION"] = version
    print(f'{len(cat)} exhibits, {len(views)} wall decorations, {len(data["TAKE"])} merged placements')
    return b"".join(b"export const " + k.encode() + b"=" + encode(v) + b";\n" for k, v in data.items())


def check_bed_frames(bp, rp):
    # A server-side check for two occupied blocks cannot detect a missing client model.
    terrain = json.loads(rp["textures/terrain_texture.json"])["texture_data"]
    for i in range(6):
        key = f"bed_{i}"
        block = json.loads(bp[f"blocks/{key}.json"])["minecraft:block"]
        require(block["description"]["traits"]["minecraft:multi_block"]["parts"] == 2, key)
        base = block["components"]
        heads = [p["components"] for p in block["permutations"]
                 if p["condition"] == "q.block_state('minecraft:multi_block_part') == 1"]
        require(len(heads) == 1, f"Missing or ambiguous head for {key}")
        materials = base["minecraft:material_instances"]
        for part, components in [(key, base), (key + "_part2", heads[0])]:
            model = json.loads(rp[f"models/blocks/mzc/{part}.geo.json"])["minecraft:geometry"][0]
            require(components["minecraft:geometry"] == model["description"]["identifier"]
                    == "geometry.mzc." + part, f"Wrong geometry for {part}")
            faces = [f for b in model["bones"] for c in b.get("cubes", []) for f in c["uv"].values()]
            require(faces, f"Empty model for {part}")
            for name in {f.get("material_instance", "*") for f in faces}:
                paths = terrain[materials[name]["texture"]]["textures"]
                require(paths and all(path + ".png" in rp for path in paths), f"Missing texture for {part}")
    print("Verified both model halves and texture references for all six bed frames")


def gallery_level(raw, title, manifest):
    """Keep world settings from the small template; enable only the API the pack uses."""
    # Accept the optional project-local build dependencies as well as pip installs.
    libs = str(ATRIUM / "libs")
    if Path(libs).is_dir() and libs not in sys.path:
        sys.path.append(libs)
    import nbtlib as nb

    require(int.from_bytes(raw[4:8], "little") == len(raw)-8, "Invalid level.dat length")
    level = nb.File.parse(io.BytesIO(raw[8:]), byteorder="little")
    require(str(level["LevelName"]).endswith("1.2.5"), "Unexpected template level name")
    level["LevelName"] = nb.String(title.decode("utf8"))
    if any(d.get("module_name") == "@minecraft/server" and d["version"].endswith("-beta")
           for d in manifest.get("dependencies", [])):
        flags = level.setdefault("experiments", nb.Compound())
        for key in ("experiments_ever_used", "saved_with_toggled_experiments", "gametest"):
            flags[key] = nb.Byte(1)
    stream = io.BytesIO()
    level.write(stream, byteorder="little")
    payload = stream.getvalue()
    return raw[:4] + len(payload).to_bytes(4, "little") + payload


def contents(packs=None):
    if packs is None:
        packs = load_packs(include_seasons=False)
    check_bed_frames(packs[BP], packs[RP])
    files = {prefix + k: v for prefix in ADDON.values() for k, v in packs[prefix].items()}
    manifest = json.loads(files[BP+"manifest.json"])
    version = manifest["header"]["version"]
    number = ".".join(map(str, version))
    with ZipFile(BASE) as old:
        name = old.read("levelname.txt")
        updated = name.replace(b"1.2.5", number.encode())
        files["level.dat"] = gallery_level(old.read("level.dat"), updated, manifest)
        files["levelname.txt"] = updated
        m = json.loads(old.read(GUIDE+"manifest.json"))
        for node in [m["header"], *m["modules"]]:
            node["version"] = version
        files[GUIDE+"manifest.json"] = encode(m)
        files[GUIDE+"scripts/main.js"] = (ATRIUM / "room.js").read_bytes()
        files[GUIDE+"scripts/catalog.js"] = catalog(old, packs[BP], number)
        for layer, parts in [("behavior", [GUIDE, BP]), ("resource", [RP])]:
            key = "world_" + layer + "_packs.json"
            stack = json.loads(old.read(key))
            require(len(stack) == len(parts), key)
            for ref, prefix in zip(stack, parts):
                header = json.loads(files[prefix+"manifest.json"])["header"]
                require(ref["pack_id"] == header["uuid"] and header["version"] == version, prefix)
                ref["version"] = version
            files[key] = encode(stack)
    return "Mizuno_Gallery_" + number + ".mcworld", files


def verify(path, files):
    with ZipFile(path) as z:
        require(z.testzip() is None and z.getinfo("db/").is_dir(), "World archive or db/")
        require(len(z.namelist()) == len(files)+1 and set(z.namelist()) == set(files) | {"db/"}, "File set")
        for key, data in files.items():
            require(z.read(key) == data, key)
    print("Verified", path, path.stat().st_size, "bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify the checked-in small world")
    mode.add_argument("--output", action="store_true", help="write to the project output folder")
    args = parser.parse_args()
    name, files = contents()
    if args.check:
        return verify(RELEASE / name, files)
    dest = RELEASE if args.output else DIST
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as work:
        path = Path(work) / name
        with ZipFile(path, "w") as z:
            # An empty world is intentional. The guide builds the room once on first spawn.
            z.writestr(ZipInfo("db/", (2026, 1, 1, 0, 0, 0)), b"")
            for key in sorted(files):
                write(z, key, files[key])
        verify(path, files)
        os.replace(path, dest / name)
    print(dest / name)


if __name__ == "__main__":
    main()
