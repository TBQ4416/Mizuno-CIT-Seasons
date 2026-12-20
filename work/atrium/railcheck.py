"""Regenerate custom rail mechanics without touching model, UV or any old state."""
import argparse
from copy import deepcopy
import io
from json import loads
import zipfile
from common import BP, js, previous_addon, read, save

# Vanilla map components measured on Bedrock 1.26.70.3. Nether stems
# deliberately have different colors for the fence post and the gate.
MAP_COLORS = {
    "oak": "#8f7748", "spruce": "#815631", "birch": "#f7e9a3", "acacia": "#d87f33",
    "jungle": "#976d4d", "dark_oak": "#664c33", "mangrove": "#993333", "cherry": "#d1b1a1",
    "crimson": "#700200", "warped": "#4c7f99", "nether_brick": "#700200",
}


def upgrade(base):
    doc = deepcopy(base)
    block = doc["minecraft:block"]
    key = block["description"]["identifier"]
    assert key.startswith("mzc:je_") and key.endswith(("_fence", "_fence_gate"))
    # Expose only the vanilla item in the creative catalogue.
    block["description"].pop("menu_category")
    c = block["components"]
    kind = key.split("mzc:je_")[1].split("_fence")[0]
    gate = key.endswith("_gate")
    brick = key == "mzc:je_nether_brick_fence"
    name = "fence_gate" if key == "mzc:je_oak_fence_gate" else key.removeprefix("mzc:je_")
    c["minecraft:loot"] = f"loot_tables/mzc/vanilla/{name}.json"
    c["minecraft:item_visual"] = {
        "geometry": "geometry.mzc.je_gate_inventory" if gate else "geometry.mzc.je_fence_inventory",
        "material_instances": {"*": {"texture": "fence_" + kind,
                                     "render_method": "alpha_test_single_sided" if gate else "blend",
                                     "face_dimming": True, "ambient_occlusion": 1}},
    }
    # Match the vanilla blast threshold and slower bare-hand breaking of brick.
    c["minecraft:destructible_by_explosion"] = {"explosion_resistance": 30 if brick else 15}
    if brick:
        c["minecraft:destructible_by_mining"] = {
            "base_time_to_destroy": 20 / 3,
            "item_specific_speeds": [{"item": {"tags": "q.any_tag('minecraft:is_pickaxe')"},
                                      "destroy_speed": 2}],
        }
    c["minecraft:map_color"] = MAP_COLORS[kind]
    c["minecraft:destruction_particles"] = {"particle_count": 48}
    c["minecraft:precipitation_interactions"] = {"precipitation_behavior": "obstruct_rain_accumulate_snow"}
    if gate:
        block["description"]["traits"]["minecraft:placement_direction"]["y_rotation_offset"] = 180
        c["minecraft:map_color"] = {"crimson": "#943f61", "warped": "#3a8e8c"}.get(kind, MAP_COLORS[kind])
        c.pop("minecraft:tick")
        c["minecraft:neighbor_change"] = {"neighbor_directions": ["north", "east", "south", "west"]}
        c["minecraft:liquid_detection"] = {"detection_rules": [{"liquid_type": "water", "can_contain_liquid": True}]}
        # only_fences deliberately excludes walls, so allow a reciprocal
        # connection along the hinge axis only when the gate is set in a wall.
        for a, b, ends in (("north", "south", ["east", "west"]), ("east", "west", ["north", "south"])):
            face = "q.block_state('minecraft:cardinal_direction')"
            block["permutations"].append({
                "condition": f"q.block_state('mzc:in_wall') && ({face} == '{a}' || {face} == '{b}')",
                "components": {"minecraft:connection_rule": {"accepts_connections_from": "all",
                                                              "enabled_directions": ends}}
            })
    c["minecraft:instrument_sound"] = {"up": "note.bd" if brick else "note.bassattack"}
    if combustible(key):
        c["minecraft:flammable"] = {"catch_chance_modifier": 5, "destroy_chance_modifier": 20,
                                    "lava_flammable": "always"}
    return doc


def combustible(key):
    return not key.startswith(("mzc:je_crimson_", "mzc:je_warped_", "mzc:je_nether_brick_"))


def item(base):
    block = base["minecraft:block"]
    desc = block["description"]
    key = desc["identifier"]
    components = {
        "minecraft:block_placer": {"block": key, "aligned_placement": True, "replace_block_item": True},
        "minecraft:display_name": {"value": "tile." + key + ".name"},
    }
    if combustible(key):
        components["minecraft:fuel"] = {"duration": 15}
    return {"format_version": base["format_version"], "minecraft:item": {
        "description": {"identifier": key, "menu_category": {"category": "none"}},
        "components": components
    }}


def generate(check=True):
    with zipfile.ZipFile(previous_addon('1.2.8')) as addon:
        before = io.BytesIO(addon.read('mizuno_cit_bp.mcpack'))
    count = fuels = 0
    with zipfile.ZipFile(before) as bp:
        for name in bp.namelist():
            if not (name.startswith('blocks/je_') and name.endswith(('_fence.json', '_fence_gate.json'))):
                continue
            base = loads(bp.read(name))
            block = upgrade(base)
            obj = item(base)
            for path, value in ((BP / name, block), (BP / 'items' / name.split('/')[1], obj)):
                if check:
                    assert read(path) == value, path
                else:
                    save(path.with_suffix('.writing'), js(value))
                    path.with_suffix('.writing').replace(path)
            count += 1
            fuels += int("minecraft:fuel" in obj["minecraft:item"]["components"])
    assert (count, fuels) == (21, 16)
    print('11 fences + 10 gates, 16 overworld fuels')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    generate(not parser.parse_args().write)
