"""Build independent pack pairs from the shared source used by the Life world."""
import json
import re
from pathlib import Path

from pack_scripts import partition_scripts

MODULES = Path(__file__).resolve().parents[1] / "packs/modules"
KINDS = ("CTM", "3D", "CIT")
BP, RP = "behavior_packs/mzc/", "resource_packs/mzc/"
TERRAIN = "textures/terrain_texture.json"
ITEMS = "textures/item_texture.json"
FLIPS = "textures/flipbook_textures.json"
CUBE = "geometry.mzc.connected_glass"
INVENTORY = "geometry.mzc.je_inventory_cube"

# Vanilla appearances without a custom block definition. Material keys of
# custom blocks are taken directly from their components and permutations.
VARIANTS = {
    "CTM": """wood_acacia wood_big_oak wood_spruce wood_jungle wood_oak wood_birch
              acacia_planks dark_oak_planks spruce_planks jungle_planks oak_planks birch_planks
              planks dirt flattened_dirt coarse_dirt gravel stone_bricks infested_stone_bricks
              stone_brick_slab cobblestone_mossy mossy_cobblestone_slab""".split(),
    "3D": "short_grass fern tallgrass waterlily mzc_pond_leaf mzc_pond_flower mzc_pond_hidden".split(),
    "CIT": [],
}


def encode(data):
    return (json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def strings(data):
    if isinstance(data, str):
        yield data
    elif isinstance(data, (list, dict)):
        for value in data.values() if isinstance(data, dict) else data:
            yield from strings(value)


def owner(block):
    if "mzc:ctm" in block["components"] or "mzc:vertical" in block["components"]:
        return "CTM"
    if block["description"]["identifier"].startswith("mzc:je_"):
        return "3D"
    return "CIT"


def behavior(bp):
    groups = {kind: {} for kind in KINDS}
    owners = {}
    for file, data in bp.items():
        if file.startswith("blocks/"):
            document = json.loads(data)
            block = document["minecraft:block"]
            key = block["description"]["identifier"]
            if key in owners:
                raise ValueError(f"Duplicate block {key}")
            kind = owners[key] = owner(block)
            # A 3D inventory icon and CTM previously shared one geometry.
            if kind == "3D":
                visual = block["components"].get("minecraft:item_visual", {})
                if visual.get("geometry") == CUBE:
                    visual["geometry"] = INVENTORY
                    data = encode(document)
            groups[kind][file] = data
            for path in set(strings(block)):
                if path.startswith("loot_tables/"):
                    groups[kind][path] = bp[path]

    ids = {k: {key for key, dest in owners.items() if dest == k} for k in KINDS}
    for kind, scripts in partition_scripts(bp, ids).items():
        groups[kind].update(scripts)
    for file, data in bp.items():
        if file.startswith("items/"):
            key = json.loads(data)["minecraft:item"]["description"]["identifier"]
            kind = owners.get(key, "CIT")
        elif file.startswith("recipes/"):
            # The recipe identifier is not an ingredient. Keep cross-module
            # companions only in Life, where every referenced item exists.
            recipe = next(v for k, v in json.loads(data).items() if k.startswith("minecraft:recipe_"))
            links = {owners.get(x, "CIT") for k, value in recipe.items() if k != "description"
                     for x in strings(value) if x.startswith("mzc:")}
            if len(links) > 1:
                continue
            kind = next(iter(links), "CIT")
        elif file.startswith(("feature_rules/", "features/")):
            kind = "CTM" if file.split("/")[-1].startswith("ctm_path") else "3D"
        elif file.startswith(("entities/", "structures/", "item_catalog/")):
            kind = "CIT"
        elif file.startswith("loot_tables/") and not file.startswith("loot_tables/mzc/vanilla/"):
            kind = "CIT"
        else:
            continue
        groups[kind][file] = data
    return groups, ids


def art(kind, rp, out):
    """CIT client entities may display vanilla items. Leave world textures to the user."""
    for file, raw in rp.items():
        if file.startswith("models/blocks/mzc/"):
            if file.endswith("/ctm_path.geo.json"):
                if kind == "CTM":
                    out[file] = raw
            elif file.endswith("/connected_glass.geo.json"):
                if kind == "CTM":
                    out[file] = raw
                elif kind == "3D":
                    obj = json.loads(raw)
                    obj["minecraft:geometry"][0]["description"]["identifier"] = INVENTORY
                    out["models/blocks/mzc/je_inventory_cube.geo.json"] = encode(obj)
            elif kind == ("3D" if file.startswith("models/blocks/mzc/je_") else "CIT"):
                out[file] = raw
        elif file.startswith(("attachables/mzc/ctm/", "models/entity/mzc/ctm/",
                              "animations/mzc_ctm_", "animation_controllers/mzc_ctm_")):
            # The hoe meshes bind to the held item. Their texture paths resolve
            # against the active pack stack, without replacing vanilla tools.
            if kind == "CTM":
                out[file] = raw
        elif kind == "CTM" and file.startswith("block_culling/"):
            out[file] = raw
        elif kind == "CIT":
            if file.startswith(("animations/", "materials/", "particles/", "textures/entity/mzc",
                                "textures/items/mzc_", "textures/particle/mzc_",
                                "textures/particle/soda_market.", "textures/particle/winter_fair.")):
                out[file] = raw
            elif file.startswith("textures/blocks/mzc/") and file.split("/")[3] not in ("je", "ctm", "tiles", "rail"):
                # Includes the MER sidecars and the honey jar's glass front.
                out[file] = raw
            elif file.startswith(("entity/", "models/entity/", "render_controllers/")) and b"mzc" in raw:
                out[file] = raw


def texts(kind, rp, out, selected, bp):
    out["texts/languages.json"] = rp["texts/languages.json"]
    groups = set()
    if kind == "CIT":
        catalog = json.loads(bp["item_catalog/crafting_item_catalog.json"])["minecraft:crafting_items_catalog"]
        groups = {g["group_identifier"]["name"] for c in catalog["categories"] for g in c["groups"]}
    for locale in json.loads(out["texts/languages.json"]):
        file = f"texts/{locale}.lang"
        lines = []
        for line in rp[file].decode("utf-8-sig").splitlines():
            key = line.partition("=")[0]
            if key.startswith("tile.mzc:") and key.endswith(".name"):
                keep = key[5:-5] in selected
            elif key.startswith("mzc:itemGroup.name."):
                keep = key in groups
            else:
                keep = kind == "CIT" and not key.startswith("pack.")
            if keep:
                lines.append(line)
        out[file] = ("\n".join(lines) + "\n").encode()


def resources(kind, rp, bp, ids):
    out = {}
    art(kind, rp, out)
    texts(kind, rp, out, ids, bp)
    raw = json.loads(rp["blocks.json"])
    blocks = {"format_version": raw["format_version"], **{key: raw[key] for key in sorted(ids)}}
    terrain = set(VARIANTS[kind])
    if kind == "3D":
        for key in sorted(ids):
            name = key.removeprefix("mzc:je_")
            if name == "oak_fence_gate":
                name = "fence_gate"
            if "_fence" in name or name in ("fence_gate", "bookshelf", "crafting_table"):
                blocks[name] = raw[name]
                terrain.update(strings(raw[name]["textures"]))
        blocks["waterlily"] = raw["waterlily"]
    out["blocks.json"] = encode(blocks)
    for name, data in bp.items():
        if name.startswith("blocks/"):
            terrain.update(re.findall(r'"texture"\s*:\s*"([^"]+)"', data.decode("utf8")))
    # Include keys referenced by animated entities in addition to block faces.
    if kind == "CIT":
        terrain.update(k for k in json.loads(rp[TERRAIN])["texture_data"]
                       if k.startswith("mzc_") and not k.startswith(("mzc_je_", "mzc_ctm_", "mzc_terracotta_", "mzc_pond_")))
    for file in (TERRAIN, ITEMS):
        atlas = json.loads(rp[file])
        source = atlas["texture_data"]
        if file == ITEMS:
            keys = {k for k in source if ("3D" if k.startswith("mzc_inv_") else "CIT") == kind}
        else:
            keys = terrain
        if not keys:
            continue
        patch = MODULES / kind / "RP" / file
        if patch.is_file():
            extra = json.loads(patch.read_bytes())["texture_data"]
            if source.keys() & extra.keys():
                raise ValueError(f"Redundant standalone atlas keys in {patch}")
            source.update(extra)
            keys.update(extra)
        atlas["resource_pack_name"] = "mizuno_be_" + kind.lower()
        entries = atlas["texture_data"] = {k: source[k] for k in sorted(keys)}
        out[file] = encode(atlas)
        for path in set(strings(entries)):
            if not path.startswith("textures/"):
                continue
            for suffix in (".png", ".tga"):
                if path + suffix in rp:
                    out[path + suffix] = rp[path + suffix]
                    break
            else:
                raise ValueError(f"{kind} missing texture {path}")
    animations = [entry for entry in json.loads(rp[FLIPS]) if entry["atlas_tile"] in terrain]
    if animations:
        out[FLIPS] = encode(animations)
    return out


def standalone(packs):
    behaviors, ids = behavior(packs[BP])
    results = {}
    for kind in KINDS:
        folder = MODULES / kind
        bp = behaviors[kind]
        rp = resources(kind, packs[RP], bp, ids[kind])
        for part, files in (("BP", bp), ("RP", rp)):
            files["manifest.json"] = (folder / part / "manifest.json").read_bytes()
            files["pack_icon.png"] = (folder / "pack_icon.png").read_bytes()
        results[kind] = {BP: dict(sorted(bp.items())), RP: dict(sorted(rp.items()))}
    return results


def compose(source, modules, expected):
    """Reunite independent assets with the full pack's base and single runtime.

    A projected main module, material table, translated name list or atlas cannot
    replace the complete index. Fail on divergent indexes or ambiguous edits to
    shared files, rather than picking whichever directory was read last.
    """
    combined = {BP: {}, RP: {}}
    for kind in KINDS:
        for side in (BP, RP):
            files = modules[kind][side]
            reference = expected[kind][side]
            if files.keys() != reference.keys():
                diff = sorted(files.keys() ^ reference.keys())
                raise ValueError(f"{kind} file list changed: {diff[:5]}. Update packs/ and rebuild all.")
            for name, data in files.items():
                if name in ("pack_icon.png", "manifest.json"):
                    continue
                # Generated indices and the standalone inventory geometry are
                # owned by the shared source. Everything else comes from the BP/RP.
                if reference[name] != source[side].get(name):
                    if data != reference[name]:
                        raise ValueError(f"{kind}/{name} is generated. Edit the shared source under packs/.")
                    continue
                if combined[side].setdefault(name, data) != data:
                    raise ValueError(f"Conflicting copies of {name} in standalone packs")
    # Preserve original order for deterministic and byte-identical round trips.
    return {side: {k: combined[side].get(k, v) for k, v in files.items()}
            for side, files in source.items()}
