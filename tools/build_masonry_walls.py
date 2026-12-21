"""Generate the eight Java wall CTM sets, without rewriting shared registries.

Pass the path to assets/minecraft/optifine/ctm. Merge the fields of
dist/masonry_walls.patch.json into terrain_texture.json's texture_data,
blocks.json, model_materials.js and the RP language files, respectively.
The original PNGs in the repository suffice for builds without a Java pack.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BP, RP = ROOT / "packs/BP", ROOT / "packs/RP"
# Original BE texture for the underside and inventory, name, map tint, hardness.
WALLS = {
    "brick": ("brick", "红砖墙", "#993333", 2),
    "cobblestone": ("cobblestone", "圆石墙", "#707070", 2),
    "end_stone_brick": ("end_bricks", "末地石砖墙", "#F7E9A3", 3),
    "mossy_cobblestone": ("cobblestone_mossy", "苔石墙", "#707070", 2),
    "mossy_stone_brick": ("stonebrick_mossy", "苔石砖墙", "#707070", 1.5),
    "nether_brick": ("nether_brick", "下界砖墙", "#700200", 2),
    "red_nether_brick": ("red_nether_brick", "红色下界砖墙", "#700200", 2),
    "stone_brick": ("stonebrick", "石砖墙", "#707070", 1.5),
}
DIRECTIONS = ("north", "east", "south", "west")
WORLD = "geometry.mzc.je_masonry_wall"
ITEM = "geometry.mzc.je_masonry_wall_inventory"
MASK = "q.block_state('mzc:wall_mask')"
PROFILE = "q.block_state('mzc:wall_profile')"
MOSS = "q.block_state('mzc:wall_moss')"


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n").encode())


def cube(x, z, w, d, height, inventory=False):
    """Coordinates use Bedrock model X (positive west), with y=0 on the ground."""
    def face(u, v, du, dv, slot):
        result = {"uv": [u, v], "uv_size": [du, dv]}
        if not inventory:
            result["material_instance"] = slot
        return result

    return {"origin": [x, 0, z], "size": [w, height, d], "uv": {
        "north": face(8+x, 16-height, w, height, "side"),
        "south": face(8-x-w, 16-height, w, height, "side"),
        "east": face(8-z-d, 16-height, d, height, "side"),
        "west": face(8+z, 16-height, d, height, "side"),
        "up": face(8-x, 8+z+d, -w, -d, "cap"),
        "down": face(8-x, 8+z, -w, d, "base"),
    }}


def geometry():
    # The post and arms meet at the post boundary. A straight run replaces
    # them with one six-pixel-wide span, avoiding overlapping top faces.
    # Block permutation conditions support state comparisons without bit math.
    directions = ["(" + " || ".join(f"{MASK} == {mask}" for mask in range(16)
                                      if mask & (1 << bit) and mask not in (5, 10)) + ")"
                  for bit in range(4)]
    ns, ew = f"{MASK} == 5", f"{MASK} == 10"
    post = f"{MASK} != 5 && {MASK} != 10"
    center = (-4, -4, 8, 8, 16)
    stubs = [(-3, -8, 6, 4), (-8, -3, 4, 6), (-3, 4, 6, 4), (4, -3, 4, 6)]
    bones = [{"name": "post", "pivot": [0, 0, 0], "cubes": [cube(*center)]}]
    visible = {"post": post}
    parts = [(d, stub, conn) for d, stub, conn in zip(DIRECTIONS, stubs, directions)]
    parts.extend([("ns", (-3, -8, 6, 16), ns), ("ew", (-8, -3, 16, 6), ew)])
    for label, rect, condition in parts:
        for h, test in ((14, "== 0"), (16, "!= 0")):
            name = f"{label}_{h}"
            visible[name] = condition + f" && {PROFILE} {test}"
            bones.append({"name": name, "pivot": [0, 0, 0], "cubes": [cube(*rect, h)]})
    inventory = [cube(*center, inventory=True)] + [cube(*rect, 14, inventory=True) for rect in stubs[::2]]
    for name, elements in ((WORLD, bones), (ITEM, [{"name": "wall", "pivot": [0, 0, 0], "cubes": inventory}])):
        desc = {"identifier": name, "texture_width": 16, "texture_height": 16}
        write_json(RP / "models/blocks/mzc" / (name.split(".")[-1] + ".geo.json"),
                   {"format_version": "1.21.0", "minecraft:geometry": [{"description": desc, "bones": elements}]})
    return {"identifier": WORLD, "bone_visibility": visible}


def boxes(mask, height=16):
    n, e, s, w = [bool(mask & (1 << bit)) for bit in range(4)]
    # Collision boxes use world X. The legacy selection origin uses model X.
    straight = mask in (5, 10)
    boxes = [] if straight else [{"min": [4, 0, 4], "max": [12, 24, 12]}]
    if n or s:
        boxes.append({"min": [5, 0, 0 if n else 12], "max": [11, 24, 16 if s else 4]})
    if w or e:
        boxes.append({"min": [0 if w else 12, 0, 5], "max": [16 if e else 4, 24, 11]})
    radius = 3 if straight else 4
    xmin, xmax = (-8 if e else -radius), (8 if w else radius)
    zmin, zmax = (-8 if n else -radius), (8 if s else radius)
    selection = {"origin": [xmin, 0, zmin], "size": [xmax-xmin, height, zmax-zmin]}
    # There is no "only_walls". Permit incoming connections only on arms
    # independently selected by the script, leaving ordinary fences detached.
    directions = [d for i, d in enumerate(DIRECTIONS) if mask & (1 << i)]
    rule = ({"accepts_connections_from": "all", "enabled_directions": directions}
            if directions else {"accepts_connections_from": "none"})
    return {"minecraft:selection_box": selection, "minecraft:collision_box": boxes,
            "minecraft:connection_rule": rule}


def bounds():
    for mask in range(1, 16):
        cond = f"{MASK} == {mask}"
        yield {"condition": cond, "components": boxes(mask)}
        if mask in (5, 10):
            yield {"condition": cond + f" && {PROFILE} == 0", "components": boxes(mask, 14)}


def material(texture):
    return {"texture": texture, "render_method": "opaque", "face_dimming": True, "ambient_occlusion": 0.5}


def block(name, hardness, tint, shape, mossy):
    key = "mzc_je_" + name
    base = material(key + "_base")

    def surfaces(tile):
        side = material(f"{key}_{tile}")
        return {"*": side, "side": side, "cap": material(key + "_2"), "base": base}

    states = {"mzc:wall_mask": list(range(16)), "mzc:wall_profile": [0, 1, 2]}
    if mossy:
        states["mzc:wall_moss"] = [0, 1, 2]
    description = {"identifier": "mzc:je_" + name, "states": states}
    # Match the project fence's survival destroy speed convention. End stone
    # bricks are the only material here with increased blast resistance.
    components = {
        "minecraft:loot": f"loot_tables/mzc/vanilla/{name}.json",
        "minecraft:tags": ["minecraft:is_pickaxe_item_destructible"],
        "minecraft:destructible_by_explosion": {"explosion_resistance": 45 if name == "end_stone_brick_wall" else 30},
        "minecraft:destructible_by_mining": {"base_time_to_destroy": hardness * 10 / 3,
            "item_specific_speeds": [{"item": {"tags": "q.any_tag('minecraft:is_pickaxe')"}, "destroy_speed": hardness}]},
        "minecraft:light_dampening": 0,
        "minecraft:precipitation_interactions": {"precipitation_behavior": "obstruct_rain_accumulate_snow"},
        "minecraft:liquid_detection": {"detection_rules": [{"liquid_type": "water", "can_contain_liquid": True}]},
        "minecraft:geometry": shape, **boxes(0),
        "minecraft:material_instances": surfaces(1),
        "minecraft:item_visual": {"geometry": ITEM, "material_instances": {"*": base}},
        "minecraft:map_color": tint, "minecraft:destruction_particles": {"particle_count": 48},
        "minecraft:instrument_sound": {"up": "note.bd"}, "mzc:masonry_wall": {},
    }
    permutations = list(bounds())
    for index in range(3 if mossy else 1):
        for tile, test in ((0, "== 2"), (1, "!= 2")):
            if index == 0 and tile == 1:
                continue
            cond = f"{PROFILE} {test}" + (f" && {MOSS} == {index}" if mossy else "")
            permutations.append({"condition": cond, "components": {
                "minecraft:material_instances": surfaces(10 * index + tile)}})
    return {"format_version": "1.26.70", "minecraft:block": {
        "description": description, "components": components, "permutations": permutations}}


def textures(folder, key, original, mossy, atlas):
    # Never resample the Java images. Java changes only sides and top.
    atlas[key + "_base"] = {"textures": "textures/blocks/" + original}
    tiles = [0, 1, 2, 10, 11, 20, 21] if mossy else [0, 1, 2]
    for tile in tiles:
        path = f"textures/blocks/mzc/je/{key.removeprefix('mzc_')}/{tile}"
        dest = RP / (path + ".png")
        if folder:
            data = (folder / f"{tile}.png").read_bytes()
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        if not dest.is_file() or dest.read_bytes()[16:24] != b"\0\0\0\x10" * 2:
            raise ValueError(f"Expected an installed 16x16 tile: {dest}")
        atlas[f"{key}_{tile}"] = {"textures": path}


def build(ctm):
    shape = geometry()
    patch = {"terrain_texture": {}, "blocks": {}, "materialPairs": [], "translations": {"en_US": {}, "zh_CN": {}}}
    for kind, (original, label, tint, hardness) in WALLS.items():
        name = kind + "_wall"
        ident = "mzc:je_" + name
        source = "minecraft:" + name
        mossy = kind == "mossy_stone_brick"
        textures(ctm / ("wall_" + kind) if ctm else None, "mzc_je_" + name, original, mossy, patch["terrain_texture"])
        write_json(BP / "blocks" / f"je_{name}.json", block(name, hardness, tint, shape, mossy))
        write_json(BP / "loot_tables/mzc/vanilla" / f"{name}.json", {"pools": [{"rolls": 1, "entries": [
            {"type": "item", "name": source, "functions": [{"function": "explosion_decay"}]}]}]})
        write_json(BP / "items" / f"je_{name}.json", {"format_version": "1.26.70", "minecraft:item": {
            "description": {"identifier": ident, "menu_category": {"category": "none"}},
            "components": {"minecraft:block_placer": {"block": ident, "aligned_placement": True, "replace_block_item": True},
                           "minecraft:display_name": {"value": f"tile.{ident}.name"}}}})
        patch["blocks"][ident] = {"sound": "nether_brick" if "nether_brick" in name else "stone"}
        patch["materialPairs"].append([source, ident])
        patch["translations"]["zh_CN"][f"tile.{ident}.name"] = label
        patch["translations"]["en_US"][f"tile.{ident}.name"] = name.replace("_", " ").title()
    write_json(ROOT / "dist/masonry_walls.patch.json", patch)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ctm", nargs="?", type=Path, help="Java optifine/ctm folder (omit to reuse installed PNGs)")
    build(parser.parse_args().ctm)
