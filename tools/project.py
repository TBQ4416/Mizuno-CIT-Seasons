"""Build a local Bedrock preview or verify the checked-in distribution, with Python 3.11+."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
ATRIUM = ROOT / "work/atrium"
RELEASE = ROOT / "outputs/水野四季馆"
TEMPLATE = RELEASE / "Mizuno_Seasons_1.0.7.mcworld"
ORIGINAL = ATRIUM / "inputs/original.mcpack"
DIST = ROOT / "dist"
PACKS = {
    "behavior_packs/mzc/": ROOT / "packs/BP",
    "resource_packs/mzc/": ROOT / "packs/RP",
    "behavior_packs/guide/": ATRIUM / "guide",
    "resource_packs/score/": ATRIUM / "score",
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
    require(hashlib.sha256(ORIGINAL.read_bytes()).hexdigest() ==
            "51a55ae79093624772b94d8897d206a277d3f2977c105d2aa73863c34ea005b2", ORIGINAL)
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


def load_packs(*, include_seasons=True):
    packs, headers = {}, {}
    for prefix, tree in PACKS.items():
        if not include_seasons and prefix not in ADDON.values():
            continue
        files = {}
        for f in sorted(tree.rglob("*")):
            if not f.is_file():
                continue
            name = f.relative_to(tree).as_posix()
            safe(name)
            require(not f.is_symlink() and f.resolve().is_relative_to(tree.resolve()), f)
            require(f.suffix.lower() in {".material", ".json", ".js", ".lang", ".png", ".ogg",
                                         ".tga", ".mcfunction", ".mcstructure"}, f)
            payload = f.read_bytes()
            if name.endswith((".json", ".material")):
                json.loads(payload.decode("utf-8-sig"))
            files[name] = payload
        require(len(files) == len(set(k.casefold() for k in files)), "Case collision")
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


def make_addon(packs, target):
    with ZipFile(target, "w") as archive:
        for part, prefix in ADDON.items():
            buf = io.BytesIO()
            with ZipFile(buf, "w") as p:
                for name, data in packs[prefix].items():
                    write(p, name, data)
            write(archive, part, buf.getvalue())


def make_world(packs, target):
    # Preserve the certified terrain and original art, replacing the four project-owned packs.
    with ZipFile(TEMPLATE) as old, ZipFile(target, "w") as archive:
        refs = {}
        for prefix, files in packs.items():
            new = json.loads(files["manifest.json"])["header"]
            prev = json.loads(old.read(prefix + "manifest.json"))["header"]
            require(new["uuid"] == prev["uuid"], "A new pack ID needs a full map build")
            refs[new["uuid"]] = new["version"]
        for n in sorted(old.namelist()):
            if n.startswith(tuple(packs)):
                continue
            data = old.read(n)
            if n in ("world_behavior_packs.json", "world_resource_packs.json"):
                stack = json.loads(data)
                for ref in stack:
                    if ref["pack_id"] in refs:
                        ref["version"] = refs[ref["pack_id"]]
                data = json.dumps(stack, separators=(",", ":")).encode()
            write(archive, n, data)
        for prefix, files in packs.items():
            for name, data in files.items():
                write(archive, prefix + name, data)


def check_tree(z, prefix, files):
    names = [k[len(prefix):] for k in z.namelist() if k.startswith(prefix) and not k.endswith("/")]
    require(len(names) == len(files) and set(names) == set(files), f"Different file set in {prefix}")
    for name, data in files.items():
        require(z.read(prefix + name) == data, f"Outdated file {prefix}{name}")


def verify(packs, addon, world):
    with ZipFile(addon) as z:
        require(sorted(z.namelist()) == sorted(ADDON), "Unexpected add-on structure")
        for part, prefix in ADDON.items():
            with ZipFile(io.BytesIO(z.read(part))) as inner:
                check_tree(inner, "", packs[prefix])
    print("Verified", addon.name)
    if not world:
        return
    with ZipFile(world) as z, ZipFile(ORIGINAL) as art:
        require(not z.testzip() and "db/CURRENT" in z.namelist(), world.name)
        for prefix, files in packs.items():
            check_tree(z, prefix, files)
        check_tree(z, "resource_packs/mizuno/", {n: art.read(n) for n in art.namelist() if not n.endswith("/")})
        for kind, names in (("behavior", ["guide", "mzc"]), ("resource", ["score", "mzc", "mizuno"])):
            refs = json.loads(z.read("world_" + kind + "_packs.json"))
            require(len(refs) == len(names), kind)
            for ref, n in zip(refs, names):
                h = json.loads(z.read(f"{kind}_packs/{n}/manifest.json"))["header"]
                require(ref == {"pack_id": h["uuid"], "version": h["version"]}, n)
    print("Verified", world.name, "and all five embedded packs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "addon", "world", "textures"])
    args = parser.parse_args()
    if args.command == "textures":
        return textures()
    packs = load_packs(include_seasons=args.command == "world")
    number = ".".join(map(str, json.loads(packs["behavior_packs/mzc/"]["manifest.json"])["header"]["version"]))
    filename = f"Mizuno_CIT_{number}.mcaddon"
    if args.command == "check":
        import gallery
        verify(packs, RELEASE / filename, None)
        name, files = gallery.contents(packs)
        return gallery.verify(RELEASE / name, files)
    DIST.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DIST) as d:
        addon = Path(d) / filename
        world = Path(d) / "Mizuno_Seasons_Dev.mcworld" if args.command == "world" else None
        make_addon(packs, addon)
        if world:
            make_world(packs, world)
        verify(packs, addon, world)
        for src in (addon, world):
            if src:
                os.replace(src, DIST / src.name)
                print(DIST / src.name)


if __name__ == "__main__":
    main()
