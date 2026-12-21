"""Check vanilla texture variants in the combined RP without starting Minecraft."""
import json
import struct

from project import ROOT, require

RP = ROOT / "packs/RP"
TEXTURES = RP / "textures"


def read(path):
    return json.loads(path.read_bytes())


def image_size(path):
    with path.open("rb") as f:
        header = f.read(24)
    if path.suffix == ".tga":
        return struct.unpack_from("<HH", header, 12)
    require(header.startswith(b"\x89PNG\r\n\x1a\n"), path)
    return struct.unpack_from(">II", header, 16)


def main():
    atlas = read(TEXTURES / "terrain_texture.json")["texture_data"]
    animations = read(TEXTURES / "flipbook_textures.json")
    paths = set()

    def variants(key, weights, index=None):
        entry = atlas[key]["textures"]
        if index is not None:
            entry = entry[index]
        choices = entry["variations"]
        require([v.get("weight", 1) for v in choices] == weights, f"Wrong weights for {key} [{index}]")
        names = [v["path"] for v in choices]
        require(len(set(names)) == len(names), f"Repeated variant path for {key}")
        paths.update(names)
        return names

    soil = [5, 3, 2, 1]
    for key in ("flattened_dirt", "coarse_dirt", "gravel"):
        variants(key, soil)
    for i, key in enumerate(("flattened_dirt", "coarse_dirt")):
        require(variants("dirt", soil, i) == variants(key, soil), key)
    variants("grass_top", [6, 3, 2, 1])
    variants("cobblestone_mossy", [2, 2, 2, 1, 1])
    for i, (key, count) in enumerate((
        ("stone_bricks", 12), ("mossy_stone_bricks", 3), ("cracked_stone_bricks", 3),
    )):
        weights = [1] * count
        names = variants(key, weights)
        require(variants("infested_" + key, weights) == names, "Infested " + key)
        for legacy in ("stonebrick", "stonebrick_side"):
            require(variants(legacy, weights, i) == names, legacy)

    for half in ("bottom", "top"):
        for i, plant in enumerate(("tall_grass", "large_fern"), 2):
            require(variants(plant + "_" + half, [1, 1]) ==
                    variants("double_plant_" + half, [1, 1], i), plant + " " + half)
    for face in ("cake_side", "cake_top"):
        require(variants(face, [1] * 3, 0) == variants(face, [1] * 3, 1), face)
    require(variants("cake_west", [1] * 3, 0) == variants("cake_side", [1] * 3, 0), "Intact cake")
    require(all("cake_inner" in p for p in variants("cake_west", [1] * 3, 1)), "Cut cake")

    def animated(key, weights, frames, ticks, offset=0):
        names = variants(key, weights)
        items = [f for f in animations if f["atlas_tile"] == key]
        require(len(items) == len(names), "Animation count for " + key)
        for i, item in enumerate(sorted(items, key=lambda f: f.get("atlas_tile_variant", 0))):
            require(item.get("atlas_index", 0) == 0 and item.get("atlas_tile_variant", 0) == i, key)
            require(item["flipbook_texture"] == names[i], f"Incorrect animation path for {key} [{i}]")
            expected = [(n + offset) % frames for n in range(frames)]
            require(item["frames"] == expected and item["ticks_per_frame"] == ticks, key)
            width, height = image_size(image(names[i]))
            require(height == frames * width, f"Incorrect frame count for {names[i]}")

    def image(name):
        for ext in (".tga", ".png"):
            p = RP / (name + ext)
            if p.is_file():
                return p
        raise ValueError(f"Missing texture {name}")

    for i, letter in enumerate("abcd"):
        animated("kelp_" + letter, [1, 1], 16, 4, i * 4)
    animated("seagrass_short", [1, 1, 1], 16, 4)
    for slot in ("a", "b"):
        for half in ("bot", "top"):
            animated(f"seagrass_tall_{half}_{slot}", [1, 2], 8, 3)
    for path in paths:
        image(path)
    print(f"Checked terrain, cake, plant variants and flipbooks ({len(paths)} texture paths)")


if __name__ == "__main__":
    main()
