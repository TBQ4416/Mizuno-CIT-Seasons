"""Build standalone Mizuno resources from the same vanilla textures used by Life."""
import hashlib
import json
from zipfile import ZipFile

from addons import FLIPS, MODULES, TERRAIN, encode, strings
from project import ORIGINAL, ORIGINAL_SHA, read_tree, require

EDITIONS = {"Mizuno": "Mizuno_Craft", "Soft": "Mizuno_Craft_Soft_VV"}


def version(manifest):
    return ".".join(map(str, manifest["header"]["version"]))


def metadata(kind, seen):
    files = read_tree(MODULES / kind / "RP")
    manifest = json.loads(files["manifest.json"])
    require(not manifest.get("dependencies") and
            [m["type"] for m in manifest["modules"]] == ["resources"], kind)
    require(manifest.get("capabilities", []) == (["pbr"] if kind == "Soft" else []), kind)
    for part in [manifest["header"], *manifest["modules"]]:
        require(part["version"] == manifest["header"]["version"], f"Stale module in {kind}")
        require(part["uuid"] not in seen, f"Duplicate UUID in {kind}")
        seen.add(part["uuid"])
    return manifest, files


def localize(data, manifest, files):
    # All 29 original language files contain only the pack title and author.
    # Use English for languages without a translation for this edition.
    for lang in json.loads(data["texts/languages.json"]):
        name = f"texts/{lang}.lang"
        raw = files.get(name, files["texts/en_US.lang"])
        lines = raw.decode("utf-8-sig").splitlines()
        require(lines[0].startswith("pack.name=") and lines[0].endswith(version(manifest))
                and lines[1].startswith("pack.description=") and "Mizuno" in lines[1], name)
        data[name] = raw


def ordinary(rp, manifest, files):
    # Keep the original UI, fonts, entity models, translations and icon. Use
    # Life's normalized JSON and updated colour images at those same paths.
    require(hashlib.sha256(ORIGINAL.read_bytes()).hexdigest() == ORIGINAL_SHA, ORIGINAL)
    with ZipFile(ORIGINAL) as archive:
        data = {}
        for name in archive.namelist():
            if name.endswith("/") or name == "textures/textures_list.json":
                continue
            if name.startswith("texts/") or name == "pack_icon.png":
                data[name] = archive.read(name)
            else:
                data[name] = rp[name]
    data["manifest.json"] = files["manifest.json"]
    localize(data, manifest, files)

    atlas = json.loads(rp[TERRAIN])
    source = atlas["texture_data"]
    art = {k: v for k, v in source.items() if not k.startswith("mzc_")}
    # The 3D model adds a third leaf with a separate flower. Restore both
    # flat lily textures at their original relative weights for RP-only use.
    leaves = source["mzc_pond_leaf"]["textures"]["variations"]
    require([v["weight"] for v in leaves] == [3, 4, 1], "Review 3D lily weights")
    art["waterlily"] = {"textures": {"variations": leaves[:2]}}
    atlas.update(resource_pack_name="Mizuno Craft", texture_data=art)
    data[TERRAIN] = encode(atlas)
    blocks = json.loads(rp["blocks.json"])
    data["blocks.json"] = encode({k: v for k, v in blocks.items()
                                  if not k.startswith("mzc:") and k != "waterlily"})
    # Some vanilla animations use the game's built-in atlas entries.
    anim = [e for e in json.loads(rp[FLIPS]) if not e["atlas_tile"].startswith("mzc_")]
    data[FLIPS] = encode(anim)
    pond = set(strings({k: v for k, v in source.items() if k.startswith("mzc_pond_")})) - set(strings(art))
    for name, raw in rp.items():
        if (name.startswith("textures/blocks/") and not name.startswith("textures/blocks/mzc/")
                and name.endswith((".png", ".tga")) and name[:-4] not in pond):
            data[name] = raw
    for path in strings([art, anim]):
        if path.startswith("textures/"):
            require(not path.startswith("textures/blocks/mzc/"), path)
            require(path + ".png" in data or path + ".tga" in data, f"Missing vanilla image: {path}")
    return data


def build(rp, selected, seen, export, check):
    manifest, files = metadata("Mizuno", seen)
    base = ordinary(rp, manifest, files)
    if selected in ("mizuno", "all"):
        export("Mizuno", base, version(manifest), check)
    if selected in ("soft", "all"):
        from soft_materials import enhance, verify
        soft_manifest, soft_files = metadata("Soft", seen)
        for lang in ("zh_CN", "en_US"):
            require(version(manifest) in soft_files[f"texts/{lang}.lang"].decode().splitlines()[1],
                    f"Check the Soft base version in {lang}")
        soft = enhance(base, soft_manifest)
        localize(soft, soft_manifest, soft_files)
        path = export("Soft", soft, version(soft_manifest), check)
        if check:
            with ZipFile(path) as z:
                count = verify(base, {n: z.read(n) for n in z.namelist()})
            print(f"Verified Soft VV: {count} complete PBR sets")
