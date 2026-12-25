# 五个独立包与生活装饰整包

只换材质可以单独启用水野材质包或水野柔光。需要装饰和自定义方块时，按需组合 CIT、CTM、3D，资源包列表将这些模块放在所选材质包上方，保留立体睡莲等专用模型。

希望一次安装全部方块和普通材质时，单独选择生活装饰整包。**整包和 CIT、CTM、3D 复用了同一批方块 ID，请勿混装。** 切换组合前先备份世界，并在旧组合下取回将要停用的方块和物品。包不会自动迁移旧存档。

| CTM | 3D | CIT |
| --- | --- | --- |
| ![蓝色花窗](../packs/modules/CTM/pack_icon.png) | ![立体书架](../packs/modules/3D/pack_icon.png) | ![经典苹果](../packs/modules/CIT/pack_icon.png) |

| 构建目标 | 版本 | 内容 | 脚本依赖 |
| --- | --- | --- | --- |
| `ctm` | 1.4.0 | 13 色玻璃、17 种陶瓦、土径、5 种石材、6 种双层台阶，共 42 个方块和 75 条兼容配方，另有 11 组随机贴图 | 2.13.0-beta |
| `3d` | 1.2.1 | 11 种栅栏、10 种门、8 种墙、工作台、书架、矮草和蕨，共 42 个模型方块。另有资源包睡莲和 13 条兼容配方 | 2.13.0-beta |
| `cit` | 1.4.0 | 创意栏 881 件装饰，连同摆放方向和组合部件共 960 个方块 ID，支持三面放置、直接套树叶、双杖微调、31 组材质声音和原尺寸显示 | 2.12.0 和 UI 2.0.0，免实验 |
| `mizuno` | 1.3.0 | 完整水野材质，含 246 条随机贴图路径、44 条动画 | 无 |
| `soft` | 1.3.0 | 基于水野材质包 1.3.0 生成的柔光版，含 3,059 套 PBR | 无 |
| `life` | 2.9.0 | CIT、CTM、3D 与水野普通材质共用源，含 1,044 个方块 ID 和 90 条配方 | 2.13.0-beta 和 UI 2.0.0 |

水野材质包沿用随机纹理完整版 1.2.0 的 UUID，保留基岩版 1.21.110 的水野美术与 Java 随机纹理移植成果，加入整包的石头、末地石、幽匿变化及下界木板调色。普通版保留平面睡莲，3D 和整包使用带花的立体睡莲。CTM 保留模型配套材质及 11 组随机纹理，单独安装也能使用。图集键、随机贴图路径和方块种类采用不同的统计口径。

水野柔光沿用旧柔光的 UUID，使用相同的普通版底图和随机规则，另有灵动视效所需的清单、纹理集、法线、灯光和水面设置。它可以独立启用，两种材质任选其一。生活装饰自带部分装饰物发光材质，未打入整套柔光。地图已内置各自需要的包。安装前保留旧包和世界备份，回退时用原配套版本。详见[材质共用与验证](lessons/town-soft.md#独立水野材质与柔光)。

使用带 `-beta` 的包时，在世界设置中打开「Beta API」。生活装饰保留原仓库 UUID，CTM 和 3D 沿用独立包 1.0.0 的 UUID。这里的 CIT 来自合作仓库，使用自己的 UUID，不能作为另一个 CIT 仓库的原位升级包。

多数装饰放下时按水平视角就近对齐到 22.5° 的整数倍，离开后保持朝向。遮阳篷、柜门与壁架、挂画与壁饰、黄花和蓝花桦叶、白花和粉花橡叶按四向放置，点墙面时壁挂款自动贴墙。垂叶仍可斜放。旋转杖单击转一格，潜行点击反转。床架、宽画、双格灯串和百叶窗需要重新放置才能换向。详见[朝向换算与复测](lessons/cit-facing.md)。

**三面放置**。蝴蝶结松枝、常青枝束、两款救生圈、铃兰花束和萤石灯共用各自原物品。点支撑方块的上表面平放，点侧面贴墙，点底面贴顶。平放和贴顶时可用水平杖微调，贴墙后两把杖都沿墙面转动。见[六款模型对照图](cit-surfaces.png)和[状态说明](lessons/cit-surfaces.md)。升级前请备份，18 款固定四向装饰若用命令写入非零子角度，升级后会回正。

在「藤蔓与庭院」的 25 款植物上直接放方块会[覆盖整株](lessons/cit-plant-placement.md)，想保留植物请先挖取。其他装饰维持原有行为。[郁金香花箱](lessons/cit-tulip-light.md)只关闭花叶的环境光遮蔽。

**给已有树叶加装饰**。手持任一款圣诞彩球、白花或粉花橡叶、蓝花或黄花桦叶，直接右击未含水的原版树叶。潜行右击可把装饰单独放在旁边。也可以先放装饰再装入树叶。两种顺序都保留树种，支持双杖微调。手持剪刀右击可取出树叶，留下装饰。开启方块掉落时，在生存模式挖掉组合会[同时掉落树叶和装饰](lessons/cit-leaf-wrap.md)。

**原尺寸与音效。** 14 件主款的 16 个方块 ID 使用[原尺寸显示](lessons/cit-size.md)。蕨丛最宽可达三格，画作最大为两格见方。周围请留出展示空间，旋转、互动和拆除时仍需点原来的方块。放置和挖掉时使用[材质声音](lessons/cit-sounds.md)。进入旧世界前先备份，确认对应版本的两个包均已启用。降版请用旧包和更新前的存档副本。

## 维护 CIT 功能核对表

[功能核对表](../outputs/1.2.5/Mizuno_CIT_Checklist.xlsx)与[原始图鉴](../outputs/1.2.5/Mizuno_Catalog.csv)放在一起。用原编号和方块 ID 匹配，勾表示这项功能已实现。先按主款筛选互动大类，再按方块 ID 到主题页查细项。功能字典列出适用条件、来源和勾数，尺寸与声音分列两页。

在 [cit_features.py](../tools/cit_features.py) 增加细项时，用唯一功能键、说明、实现文件和适用 ID 注册。新增大类还需在[工作簿生成器](../tools/cit_checklist.mjs)的 `pairs` 指定主题页。手工改勾会更新当前页对应的统计，重新生成会从规则读取，长期修改需写入源规则。先另存个人批注或临时勾选。

在根目录执行以下命令。生成器使用 Node.js 22 以上和 `@oai/artifact-tool`，其余检查可独立运行。下例使用 Codex 的本机依赖，在临时目录联接模块，不更改项目的 npm 依赖。

```powershell
python -B tools/cit_sounds.py --check
python -B tools/cit_replaceable.py --check
python -B tools/cit_tulip_ao.py --check
python -B tools/cit_surfaces.py --check
python -B tools/cit_size_audit.py
python -B tools/cit_features.py
$runtime = Join-Path $HOME ".cache/codex-runtimes/codex-primary-runtime/dependencies/node"
$scratch = New-Item -ItemType Directory -Force dist/audit/cit-checklist
$modules = Join-Path $scratch.FullName "node_modules"
if (-not (Test-Path $modules)) {
    New-Item -ItemType Junction -Path $modules -Target (Join-Path $runtime "node_modules")
}
$builder = Join-Path $scratch.FullName "build.mjs"
Copy-Item -LiteralPath tools/cit_checklist.mjs -Destination $builder
& (Join-Path $runtime "bin/node.exe") $builder
```

## 其他模块

CTM 的 125 款随机贴图包括橡木、云杉、白桦、丛林、金合欢、深色橡木六种木板各 16 款，泥土、砂土、砂砾各 4 款，普通石砖 12 款，苔石 5 款。木板按坐标选图，未复刻 Java 固定平铺顺序。3D 包保留草蕨自然混生和开花睡莲，撞船判定由原版处理。玩家使用骨粉时，原版新生成的矮草和蕨也能出现立体款。详见[植物放置与骨粉选款](lessons/plant-growth.md)。

**旧世界先备份。** CTM 会在新生成或重建的区块中处理原版土径。进入旧村庄时，脚本从近到远分批转换土径并补齐连纹。无需手动重建区块。停用或回退前，请恢复启用前的世界备份。混生植物不参与靠近转换。锄头瞄准土径不会改变连纹。

**手持锄头。** CTM 和生活装饰均含七种原版锄头的单骨挂件。常规第一人称下，原版草方块和连纹土径共用 [Blockbench 手工关键帧](../sources/blockbench/hoe.bbmodel)。原版一侧随玩家挥动进度播放，土径一侧在耕作成功后播放 0.30 秒。持锄空挥和挖掘也会使用新动作。第三人称保持原有分工，独立 3D 和 CIT 不包含此功能。

**资源包顺序。** 无需安装 Blockbench 或 Actions & Stuff。若要优先使用本包的模型和第一人称动作，请将 CTM 或生活装饰资源包置于其他工具动画包上方。覆盖同名挂件或玩家挥动控制器的包会影响显示。若其他包改写了玩家实体且使用自己的控制器，原版地面可能沿用该包的动作。详见[原理和复测](lessons/terrain-ctm.md)。

CTM 的 42 种原版物品和 3D 的 33 种原版物品均可在物品栏自动转换。单层石英台阶保留原版形式，叠成双层时触发六面连纹。白桦木、红砖、下界砖、红色下界砖及苔石砖双层台阶，连同普通及錾制的两色砂岩和錾制石砖，在玩家放置后按上、下邻居选侧面。保留虫蚀錾制石砖的原版行为。墙体和土径的测试方法及已知差异见[地形连纹](lessons/terrain-ctm.md)和[墙体连接](lessons/masonry-walls.md)。

## 构建与核对

使用 Python 3.11+、Node.js 20+。构建柔光需 Pillow，构建暖木陈列馆需 nbtlib。在仓库根目录运行以下命令。

```powershell
npm ci
python -m pip install Pillow nbtlib==2.0.4
npm run addons
npm run test:addons
```

CTM、3D、CIT、Life 写出 `dist/Mizuno_<目标>_<版本>.mcaddon` 和 `dist/packs/<目标>/BP`、`RP`。每个安装包包含两个互相依赖的 mcpack。Mizuno、Soft 仅写出 `RP` 和独立的 `Mizuno_Craft_<版本>.mcpack`、`Mizuno_Craft_Soft_VV_<版本>.mcpack`。

| 操作 | 命令 |
| --- | --- |
| 只构建一个产品 | `python tools/project.py addon --pack ctm`，也可换成 `3d`、`cit`、`mizuno`、`soft`、`life` |
| 核对该产品的目录和安装包 | `python tools/project.py check --pack ctm` |
| 从共用源直接打生活装饰整包 | `python tools/project.py addon` |
| 从已展开的三套 BP/RP 合成生活装饰 | `python tools/project.py combine` |
| 从另一个三包目录合成 | `python tools/project.py combine --from-packs D:\MizunoModules` |
| 生成含整包的暖木陈列馆 | `python tools/gallery.py`，另需安装 `nbtlib==2.0.4` |
| 生成完整发行预览 | `npm run release:build`，参见[发行与 Tag](../CONTRIBUTING.md#装饰包整套发行) |

日常编辑使用 `packs/BP`、`packs/RP` 共用源。独立包的清单、图标和补充图集放在 [packs/modules](../packs/modules)。[拆包规则](../tools/addons.py)按完整 ID 和实际资源引用取材，[脚本入口](../tools/pack_scripts.mjs)按静态依赖生成。同一模型或脚本只需维护一份。重新构建会刷新对应的 `dist/packs`，请把需要长期保留的修改写回源目录。

`combine` 需要三个同一轮构建的目录及仓库源文件，可用于带回独立目录里的贴图、模型等修改。整包从共用源补齐全局材质、索引、清单、图标和统一脚本入口。两个模块改了同一份共用文件且内容不同，或修改了自动生成的映射、拆分图集和翻译时，合包会停止并指出文件。增删文件、调整映射或修改这些索引时，先更新共用源，再运行 `npm run addons`。普通构建与合包应得到相同的整包，除非有意修改了输入。

## 生成图标

在仓库内输入木牌文字和模型文件即可。省略第三个参数时输出为当前目录的 `pack_icon.png`，已有同名文件会被替换。

```powershell
npm run icon -- 3D packs/RP/models/blocks/mzc/je_bookshelf.geo.json dist/bookshelf.png
npm run icon -- CTM packs/BP/blocks/glass_blue.json dist/window.png
npm run icon -- CIT packs/RP/models/blocks/mzc/apple_0.geo.json dist/apple.png --yaw 180
npm run icons
```

最后一条命令重建三个独立产品的图标。木牌支持 1 到 12 个英文字母、数字、空格或 `- _ . + &`。渲染器按 128×128 像素输出，沿用等比透视、单像素硬边和贴地投影。

- 同一几何对应多个方块时，用 `--block packs/BP/blocks/glass_red.json` 选择材质。直接输入共用玻璃几何时默认取蓝色花窗。
- 包外单贴图模型可加 `--texture path/to/texture.png`，图集位于其他位置时用 `--rp path/to/RP`。用 `--yaw 180` 切换正面。
- 工具读取基岩版静态立方体模型和 PNG 贴图，采用默认状态和首个纹理变体。动态骨骼、连纹邻接和客户端群系染色仍需进游戏复核。

详见[拆包经验](lessons/modular-packs.md)和[图标采样经验](lessons/icon-sampling.md)。
