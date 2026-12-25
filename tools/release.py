"""Stage a versioned, closed list of release assets. Only 'draft' writes to GitHub."""
import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
from pathlib import PurePosixPath
from zipfile import ZipFile

import gallery
import visitor_catalog
import visitor_guide
from addons import BP, RP, MODULES
from material_packs import EDITIONS, version
from project import DIST, ROOT, RELEASE, require, safe, validate_pair

# Star Lantern Town is a separately released, immutable world. Never replace
# its embedded Life or Soft resources with today's standalone builds.
TOWN = "Mizuno_Snow_Town_1.0.0.mcworld"
TOWN_SHA = "c719a44ce11bdec2c1130d81abfdc85ba543dfa30c9cb1763417878130afba4f"
LABELS = {"CIT": "独立装饰 CIT", "CTM": "连接纹理 CTM", "3D": "立体模型 3D",
          "Mizuno": "水野材质包", "Soft": "水野柔光", "Life": "生活装饰整包",
          "Gallery": "暖木陈列馆", "Snow_Town": "星灯雪镇"}


def source_header(kind):
    root = ROOT / "packs" if kind == "Life" else MODULES / kind
    return json.loads((root / "RP/manifest.json").read_bytes())


def tag_for(life, requested=None):
    default = "v" + life
    tag = default if requested is None else requested
    require(re.fullmatch(re.escape(default) + r"(?:-r[1-9][0-9]*)?", tag),
            f"Expected {default} or a numbered reissue such as {default}-r2")
    return tag


def repo_bytes(relative):
    """Use the working copy or a tracked blob omitted by sparse checkout."""
    safe(relative)
    path = ROOT / relative
    require(PurePosixPath(relative).parts[0] in {"docs", "outputs"} and
            path.resolve().is_relative_to(ROOT) and not path.is_symlink(), relative)
    if path.is_file():
        return path.read_bytes()
    state = subprocess.check_output(
        ["git", "--literal-pathspecs", "ls-files", "-t", "--", relative], cwd=ROOT)
    require(state.startswith(b"S "), f"Missing release source: {relative}")
    return subprocess.check_output(["git", "show", "HEAD:" + relative], cwd=ROOT)


def companions(specs, records, files):
    """Only explicitly listed companion files can enter a release."""
    taken = {name.casefold() for name in (*files, "RELEASE.md", "versions.json", "SHA256SUMS.txt")}
    result = []
    for spec in specs:
        product, number = spec["product"], spec["version"]
        require(product in records and records[product]["version"] == number,
                f"Companion version mismatch: {spec['path']}")
        name = spec.get("filename", PurePosixPath(spec["path"]).name)
        require(re.fullmatch(r"[\w-][\w.-]*\.\w+", name) and name.casefold() not in taken,
                f"Invalid or duplicate attachment: {name}")
        taken.add(name.casefold())
        data = repo_bytes(spec["path"])
        digest = hashlib.sha256(data).hexdigest()
        require(data and digest == spec.get("sha256", digest), f"Check attachment: {name}")
        files[name] = data
        result.append(dict(title=spec["title"], product=product, version=number,
                           file=name, sha256=digest))
    return result


def town():
    raw = repo_bytes((RELEASE / TOWN).relative_to(ROOT).as_posix())
    require(hashlib.sha256(raw).hexdigest() == TOWN_SHA, "Unexpected Snow Town build")
    with ZipFile(io.BytesIO(raw)) as world:
        number = world.read("levelname.txt").decode().strip().split()[-1]
        require(TOWN == f"Mizuno_Snow_Town_{number}.mcworld", TOWN)
        embedded = {k: version(json.loads(world.read(n + "/manifest.json"))) for k, n in (
            ("Life", "resource_packs/mzc"), ("Soft", "resource_packs/mizuno"),
            ("Guide", "behavior_packs/guide"), ("Score", "resource_packs/score"))}
    return raw, number, embedded


def read_pair(archive, kind, seen):
    parts = {}
    with ZipFile(io.BytesIO(archive)) as outer:
        require(len(outer.namelist()) == 2, kind)
        for side, key in (("bp", BP), ("rp", RP)):
            raw = outer.read(f"mizuno_{kind.lower()}_{side}.mcpack")
            with ZipFile(io.BytesIO(raw)) as z:
                parts[key] = {n: z.read(n) for n in z.namelist()}
    require(validate_pair(kind, parts, seen) == version(source_header(kind)), kind)
    return parts


def collect(tag):
    files, records, seen = {}, {}, set()

    def add(kind, name, number, raw, **fields):
        files[name] = raw
        records[kind] = dict(name=LABELS[kind], version=number, file=name,
                             sha256=hashlib.sha256(raw).hexdigest(), **fields)

    for kind in ("CIT", "CTM", "3D", "Mizuno", "Soft", "Life"):
        manifest = source_header(kind)
        number = version(manifest)
        details = {}
        if kind in EDITIONS:
            name = f"{EDITIONS[kind]}_{number}.mcpack"
            raw = (DIST / name).read_bytes()
            with ZipFile(io.BytesIO(raw)) as z:
                require(json.loads(z.read("manifest.json")) == manifest and z.testzip() is None, name)
            if kind == "Soft":
                details["base"] = {"Mizuno": records["Mizuno"]["version"]}
        else:
            name = f"Mizuno_{kind}_{number}.mcaddon"
            raw = (DIST / name).read_bytes()
            pair = read_pair(raw, kind, seen)
            bp = json.loads(pair[BP]["manifest.json"])
            details["scripts"] = {d["module_name"]: d["version"] for d in bp["dependencies"]
                                  if "module_name" in d}
            if kind == "Life":
                details["integrates"] = {k: records[k]["version"] for k in ("CIT", "CTM", "3D", "Mizuno")}
                life = pair
        add(kind, name, number, raw, uuid=manifest["header"]["uuid"], **details)

    name, contents = gallery.contents(life)
    gallery.verify(DIST / name, contents)
    number = records["Life"]["version"]
    add("Gallery", name, number, (DIST / name).read_bytes(), embedded={"Life": number, "Guide": number})
    raw, town_version, embedded = town()
    add("Snow_Town", TOWN, town_version, raw, embedded=embedded)
    extras = []

    def document(title, filename, content, covers):
        require(filename.casefold() not in {n.casefold() for n in files}, f"Duplicate attachment: {filename}")
        files[filename] = content
        extras.append(dict(title=title, product="Life", version=number, file=filename,
                           covers={k: records[k]["version"] for k in covers},
                           sha256=hashlib.sha256(content).hexdigest()))

    document("水野装饰图鉴", f"Mizuno_Catalog_{number}.html", visitor_catalog.build(tag, records, life, contents),
             ("CIT", "CTM", "3D", "Life", "Gallery"))
    extras.extend(companions(json.loads((ROOT / "tools/release_assets.json").read_bytes()), records, files))
    document("入馆指南", f"Mizuno_Visitor_Guide_{number}.txt",
             visitor_guide.build(tag, records, gallery_files=contents, extras=extras), records)
    index = {"tag": tag, "products": records, "companions": extras}
    files["versions.json"] = (json.dumps(index, ensure_ascii=False, indent=2) + "\n").encode()
    files["SHA256SUMS.txt"] = "".join(f"{hashlib.sha256(raw).hexdigest()}  {name}\n"
                                      for name, raw in sorted(files.items())).encode()
    return files, notes(tag, records, extras)


def notes(tag, records, extras):
    v = {k: r["version"] for k, r in records.items()}
    town_versions = records["Snow_Town"]["embedded"]
    descriptions = {
        "CIT": "独立装饰、摆放与互动，可使用稳定版脚本接口",
        "CTM": "连纹、随模型变化的材质和部分原版随机纹理",
        "3D": "立体方块、草蕨和立体睡莲",
        "Mizuno": "基于基岩版 1.21.110 的完整水野材质，含 Java 版随机纹理",
        "Soft": f"包含水野材质包 {v['Mizuno']}，增加灵动视效 PBR、水面和灯光",
        "Life": "整合 " + "、".join(f"{k if k != 'Mizuno' else LABELS[k]} {n}"
                                for k, n in records["Life"]["integrates"].items()) + " 的共用内容，保留立体睡莲",
        "Gallery": f"内置生活装饰 {v['Life']} 和同版小馆导览，导入即可试摆",
        "Snow_Town": f"独立地图，保留生活装饰 {town_versions['Life']}、雪镇柔光 {town_versions['Soft']}、"
                     f"导览 {town_versions['Guide']} 和配乐 {town_versions['Score']}",
    }
    lines = [f"## 水野生活装饰 {tag}", "",
             "在自己的世界里可以单独使用生活装饰整包，也可以按需选择 CIT、CTM 和 3D。"
             "两种安装方式共享方块 ID，请勿混装。升级前请备份存档。", "",
             "单独换材质时，水野材质包和水野柔光任选其一。搭配独立模块时将模块放在材质包上方。"
             "整包已带基础材质，地图已带所需包。灵动视效需要设备支持。", "",
             "| 下载项 | 版本 | 内容与版本关系 | 文件 |", "| --- | --- | --- | --- |"]
    for key, entry in records.items():
        lines.append(f"| {entry['name']} | {v[key]} | {descriptions[key]} | `{entry['file']}` |")
    if extras:
        lines.extend(["", "### 配套资料", ""])
        for item in extras:
            label = records[item["product"]]["name"]
            lines.append(f"- {item['title']}（适用{label} {item['version']}）　`{item['file']}`")
    lines.extend(["", "附加包与地图面向基岩版 26.70 及以上。CTM、3D、生活装饰需开启 Beta API。"
                  "各包的脚本依赖见 `versions.json`，文件校验值见 `SHA256SUMS.txt`。",
                  "", "原画与材质来自 Mizuno’s 16 Craft。", ""])
    return "\n".join(lines).encode()


def stage(tag, check=False, sync_guides=False):
    files, body = collect(tag)
    dest = DIST / "release" / tag
    notes_path = dest / "RELEASE.md"
    assets = [dest / n for n in files]
    expected = {**files, notes_path.name: body}
    if not check:
        dest.mkdir(parents=True, exist_ok=True)
        require(not dest.is_symlink() and dest.resolve().parent == (DIST / "release").resolve(), dest)
        for name, raw in expected.items():
            path = dest / name
            require(not path.is_symlink(), path)
            path.write_bytes(raw)
    for name, raw in expected.items():
        require((dest / name).read_bytes() == raw, f"Stale staged file: {name}")
    if sync_guides:
        number = version(source_header("Life"))
        for name, target in ((f"Mizuno_Catalog_{number}.html", "Mizuno_Catalog.html"),
                             (f"Mizuno_Visitor_Guide_{number}.txt", "入馆指南.txt")):
            path = RELEASE / target
            require(not path.is_symlink(), path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(files[name])
            require(path.read_bytes() == files[name], f"Failed to sync {target}")
    print(f"Verified {len(assets)} assets and release notes in {dest}")
    return assets, notes_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["prepare", "check", "draft"])
    parser.add_argument("--tag")
    parser.add_argument("--sync-guides", action="store_true",
                        help="Also refresh the current player documents in outputs (prepare only)")
    args = parser.parse_args()
    if args.sync_guides and args.mode != "prepare":
        parser.error("--sync-guides requires prepare")
    if args.mode == "draft":
        if not args.tag:
            parser.error("Specify the release --tag explicitly to create a draft")
        require(subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT).strip() == b"main",
                "Drafts require main. Use prepare to preview instead.")
    tag = tag_for(version(source_header("Life")), args.tag)
    if args.mode == "draft":
        subprocess.run([sys.executable, "tools/project.py", "check", "--pack", "all"], cwd=ROOT, check=True)
        subprocess.run([sys.executable, "tools/test_addons.py"], cwd=ROOT, check=True)
    assets, body = stage(tag, check=args.mode != "prepare", sync_guides=args.sync_guides)
    if args.mode == "draft":
        import release_draft
        print(release_draft.create(tag, assets, body))


if __name__ == "__main__":
    main()
