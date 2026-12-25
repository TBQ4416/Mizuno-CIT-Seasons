"""Build a self-contained catalogue for the exact Life and gallery in a release."""
import base64
import collections
import csv
import json
import re
import subprocess
from pathlib import Path

import cit_features
import gallery
from addons import owner
from project import ROOT, require

TEMPLATE = Path(__file__).with_name("catalog.html")
ARTWORK = gallery.BASE.with_name("Mizuno_Catalog.html")
MOUNTS = {"floor": "平放", "wall": "贴墙", "ceiling": "顶面"}


def artwork():
    # The old single-file viewer is a read-only asset library. Never evaluate
    # its scripts or inherit the old menu layout, commands or release numbers.
    line = next(s for s in ARTWORK.read_text("utf-8-sig").splitlines()
                if s.startswith("const {items,groups,features,places,frames,"))
    data = json.loads(line.split("=", 1)[1].rstrip(";"))
    old = {o["k"]: o for o in data.pop("items")}
    data.pop("features")
    return data, old


def models(bp):
    source = bp["scripts/model_materials.js"].decode("utf8")
    rows = json.loads(source.split("export const materialPairs =", 1)[1].split(";", 1)[0])
    result = {}
    for vanilla, primary, *count in rows:
        key = primary.removeprefix("mzc:")
        item = json.loads(bp[f"items/{key}.json"])["minecraft:item"]
        require(item["components"]["minecraft:block_placer"]["block"] == primary, primary)
        for n in range(count[0] if count else 1):
            variant = key + (f"_{n}" if n else "")
            require(variant not in result, variant)
            result[variant] = (key, vanilla)
    return result


def parse_catalog(contents):
    data = {}
    for line in contents[gallery.GUIDE + "scripts/catalog.js"].decode().splitlines():
        key, raw = line.removeprefix("export const ").split("=", 1)
        data[key] = json.loads(raw.removesuffix(";"))
    return data


def thumbnails(keys):
    if not keys:
        return {}
    result = subprocess.check_output(["node", str(TEMPLATE.with_name("catalog_icons.cjs")), *sorted(keys)],
                                     cwd=ROOT)
    icons = json.loads(result)
    require(icons.keys() == keys, "Missing supplementary catalogue icons")
    return icons


def material_tips(key, group):
    if key.startswith("ctm_"):
        if key == "ctm_grass_path":
            return ["可用铲子将草方块变成土径。相邻的土径会自动连纹。"]
        if key.endswith("double_slab"):
            return ["领取对应的双层台阶。单层台阶保留半格放置和叠放规则。"]
        return ["上下叠放同种石材，观察接缝和侧面纹理。"]
    if group == "walls":
        return ["与周围可连接的方块相接。转角、直线和独立墙柱的形状不同。"]
    return []


def build(tag, records, life, contents):
    bp, rp = life[gallery.BP], life[gallery.RP]
    data, old = artwork()
    room = parse_catalog(contents)
    main = contents[gallery.GUIDE + "scripts/main.js"].decode()
    page = int(re.search(r"\bPAGE\s*=\s*(\d+)", main)[1])
    columns = len(json.loads(re.search(r"\bCOLS\s*=\s*(\[[^\]]+\])", main)[1]))
    versions = {k: v["version"] for k, v in records.items()}
    require(room["VERSION"] == versions["Gallery"] == versions["Life"], "Gallery version mismatch")
    blocks = {Path(n).stem: json.loads(raw)["minecraft:block"]
              for n, raw in bp.items() if n.startswith("blocks/") and n.endswith(".json")}
    slots = {k: (g["id"], i) for g in room["G"] for i, k in enumerate(g["keys"])}
    require(slots.keys() == room["CAT"].keys() <= blocks.keys(), "Gallery catalogue mismatch")
    materials = models(bp)
    features = cit_features.build(require_numbers=False)
    with ARTWORK.with_suffix(".csv").open(encoding="utf-8-sig", newline="") as index:
        numbers = {r["方块 ID"].removeprefix("mzc:"): int(r["编号"]) for r in csv.DictReader(index)}
    cit = {i["id"][4:]: i for i in features["blocks"]}
    require(set(cit).isdisjoint(materials) and cit.keys() | materials.keys() == blocks.keys(),
            "Reconcile CIT and material definitions with Life")
    require(set(cit) <= slots.keys(), "New decorations need gallery positions")
    for k, row in cit.items():
        require(row["item_id"] == "mzc:" + room["TAKE"].get(k, k), k)
    for wand in ("rotator", "wall_rotator"):
        require(f"items/{wand}.json" in bp, wand)
    icons = thumbnails(blocks.keys() - old.keys())
    lang = {locale: dict(re.findall(r"^tile\.mzc:(\w+)\.name=(.+)$",
                                    rp[f"texts/{locale}.lang"].decode("utf-8-sig"), re.M))
            for locale in ("zh_CN", "en_US")}
    groups = {g["id"]: {"zh": g["title"]} for g in room["G"]}
    groups.update(walls={"zh": "墙体"}, terrain={"zh": "土径与石材"})
    families = collections.defaultdict(list)
    for key in sorted(blocks):
        primary = materials[key][0] if key in materials else room["TAKE"].get(key, key)
        families[primary].append(key)
    labels = {
        "cit": "CIT 装饰", "ctm": "CTM 连纹", "3d": "3D 模型", "outside": "馆外方块",
        "action": "可互动", "original": "原尺寸显示", "glass": "拼接花窗", "clay": "连纹陶瓦",
        "join": "自动连接", "material": "原版材料", "pass": "可穿过", "rotate": "可旋转",
        "mount": "按面放置", "variants": "随机模型",
    }
    labels.update({c["key"]: c["label"] for c in features["columns"]})
    items = []
    for key in [*slots, *sorted(blocks.keys() - slots.keys())]:
        block = blocks[key]
        require(block["description"]["identifier"] == "mzc:" + key, key)
        module = owner(block)
        legacy = old.get(key, {})
        meta = room["CAT"].get(key, {})
        pos = slots.get(key)
        group = pos[0] if pos else ("walls" if key.endswith("_wall") else "terrain")
        primary, vanilla = materials.get(key, (room["TAKE"].get(key, key), ""))
        family = families[primary]
        row = cit.get(key, {})
        flags = list(row.get("features", []))
        tips = []
        # The angled wall fern uses the existing wall projection, as in the checklist.
        if "mzc:" + key in features["full_models"] or (key == "fern_0_wall" and "projection" in flags):
            flags.append("original")
            tips.append("放下即可显示原尺寸。预留周围空间，操作或拆除时请点方块本体。")
        if any(f.startswith("has_") for f in flags):
            flags.append("action")
        if "surface" in flags:
            places = list(MOUNTS)
        elif not vanilla and key == primary:
            places = list(dict.fromkeys(room["CAT"][v]["mount"] for v in family))
        else:
            places = [meta.get("mount", "floor")]
        if "redirect" in flags or "surface" in flags or (key == primary and len(family) > 1 and not vanilla):
            flags.append("mount")
        if "wand" in flags or (vanilla and "mzc:turn" in block["description"].get("states", {})):
            flags.append("rotate")
        if "wrap_direct" in flags:
            tips.append("可直接套在已有树叶上，也能先放装饰再装入树叶。用剪刀或潜行空手取叶，生存模式挖掉组合会掉落两件。")
        else:
            hint = room["HINTS"].get(key) or row.get("hint")
            if hint:
                tips.append(hint)
        if "replaceable" in flags:
            tips.append("在这里放其他方块会直接覆盖这株植物。想回收时请先挖取。")
        if "animation" in flags:
            tips.append("空手点画播放动画，潜行点画收起。")
        if vanilla:
            flags.append("material")
            if group in ("glass", "clay", "rail", "walls", "terrain"):
                flags.append("join")
            if group in ("glass", "clay"):
                flags.append(group)
            if len(family) > 1:
                flags.append("variants")
                tips.append("多个外观共用同一种材料。放置时选取造型，领取指令不指定款式。")
            tips.extend(material_tips(key, group))
        if not pos:
            flags.append("outside")
        if not block["components"].get("minecraft:collision_box", True):
            flags.append("pass")
        if "wrap_direct" not in flags:
            tips.extend(t for t in legacy.get("tips", [])
                        if "拼装" not in t and "缩放" not in t and "横向占用多格" not in t)
        flags.append(module.lower())
        picture = icons.get(key) or legacy["img"]
        require(base64.b64decode(picture, validate=True).startswith(b"\x89PNG\r\n\x1a\n"), key)
        items.append(dict(k=key, zh=meta.get("zh") or lang["zh_CN"][key], en=meta.get("en") or lang["en_US"][key],
                          p=primary, module=module, vanilla=vanilla, img=picture, group=group, places=places,
                          number=numbers.get(key), slot=pos[1] if pos else None, rel=family,
                          tags=list(dict.fromkeys(flags)), tips=list(dict.fromkeys(tips)),
                          source=legacy.get("source", ""), angle=legacy.get("angle", []),
                          size=legacy.get("size", "单格放置")))
    used = {t for item in items for t in item["tags"]}
    require(used <= labels.keys(), used - labels.keys())
    for demo in ("dials", "linen", "treats", "tiles"):
        require(data[demo].keys() <= blocks.keys(), f"Retired item in {demo}")
    beta = [k for k, r in records.items() if any("beta" in v for v in r.get("scripts", {}).values())]
    data.update(items=items, groups=groups, places=MOUNTS,
                features={k: v for k, v in labels.items() if k in used and k not in MOUNTS},
                info=dict(versions=versions, tag=tag, page=page, columns=columns, beta=beta,
                          gallery=len(slots), models=len(materials),
                          materials=len({v for _, v in materials.values()}), aliases=len(room["TAKE"]),
                          creative=len(features["items"])))
    html = TEMPLATE.read_text("utf-8").replace("__RELEASE_TAG__", tag).replace("__LIFE_VERSION__", versions["Life"])
    require(html.count("__CATALOG_DATA__") == 1, "Missing catalogue template slot")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return html.replace("__CATALOG_DATA__", payload).encode()
