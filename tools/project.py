"""Build the Bedrock add-on or verify it and the small gallery, with Python 3.11+."""
import argparse
import hashlib
import io
import json
import os
import stat
import subprocess
from pathlib import Path, PurePosixPath
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
ATRIUM = ROOT / "work/atrium"
RELEASE = ROOT / "outputs/水野四季馆"
ORIGINAL = ATRIUM / "inputs/original.mcpack"
ORIGINAL_SHA = "51a55ae79093624772b94d8897d206a277d3f2977c105d2aa73863c34ea005b2"
DIST = ROOT / "dist"
PACKS = {
    "behavior_packs/mzc/": ROOT / "packs/BP",
    "resource_packs/mzc/": ROOT / "packs/RP",
}
ADDON = {"mizuno_cit_bp.mcpack": "behavior_packs/mzc/", "mizuno_cit_rp.mcpack": "resource_packs/mzc/"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def safe(name):
    p = PurePosixPath(name)
    require(not p.is_absolute() and ".." not in p.parts and ":" not in name
            and "\\" not in name and p.as_posix() == name, f"Unsafe path {name}")


def textures():
    """Expand a pinned base pack locally for the guide checks and map renderer."""
    path = ATRIUM / "build/mizuno"
    if (path / "manifest.json").is_file():
        return
    require(hashlib.sha256(ORIGINAL.read_bytes()).hexdigest() == ORIGINAL_SHA, ORIGINAL)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as d, ZipFile(ORIGINAL) as z:
        stage = Path(d) / "base"
        for i in z.infolist():
            if i.is_dir():
                continue
            safe(i.filename)
            f = stage / i.filename
            f.parent.mkdir(parents=True, exist_ok=True)
            with f.open("xb") as out:
                out.write(z.read(i))
        require((stage / "manifest.json").is_file(), "Missing original manifest")
        stage.rename(path)
    print("Ready:", path)


def source_files(tree):
    """Reject symlinks and Windows junctions before descending into a directory."""
    def visit(folder):
        with os.scandir(folder) as scan:
            entries = sorted(scan, key=lambda e: e.name)
        for entry in entries:
            info = entry.stat(follow_symlinks=False)
            reparse = getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            require(not entry.is_symlink() and not reparse, entry.path)
            if stat.S_ISDIR(info.st_mode):
                yield from visit(entry.path)
            else:
                require(stat.S_ISREG(info.st_mode), entry.path)
                yield Path(entry.path)
    yield from visit(tree)


def read_tree(tree):
    files = {}
    for f in source_files(tree):
        name = f.relative_to(tree).as_posix()
        safe(name)
        require(f.suffix.lower() in {".material", ".json", ".js", ".lang", ".png", ".ogg",
                                     ".tga", ".mcfunction", ".mcstructure"}, f)
        payload = f.read_bytes()
        if name.endswith((".json", ".material")):
            json.loads(payload.decode("utf-8-sig"))
        files[name] = payload
    require(len(files) == len(set(k.casefold() for k in files)), "Case collision")
    return files


def load_packs(*, include_seasons=False):
    # gallery.py and deliver.py explicitly request the two add-on packs.
    require(not include_seasons, "Use noel_delivery.py for the Christmas world")
    # Sync only the BP being packaged. Historical packs predate the material map.
    bp = PACKS["behavior_packs/mzc/"]
    if (bp / "scripts/model_materials.js").is_file():
        subprocess.run(["node", str(ROOT / "tools/sync_recipes.mjs"), "--bp", str(bp)], check=True)
    packs, headers = {}, {}
    for prefix, tree in PACKS.items():
        files = read_tree(tree)
        packs[prefix] = files
        header = json.loads(files["manifest.json"])["header"]
        require(header["uuid"] not in headers, "Duplicate pack identifier")
        headers[header["uuid"]] = header["version"]
    for files in packs.values():
        for dep in json.loads(files["manifest.json"]).get("dependencies", []):
            if "uuid" in dep:
                require(headers.get(dep["uuid"]) == dep["version"], dep)
    return packs


def write(z, name, data):
    safe(name)
    i = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
    i.create_system = 3
    i.external_attr = 0o100644 << 16
    z.writestr(i, data, compress_type=ZIP_DEFLATED, compresslevel=6)


def make_addon(packs, target, *, parts=ADDON):
    with ZipFile(target, "w") as archive:
        for part, prefix in parts.items():
            buf = io.BytesIO()
            with ZipFile(buf, "w") as p:
                for name, data in packs[prefix].items():
                    write(p, name, data)
            write(archive, part, buf.getvalue())


def check_tree(z, files):
    names = [k for k in z.namelist() if not k.endswith("/")]
    require(len(names) == len(files) and set(names) == set(files), "Different add-on file set")
    for name, data in files.items():
        require(z.read(name) == data, f"Outdated file {name}")


def verify(packs, addon, world=None, *, parts=ADDON):
    require(world is None, "Use gallery.py or noel_delivery.py to verify a world")
    with ZipFile(addon) as z:
        require(sorted(z.namelist()) == sorted(parts), "Unexpected add-on structure")
        for part, prefix in parts.items():
            with ZipFile(io.BytesIO(z.read(part))) as inner:
                check_tree(inner, packs[prefix])
    print("Verified", addon.name)


def validate_pair(name, packs, seen):
    manifests = [json.loads(files["manifest.json"]) for files in packs.values()]
    version = manifests[0]["header"]["version"]
    for m, peer in zip(manifests, reversed(manifests)):
        for entry in [m["header"], *m["modules"]]:
            require(entry["version"] == version, f"Inconsistent version in {name}")
            require(entry["uuid"] not in seen, f"Duplicate UUID in {name}")
            seen.add(entry["uuid"])
        linked = [d for d in m["dependencies"] if "uuid" in d]
        require(linked == [{"uuid": peer["header"]["uuid"], "version": version}], linked)
    for files in packs.values():
        require(len(set(f.casefold() for f in files)) == len(files), f"Case collision in {name}")
        for filename in files:
            safe(filename)
    return ".".join(map(str, version))


def export_product(name, filename, trees, pack, validate, check):
    """Stage an archive and its editable tree together for either package format."""
    folder = DIST / "packs" / name
    if check:
        validate(DIST / filename)
        for side, files in trees.items():
            tree = folder / side
            require(read_tree(tree) == files, f"Outdated {tree}")
        return DIST / filename
    folder.parent.mkdir(parents=True, exist_ok=True)
    # Only replace generated directories after their archives pass verification.
    with tempfile.TemporaryDirectory(dir=DIST) as d:
        stage = Path(d) / name
        addon = Path(d) / filename
        pack(addon)
        validate(addon)
        for side, files in trees.items():
            for path, data in files.items():
                f = stage / side / path
                if not f.parent.is_dir():
                    f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(data)
        (stage / ".generated").write_text("Generated by tools/project.py\n", encoding="utf8")
        previous = Path(d) / "previous"
        if folder.exists():
            require((folder / ".generated").is_file() and folder.resolve().parent == (DIST / "packs").resolve(),
                    f"Unexpected output directory {folder}")
            folder.rename(previous)
        try:
            stage.rename(folder)
            os.replace(addon, DIST / filename)
        except OSError:
            if folder.exists():
                folder.rename(stage)
            if previous.exists():
                previous.rename(folder)
            raise
        print(DIST / filename, flush=True)
    return DIST / filename


def export_pair(name, packs, version, check):
    filename = f"Mizuno_{name}_{version}.mcaddon"
    parts = {f"mizuno_{name.lower()}_{side.lower()}.mcpack": key
             for side, key in zip(("BP", "RP"), PACKS)}
    trees = {side: packs[key] for side, key in zip(("BP", "RP"), PACKS)}
    return export_product(name, filename, trees,
                          lambda path: make_addon(packs, path, parts=parts),
                          lambda path: verify(packs, path, parts=parts), check)


def export_resource(name, files, version, check):
    from material_packs import EDITIONS

    def pack(path):
        with ZipFile(path, "w") as z:
            for key, data in sorted(files.items()):
                write(z, key, data)

    def validate(path):
        with ZipFile(path) as z:
            check_tree(z, files)
        print("Verified", path.name)

    return export_product(name, f"{EDITIONS[name]}_{version}.mcpack", {"RP": files},
                          pack, validate, check)


def build(packs, selected, check=False, source=None):
    from addons import RP, compose, standalone
    # Life retains the unified entry point, art base and original gallery UUIDs.
    # Never install three independent runtimes inside this pack.
    editions = {"Life": packs}
    if source or selected != "life":
        modules = standalone(packs)
        if source:
            disk = {name: {key: read_tree(source / name / side)
                           for side, key in zip(("BP", "RP"), PACKS)} for name in modules}
            editions["Life"] = compose(packs, disk, modules)
            modules = disk
        editions.update(modules)
    seen = set()
    versions = {name: validate_pair(name, pair, seen) for name, pair in editions.items()}
    for name, pair in editions.items():
        if selected in ("all", name.lower()):
            export_pair(name, pair, versions[name], check)
    if selected == "all":
        import material_packs
        material_packs.build(packs[RP], selected, seen, export_resource, check)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "addon", "textures", "combine"])
    parser.add_argument("--pack", type=str.lower, choices=["ctm", "3d", "cit", "mizuno", "soft", "life", "all"],
                        help="Build or verify add-ons and standalone resource packs under dist")
    parser.add_argument("--from-packs", type=Path, help="Directory with CTM, 3D and CIT pairs for combine")
    args = parser.parse_args()
    if args.from_packs and args.command != "combine":
        parser.error("--from-packs requires combine")
    if args.pack and args.command not in ("check", "addon"):
        parser.error("--pack requires check or addon")
    if args.command == "textures":
        return textures()
    if args.pack in ("mizuno", "soft"):
        import material_packs
        return material_packs.build(read_tree(ROOT / "packs/RP"), args.pack, set(),
                                    export_resource, args.command == "check")
    packs = load_packs()
    if args.command == "combine":
        return build(packs, "life", source=args.from_packs or DIST / "packs")
    number = ".".join(map(str, json.loads(packs["behavior_packs/mzc/"]["manifest.json"])["header"]["version"]))
    filename = f"Mizuno_CIT_{number}.mcaddon"
    if args.command == "check" and args.pack is None:
        import gallery
        verify(packs, RELEASE / filename)
        name, files = gallery.contents(packs)
        return gallery.verify(RELEASE / name, files)
    build(packs, args.pack or "life", check=args.command == "check")


if __name__ == "__main__":
    main()
