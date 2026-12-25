"""Render the Chinese player guide from a release's verified worlds and packages."""
import json


# Match the names players see on the gallery's compass. Catch renames before
# publishing directions that no longer work.
TOURS = (
    ("画里的小街", "点风车画，潜行点画停下。拿一朵花点抽屉上层或下层，空手点同层取回。\n"
                  "    抽屉可供其他玩家取物。便笺只给自己看，点一行打勾，潜行点便笺编辑。"),
    ("会动的画", "空手点画播放，潜行点画收起。双格画和三联画点任意一格都能动。"),
    ("口袋游园会", "点果桶开始捉迷藏。花栗鼠在哪边探头，就点它下方的桶身。潜行点桶退出。\n"
                  "    点狗碗叫小狗，再点看表演。点玻璃瓶吹泡泡，等泡泡闪金时再点一次。"),
    ("小小创作室", "点黑板打开画板，重复点格子换色。潜行点格子擦除，潜行点边框收起。\n"
                  "    潜行点尚未打开的同款画框，能找回上次画作。还可试试井字棋、盆景修剪和敲罐录音。"),
    ("雪夜集市", "点白树看雪景球，点雪人打雪仗。点冰桶开局，等冰块滑进金框再点。"),
    ("旅人工坊", "点工具箱估算铺地用料。点皮质背包记下路标，走几步再点一次测距，潜行点清除。"),
    ("炉边小厨", "点汤锅掀盖。点单柄锅抛起煎蛋，等绿色「接！」出现再点同一口锅。"),
    ("花溪邮局", "点花招蝶，点鱼桶看鱼跃出水面。走到后排拆信、读诗或点卷轴听小曲。"),
    ("茶香与星光", "点坩埚看星光。点电脑开始回声琴，按亮灯顺序点左、中、右，潜行点退出。"),
    ("玩偶合奏", "拿音符盒点玩偶，让它们依次跳起奏乐。按准星提示拿食物点玩偶，还能看到爱心。"),
    ("床架体验", "拿床点床架，再用指南针选「切换昼夜」，夜间空手点床试睡。潜行持剪刀点床可拆下。"),
    ("花窗与栅栏", "潜行用指南针取一块青色花窗，在展台外并排摆放，看看窗格怎样连起来。"),
)


def _gallery_facts(files, version):
    guide = "behavior_packs/guide/scripts/"
    bp = "behavior_packs/mzc/"
    catalog = {}
    for line in files[guide + "catalog.js"].decode("utf8").splitlines():
        if line.startswith("export const "):
            key, value = line.removeprefix("export const ").split("=", 1)
            catalog[key] = json.loads(value.removesuffix(";"))
    if catalog["VERSION"] != version:
        raise ValueError("Visitor guide and embedded gallery versions disagree")
    room = files[guide + "main.js"].decode("utf8")
    for title in [t for t, _ in TOURS] + ["插花", "壁挂试转", "互动体验", "按名称或 ID 搜索", "返回茶室"]:
        if title not in room:
            raise ValueError(f"Review the visitor guide for changed gallery menu: {title}")
    items = catalog["CAT"]
    surfaces = [items[k]["zh"] for k, hint in catalog["HINTS"].items() if "可平放、贴墙、贴顶" in hint]
    if not surfaces:
        raise ValueError("Review three-face placement hints in the visitor guide")
    materials = files[bp + "scripts/model_materials.js"].decode("utf8")
    pairs = json.loads(materials.split("export const materialPairs =", 1)[1].split(";", 1)[0])
    minimum = json.loads(files[bp + "manifest.json"])["header"]["min_engine_version"]
    return (
        f"小馆需要基岩版 {'.'.join(map(str, minimum))} 或更高版本。",
        f"小馆目录有 {len(items):,} 个展项。「壁挂试转」收录 {len(catalog['WALL']):,} 款，「插花」收录 {len(catalog['VASES']):,} 款。",
        "、".join(surfaces),
        f"{len(pairs):,} 种",
    )


def build(tag, records, *, gallery_files, extras):
    """Return the player guide in the repository's original UTF-8 BOM format."""
    gallery = records["Gallery"]
    town = records["Snow_Town"]
    small = gallery["embedded"]
    snow = town["embedded"]
    minimum, counts, surfaces, quantity = _gallery_facts(gallery_files, gallery["version"])

    def html(product, prefix):
        names = [item["file"] for item in extras if item["product"] == product
                 and item["file"].startswith(prefix) and item["file"].endswith(".html")]
        if len(names) != 1:
            raise ValueError(f"Expected a single {prefix} guide for {product}")
        return names[0]

    catalog = html("Life", "Mizuno_Catalog_")
    atlas = html("Snow_Town", "Mizuno_Snow_Town_Atlas_")
    tour = "\n".join(f"  〈{title}〉{tip}" for title, tip in TOURS)
    packages = []
    for key in ("Life", "CIT", "CTM", "3D", "Mizuno", "Soft"):
        item = records[key]
        deps = item.get("scripts", {})
        beta = "  ·  需开启 Beta API" if any("beta" in v for v in deps.values()) else ""
        packages.append(f"  {item['name']} {item['version']}{beta}\n    {item['file']}")
    package_list = "\n".join(packages)

    text = f"""水野生活装饰  ·  入馆指南  ·  {tag}

想试摆装饰、取样或玩小游戏，选暖木陈列馆。想逛街、看舞会或自由搭建，选星灯雪镇。
用 Minecraft 基岩版打开所选的 .mcworld，等导入完成后，从世界列表进入。两张地图都已带齐所需包。
导入新版会创建新世界。旧建筑和个人进度不会随之迁移，请先备份并保留原存档。

一　暖木陈列馆  {gallery['version']}
    {gallery['file']}
    内置生活装饰 {small['Life']} 和小馆导览 {small['Guide']}。{minimum}

第一次进馆
  1. 空手点正中的风车画试试。把准星移到展品上可读名称和玩法，提示淡出后移开再看。
  2. 拿指南针点方块打开目录，选「按名称或 ID 搜索」。输入「动画」找画，输入「小街」回到起点。
  3. 拿羽毛点方块翻到下一页，用纸返回上一页。想回休息区，用指南针选「返回茶室」。
  4. 潜行拿指南针点展品取样。背包要有空位，合并款会发放基础物品，换个面放置就能试出对应造型。

换页前先取回物品。展台上的插花、床铺、框中物品、盆景和棋局会重置。
若换页被拦住，按提示找到抽屉，空手点有物品的那一层取回。想长期保留的作品请放在展台外。

用指南针选一个展台
{tour}

二　摆放与互动  ·  暖木陈列馆及同版装饰包

{counts}
  · 朝向　多数装饰放下时按视角就近对齐，之后保持朝向。遮阳篷、柜门、壁架和挂画等按四向或墙面摆放。
  · 三面放置　{surfaces}可平放、贴墙或贴顶。
    拿同一件物品，依次点方块上表面、侧面和天花板底面，就能比较三种摆法。
  · 微调　装饰旋转杖调水平方向，壁挂旋转杖沿墙面转。每次 22.5°，潜行反转。
    三面放置款贴墙后，两把杖都能沿墙转。横向跨格的装饰请按所需方向重新放置。
  · 彩球与花叶　选「互动体验」，拿原版树叶点空装饰，或拿圣诞彩球、花叶直接点未含水的原版树叶。
    想放在树叶旁边时请潜行。用剪刀可单独取叶，生存模式下直接挖掉组合可拿回树叶和装饰。
  · 插花　拿一朵原版花点花器，换一朵再点即可替换，空手点花器取回。双盆要分别对准盆口。
    高陶瓶和木盆上方留一格空气。生存插花会消耗一朵，创造模式插入的花取下时不会额外掉落。

三　星灯雪镇  {town['version']}
    {town['file']}
    内置生活装饰 {snow['Life']}、雪镇柔光 {snow['Soft']}、漫游手册 {snow['Guide']} 和配乐 {snow['Score']}。

  · 认路　首次进镇选择电脑或手机。拿指南针点方块打开「星灯大地图」，点地名传送，用「＋ 放大」看街区。
    若地图空白，先退出界面，站直用指南针点头顶方块的底面打开文字导览。再点地面或墙面可回到图形地图。
  · 看画　选「搜索展品」，输入「白虎」后选「前往展品」。空手点画看追蝶，潜行点画收起。
    同一间风色画室里还可以找「林间小屋」，跟画中猫下井字棋。
  · 赏雪　「参观设置」里点「下雪」或「晴天」即可切换，天气由全体玩家共享。水晶球和舞台飘雪可单独开关。
  · 看舞会　从地图去「雪幕剧场」，点入口播放牌开演，潜行空手点播放牌提前谢幕。
    听不到舞曲时，检查游戏的唱片音量和指南针「音乐」里的个人音量。
  · 自由搭建　选「筑梦庭院」去草坪，选「东岭雪原」去雪地。潜行用指南针点方块可从建造场回到出发点。
    想保留原版材料，在「参观设置」第二页关闭「材料转换」。已建好的方块保持原样。

四　在自己的世界里安装

先备份世界。若旧存档用过已移除的方块或多格拼装款，请在旧版中先拆除并清理库存，再用副本试升级。
  · 想一次装齐，选生活装饰整包，已含基础材质。整包与 CIT、CTM、3D 共用方块 ID，请勿混装。
  · 想自由组合，可按需选 CIT（装饰互动）、CTM（连纹和材质变化）、3D（立体模型）。
    导入 .mcaddon 后，在世界设置启用对应行为包和资源包。标有 Beta API 的包需要在实验设置中开启该选项。
  · 只换材质，可在两款 .mcpack 中任选一款。水野柔光已含水野材质包 {records['Soft']['base']['Mizuno']} 的底图。
    设备支持时可在视频设置开启灵动视效。搭配独立模块时，请把模块的资源包放在所选材质包上方。

{package_list}

原版材料开关
  小馆与整包支持 {quantity}原版材料转换。此设置影响自己的普通材料和后续放置，已建好的方块保持原样。
  有命令权限时，输入下方第一条关闭转换，第二条恢复转换。随机纹理仍会显示。
    /tag @s add mzc_keep_vanilla
    /tag @s remove mzc_keep_vanilla

五　离线查阅

用浏览器打开下载的 HTML 文件。两份资料可以分开使用。
  · {catalog}
    按名称、ID、玩法或原图鉴编号搜索。输入 #630 可找到散页。按「馆外方块」查看未在小馆展出的造型。
    点击图片可查看获取指令与展位。复制指令需在允许作弊的世界中使用，馆内搜索指令仅限暖木陈列馆。
  · {atlas}
    查雪镇街区、展位和人物志，预览演出。雪镇使用独立版本，展位以这份导览为准。

各文件对应的版本见 versions.json，整套下载的校验值见 SHA256SUMS.txt。
原画与材质来自 Mizuno’s 16 Craft。
"""
    return text.encode("utf-8-sig")
