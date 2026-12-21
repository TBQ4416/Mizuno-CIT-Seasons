"""Build double quartz and path CTM from the Java pack's assets/minecraft folder."""
import json
import re
import shutil
import sys
from pathlib import Path

from ctm_items import inventory

root = Path(__file__).resolve().parents[1]
bp, rp = root / "packs/BP", root / "packs/RP"
art = "textures/blocks/mzc/ctm/"
atlas = {}
patch = {"terrain_texture": atlas, "blocks": {}, "translations": {"zh_CN": {}, "en_US": {}}}


def save(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_bytes((json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n").encode())


def texture(source, name):
    path = art + name
    shutil.copyfile(source, rp / (path + ".png"))
    return path


def add_block(name, doc, sound, zh, en, drop, count=1):
    block = doc["minecraft:block"]
    key = block["description"]["identifier"] = "mzc:ctm_" + name
    patch["blocks"][key] = {"sound": sound}
    for lang, title in (("zh_CN", zh), ("en_US", en)):
        patch["translations"][lang]["tile." + key + ".name"] = title
    loot = block["components"]["minecraft:loot"] = f"loot_tables/mzc/vanilla/{name}.json"
    entry = {"type": "item", "name": "minecraft:" + drop, "functions": [{"function": "explosion_decay"}]}
    save(bp / loot, {"pools": [{"rolls": count, "entries": [entry]}]})
    save(bp / "items" / ("ctm_" + name + ".json"), inventory(name, doc, atlas))
    save(bp / "blocks" / ("ctm_" + name + ".json"), doc)


def quartz(folder):
    assert "tiles=0-46" in (folder / "quartz_slab.properties").read_text()
    for i in range(47):
        path = texture(folder / f"{i}.png", f"quartz_{i}")
        atlas[f"mzc_ctm_quartz_{i}"] = {"textures": [path]}
    # Same 6-face map and diagonal pruning as the opaque terracotta set.
    raw = (bp / "blocks/terracotta.json").read_text("utf8")
    doc = json.loads(raw.replace("mzc_terracotta_", "mzc_ctm_quartz_"))
    components = doc["minecraft:block"]["components"]
    components.pop("minecraft:item_visual")
    components["minecraft:map_color"] = "#fffcf5"
    for key in ("minecraft:destructible_by_mining", "minecraft:destructible_by_explosion"):
        slab = json.loads((bp / "blocks/ctm_brick_double_slab.json").read_bytes())["minecraft:block"]
        components[key] = slab["components"][key]
    add_block("quartz_double_slab", doc, "stone", "双层石英台阶", "Double Quartz Slab", "quartz_slab", 2)


def path(folder, blocks):
    variants = {}
    for rule in sorted(folder.glob("*.properties")):
        spec = dict(re.findall(r"^(\w+)=(.+)$", rule.read_text(), re.M))
        if spec.get("method") == "random":
            i = int(Path(spec["matchTiles"]).stem)
            tiles = list(map(int, spec["tiles"].split()))
            weights = list(map(int, spec["weights"].split()))
            variants[i] = list(zip(tiles, weights, strict=True))
    # The script uses two extra slots per shape in this exact order.
    assert sorted(variants) == [0, 2, 14, 24, 25, 27, 38]
    images = list(range(47))
    for i in sorted(variants):
        assert variants[i] == [(i, 2), (i+50, 1), (i+100, 1)]
        images.extend([i+50, i+100])
    for slot, image in enumerate(images):
        file = texture(folder / f"{image}.png", f"path_{image}")
        atlas[f"mzc_ctm_path_{slot}"] = {"textures": [file]}
    for name in ("dirt", "dirt_path_side"):
        atlas["mzc_ctm_" + name] = {"textures": [texture(blocks / (name + ".png"), "path_" + name)]}

    geo = json.loads((rp / "models/blocks/mzc/connected_glass.geo.json").read_bytes())
    g = geo["minecraft:geometry"][0]
    geometry = g["description"]["identifier"] = "geometry.mzc.ctm_path"
    bone = g["bones"][0]
    bone["name"] = "path"
    cube = bone["cubes"][0]
    cube["size"][1] = 15
    for face, uv in cube["uv"].items():
        if face not in ("up", "down"):
            uv["uv"] = [0, 1]
            uv["uv_size"] = [16, 15]
            uv.pop("material_instance")
    save(rp / "models/blocks/mzc/ctm_path.geo.json", geo)

    def materials(i):
        return {"minecraft:material_instances": {
            slot: {"texture": "mzc_ctm_" + name, "render_method": "opaque"}
            for slot, name in [("*", "dirt_path_side"), ("pane_up", f"path_{i}"), ("pane_down", "dirt")]}}

    box = {"origin": [-8, 0, -8], "size": [16, 15, 16]}
    components = {
        "minecraft:geometry": geometry, **materials(0),
        "minecraft:collision_box": [{"min": [0, 0, 0], "max": [16, 15, 16]}], "minecraft:selection_box": box,
        "minecraft:destructible_by_mining": {
            "base_time_to_destroy": 0.65,
            "item_specific_speeds": [{"item": {"tags": "q.any_tag('minecraft:is_shovel')"}, "destroy_speed": 0.65}]},
        "minecraft:destructible_by_explosion": {"explosion_resistance": 3.25},
        "minecraft:tags": ["minecraft:is_shovel_item_destructible"],
        "minecraft:light_dampening": 15, "minecraft:map_color": "#976d4d",
        "minecraft:neighbor_change": {"neighbor_directions": ["up", "north", "south", "west", "east"]},
        "mzc:ctm": {}
    }
    states = {"mzc:path_a": list(range(8)), "mzc:path_b": list(range(8))}
    perms = [{"condition": f"q.block_state('mzc:path_a') == {i % 8} && q.block_state('mzc:path_b') == {i // 8}",
              "components": materials(i)} for i in range(1, len(images))]
    doc = {"format_version": "1.26.70", "minecraft:block": {
        "description": {"states": states}, "components": components, "permutations": perms}}
    add_block("grass_path", doc, "grass", "土径", "Dirt Path", "dirt")


if __name__ == "__main__":
    java = Path(sys.argv[1])
    ctm = java / "optifine/ctm"
    quartz(ctm / "slab_quartz")
    path(ctm / "dirt_path", java / "textures/block")
    save(root / "dist/surfaces.patch.json", patch)
