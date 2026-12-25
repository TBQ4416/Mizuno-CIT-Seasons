"""Offline regression for the four packaged add-ons. Run after building all targets."""
import io
import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read_addon(dist, kind):
    # Old Life archives also used Mizuno_CIT_* and can have a higher version.
    manifest = dist / "packs" / kind / "BP/manifest.json"
    version = ".".join(map(str, json.loads(manifest.read_bytes())["header"]["version"]))
    path = dist / f"Mizuno_{kind}_{version}.mcaddon"
    check(path.is_file(), f"Build {kind} before running this test")
    packs = {}
    with ZipFile(path) as addon:
        for part in addon.namelist():
            with ZipFile(io.BytesIO(addon.read(part))) as pack:
                role = json.loads(pack.read("manifest.json"))["modules"][0]["type"]
                packs[role] = {p: pack.read(p) for p in pack.namelist() if not p.endswith("/")}
    return packs["data"], packs["resources"]


def fields(node):
    if isinstance(node, dict):
        for key, value in node.items():
            yield key, value
            yield from fields(value)
    elif isinstance(node, list):
        for item in node:
            yield from fields(item)


def definitions(files, prefix):
    for path, data in files.items():
        if path.startswith(prefix + "/") and path.endswith(".json"):
            yield json.loads(data)


def unique(values, label):
    values = list(values)
    check(len(values) == len(set(values)), f"Duplicate {label}")
    return set(values)


def check_hoe_attachables(kind, rp):
    tools = {"wooden": "wood", "stone": "stone", "copper": "copper", "iron": "iron",
             "golden": "gold", "diamond": "diamond", "netherite": "netherite"}
    from check_hoe_pose import (CONTROLLER, GEOMETRY, HELD, REMOVED_CONTROLLER, TILL,
                                check_attachment, check_motion)

    paths = {f"attachables/mzc/ctm/{name}_hoe.json" for name in tools}
    check(REMOVED_CONTROLLER not in rp, f"Obsolete hoe controller in {kind}")
    expected = paths | {GEOMETRY, HELD, TILL, CONTROLLER}
    if kind not in ("CTM", "Life"):
        check(expected.isdisjoint(rp), f"Hoe overrides leaked into {kind}")
        return
    check(expected <= rp.keys(), f"Missing hoe files in {kind}: {expected - rp.keys()}")
    check("entity/player.entity.json" not in rp, "Do not replace the whole player to animate hoes")
    model, = json.loads(rp[GEOMETRY])["minecraft:geometry"]
    check_motion(lambda file: json.loads(rp[file]))
    for mat, sprite in tools.items():
        doc = json.loads(rp[f"attachables/mzc/ctm/{mat}_hoe.json"])["minecraft:attachable"]["description"]
        check_attachment(doc)
        item = f"minecraft:{mat}_hoe"
        check(doc["identifier"] == item and doc["item"] == {item: "q.is_owner_identifier_any('minecraft:player')"},
              f"Incorrect hoe owner or item {mat}")
        check(doc["geometry"]["default"] == model["description"]["identifier"], f"Missing mesh {mat}")
        tex = f"textures/items/{sprite}_hoe"
        check(doc["textures"] == {"default": tex, "enchanted": "textures/misc/enchanted_item_glint"}
              and doc["materials"]["enchanted"] == "entity_alphatest_glint"
              and doc["render_controllers"] == ["controller.render.item_default"], f"Hoe glint {mat}")
        check((tex + ".png" in rp) == (kind == "Life"), f"Unexpected sprite ownership {mat}")


def check_bed_trim(bp, rp, terrain):
    entity = json.loads(rp["entity/bed_trim.entity.json"])["minecraft:client_entity"]["description"]
    name = "controller.render.mzc.bed_trim"
    rc = json.loads(rp["render_controllers/mzc_bed_trim.render_controllers.json"])["render_controllers"][name]
    check(entity["render_controllers"] == [name] and rc["materials"] == [{"*": "Material.default"}]
          and entity["materials"]["default"] == "entity_alphatest", "Bed frame must use its original material")
    check(rc.get("ignore_lighting") is True
          and not {"color", "overlay_color", "light_color_multiplier"}.intersection(rc),
          "Fitted bed frame should ignore lighting without tinting the wood")
    check(rc["textures"] == ["Array.bed_textures[q.property('mzc:form')]"], "Bed frame texture selector")
    textures = rc["arrays"]["textures"]["Array.bed_textures"]
    check(len(textures) == 6, "Missing bed frame variants")
    for index, ref in enumerate(textures):
        path = entity["textures"][ref.removeprefix("Texture.")]
        check([path] == terrain[f"mzc_cit_bed_{index}"]["textures"], f"Wrong bed frame texture {index}")
        block = json.loads(bp[f"blocks/bed_{index}.json"])["minecraft:block"]
        for components in [block["components"], *(p["components"] for p in block["permutations"])]:
            check(not components.get("minecraft:light_emission"), f"Bed frame {index} emits light")
            for face, material in components.get("minecraft:material_instances", {}).items():
                ao = material.get("ambient_occlusion")
                check(material["texture"] == f"mzc_cit_bed_{index}" and material["face_dimming"] is False
                      and type(ao) in (float, int) and ao == 0, f"Bed frame {index} shading on {face}")
        check({"*", "mat0"} <= block["components"]["minecraft:material_instances"].keys(),
              f"Missing bed frame materials {index}")


def check_cit_placement(kind, bp, blocks):
    included = kind in ("CIT", "Life")
    for script in ("mount", "heading", "view_cells", "leaf", "full_model", "glass", "wall", "surface"):
        check((f"scripts/{script}.js" in bp) == included, f"{kind} placement script {script}")
    if kind == "CIT":
        deps = json.loads(bp["manifest.json"])["dependencies"]
        check([d["version"] for d in deps if d.get("module_name") == "@minecraft/server"] == ["2.12.0"],
              "Standalone CIT requires stable Script API 2.12.0")

    rotatable = set()
    for block in blocks:
        desc, components = block["description"], block["components"]
        name = desc["identifier"]
        # 3D grasses also have mzc:turn. Only CIT uses the placement component.
        states = desc.get("states", {})
        traits = desc.get("traits", {})
        axis = traits.get("minecraft:multi_block", {}).get("direction")
        free = ("mzc:turn" in states and not name.startswith("mzc:je_")
                and axis in (None, "up", "down") and "mzc:shutters" not in components)
        # The horizontal lantern uses mount only to choose between wall and ceiling.
        mounted = free or name in {"mzc:lantern_0", "mzc:lantern_0_top"}
        check(("mzc:mount" in components) == mounted, f"Wrong placement component on {name}")
        if free:
            check(states["mzc:turn"][:4] == [0, 1, 2, 3] and
                  traits["minecraft:placement_direction"]["y_rotation_offset"] == 0, f"Wrong angles on {name}")
            rotatable.add(name)
    check(len(rotatable) == (942 if included else 0), f"{kind} has {len(rotatable)} rotatable CIT blocks")
    return rotatable


def check_cit_rules(kind, bp, blocks, catalog, rotatable):
    from addons import owner
    from cit_replaceable import COMPONENT, PLANTS
    from cit_tulip_ao import COLORS, FLOWERS, PLANTER

    def script_ids(module, key):
        # Read the shipped tables, independent of the current source BP.
        text = bp[f"scripts/{module}.js"].decode("utf-8-sig")
        match = re.search(rf"\b{key}\s*=\s*new Set\(\s*", text)
        check(match, f"Missing {kind} {module}.js table {key}")
        names = json.JSONDecoder().raw_decode(text, match.end())[0]
        return unique(("mzc:" + name for name in names), key)

    cit = {b["description"]["identifier"]: b for b in blocks if owner(b) == "CIT"}
    groups = {g["group_identifier"]["name"].split(".")[-1]: set(g["items"])
              for c in catalog["categories"] for g in c["groups"]}
    awnings = {k for k in groups["textile"] if re.fullmatch(r"mzc:\w+_carpet_0a?", k)}
    shrubs = {k for k in groups["leaves"] if re.fullmatch(r"mzc:(birch|oak)_leaves_2a?", k)}
    expected = groups["cabinet"] | groups["art"] | awnings | shrubs
    cardinal = script_ids("heading", "cardinalPlacement")
    fixed = script_ids("rotate", "fixed")
    check(len(expected) == 123 and cardinal == expected, f"{kind} cardinal placement: {cardinal ^ expected}")
    # Seven wide paintings belong to both sets. Other cardinal models retain wand rotation.
    check(rotatable == cit.keys() - fixed and len(fixed) == 18, f"{kind} rotation wand eligibility")
    check(len(rotatable - cardinal) == 826 and len(cardinal | fixed) == 134, f"{kind} placement angles")
    for name in fixed:
        block = cit[name]
        check(block["description"]["states"]["mzc:turn"] == [0] and
              all("mzc:turn" not in p["condition"] for p in block["permutations"]),
              f"{kind} unused rotation on locked assembly {name}")

    plants = {"mzc:" + k for k in PLANTS}
    check(len(plants) == 25 and plants == groups["leaves"] <= cit.keys(), f"{kind} leaves catalogue")
    for name, block in cit.items():
        base = block["components"]
        check((base.get(COMPONENT) == {} if name in plants else COMPONENT not in base),
              f"{kind} unexpected replaceability on {name}")
        check(all(COMPONENT not in p["components"] for p in block.get("permutations", [])),
              f"{kind} pose-dependent replaceability on {name}")

    boxes = {f"mzc:{c}_tulip_0{s}{wall}" for c in COLORS for s in ("", "a") for wall in ("", "_wall")}
    check(boxes == {k for k in cit if "_tulip_" in k}, f"{kind} tulip box variants")
    for name in boxes:
        block = cit[name]
        base = block["components"]
        check("minecraft:item_visual" not in base and
              all("minecraft:material_instances" not in p["components"] for p in block["permutations"]),
              f"{kind} separate tulip materials on {name}")
        mats = base["minecraft:material_instances"]
        textures = {m["texture"] for m in mats.values()}
        check(PLANTER <= textures <= PLANTER | FLOWERS and
              len(textures & FLOWERS) == (2 if name.removesuffix("_wall").endswith("a") else 1),
              f"{kind} unexpected tulip textures on {name}")
        for slot, material in mats.items():
            ao = material.get("ambient_occlusion")
            check(type(ao) is float and ao == (0.0 if material["texture"] in FLOWERS else 0.5),
                  f"{kind} wrong ambient occlusion on {name} {slot}")


def check_surfaces(kind, blocks, rp):
    from cit_surfaces import MOUNTS, NAMES, GEO, SEL, TURN, SURFACE
    targets = {b["description"]["identifier"][4:]: b for b in blocks
               if SURFACE in b["description"].get("states", {})}
    check(set(targets) == (set(MOUNTS) if kind in ("Life", "CIT") else set()), f"{kind} mounting scope")
    for key, block in targets.items():
        states = block["description"]["states"]
        base = block["components"]
        check(states[TURN] == list(range(4)) and states[SURFACE] == list(range(6)), key)
        check(base["minecraft:collision_box"] is False and
              "_surface_" not in base["minecraft:item_visual"]["geometry"], f"{key} item or collision")
        by_condition = {p["condition"]: p["components"] for p in block["permutations"]}
        for turn in range(4):
            turn_test = f"q.block_state('{TURN}') == {turn}"
            binding = (by_condition[turn_test] if turn else base)[GEO]
            stem = f"{key}_surface_{turn}"
            model, = json.loads(rp[f"models/blocks/mzc/{stem}.geo.json"])[GEO]
            check(binding["identifier"] == model["description"]["identifier"] == "geometry.mzc."+stem, stem)
            check({b["name"] for b in model["bones"] if b.get("cubes")} == set(NAMES), stem)
            for mode, label in enumerate(NAMES):
                test = f"q.block_state('{SURFACE}') == {mode}"
                check(binding["bone_visibility"][label] == test, f"{stem} visibility of {label}")
                if mode:
                    box = by_condition[test+" && "+turn_test][SEL]
                    axis, edge = (1, 16) if mode == 1 else (2, -8)
                    contact = box["origin"][axis]+(box["size"][axis] if mode == 1 else 0)
                    check(contact == edge and all(v > 0 for v in box["size"]), f"{stem} {label} support")


def audit(kind, bp, rp):
    check_hoe_attachables(kind, rp)
    blocks = [d["minecraft:block"] for d in definitions(bp, "blocks")]
    rotatable = check_cit_placement(kind, bp, blocks)
    check_surfaces(kind, blocks, rp)
    items = [d["minecraft:item"] for d in definitions(bp, "items")]
    ids = unique((b["description"]["identifier"] for b in blocks), "block")
    held = unique((i["description"]["identifier"] for i in items), "item")
    check({k for k in json.loads(rp["blocks.json"]) if k.startswith("mzc:")} == ids, "RP block list")
    for locale in ("en_US", "zh_CN"):
        labels = set(re.findall(r"^tile\.(mzc:\w+)\.name=", rp[f"texts/{locale}.lang"].decode("utf-8-sig"), re.M))
        check(ids == labels, f"{locale} block names: {ids ^ labels}")

    models = unique((g["description"]["identifier"] for d in definitions(rp, "models/blocks")
                     for g in d["minecraft:geometry"]), "geometry")
    terrain = json.loads(rp["textures/terrain_texture.json"])["texture_data"]
    icons = json.loads(rp.get("textures/item_texture.json", b"{}")).get("texture_data", {})
    for key, entry in (terrain | icons).items():
        for path in re.findall(r'"(textures/[^"]+)"', json.dumps(entry)):
            check(path + ".png" in rp or path + ".tga" in rp, f"{key} missing image {path}")
    for key, value in fields(blocks + items):
        if key in ("minecraft:geometry", "geometry"):
            name = value if isinstance(value, str) else value["identifier"]
            check(name in models or name == "minecraft:geometry.full_block", f"Missing geometry {name}")
        elif key == "texture":
            # The legacy full RP resolves some vanilla inventory icons from Bedrock.
            check(value in terrain or (kind == "Life" and not value.startswith("mzc_")), f"Missing tile {value}")
        elif key == "minecraft:loot":
            check(value in bp, f"Missing loot table {value}")
        elif key == "minecraft:block_placer":
            check(value["block"] in ids, f"Invalid placer {value}")
        elif key == "minecraft:icon":
            for icon in [value] if isinstance(value, str) else value["textures"].values():
                check(icon in icons, f"Missing item icon {icon}")

    recipes = []
    for doc in definitions(bp, "recipes"):
        rule, = (v for k, v in doc.items() if k.startswith("minecraft:recipe_"))
        recipes.append(rule["description"]["identifier"])
        for key, value in fields(rule):
            if key in ("item", "input", "output") and isinstance(value, str) and value.startswith("mzc:"):
                check(value in ids | held, f"Unknown ingredient or result {value}")
    sources, mapped = [], []
    for path, data in bp.items():
        if not path.endswith("/model_materials.js"):
            continue
        raw = re.split(r"\bmaterialPairs\s*=\s*", data.decode("utf-8-sig"), 1)[1]
        for source, target, *count in json.JSONDecoder().raw_decode(raw)[0]:
            sources.append(source)
            check(target in held, f"Missing inventory item {target}")
            mapped.extend(target if not i else f"{target}_{i}" for i in range((count or [1])[0]))

    expected = {"CTM": (42, 42, 75), "3D": (42, 33, 13), "CIT": (960, 0, 2), "Life": (1044, 75, 90)}
    actual = len(ids), len(sources), len(recipes)
    check(actual == expected[kind], f"{kind} blocks, materials, recipes: {actual}")
    if kind in ("CIT", "Life"):
        check_bed_trim(bp, rp, terrain)
        catalog = json.loads(bp["item_catalog/crafting_item_catalog.json"])["minecraft:crafting_items_catalog"]
        check_cit_rules(kind, bp, blocks, catalog, rotatable)
        decor = unique((i for c in catalog["categories"] for g in c["groups"] for i in g["items"]), "catalog entry")
        check(len(decor) == 881 and decor <= ids, "Creative inventory lost CIT decorations")
        check({"mzc:apple_0", "mzc:glass_bottle_0", "mzc:terracotta_0", "mzc:oak_fence_0"} <= decor,
              "A prefix-based filter removed CIT blocks")
        check({"mzc:rotator", "mzc:wall_rotator"} <= held, "Missing rotators")
        check({"scripts/glass.js", "scripts/rotate.js", "scripts/wall.js"} <= bp.keys()
              and {"materials/entity.material", "entity/glass_shell.entity.json",
                   "textures/particle/soda_market.png", "textures/particle/winter_fair.png"} <= rp.keys(),
              "Missing CIT glass, wall art or seasonal particles")
        flips = json.loads(rp["textures/flipbook_textures.json"])
        check(sum(f["atlas_tile"].startswith("mzc_") for f in flips) == 11, "Missing CIT animations")
    else:
        check("item_catalog/crafting_item_catalog.json" not in bp, "Unexpected creative catalog")
    if kind != "Life":
        check(not any(p.startswith(("ui/", "textures/ui/", "font/", "models/mobs.json")) for p in rp),
              "Global base assets leaked into a standalone RP")
    if kind == "CIT":
        check(all(k.startswith("mzc_") for k in terrain), "Vanilla terrain overrides in CIT")
    check(("scripts/plant_growth.js" in bp) == (kind in ("3D", "Life")), "Plant handler ownership")
    if kind in ("3D", "Life"):
        check(b'from "./plant_growth.js"' in bp["scripts/placement.js"], "Plant handler is unreachable")
        for name in ("short_grass", "fern"):
            feature = json.loads(bp[f"features/mix_{name}.json"])["minecraft:single_block_feature"]
            check(feature["may_replace"] == [f"minecraft:{name}"], "Growth must preserve species")
            check(feature["description"]["identifier"] == f"mzc:mix_{name}", "Plant feature ID")
        block_map = json.loads(rp["blocks.json"])
        for source in sources:
            name = source.removeprefix("minecraft:")
            if name.endswith(("_fence", "fence_gate")) or name in ("bookshelf", "crafting_table"):
                check(name in block_map, f"Missing vanilla appearance for {name}")
                texture = block_map[name]["textures"]
                for key in texture.values() if isinstance(texture, dict) else [texture]:
                    check(key in terrain, f"Missing appearance {key} for {name}")
    placed = {key for key in ids if key.startswith("mzc:ctm_")}
    stroke = "animations/mzc_ctm_till.animation.json"
    check((stroke in rp) == (kind in ("CTM", "Life")), "Hoe animation ownership")
    if kind in ("CTM", "Life"):
        check(len(placed) == 12 and placed <= held, "Missing terrain inventory conversion")
        for item in placed:
            check("minecraft:" + item.removeprefix("mzc:ctm_") in sources, "Missing original " + item)
        check(not any(s.endswith("_slab") and not s.endswith("_double_slab") for s in sources),
              "Single slabs must still merge through vanilla placement")
        anim = json.loads(rp[stroke])["animations"]["animation.mzc.ctm.till"]
        check(not anim["loop"] and "rightarm" in anim["bones"], "Missing hoe stroke")
        check("variable.attack_time" in anim["blend_weight"] and anim["animation_length"] == .3,
              "Scripted till must yield to an active native swing")
        placement = bp["scripts/terrain_placement.js"]
        check(placement.count(b'playAnimation("animation.mzc.ctm.till"') == 1, "Expected a single till trigger")
        check(all(part in placement for part in (b'controller:"controller.animation.mzc.ctm.till"',
              b"q.any_animation_finished", b"v.attack_time", b"q.is_item_name_any", b"${hoe.typeId}")),
              "A finished, interrupted or unequipped hoe stroke must stop")
        check({"scripts/terrain_placement.js", "scripts/vertical.js", "feature_rules/ctm_path_pass.json",
               "features/ctm_path_column.json", "features/ctm_path.json"} <= bp.keys(), "Missing terrain handlers")
        rule = json.loads(bp["features/ctm_path.json"])["minecraft:single_block_feature"]
        check(rule["may_replace"] == ["minecraft:grass_path"] and rule["places_block"] == "mzc:ctm_grass_path",
              "Only grass_path may be replaced")
        for i in range(47):
            check(terrain[f"mzc_ctm_quartz_{i}"]["textures"] == [f"textures/blocks/mzc/ctm/quartz_{i}"],
                  "Quartz tile ordering")
        images = list(range(47)) + [i+j for i in (0, 2, 14, 24, 25, 27, 38) for j in (50, 100)]
        for slot, image in enumerate(images):
            check(terrain[f"mzc_ctm_path_{slot}"]["textures"] == [f"textures/blocks/mzc/ctm/path_{image}"],
                  "Path variants")
        check("scripts/ctm.js" in bp and "block_culling/mzc_ctm_glass.json" in rp, "Missing CTM seams")
        check({"oak_planks", "coarse_dirt", "gravel", "stone_bricks", "cobblestone_mossy"} <= terrain.keys(),
              "Missing CTM terrain variants")
    if kind in ("3D", "Life"):
        check({"scripts/rail.js", "scripts/placement.js", "feature_rules/mix_plant_pass.json"} <= bp.keys()
              and "waterlily" in json.loads(rp["blocks.json"]),
              "Missing native vegetation")
    replacements = unique(mapped, "replacement")
    check(replacements <= ids and (kind not in ("3D", "CTM") or ids == replacements), "Replacement registry")
    return dict(blocks=ids, items=held, materials=unique(sources, "material"), models=models,
                terrain=set(terrain), icons=set(icons), recipes=unique(recipes, "recipe"))


def check_composition(pairs):
    from addons import BP, RP, compose, standalone

    life = pairs["Life"]
    expected = standalone(life)
    modules = {k: pairs[k] for k in expected}
    check(modules == expected, "The three archived pairs differ from the shared source")
    check(compose(life, modules, expected) == life, "Lossy round trip")
    # A local art change should reach Life, but ambiguous script edits must fail.
    ctm = modules["CTM"]
    tile = "textures/blocks/mzc/ctm/blue_3.png"
    ctm[RP][tile] = ctm[RP]["textures/blocks/mzc/ctm/red_3.png"]
    check(compose(life, modules, expected)[RP][tile] == ctm[RP][tile], "CTM edit lost")
    ctm[BP]["scripts/rail_inventory.js"] += b"\n"
    try:
        compose(life, modules, expected)
    except ValueError as error:
        check("rail_inventory.js" in str(error), str(error))
    else:
        raise ValueError("Conflicting inventory scripts accepted")


def check_materials(dist, pairs):
    from addons import RP, TERRAIN, FLIPS
    from material_packs import EDITIONS, version

    def variants(entries):
        paths = set()
        for entry in entries.values():
            value = entry["textures"]
            for layer in value if isinstance(value, list) else [value]:
                if isinstance(layer, dict):
                    paths.update(v["path"] for v in layer.get("variations", []))
        return paths

    def atlas(kind):
        return json.loads(pairs[kind][RP][TERRAIN])["texture_data"]

    life = atlas("Life")
    for kind, prefix in EDITIONS.items():
        meta = json.loads((dist / "packs" / kind / "RP/manifest.json").read_bytes())
        path = dist / f"{prefix}_{version(meta)}.mcpack"
        with ZipFile(path) as z:
            files = set(z.namelist())
            check("scripts/main.js" not in files and not any("/mzc/" in p for p in files), kind)
            check(json.loads(z.read("manifest.json")) == meta and not meta.get("dependencies"), kind)
            a = json.loads(z.read(TERRAIN))["texture_data"]
            check(set(a) == {k for k in life if not k.startswith("mzc_")}, "Vanilla terrain keys")
            check(all(a[k] == life[k] for k in a if k != "waterlily"), "Life overrides")
            for pack in ("CTM", "3D", "CIT"):
                other = atlas(pack)
                check(all(a[k] == other[k] for k in a.keys() & other.keys() - {"waterlily"}),
                      f"Shared terrain mismatch with {pack}")
            lily = a["waterlily"]["textures"]["variations"]
            check([v["weight"] for v in lily] == [3, 4] and
                  lily == atlas("3D")["mzc_pond_leaf"]["textures"]["variations"][:2], "Flat lilies")
            blocks = json.loads(z.read("blocks.json"))
            check("waterlily" not in blocks and "sculk" in blocks and
                  not any(k.startswith("mzc:") for k in blocks), "Model-only blocks leaked")
            animations = json.loads(z.read(FLIPS))
            check(len(animations) == 44 and sum(e["atlas_tile"] == "sculk" for e in animations) == 2,
                  "Keep the 42 source animations and both sculk variants")
            paths = variants(a)
            check(len(paths) == 246 and paths <= variants(life), "Standalone random surface coverage")
            for stem in paths:
                check(any(stem + ext in files for ext in (".tga", ".png")), stem)
                check((stem + ".texture_set.json" in files) == (kind == "Soft"), "PBR " + stem)
            print(f"{kind}: {len(a)} terrain keys, {len(paths)} random paths, {len(animations)} animations")


def main(dist):
    from addons import BP, RP

    pairs = {}
    combined = {}
    for kind in ("CTM", "3D", "CIT", "Life"):
        bp, rp = read_addon(dist, kind)
        pairs[kind] = {BP: bp, RP: rp}
        stats = audit(kind, bp, rp)
        for category, names in stats.items():
            known = combined.setdefault(category, set())
            if kind != "Life":
                check(not known & names, f"{kind} conflicts in {category}: {known & names}")
                known.update(names)
            elif category in ("blocks", "items", "materials", "recipes"):
                check(known == names, f"Life mismatch in {category}: {known ^ names}")
        print(f"{kind}: {len(stats['blocks'])} blocks, {len(stats['materials'])} materials, "
              f"{len(stats['recipes'])} recipes")
    check_composition(pairs)
    check_materials(dist, pairs)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "dist")
