"""Assign native Bedrock sound groups to CIT blocks without touching vanilla, CTM or 3D."""
import argparse
import json
from collections import Counter
from fnmatch import fnmatchcase
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Resource-pack group -> material label, place event, break event. Both events
# must exist in vanilla sounds.json. The client applies volume and pitch itself.
SOUNDS = {
    "wood": ("木材", "place.wood", "dig.wood"),
    "hanging_sign": ("悬挂木牌", "place.hanging_sign", "break.hanging_sign"),
    "bamboo": ("竹枝", "block.bamboo.place", "block.bamboo.break"),
    "bamboo_wood": ("竹藤编织", "place.bamboo_wood", "break.bamboo_wood"),
    "itemframe": ("画框", "block.itemframe.place", "block.itemframe.break"),
    "chiseled_bookshelf": ("书架", "place.chiseled_bookshelf", "break.chiseled_bookshelf"),
    "cloth": ("布料与软质物", "place.cloth", "dig.cloth"),
    "sponge": ("海绵与软胶", "place.sponge", "break.sponge"),
    "glass": ("玻璃", "place.stone", "random.glass"),
    "calcite": ("陶瓷", "place.calcite", "break.calcite"),
    "iron": ("铁器", "place.iron", "break.iron"),
    "metal": ("金属", "place.stone", "dig.stone"),
    "copper": ("铜器", "place.copper", "dig.copper"),
    "netherite": ("下界合金", "place.netherite", "dig.netherite"),
    "chain": ("金属挂钩", "place.chain", "dig.chain"),
    "lantern": ("灯笼", "block.lantern.place", "block.lantern.break"),
    "candle": ("蜡烛", "place.candle", "dig.candle"),
    "stone": ("石材与砖", "place.stone", "dig.stone"),
    "nether_brick": ("下界砖", "place.nether_brick", "dig.nether_brick"),
    "amethyst_block": ("晶体", "place.amethyst_block", "break.amethyst_block"),
    "bone_block": ("骨质", "place.bone_block", "dig.bone_block"),
    "snow": ("积雪", "place.snow", "dig.snow"),
    "sand": ("粉末", "place.sand", "dig.sand"),
    "grass": ("草叶与蔬果", "place.grass", "dig.grass"),
    "azalea_leaves": ("枝叶", "place.azalea_leaves", "dig.azalea_leaves"),
    "vines": ("藤蔓", "place.vines", "dig.vines"),
    "pink_petals": ("花瓣", "place.pink_petals", "break.pink_petals"),
    "moss_block": ("苔藓", "place.moss", "dig.moss"),
    "sweet_berry_bush": ("浆果", "block.sweet_berry_bush.place", "block.sweet_berry_bush.break"),
    "nether_wart": ("下界疣", "place.nether_wart", "dig.nether_wart"),
    "honey_block": ("柔软湿润的食材", "place.honey_block", "dig.honey_block"),
}

# Match the displayed object, not the Java ingredient. A board, plate, pan or
# basket makes contact first. Match only inventory IDs; TAKE handles other mounts.
# Each ID must have exactly one rule, independent of rule order.
RULES = {
    "wood": """
        bed_[01245] oak_fence_* spruce_fence_* birch_fence_* jungle_fence_* acacia_fence_* dark_oak_fence_*
        *_trapdoor_* oak_log_* stick_0 white_banner_0 clock_0* oak_sign_2
        painting_decor_5[012]* painting_decor_3[0124]* painting_decor_1[23] painting_decor_6
        wooden_* fishing_rod_* bow_0 crossbow_0 shield_[01] crafting_table_[012345]*
        grass_6 painting_decor_40 jungle_sapling_[234] *_tulip_0* barrel_*
        beetroot_2 potato_2 carrot_2 raw_beef_1 raw_cod_0 raw_mutton_0 raw_porkchop_1
        raw_salmon_[01] pufferfish_0 tropical_fish_* bread_1 *_stew_0 beetroot_soup_0 cooked_cod_0
        bowl_[01] sugar_2 milk_bucket_6 water_bottle_3a glass_bottle_7
        bucket_[12] water_bucket_1* water_bucket_2 chest_[0134]* cartography_table_1*
    """,
    "hanging_sign": "*_sign_[a-z]* oak_sign_[01]",
    "bamboo": "bamboo_0",
    "bamboo_wood": """
        chest_2* bowl_6 apple_1 golden_apple_1 beetroot_1 potato_1 carrot_1 *_berries_1 egg_0 bread_[234]
    """,
    "itemframe": "item_frame_0 painting_decor_20* painting_[0-8]* cartography_table_2",
    "chiseled_bookshelf": "painting_decor_33* book_3*",
    "cloth": """
        *_carpet_* white_banner_[14] *_wool_0* rabbit_hide_* creeper_head_* raw_porkchop_4
        painting_decor_14* painting_decor_42 painting_decor_7 painting_decor_9[01] gold_block_*
        leather_* wheat_[01] wheat_seeds_0 cocoa_beans_0 bread_[05] cake_1 baked_potato_0 cooked_mutton_0
        bowl_2* enchanted_book_* book_[012456789]* book_and_quill_[012] paper_*
        painting_decor_1[01]* painting_decor_15*
    """,
    "sponge": "egg_[12] painting_decor_16*",
    "glass": """
        glowstone_0 lantern_[123]* spruce_leaves_[01]* allium_0 cookie_0
        honey_bottle_* milk_bucket_[15] sugar_[4567]* glass_bottle_[012345689]* water_bottle_[014567]*
        water_bottle_3 potion_0 *_potion_0 melon_seeds_0
    """,
    "calcite": """
        flower_pot_* bone_1* terracotta_* bowl_[345]* bowl_7 painting_decor_1 painting_decor_1a
        milk_bucket_[34]* sugar_[01]* glowstone_dust_0 nether_wart_1 beetroot_seeds_0 pumpkin_seeds_0
        cake_0* pumpkin_pie_0 cooked_chicken_0 cooked_porkchop_0 cooked_rabbit_0 cooked_salmon_0 steak_0 egg_5*
    """,
    "iron": """
        bed_3 iron_* nether_brick_fence_0 item_frame_1* clock_1* egg_3 shield_2 crafting_table_[67]*
        book_and_quill_[34] torch_8 bucket_[03] water_bucket_[034] lava_bucket_0 bucket_of_*
        cauldron_[012356]* cauldron_4[a-d] heavy_weighted_pressure_plate_0 painting_decor_[0245]
        milk_bucket_[027] sugar_3 water_bottle_2 bread_6* cookie_1 egg_4*
    """,
    "metal": """
        golden_axe_* golden_hoe_* golden_pickaxe_* golden_shovel_* golden_sword_* gold_ingot_0
        golden_apple_0 golden_carrot_0 enchanted_golden_apple_0 glistering_melon_slice_0
        cake_2 totem_of_undying_* cartography_table_0*
    """,
    "copper": "cauldron_4 light_weighted_pressure_plate_0",
    "netherite": "netherite_*",
    "chain": "raw_cod_1* raw_porkchop_[23] raw_salmon_2 pufferfish_1",
    "lantern": "lantern_0 torch_[0123467]*",
    "candle": "torch_5* torch_9 painting_decor_41",
    "stone": "stone_* brick_0 candy_cane* cookie_[23]",
    "nether_brick": "nether_brick_0",
    "amethyst_block": "diamond_*",
    "bone_block": "bone_[02] skeleton_skull_0",
    "snow": "snow_block_* snowball_0",
    "sand": "redstone_0 blaze_powder_0 gunpowder_0",
    "grass": """
        grass_[012345] fern_* cactus_* apple_0 beetroot_0 potato_0 carrot_0 melon_slice_0 pumpkin_[01]
        painting_decor_3 painting_decor_3a
    """,
    "azalea_leaves": "birch_sapling_* oak_sapling_* spruce_sapling_* spruce_leaves_[23]* oak_leaves_* birch_leaves_* jungle_leaves_*",
    "vines": "vine_*",
    "pink_petals": """
        azure_bluet_0 blue_orchid_* cornflower_0 dandelion_* oxeye_daisy_0 poppy_0 lilac_0 peony_0
        rose_bush_0 sunflower_0 lily_of_the_valley_0 wither_rose_0
    """,
    "moss_block": "jungle_sapling_[01]",
    "sweet_berry_bush": "sweet_berries_0 glow_berries_0",
    "nether_wart": "nether_wart_0",
    "honey_block": "raw_beef_0 raw_chicken_0 raw_porkchop_0 raw_rabbit_0",
}


def read(path):
    return json.loads(path.read_bytes())


def assignments(bp):
    # Keep the exact same owner test as the package splitter.
    from addons import owner

    catalog = read(bp / "item_catalog/crafting_item_catalog.json")["minecraft:crafting_items_catalog"]
    items = [item for cat in catalog["categories"] for g in cat["groups"] for item in g["items"]]
    if len(items) != len(set(items)) or RULES.keys() != SOUNDS.keys():
        raise ValueError("Duplicate catalog entry or inconsistent sound group list")
    result = {}
    for sound, patterns in RULES.items():
        for pattern in patterns.split():
            matches = [k for k in items if fnmatchcase(k, "mzc:" + pattern)]
            if not matches:
                raise ValueError(f"Unused CIT sound rule: {pattern}")
            for key in matches:
                if key in result:
                    raise ValueError(f"{key}: conflicting sound rules {result[key]} and {sound} ({pattern})")
                result[key] = sound
    if missing := set(items) - result.keys():
        raise ValueError(f"Missing CIT sound rules: {sorted(missing)}")
    for variant, source in read(ROOT / "work/atrium/build/TAKE.json").items():
        if "mzc:" + variant in result or "mzc:" + source not in items:
            raise ValueError(f"Bad CIT mount alias: {variant} -> {source}")
        result["mzc:" + variant] = result["mzc:" + source]
    blocks = (read(p)["minecraft:block"] for p in (bp / "blocks").glob("*.json"))
    ids = {b["description"]["identifier"] for b in blocks if owner(b) == "CIT"}
    if ids != result.keys():
        raise ValueError(f"CIT/placement sound mismatch: {sorted(ids ^ result.keys())}")
    return result


def check_vanilla(vanilla):
    groups = read(vanilla / "sounds.json")["block_sounds"]
    definitions = read(vanilla / "sounds/sound_definitions.json")["sound_definitions"]
    for sound, (_, place, destroy) in SOUNDS.items():
        for action, expected in (("place", place), ("break", destroy)):
            event = groups[sound]["events"][action]
            actual = event["sound"] if isinstance(event, dict) else event
            if actual != expected or not definitions[actual]["sounds"]:
                raise ValueError(f"Unknown or changed native sound: {sound}.{action} -> {actual}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check without writing")
    parser.add_argument("--pack", type=Path, help="Check an expanded CIT or Life pair containing BP and RP")
    parser.add_argument("--vanilla", type=Path, help="Also verify events in Mojang bedrock-samples/resource_pack")
    args = parser.parse_args()
    if args.pack and not args.check:
        parser.error("--pack is read-only and requires --check")
    if args.vanilla:
        check_vanilla(args.vanilla)
    pack = args.pack or ROOT / "packs"
    expected = assignments(pack / "BP")
    path = pack / "RP/blocks.json"
    blocks = read(path)
    changed = [k for k, sound in expected.items() if blocks[k].get("sound") != sound]
    if args.check and changed:
        raise ValueError(f"{len(changed)} wrong CIT sound groups, first ten: {changed[:10]}")
    if changed:
        for key in changed:
            blocks[key]["sound"] = expected[key]
        path.write_bytes((json.dumps(blocks, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
    print(f"{len(expected)} CIT IDs, {len(SOUNDS)} native groups, {len(changed)} changed")
    print(dict(sorted(Counter(expected.values()).items())))


if __name__ == "__main__":
    main()
