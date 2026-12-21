"""Build the inventory view independently of a terrain block's neighbour states."""
from pathlib import Path

BLOCKS = Path(__file__).resolve().parents[1] / "packs/RP/textures/blocks"


def faces(name):
    if name == "grass_path":
        return "grass_path_side", "grass_path_top", "dirt"
    if name in ("sandstone", "red_sandstone"):
        return name + "_normal", name + "_top", name + "_bottom"
    if name in ("chiseled_sandstone", "chiseled_red_sandstone"):
        stem = name.removeprefix("chiseled_") + "_carved"
        return stem + "_side", stem, stem
    if name == "chiseled_stone_bricks":
        return ("stonebrick_carved",) * 3
    if not name.endswith("_double_slab"):
        raise ValueError("No CTM item textures for " + name)
    prefix = "double_slab/double_slab_"
    material = name.removesuffix("_double_slab")
    if material in ("birch", "quartz"):
        return (prefix + ("birch" if material == "birch" else "quartz_block"),) * 3
    stem = prefix + ("mossy_stone_bricks" if material == "mossy_stone_brick" else material)
    return stem + "_side", stem + "_top", stem + "_top"


def inventory(name, doc, atlas):
    block = doc["minecraft:block"]
    identifier = block["description"]["identifier"]
    assert identifier == "mzc:ctm_" + name
    side, top, bottom = faces(name)
    path = name == "grass_path"
    textures = {"*": side, "pane_up": top, "pane_down": bottom}
    if not path:
        for direction in ("north", "south", "west", "east"):
            textures["pane_" + direction] = side
    materials = {}
    for slot, file in textures.items():
        if not (BLOCKS / (file + ".png")).is_file():
            raise FileNotFoundError(file)
        tile = "mzc_ctm_inv_" + file.split("/")[-1]
        atlas[tile] = {"textures": ["textures/blocks/" + file]}
        materials[slot] = {"texture": tile, "render_method": "opaque", "ambient_occlusion": 1.0}
    block["components"]["minecraft:item_visual"] = {
        "geometry": "geometry.mzc.ctm_path" if path else "geometry.mzc.connected_glass",
        "material_instances": materials,
    }
    return {"format_version": "1.26.70", "minecraft:item": {
        "description": {"identifier": identifier, "menu_category": {"category": "none"}},
        "components": {
            "minecraft:block_placer": {"block": identifier, "aligned_placement": True, "replace_block_item": True},
            "minecraft:display_name": {"value": "tile." + identifier + ".name"},
        },
    }}
