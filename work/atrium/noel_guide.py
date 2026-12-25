"""Assemble the snow town handbook from the live scene, without rewriting Seasons."""
import json
import re

import numpy as np

import scene
from baker import uid
from common import BP, CAT, D, RP, WORK, groups, js, read, save
from leafart import FORMS
from noel_migrate import TARGETS
from noel_score import playlist, score_manifest, TITLE
from vaseart import VASES

NOEL = WORK / "noel"
BASE = D / "guide"
ICONS = ("lantern", "seeds_wheat", "boat_spruce", "bread", "leather", "book_writable",
         "bed_pink", "snowball", "amethyst_shard", "brick")
GLOBE = ("水晶球观景台", "圣诞水晶球", "雪村礼拜堂", "雪村邮局", "姜饼小屋")
DIALS = [[-48, 83, -42, 1, 0], [-54, 83, -48, 0, 1],
         [-48, 83, -54, -1, 0], [-42, 83, -48, 0, -1]]


def hints():
    # Same overrides as the small gallery. Neither guide writes the common cache.
    data = read(WORK / "HINTS.json")
    for k in FORMS:
        data[k] = "装树叶 · 双杖可转 · 剪刀取叶 · 贴合面自动隐藏"
    for k in VASES:
        data[k] = ("两盆可分插 · " if k == "flower_pot_1" else "") + "插花 · 持花插入或换花 · 空手取回"
    assert data.keys() <= CAT.keys()
    return data


def _materials():
    # Follow Life's real item pairs. An alternate model (e.g. bookshelf_2)
    # uses the primary placer, and a double slab never grants a single slab.
    source = (BP / "scripts/model_materials.js").read_text("utf8")
    pairs = json.loads(re.search(r"export const materialPairs = (\[.*?\]);", source, re.S)[1])
    sources, primary = {}, {}
    for vanilla, model, *count in pairs:
        base = model.removeprefix("mzc:")
        for i in range(count[0] if count else 1):
            key = f"{base}_{i}" if i else base
            sources[key], primary[key] = vanilla, base
    return sources, primary


def _names(locale):
    text = (RP / "texts" / (locale + ".lang")).read_text("utf8")
    return dict(re.findall(r"^tile\.mzc:(\w+)\.name=(.+)$", text, re.M))


def _catalog():
    # Keep the 1.0.2 tour numbers and sight lines, including the six former
    # hidden aliases now occupied by distinct wall models.
    nav = read(NOEL / "nav.json")
    numbers = {n["k"]: n["i"] for n in nav}
    assert list(numbers.values()) == list(range(1, len(nav) + 1))
    assert list(numbers)[:len(CAT)] == list(CAT)
    assert TARGETS.keys() <= {"mzc:" + k for k in numbers}
    tips, merged = hints(), read(WORK / "TAKE.json")
    sources, primary = _materials()
    zh, en = _names("zh_CN"), _names("en_US")
    rows, notes, rooms, wide = [], [""], [], []
    extra = {}
    for n in nav:
        old = n["k"]
        key = TARGETS.get("mzc:" + old, old).removeprefix("mzc:")
        item, mount, tip = n["i"], "落地", tips.get(key, "")
        assert n["stand"][1] == 64
        if key.startswith("minecraft:"):
            # Only these coordinates are exhibits. Don't label every path,
            # grass block and plant in the town as a catalogue item.
            d = CAT[old]
            name, english, category = d["中文名称"], d["英文名称"], d["分类"]
            x, y, z = n["loc"]
            extra[f"{x}/{y}/{z}/{key}"] = item
            if old.startswith(("je_large_fern", "je_tall_")):
                extra[f"{x}/{y+1}/{z}/{key}"] = item
            note = "领取原版物品。随机纹理随放置位置变化，实际花色可能与展位不同。"
            if key == "minecraft:cake":
                name, english, tip = f"整蛋糕 · {item - numbers['je_cake'] + 1}", "Cake", "饥饿时可品尝"
                note += " 展馆内的蛋糕吃完后约 45 秒补齐。"
            elif key == "minecraft:grass_block":
                name = "草方块 · 雪人脚下" if old.endswith("_4") else "草方块 · 花房"
                english = "Grass Block"
            elif key == "minecraft:waterlily":
                mount = "水面"
            elif key in ("minecraft:kelp", "minecraft:seagrass"):
                mount = "水下"
                if old.startswith("je_tall_seagrass"):
                    note += " 在水下种海草，再用骨粉催高。"
        elif key != old:
            assert key in primary and primary[key] == key
            name, english, category = zh[key], en[key], "建筑与工艺"
            if key.endswith("_wall"):
                note = "与邻墙并排放置，试试转角、十字路口和在墙顶加盖方块。"
            elif key.endswith("_double_slab"):
                note = "领取整格高的双层台阶。可与同款上下叠放，观察连纹。"
            elif key == "ctm_grass_path":
                note = "把土径铺成小路，试试转弯和交叉处的连纹。"
            else:
                note = "同款方块上下相接时会自动连纹，适合砌墙和立柱。"
        else:
            d, model = CAT[key], scene.C[key]
            base = merged.get(key, key)
            assert d["主款 ID"] == "mzc:" + base
            item = numbers[primary.get(key, base)]
            name, english, category = d["中文名称"], d["英文名称"], d["分类"]
            mount, note = d["放置方式"], d["用法"]
            if model["shutters"] or model["count"] > 1 and model["direction"] not in ("up", "down"):
                wide.append(key)
            if "原尺寸版" in note:
                note = "按摆放位置选择旋转杖调整方向。" if model["mount"] == "wall" else "用装饰旋转杖调整朝向。"
            if key in primary and primary[key] in ("je_bookshelf", "je_fern", "je_grass"):
                note = "领取主款，在不同位置摆放可看到不同造型。"
        if note not in notes:
            notes.append(note)
        if n["room"] not in rooms:
            rooms.append(n["room"])
        rows.append([key, name, english, list(groups).index(category),
                     item, n["zone"], rooms.index(n["room"]), *n["loc"],
                     n["stand"][0], n["stand"][2], *n["aim"], notes.index(note),
                     tip, mount])
    models = [r[0] for r in rows if not r[0].startswith("minecraft:")]
    assert sorted(models) == sorted(path.stem for path in (BP / "blocks").rglob("*.json"))
    assert primary.keys() <= set(models)
    return dict(CATALOG=rows, EXTRA=extra, SOURCES=sources, NOTES=notes, ROOMS=rooms, WIDE=wide, CATEGORIES=list(groups))


def _xyz(x, y, z):
    return [x + .5, y + scene.Y, z + .5]


def _halls():
    names = [a[2] for a in scene.Z]
    gates, stops = {}, [[] for _ in names]
    for name, x, y, z, tx, ty, tz in scene.spots:
        dest = [name, _xyz(x, y, z), _xyz(tx, ty, tz)]
        if name in names:
            gates[name] = dest
            continue
        j = scene.zone(x, z)
        if name == '雪幕剧场':
            j = 2
        elif name in GLOBE:
            j = 8
        elif j != 9 and max(abs(x), abs(z)) > 128:
            j = 6
        if any(site[0] == name for site in stops[j]):
            dest[0] += " · 东"
        stops[j].append(dest)
    gates[names[0]] = [names[0], _xyz(0, 1, 20), _xyz(0, 10, 0)]
    assert set(GLOBE) | {"琉璃露台", "花窗仰望"} <= {site[0] for site in stops[8]}
    return [[a[2], a[4], a[7], ICONS[j], gates[a[2]], stops[j]] for j, a in enumerate(scene.Z)]


def _meals(rows):
    source = (BP / "scripts/living.js").read_text("utf8")
    foods = json.loads(re.search(r"const foods=(.*?);", source)[1])
    trays = [[*r[7:10], r[0], {"bite_counter": 0}, 7, False]
             for r in rows if r[0] == "minecraft:cake"]
    for i, x, y, z, _, _, cells in scene.placements:
        k = scene.dk(i)
        if k in foods and "mzc:" + k not in TARGETS and x < 240:
            trays.append([x, y + scene.Y, z, k, scene.pal[cells[0][3]][1], *foods[k][:2]])
    return trays


def _occupied():
    # The town occupies the western 448 × 448 cells. Preserve only original
    # occupied vertical runs. The creative field lies outside these columns.
    columns = []
    for strip in scene.V[:448]:
        active = np.pad(strip != 0, ((0, 0), (1, 1)))
        changes = np.diff(active, axis=1)
        columns.append("|".join("".join(chr(1024 + scene.Y - 2 + t) for t in np.flatnonzero(row))
                                for row in changes))
    return columns


def _globe():
    # Ignore the glass dome for snow but keep the village roofs, trees and lamps.
    # The 49 × 49 entries are absolute top block heights, indexed x then z.
    ceiling = []
    for x in range(-182, -133):
        for z in range(-24, 25):
            for y in range(69, -3, -1):
                if not scene.peek(x, y, z):
                    continue
                radius2 = (x + 158)**2 + z**2 + (y - 20)**2
                if radius2 >= 22**2 and scene.at(x, y, z) == "glass_cyan":
                    continue
                break
            ceiling.append(y + scene.Y)
    return ceiling


def _data():
    tracks = playlist()
    panels = [[x, y + scene.Y, z, k] for x, y, z, k in scene.portals]
    catalog = _catalog()
    return dict(**catalog, HALLS=_halls(), TRACKS=tracks, PANELS=panels, MEALS=_meals(catalog["CATALOG"]),
                COLUMNS=_occupied(), GLOBE_TOP=_globe(), DIALS=DIALS)


def _manifest():
    doc = read(BASE / "manifest.json")
    bp = read(BP / "manifest.json")
    score = score_manifest()["header"]
    doc["header"].update(name="星灯雪镇 · 漫游手册", description=TITLE,
                         uuid=uid("noel/guide"), version=[1, 4, 2],
                         min_engine_version=bp["header"]["min_engine_version"])
    for m in doc["modules"]:
        m.update(uuid=uid("noel/guide/" + m["type"]), version=doc["header"]["version"])
    doc["dependencies"] = [d for d in bp["dependencies"] if "module_name" in d]
    doc["dependencies"].append(dict(uuid=score["uuid"], version=score["version"]))
    return doc


def _read(name):
    return (BASE / "scripts" / (name + ".js")).read_text("utf8")


def _snowtown(name):
    return (D / ("noel_" + name + ".js")).read_text("utf8")


def _part(text, start, end=None):
    """Reuse named sections from the pinned guides. Fail the build if a boundary moves."""
    i = text.index(start)
    return text[i:text.index(end, i) if end else None]


def _visit():
    # Share the music, coda, occupied-spot fallback, return trips and meal service.
    # Stamps are earned manually here, so omit the old auto-stamp on entering.
    old = _read("visit")
    visit = (old[:old.index("export function district(")]
             + _part(old, "export function here(", " if(n<9&&!(marks(p)")
             + _part(old, " if(announce)title(", "function clearAt(")
             + _part(old, "export async function go(", "const guards=")
             + _part(old, "const waiting=")
             + "\n" + _snowtown("visit"))
    # The north theatre borrows the harbour's map entry but has no ambient
    # soundtrack. Treat its threshold as a change even on a walking visit.
    visit = (visit
             .replace(' const data=runtime(p), vol=volume(p), track=', ''' const stateForSong=runtime(p);
 if(inHall(p.location)){
  if(stateForSong.song!=="theatre")enterHall(p);
  stateForSong.song="theatre";
  if(!volume(p))leaveHall(p);
  return;
 }
 if(stateForSong.song==="theatre")leaveHall(p);
 const data=runtime(p), vol=volume(p), track=''')
             .replace('if(a.song!=="away"){p.stopMusic();',
                      'if(a.song!=="away"){if(a.song==="theatre")leaveHall(p);p.stopMusic();')
             .replace('function leaving(id){state.delete(id);}',
                      'function leaving(id){leaveHall({id});state.delete(id);}')
             .replace('export function title(p,n){', 'export function title(p,n){\n if(inHall(p.location))return;')
             .replace(' if(n===a.hall){a.tryHall=n;', ''' if(inHall(p.location)!==(a.song==="theatre")){enter(p,n,false);return;}
 if(n===a.hall){a.tryHall=n;'''))
    assert 'stateForSong' in visit and 'a.song==="theatre"' in visit
    assert visit.count('p.teleport(place(arrive),opt);') == 1
    assert visit.count('BlockPermutation.resolve("mzc:"+id,states)') == 1
    return (visit.replace("136.5,64,-128.5","168.5,64,-160.5").replace("136.5,67,-142.5","168.5,67,-174.5")
            .replace('BlockPermutation.resolve("mzc:"+id,states)', 'BlockPermutation.resolve(id.includes(":")?id:"mzc:"+id,states)')
            .replace('p.teleport(place(arrive),opt);', 'p.teleport(snowLanding(d,...arrive)??place(arrive),opt);')
            .replace("-84.5,64,53.5","-116.5,64,85.5").replace("-86.5,65.4,53.5","-118.5,65.4,85.5")
            .replace("<170","<224").replace("四季馆", "星灯雪镇").replace("九馆纪念星", "圣诞纪念星")
            .replace(':HALLS[n],song=', ':heading(p,n),song=')
            .replace('change=n!==a.hall;', 'change=n!==a.hall||n===9&&(p.location.z< -96)!==(arrive[2]< -96);')
            .replace('"§r在展馆潜行使用，前往筑梦庭院","§r在庭院潜行使用，返回参观处"',
                     '"§r点方块打开导览，可选筑梦庭院或东岭雪原","§r在镇上潜行使用，直达筑梦庭院","§r在两处建造区潜行使用，返回参观处"')
            .replace("在樱树下启程，在彩窗前驻足。", "九枚印章，九盏小灯。")
            .replace('prop(p,"headings",true)', 'prop(p,"headings",false)'))


def _menu():
    # Retain catalogue, delivery and search. Route their actions into the atlas sidebar.
    old = _read("menu")
    menu = (old[:old.index("const trial=")] + _part(old, "const kits=", "export async function main(")
            + _part(old, "function wing(", "export async function music(")
            + _part(old, "export function kit(", "async function settings(") + "\n" + _snowtown("menu"))
    assert menu.count('give(p,["mzc:"+item[0]])') == menu.count('   mzc:"+r[0]') == 1
    return (menu.replace("四季馆", "星灯雪镇")
            .replace("const icons=\"textures/items/\";", "")
            .replace('   mzc:"+r[0]', '   "+catalogId(r)')
            .replace('give(p,["mzc:"+item[0]])', 'give(p,[catalogId(item)])')
            .replace('r[0]+" "+r[1]', 'r[0]+" "+(SOURCES[r[0]]||"")+" "+r[1]')
            .replace("export function closePlayer(id){open.delete(id);}", "")
            .replace("async function choose(p,title,body,rows){",
                     "async function display(p,title,body,rows){\n ({title,body,rows}=formContent(p,title,body,rows));")
            .replace('for(const [s,icon]of rows)if(icon)f.button(s,icons+icon);else f.button(s);',
                     'for(const [s] of rows)f.button(s.split("\\n")[0]);')
            .replace('new ModalFormData().title("查找展品")','new ModalFormData().title(readers.has(p.id)?"查找展品":"星灯雪镇 · 查找展品")')
            .replace('prop(p,"headings",true)', 'prop(p,"headings",false)')
            .replace("NOTES[r[15]]||r[16]", '[r[16], NOTES[r[15]]].filter(Boolean).join("\\n\\n")'))


def _main():
    studio = 'if(action==="studio"){studio(p);return;}'
    old = (_read("main").replace("b.location.x-132","b.location.x-164")
           .replace(studio, studio + '\n  if(action==="snowfield"){snowfield(p);return;}')
           .replace(' const focus=identify(b),quick=', ' const cancelShow=p.isSneaking&&!e.itemStack;\n const reader=compass&&e.blockFace===Direction.Down;\n const focus=identify(b),quick=')
           .replace('  if(action==="kit")invoke(p,kit);','  setReader(p,reader);\n  if(action==="kit")invoke(p,kit);')
           .replace('  if(quick){', '  if(action==="theatre"){perform(p,cancelShow);return;}\n  if(quick){'))
    assert 'perform(p,cancelShow)' in old and 'const cancelShow=' in old and 'setReader(p,reader)' in old
    return (old[:old.index("const identify=")]
            + _part(old, "world.afterEvents.playerSpawn", " if(!compass&&!action)")
            + " if(!compass&&!action){pauseHints(e);return;}\n"
            + _part(old, " e.cancel=true;\n if(e.isFirstEvent===false||", "function caption(")
            + "\n" + _snowtown("main"))


def _quiet():
    # Same immediate and delayed feedback handling as the small gallery. No
    # page setup, test fixtures, time rules or room teleport scripts are copied.
    old = (D / "room.js").read_text("utf8")
    return ('import {system, world} from "@minecraft/server";\n'
            'import {CATALOG} from "./data.js";\n'
            'const ID="mzc:", HINTS=Object.fromEntries(CATALOG.map(r=>[r[0],r[16]]));\n'
            + _part(old, "const feedbackTag=", "world.afterEvents.playerSpawn")
            + _part(old, "const recentInteractions=", "world.beforeEvents.playerInteractWithBlock")
            + "export {feedbackTag, pauseHints, showingFeedback};\n")


def build_guide():
    """Run after preparing scene, noel/nav.json and noel/score in this process."""
    from noel_program import install
    folder = NOEL / "guide"
    save(NOEL / "score/manifest.json", score_manifest())
    install(folder)
    import noel_life
    noel_life.install(folder, NOEL / "score")
    data = _data()
    from noel_map import install_map
    install_map(data, folder, NOEL / "score")
    tower = _read("tower")
    tower = ('import {system, world} from "@minecraft/server";\n'
             'import {DIALS as pointers} from "./data.js";\n' + _part(tower, "const oneQuadrant="))
    snow = read(RP / "particles/winter_snow.json")["particle_effect"]
    assert snow["description"]["identifier"] == "mzc:winter_snow"
    save(folder / "manifest.json", _manifest())
    # Only the flat Christmas world loads this override. Keep natural
    # precipitation, but stop Bedrock placing layers on clear chunk loads.
    save(folder / "biomes/ice_plains.biome.json", (D / "ice_plains.biome.json").read_bytes())
    for name in ("pack_icon.png", "blocks/keyboard.json"):
        save(folder / name, (BASE / name).read_bytes())
    for name, content in (("main", _main()), ("menu", _menu()), ("tower", tower),
                          ("visit", _visit()), ("quiet", _quiet()), ("show", _snowtown("show"))):
        save(folder / "scripts" / (name + ".js"), content)
    save(folder / "scripts/data.js", "".join(f"export const {k}={js(v)};\n" for k, v in data.items()))
    save(NOEL / "handbook.json", data)
    print("Noel handbook", len(data["CATALOG"]), "exhibits", sum(bool(r[16]) for r in data["CATALOG"]),
          "hints", len(data["PANELS"]), "panels", len(data["MEALS"]), "meals")
    return folder
