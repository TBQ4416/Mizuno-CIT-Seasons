"""Build a CIT feature register from the creative catalogue, placement data and live handlers.

Run python -B tools/cit_features.py. Each key is stable across translations. A block
records only its own features. A creative item gets the union of its obtainable styles.
Extend a section with feature(key, label, explanation, source, matching_ids). An empty
or unknown selection, an unmapped variant or an unclassified interaction is an error.
"""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import re

if __package__:
    from .cit_replaceable import PLANTS
    from .cit_sounds import SOUNDS
    from .cit_tulip_ao import FLOWERS
else:
    from cit_replaceable import PLANTS
    from cit_sounds import SOUNDS
    from cit_tulip_ao import FLOWERS


ROOT = Path(__file__).resolve().parents[1]
BP = ROOT / "packs/BP"
SCRIPTS = BP / "scripts"
INDEX = ROOT / "work/atrium/build"
MOUNTS = {"floor": "地面", "wall": "壁挂", "ceiling": "吊挂"}


def read(path):
    return json.loads(path.read_bytes())


def literal(module, name):
    """Read JSON tables embedded in JS without executing pack scripts."""
    text = (SCRIPTS / (module + ".js")).read_text("utf-8-sig")
    match = re.search(r"\b" + name + r"\s*=\s*(?:new Set\(\s*)?", text)
    if not match:
        raise ValueError(f"Missing {module}.js table {name}")
    return json.JSONDecoder().raw_decode(text, match.end())[0]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def build(*, require_numbers=True):
    catalog = read(INDEX / "CAT.json")
    hints = read(INDEX / "HINTS.json")
    take = read(INDEX / "TAKE.json")
    path = "packs/BP/item_catalog/crafting_item_catalog.json"
    menu = read(ROOT / path)["minecraft:crafting_items_catalog"]
    items = [name.removeprefix("mzc:") for c in menu["categories"]
             for g in c["groups"] for name in g["items"]]
    labels = dict(re.findall(r"^mzc:itemGroup.name\.(\w+)=Mizuno · (.+)$",
                             (ROOT / "packs/RP/texts/zh_CN.lang").read_text("utf-8-sig"), re.M))
    selectable = set(items)
    require(len(items) == len(selectable) and not selectable.intersection(take), "Duplicate creative item")
    require(set(take.values()) <= selectable, "Variant points outside the creative catalogue")
    ids = selectable.union(take)
    families = {k: [k] for k in items}
    for variant, owner in take.items():
        families[owner].append(variant)
    all_blocks = {p.stem: read(p)["minecraft:block"] for p in (BP / "blocks").glob("*.json")}
    # Match the splitter's ownership boundary, including CIT glass and shelf blocks.
    blocks = {k: b for k, b in all_blocks.items() if not k.startswith("je_")
              and not {"mzc:ctm", "mzc:vertical"}.intersection(b["components"])}
    require(set(blocks) == ids, f"Review creative items and TAKE for {set(blocks) ^ ids}")
    by_component, by_state = defaultdict(set), defaultdict(set)
    for k, b in blocks.items():
        require(b["description"]["identifier"] == "mzc:" + k and k in catalog, k)
        for stage in [b, *b.get("permutations", [])]:
            for key in stage["components"]:
                by_component[key.removeprefix("mzc:")].add(k)
        for key in b["description"].get("states", {}):
            by_state[key.removeprefix("mzc:")].add(k)

    columns, matches = [], {}
    special = {}
    group = ""

    def feature(key, label, description, source, selection, *, summary=False):
        if isinstance(selection, str):
            selection = selection.split()
        selected = set(selection)
        require(key not in matches and selected, f"Empty or duplicate feature {key}")
        require(selected <= ids, f"Unknown CIT blocks for {key}: {selected - ids}")
        if "/" not in source:
            source = f"packs/BP/scripts/{source}.js"
        require((ROOT / source).exists(), source)
        columns.append(dict(key=key, group=group, label=label, description=description,
                            source=source, summary=summary))
        matches[key] = selected

    def section(name, key):
        nonlocal group
        group = name
        special[key] = name

    def basic(*args):
        feature(*args, summary=True)

    group = "取样与变体"
    mounts = literal("mount", "mounts")
    redirect = {dest for k, spec in mounts.items() for dest in spec.values() if dest != k}
    require({v: k for k, spec in mounts.items() for v in spec.values() if v != k}
            == {v: take[v] for v in redirect}, "Placement and gallery mappings disagree")
    basic("creative", "创意栏", "可从创意物品栏直接选择主款。", path, selectable)
    basic("sample", "小馆取样", "仅限暖木陈列馆，潜行持指南针点展品获得主款。", "work/atrium/room.js", ids)
    basic("merged", "合并取样", "关联款取样归入同一主款，含收束窗帘。", "work/atrium/build/TAKE.json", take)
    basic("redirect", "按面换款", "主款点击指定表面自动换成该壁挂或吊挂款。", "mount", redirect)

    group = "摆放与占格"
    for mode, label in MOUNTS.items():
        basic(mode, label, "图鉴指定为" + label + "款，表示原设计用途。", "work/atrium/build/CAT.json",
              {k for k in ids if catalog[k]["mount"] == mode})
    vertical = {k for k in ids if catalog[k]["count"] > 1 and catalog[k]["direction"] in ("up", "down")}
    fixed = set(literal("rotate", "fixed"))
    wide = {k for k in ids if catalog[k]["count"] > 1} - vertical
    require(wide == fixed, f"Check rotation lock for {wide ^ fixed}")
    basic("vertical", "竖向多格", "向上或向下延伸，分段沿同一竖轴摆放。", "rotate", vertical)
    basic("wide", "横向多格", "横向占用两格或三格，含双扇百叶窗。", "rotate", wide)
    basic("collision", "实体碰撞", "默认形态启用了方块碰撞箱，区别于准星选框。", "packs/BP/blocks",
          {k for k, b in blocks.items() if b["components"].get("minecraft:collision_box")})
    replaceable = {k for k, b in blocks.items() if "minecraft:replaceable" in b["components"]}
    require(replaceable == set(PLANTS), f"Review replaceable CIT plants: {replaceable ^ set(PLANTS)}")
    leaves = {k for k in ids if catalog[k]["group"] == "leaves"}
    require(replaceable == leaves, f"Review leaves group in the gallery catalogue: {replaceable ^ leaves}")
    basic("replaceable", "原地替换", "仅“藤蔓与庭院”分组的植物可被其他方块直接覆盖。", "tools/cit_replaceable.py", replaceable)
    # A surface pose keeps the original item, catalogue mount and block ID.
    # It does not add a redirected variant or a wall projection.
    surfaces = by_state["surface"]
    require(surfaces <= (matches["floor"] & selectable), "Check the original mount for surface decorations")
    for k in surfaces:
        states = blocks[k]["description"]["states"]
        require(states["mzc:surface"] == list(range(6)) and states["mzc:turn"] == list(range(4)),
                f"Review placement and wall angles for {k}")
        geometries = [p["components"]["minecraft:geometry"] for p in [blocks[k], *blocks[k]["permutations"]]
                      if "minecraft:geometry" in p["components"]]
        require(len(geometries) == 4 and all(isinstance(g, dict) and g.get("bone_visibility") for g in geometries),
                f"Check the four surface models and their bone visibility for {k}")
    basic("surface", "三面放置", "点上表面平放，点侧面贴墙，点底面贴顶。三种摆法共用一个方块 ID。", "surface", surfaces)

    group = "旋转与朝向"
    rotatable = by_state["turn"] - fixed
    walls = set(literal("wall_data", "views"))
    require(rotatable <= by_component["mount"] and (walls | surfaces) <= rotatable, "Incomplete facing component")
    require(not walls.intersection(surfaces), "Surface decorations must not reuse wall projections")
    cardinal = set(literal("heading", "cardinalPlacement")) | fixed
    require(rotatable | fixed == ids and cardinal <= ids, "Review CIT placement directions")
    basic("yaw", "放置16向", "自由摆放按视角每 22.5° 对齐，点墙时优先贴墙，放好后不追踪。", "heading", ids - cardinal)
    basic("cardinal", "放置四向", "放置时按四个主方向对齐，壁挂款贴墙。微调能力见两种旋转杖。", "heading", cardinal)
    basic("locked", "换向须重放", "横向占用多格，旋转杖无法调整方向，需重新放置。", "rotate", fixed)
    basic("wand", "水平旋转杖", "点一下顺转 22.5°，潜行点击反转。", "rotate", rotatable)
    basic("roll", "壁挂旋转杖", "沿墙面每次转 22.5°，潜行反转。三面放置款仅在贴墙时可用。", "rotate", walls | surfaces)
    basic("linked", "多格联转", "点击任一分段，同组分段一起水平转动。", "rotate", vertical & rotatable)

    group = "外观与光照"
    basic("light", "方块发光", "默认排列会产生方块光照，亮度见方块定义。", "packs/BP/blocks",
          {k for k, b in blocks.items() if b["components"].get("minecraft:light_emission")})
    basic("glazed", "玻璃外壳", "额外的玻璃外壳实体随瓶罐位置和方向同步。", "glass", by_component["glass"])
    basic("projection", "倾斜投影", "壁挂倾斜时改由投影实体显示，原方块保留交互。", "wall",
          {k for k, d in literal("wall_data", "views").items() if not d.get("native")})
    tulips = set()
    for k, b in blocks.items():
        if "_tulip_" not in k:
            continue
        materials = b["components"]["minecraft:material_instances"].values()
        flowers = [m for m in materials if m["texture"] in FLOWERS]
        require(flowers and all(m.get("ambient_occlusion") == 0 for m in flowers),
                f"Check flower shading for {k}")
        tulips.add(k)
    basic("flower_ao", "花朵关闭 AO", "郁金香的花叶关闭环境光遮蔽，花箱材质保留原有明暗。", "tools/cit_tulip_ao.py", tulips)

    c, s = by_component, by_state
    section("家居机关", "home")
    feature("seat", "落座", "点击空闲坐具坐下，潜行离座。", "decor",
            [v.removeprefix("mzc:") for v in literal("decor", "seats")])
    feature("bed", "装床与拆回", "装入原版床，潜行空手或持剪刀卸下床铺并还原床架。", "beds", {k for k in fixed if k.startswith("bed_")})
    feature("drape", "帘布开合", "点击升降帘布或将长帘向左右收束。", "decor", s["lift"] | s["drape"])
    feature("shutter", "窗扇开合", "在开启与关闭之间切换单扇百叶窗。", "decor", s["swing"])
    feature("pair", "双扇联放", "定位窗洞，在两侧一起安装百叶窗。", "shutters", c["shutters"])
    feature("awning", "遮阳篷收放", "空手展开或收起遮阳篷。", "home", c["home"] - {"painting_decor_10"})
    feature("switch", "开关照明", "点击点亮或熄灭灯具、蜡烛，双格灯串同步。", "living", literal("living", "lamps"))
    feature("globe", "地球仪自转", "点击后球体转动一周。", "decor", s["spin"])

    section("陈列与经营", "store")
    feature("drawer", "分层存放", "选中上层或下层存放整组物品，空手取回。", "drawer", c["drawer"])
    feature("frame", "物品展示", "放入和取回物品，支持潜行空手取快捷栏右侧物品。", "display", c["exhibit"])
    feature("pose", "展品调姿", "框中物品能调八档角度、六种尺寸或姿态。", "display", c["exhibit"])
    feature("sign", "安装告示牌", "安装普通原版告示牌后可编辑，潜行空手取下。", "display",
            [v.removeprefix("mzc:") for v in literal("display", "surrounds")])
    feature("business", "营业切换", "空手切换营业与打烊，潜行只读状态。", "shop", c["shop"] - {"egg_3", "painting_decor_91"})
    feature("note", "私人便笺", "编辑三行个人事项，点击标记或取消完成。", "home", "painting_decor_10")

    section("餐饮与厨房", "food")
    foods = literal("living", "foods")
    feature("eat", "分份品尝", "逐份食用，生存模式补充饥饿值。", "living", foods)
    feature("refill", "空盘补餐", "吃完保留餐具，可手持同款补满。", "living", {k for k, v in foods.items() if v[1]})
    feature("toast", "烘烤吐司", "吐司下沉、烘烤后弹出。", "living", s["toast"])
    feature("drink", "咖啡续杯", "分次喝咖啡，喝完再点续杯。", "little", "milk_bucket_4a milk_bucket_4b")
    feature("tea", "烧水与冲泡", "按款式烧水、斟茶、滴滤或搅汤。", "teatime", c["teatime"])
    feature("cook", "刀锅与调味", "按款式演示切菜、揭盖或撒调料。", "stove", c["stove"])
    feature("kitchen", "厨房小景", "开龙头、看水槽泡泡、蜜蜂采蜜或壶嘴香圈。", "kitchen",
            "barrel_2 cauldron_5 cauldron_6 honey_bottle_1 milk_bucket_7")
    feature("orchard", "果蔬与鸡蛋", "轻点播放食材特有的杂耍、粒子或声音。", "orchard", c["orchard"])
    feature("soda", "饮品表演", "呈现奶泡、苏打气泡、果味图案或饮品旋律。", "soda", c["soda"] - {"water_bottle_2"})

    section("园艺与水景", "plants")
    feature("insert", "插花换花", "手持花朵插入或替换，空手取回。", "vase", c["vase"])
    feature("two", "双槽插花", "两个盆口独立判断落点并保存花种。", "vase", "flower_pot_1")
    wraps = [v.removeprefix("mzc:") for v in literal("leaf_data", "forms")]
    feature("wrap", "树叶贴合", "装入原版树叶，贴合面自动隐藏，潜行空手或用剪刀取回。", "leaf", wraps)
    feature("wrap_direct", "直接套树叶", "手持装饰右击原版树叶，保留树种并阻止自然消失。潜行时单独放置。", "leaf", wraps)
    feature("wrap_drop", "破坏双掉落", "生存模式开启方块掉落时，徒手、剪刀或精准采集均掉落原树叶和装饰各一件。", "leaf", wraps)
    feature("grow", "盆景培育", "分左、中、右三处培育枝条，潜行修剪。", "topiary", c["topiary"])
    feature("garden", "花瓣与蝴蝶", "按款式播放落花引蝶或蝴蝶振翅。", "garden", c["garden"] - {"water_bucket_3"})
    feature("water", "洒水", "轻点让水从壶嘴洒出。", "garden", "water_bucket_3")
    feature("pond", "鱼跃与扬竿", "鱼桶展示鱼跃，钓竿扬起并响铃。", "pond", c["pond"])

    section("工坊与测量", "craft")
    feature("wood", "木工演示", "木锤连敲或锯木飞屑。", "handcraft", "crafting_table_0 crafting_table_0a crafting_table_1 crafting_table_1a")
    feature("blueprint", "铺地算料", "估算水平矩形填满所需方块数。", "handcraft", "crafting_table_5 crafting_table_5a chest_1")
    feature("perimeter", "边框算料", "在矩形两端选点计算外圈用料。", "keepsake", "chest_1")
    feature("circle", "圆形图纸", "显示圆环与实心圆用料，可调整直径。", "keepsake", "chest_2")
    feature("inventory", "背包清点", "查看剩余空位和装饰种类、件数及槽数。", "keepsake", "chest_2a")
    feature("counter", "个人计数", "点左减一、点右加一，潜行归零。", "keepsake", "chest_3")
    feature("palette", "配色推荐", "翻阅八组建筑配色和建议材料。", "keepsake", "chest_4")
    feature("construction", "砌筑与金工", "演示砌屋、建堡、金币泉或齿轮。", "handcraft", "brick_0 nether_brick_0 gold_ingot_0 iron_ingot_0")
    feature("mechanical", "打字与摇柄", "点击模拟打字或连续转动手柄。", "little", "milk_bucket_6 book_and_quill_3")

    section("时间与旅行", "travel")
    feature("clock", "走时与拨钟", "指针自动走时，可暂停。潜行空手前进五分钟，潜行持钟前进一小时。", "clock", c["clock"])
    feature("report", "查询时间", "显示主世界时刻。", "wayfinder", "book_12 milk_bucket_4 egg_3")
    feature("weather", "查看天气", "查看主世界天气，无法读取时显示昼夜。", "shop", "egg_3")
    feature("timer", "倒计时", "选择烹饪时长、开始计时或潜行取消。", "kitchen", "heavy_weighted_pressure_plate_0")
    feature("stopwatch", "秒表", "点击启停，潜行归零。", "wayfinder", "book_9")
    feature("direction", "北针与出生点", "查看当前朝向，或查询主世界出生点方位与距离。", "wayfinder", "cartography_table_0 cartography_table_0a")
    feature("measure", "定位测距", "记录脚下坐标，换地点再次点击测距。", "wayfinder", "leather_1")
    feature("coords", "区块与换算", "查询区块坐标或换算主世界与下界坐标。", "wayfinder", "book_7 book_8")
    feature("sky", "月相与星图", "查询距离满月的天数或轮换三幅星图。", "wayfinder", "book_11 book_13")
    feature("health", "查看生命值", "显示当前生命值。", "lantern", "totem_of_undying_0")

    section("绘画与阅读", "art")
    feature("animation", "动态画作", "点击播放整幅动画，潜行收起。", "canvas", c["canvas"])
    feature("screen", "短片放映", "播放落日缆车或月夜列车。", "lantern", "painting_decor_20 painting_decor_20a")
    feature("chalk", "粉笔画板", "格子绘画、换色、擦除，可恢复个人画作。", "chalk", "painting_0 painting_0b painting_0d")
    feature("mirror", "对称绘画", "支持左右镜像或四向对称。", "chalk", "painting_0b painting_0d")
    feature("brush", "挥笔作画", "挥笔绘制四叶草、樱花、红鱼或星夜。", "handcraft", "crafting_table_6 crafting_table_6a crafting_table_7 crafting_table_7a")
    feature("poem", "诗信阅读", "翻阅小诗、来信、明信片或海岛故事。", "post", "book_1 book_and_quill_2 book_1a paper_3")
    feature("story", "分支故事", "点左右选择故事走向，可从头重读。", "story", c["story"])
    feature("ending", "书签与结局", "按玩家和书本保存进度与结局收集。", "story", c["story"])
    feature("paper", "纸艺与邮局", "纸团、写信、纸飞机、纸鸟或纸花礼炮表演。", "voyage", "paper_0 paper_1 paper_2 paper_5 book_and_quill_1")

    section("声音与玩偶", "music")
    feature("bounce", "玩偶动作", "轻点播放专属动作与叫声，潜行空手静音。", "plush", c["rebound"])
    feature("treat", "喜好物连跳", "用对应喜好物触发爱心和二次弹跳。", "plush", c["rebound"])
    feature("chorus", "玩偶合奏", "手持音符盒点击，让附近玩偶依次奏响。", "plush", c["rebound"])
    feature("dog", "召唤小狗", "空手唤出小狗，再点表演，潜行收起。", "pup", c["pup"])
    feature("dish", "餐具演奏", "按餐具左中右区域演奏，可回放最近十二音。", "kitchen",
            {k for k in c["kitchen"] if k.startswith("bowl_")})
    feature("record", "录音回放", "录下三音区的音符与时距，保存后按玩家回放。", "beat", c["beat"])
    feature("melody", "曲目播放", "演奏礼盒、书本或松枝的固定旋律。", "workshop",
            "gold_block_0 gold_block_1 book_0 book_0a book_10 spruce_leaves_2 spruce_leaves_2a spruce_leaves_2b")

    section("游戏与挑战", "games")
    feature("grid", "井字棋", "与画中猫轮流落子。", "chalk", "painting_0a")
    feature("lights", "十字熄灯", "切换目标与相邻格的明暗，挑战六关。", "chalk", "painting_0c")
    feature("find", "桶中捉迷藏", "按动物露头位置点击相应区域，五轮一局。", "peek", c["peek"])
    feature("best", "个人最高分", "按玩家与桶的款式保存最佳成绩。", "peek", c["peek"])
    feature("bubble", "泡泡接力", "在泡泡金边出现时再次点击，挑战三轮。", "bubbles", c["bubbles"])
    feature("echo", "回声琴", "依次复现亮灯顺序，挑战音乐记忆。", "workshop", "book_and_quill_4")
    feature("gem", "追踪宝石", "观察换位后从三个位置找出蓝宝石。", "voyage", "chest_10")
    feature("catch", "接蛋与接冰", "根据提示把握时机再次点击。", "kitchen", "cauldron_2 water_bottle_2")
    feature("dice", "掷骰子", "投出单骰或双骰并查看结果。", "voyage", "book_2 book_2a")

    section("节庆与特效", "festive")
    feature("alchemy", "炼金星光", "点击播放月潮、烟花、萤火虫或彩星。", "alchemy", c["alchemy"])
    feature("wish", "抽签与礼物", "抽新年签或旅行签，或查看袜中礼物。", "winter", "bamboo_0 paper_4 painting_decor_90")
    feature("snow", "打雪仗", "雪人朝玩家抛出一发或两发雪球。", "winter", "snow_block_1 snow_block_1a")
    feature("winter", "冬夜小景", "彩灯、雪景、开礼物、糖果或姜饼主题表演。", "winter",
            c["winter"] - matches["melody"] - matches["snow"] - matches["wish"])
    feature("firework", "烟花连击", "连续点三次触发压轴花火。", "lantern", "gunpowder_0")
    feature("magic", "奇幻光影", "火鸟、萤火、蝙蝠、南瓜、星雨等图案或动作。", "lantern",
            (c["lantern"] - matches["health"] - matches["screen"] - matches["firework"]) |
            {"painting_decor_91", "enchanted_book_2", "enchanted_book_0"})
    feature("coast", "海滨与盾牌", "救生圈水花、鱼跃或盾面星火。", "wayfinder", "painting_decor_16 painting_decor_16a shield_0")
    feature("show", "天平与宝箱", "点击天平左右盘或打开宝箱展示宝藏。", "workshop", "light_weighted_pressure_plate_0 chest_0")

    group = "互动总览"
    for key, name in special.items():
        parts = [col["key"] for col in columns if col["group"] == name]
        basic("has_" + key, name, f"包含“{name}”下至少一项功能。", "tools/cit_features.py",
              set.union(*(matches[part] for part in parts)))
    interactive = set.union(*(matches["has_" + k] for k in special))
    expected = ((ids & hints.keys()) - {"honey_bottle_2"}) | c["vase"] | c["shutters"]
    require(interactive == expected, f"Review unclassified or unexpected interactions: {interactive ^ expected}")

    for k in c["vase"]:
        hints[k] = ("两个盆口分别操作 · " if k in matches["two"] else "") + "持花插入或换花 · 空手取回"
    for k in c["shutters"]:
        hints[k] = "窗洞两侧各留一格 · 双扇同时安装"
    for k in matches["wrap"]:
        hints[k] = "持装饰点树叶或持树叶点装饰 · 用剪刀或潜行空手取叶"
    for k, (portions, tray, _) in foods.items():
        hints[k] = f"可品尝 {portions} 份" + (" · 吃完用同款补餐" if tray else " · 吃完消失")
    for k in surfaces:
        hints[k] = "可平放、贴墙或贴顶。" + hints.get(k, "")

    with (ROOT / "outputs/1.2.5/Mizuno_Catalog.csv").open(encoding="utf-8-sig", newline="") as f:
        original = {v["方块 ID"].removeprefix("mzc:"): v for v in csv.DictReader(f)}
    sounds = read(ROOT / "packs/RP/blocks.json")

    def row(k, styles):
        meta = catalog[k]
        hint = "。".join(dict.fromkeys(hints[v] for v in styles if hints.get(v))).replace(" · ", "，")
        # The live viewer can list new IDs before the historical CSV has
        # assigned them a number. Checklist exports still require that index.
        original_row = original.get(k)
        if original_row is None:
            require(not require_numbers, f"Missing catalogue number for {k}")
            primary = "mzc:" + take.get(k, k)
            original_row = {"主款 ID": primary, "推荐获取指令": "/give @s " + primary, "编号": None}
        sound = sounds["mzc:" + k]["sound"]
        require(sound in SOUNDS and all(sounds["mzc:" + v]["sound"] == sound for v in styles),
                f"Check the material group and its variants for {k}")
        require(original_row["主款 ID"] == "mzc:" + take.get(k, k), f"Review original ID for {k}")
        return dict(id="mzc:" + k, name=meta["zh"], en=meta["en"], group=labels[meta["group"]],
                    group_key=meta["group"], features=[key for key, sel in matches.items() if sel.intersection(styles)],
                    hint=hint, number=int(original_row["编号"]) if original_row["编号"] is not None else None,
                    command=original_row["推荐获取指令"], sound=sound)

    item_rows, block_rows = [], []
    for k, styles in families.items():
        item_rows.append(dict(**row(k, styles), block_ids=["mzc:" + v for v in styles]))
        for v in styles:
            meta = catalog[v]
            block_rows.append(dict(**row(v, [v]), item_id="mzc:" + k, mount=MOUNTS[meta["mount"]],
                                   count=meta["count"], direction=meta["direction"]))
    return dict(columns=columns, items=item_rows, blocks=block_rows, sounds=SOUNDS,
                full_models=literal("full_data", "forms"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist/audit/cit_features.json")
    args = parser.parse_args()
    result = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print({key: len(rows) for key, rows in result.items()})
