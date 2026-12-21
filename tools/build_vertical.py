"""Import the vertical sandstone, chiseled brick and double slab rules from JE 1.20.4.

Pass the extracted pack, its assets/minecraft directory or its optifine/ctm
directory. Shared registries are emitted separately as dist/vertical.patch.json.
"""
import argparse
import json
from pathlib import Path

from ctm_items import inventory


ROOT = Path(__file__).resolve().parents[1]
STATE = "mzc:vertical_join"
# Bedrock identifier: localized name, hardness, blast resistance, map color, sound.
BLOCKS = {
    "sandstone": ("砂岩", 0.8, 0.8, "#f7e9a3", "stone"),
    "red_sandstone": ("红砂岩", 0.8, 0.8, "#d87f33", "stone"),
    "chiseled_sandstone": ("錾制砂岩", 0.8, 0.8, "#f7e9a3", "stone"),
    "chiseled_red_sandstone": ("錾制红砂岩", 0.8, 0.8, "#d87f33", "stone"),
    "chiseled_stone_bricks": ("錾制石砖", 1.5, 6, "#707070", "stone"),
    "birch_double_slab": ("双层白桦木台阶", 2, 3, "#f7e9a3", "wood"),
    "brick_double_slab": ("双层红砖台阶", 2, 6, "#993333", "stone"),
    "mossy_stone_brick_double_slab": ("双层苔石砖台阶", 1.5, 6, "#707070", "stone"),
    "nether_brick_double_slab": ("双层下界砖台阶", 2, 6, "#700200", "nether_brick"),
    "red_nether_brick_double_slab": ("双层红色下界砖台阶", 2, 6, "#700200", "nether_brick"),
}


def read_rules(ctm):
    """Index only full blocks and double slabs, never the matching single slab item."""
    rules = {}
    for file in sorted(ctm.rglob("*.properties")):
        props = dict(line.strip().split("=", 1) for line in file.read_text(encoding="utf-8-sig").splitlines()
                     if "=" in line and not line.lstrip().startswith("#"))
        if props.get("method") != "vertical" or props.get("faces") != "sides":
            continue
        for match in props.get("matchBlocks", props.get("matchTiles", "")).split():
            name = match.removeprefix("minecraft:").replace("_slab:type=double", "_double_slab")
            if name not in BLOCKS:
                continue
            tiles = props["tiles"].split()
            if name in rules or len(tiles) != 4 or not all(tile.isdecimal() for tile in tiles):
                raise ValueError(f"Unexpected vertical rule in {file}")
            # Bits 1 and 2 indicate a neighbour above and below respectively.
            # OptiFine lists above, both, below, isolated.
            rules[name] = [file.parent / (tiles[i] + ".png") for i in (3, 0, 2, 1)]
    if missing := BLOCKS.keys() - rules.keys():
        raise ValueError(f"Missing vertical rules in {ctm}: {sorted(missing)}")
    return rules


def end_faces(mc, name):
    """Use the JE model's original top and bottom, outside the sides-only rule."""
    folder = mc / "textures/block"
    if name in ("sandstone", "red_sandstone"):
        return folder / f"{name}_top.png", folder / f"{name}_bottom.png"
    if name.endswith("_double_slab"):
        single = name.replace("_double_slab", "_slab")
        state = json.loads((mc / f"blockstates/{single}.json").read_bytes())
        model = state["variants"]["type=double"]["model"]
    else:
        model = "block/" + name
    textures = json.loads((mc / f"models/{model}.json").read_bytes())["textures"]
    end = textures.get("end") or textures["all"]
    image = mc / f"textures/{end}.png"
    return image, image


def definition(name, sides, top, bottom, loot):
    _, hardness, resistance, color, sound = BLOCKS[name]
    wood = sound == "wood"
    mining = {"base_time_to_destroy": hardness}
    if not wood:
        # Use the same 100 vs 30 mining-tick ratio as the pack's other stone blocks.
        mining = {"base_time_to_destroy": hardness * 10 / 3, "item_specific_speeds": [
            {"item": {"tags": "q.any_tag('minecraft:is_pickaxe')"}, "destroy_speed": hardness}
        ]}

    def faces(side):
        return {face: {"texture": key, "render_method": "opaque"}
                for face, key in (("*", side), ("up", top), ("down", bottom))}

    components = {
        "minecraft:loot": loot,
        "minecraft:destructible_by_mining": mining,
        "minecraft:destructible_by_explosion": {"explosion_resistance": resistance * 5},
        "minecraft:tags": [f"minecraft:is_{'axe' if wood else 'pickaxe'}_item_destructible"],
        "minecraft:light_dampening": 15,
        "minecraft:map_color": color,
        "minecraft:instrument_sound": {"up": "note.bassattack" if wood else "note.bd"},
        "minecraft:precipitation_interactions": {"precipitation_behavior": "obstruct_rain_accumulate_snow"},
        "minecraft:geometry": "minecraft:geometry.full_block",
        "minecraft:material_instances": faces(sides[0]),
        "minecraft:neighbor_change": {"neighbor_directions": ["up", "down"]},
        "mzc:vertical": {},
    }
    if wood:
        components["minecraft:flammable"] = {
            "catch_chance_modifier": 5, "destroy_chance_modifier": 20, "lava_flammable": "always",
        }
    return {"format_version": "1.26.70", "minecraft:block": {
        "description": {"identifier": "mzc:ctm_" + name, "states": {STATE: [0, 1, 2, 3]}},
        "components": components,
        "permutations": [
            {"condition": f"q.block_state('{STATE}') == {i}",
             "components": {"minecraft:material_instances": faces(side)}}
            for i, side in enumerate(sides) if side != sides[0]
        ],
    }}


def loot_table(source):
    # Player/tool filtering is shared with the other CTM blocks in model_loot.js.
    item = source.replace("_double_slab", "_slab")
    functions = [{"function": "set_count", "count": 2}] if item != source else []
    functions.append({"function": "explosion_decay"})
    return {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": item, "functions": functions}]}]}


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def build(mc):
    rules = read_rules(mc / "optifine/ctm")
    patch = {"terrain_texture": {}, "blocks": {}, "translations": {"zh_CN": {}, "en_US": {}},
             "mapping": {}, "slabs": {}}
    files = {}

    def texture(key, image):
        path = f"textures/blocks/mzc/ctm/{key}"
        patch["terrain_texture"][key] = {"textures": path}
        files[f"packs/RP/{path}.png"] = image.read_bytes()
        return key

    for name, (zh, _, _, _, sound) in BLOCKS.items():
        source, target = "minecraft:" + name, "mzc:ctm_" + name
        prefix = "mzc_ctm_" + name
        tiles = {p: texture(f"{prefix}_{p.stem}", p) for p in dict.fromkeys(rules[name])}
        sides = [tiles[p] for p in rules[name]]
        up, down = end_faces(mc, name)
        top = texture(prefix + "_top", up)
        bottom = top if up == down else texture(prefix + "_bottom", down)
        loot = f"loot_tables/mzc/vanilla/{name}.json"
        files[f"packs/BP/{loot}"] = encode(loot_table(source))
        doc = definition(name, sides, top, bottom, loot)
        files[f"packs/BP/items/ctm_{name}.json"] = encode(inventory(name, doc, patch["terrain_texture"]))
        files[f"packs/BP/blocks/ctm_{name}.json"] = encode(doc)
        patch["mapping"][source] = target
        patch["blocks"][target] = {"sound": sound}
        patch["translations"]["zh_CN"][f"tile.{target}.name"] = zh
        patch["translations"]["en_US"][f"tile.{target}.name"] = name.replace("_", " ").title()
        if name.endswith("_double_slab"):
            patch["slabs"][source.replace("_double_slab", "_slab")] = source
    files["dist/vertical.patch.json"] = encode(patch)
    for path, data in files.items():
        dest = ROOT / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    print(f"Imported {len(rules)} vertical rules and {len(patch['terrain_texture'])} texture keys")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    source = parser.parse_args().source.resolve()
    if (source / "assets/minecraft").is_dir():
        source = source / "assets/minecraft"
    elif source.name == "ctm":
        source = source.parent.parent
    build(source)
