# 怎样让同一件装饰平放、贴墙和贴顶

适用于独立 CIT 1.4.0（Script API 2.12.0）、生活装饰与暖木陈列馆 2.9.0（2.13.0-beta）。最低基岩版为 26.70，隔离测试使用基岩版专用服务器 1.26.71.1。

## 按装饰的正面选择摆法

在地面上放一个救生圈，再点墙的侧面和天花板底面。旧版只改变水平角度，圈仍平躺。松枝也有类似现象，但红色蝴蝶结的正面本来就是竖直的，统一旋转 90° 会让结朝上或朝下。测试中还试过把松枝直接上移到顶板，离线预览显示从下方看时结被松针挡住。

| 图鉴编号 | 装饰 | 贴墙 | 贴顶 |
| --- | --- | --- | --- |
| 123 | 萤石灯 | 灯面朝外 | 灯面向下，保留开关 |
| 204、205 | 红白、橙色救生圈 | 圈竖立，系绳在上 | 圈平贴底面 |
| 227 | 蝴蝶结松枝 | 蝴蝶结朝外，飘带向下 | 蝴蝶结转向下方 |
| 228 | 常青枝束 | 枝束展开面朝外 | 枝束倒挂 |
| 282 | 铃兰花束 | 花朝上，花柄朝下 | 花束贴顶 |

![地面、墙面、顶面的离线模型对照](../cit-surfaces.png)

## 同一方块切换可见骨骼

[放置组件](../../packs/BP/scripts/mount.js)先在 [beforeOnPlayerPlace](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/blockcustomcomponent?view=minecraft-bedrock-stable#beforeonplayerplace) 中读取实际点击面。上表面和底面分别取 `mzc:surface` 的 0 和 1，并沿用玩家水平视角。侧面由支撑方块决定主方向，初始 `surface=2` 且 `mzc:turn=0`。墙内旋转的档位为 `(surface - 2) × 4 + turn`，共 16 档。两把杖在墙上都只改变墙内角度，保持支撑方向。平放与贴顶使用水平杖。详见[姿态和特效](../../packs/BP/scripts/surface.js)与[双杖入口](../../packs/BP/scripts/rotate.js)。

[生成器](../../tools/cit_surfaces.py)按四个原有子角度分别生成模型，每个含平放、贴顶和四组墙面角度。默认几何及各子角度几何都提供 [bone_visibility](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/blockreference/examples/blockcomponents/minecraftblock_geometry?view=minecraft-bedrock-stable)，用 `q.block_state('mzc:surface')` 只显示对应组。以[救生圈方块](../../packs/BP/blocks/painting_decor_16.json)和[对应几何](../../packs/RP/models/blocks/mzc/painting_decor_16_surface_0.geo.json)为例，先旋转模型，再按边界贴紧支撑面，最后在墙内转动。每个角度分别计算选框。保留原有物品、掉落与无碰撞设置，不创建显示实体。物品栏使用独立单姿势几何。

## 状态数量和旧存档

原整包占用 65,520 个状态组合。直接把六款的状态数乘以六会增加 560 个组合，超过[官方排列预算](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/blockreference/examples/blockstatesandpermutations?view=minecraft-bedrock-stable)。萤石灯因有亮灭两种状态按两份计。床架、宽画、双格灯串和双扇百叶窗共 18 款早已锁定四向，正常放置与旋转都不会用到非零子角度。将这些方块的 `mzc:turn` 保留为单值 0，移除无效排列，释放 576 个组合。整包现为 65,504 个。

复测时先在 1.3.0 世界副本中将固定款按四个主方向和四个子角度摆放，箱内存入 18 组带名称和说明的物品。成对更新到 1.4.0 并重开。实测 608 格保留方块 ID、主方向、分件和灯光，18 组物品均能移入背包及快捷栏并放置，每次只消耗一个。正常子角度为零。用命令强写的 1、2、3 会自动回正。原方块与物品 ID 保持不变，正常摆件无需重新放置。升级前请备份，回退使用配套旧包与升级前备份。

另在关闭实验的 1.3.0 临时世界摆放六款各 16 个方向，萤石灯再测另一种开关状态。升级和停服重开后共 112 格全部取平放状态 0，主方向与子角度保留，灯仍有 16 亮、16 灭，箱内 6 组物品数量、命名和说明不变。

## 重建与复测

1. 运行 `python -B tools/cit_surfaces.py`，再加 `--check` 复核。检查覆盖 24 个模型、144 组骨骼、原平放顶点、支撑面位置及模型尺寸。运行 `python -B work/atrium/wallcheck.py` 重算整包状态数量。
2. 运行 `npm run addons`、`npm run test:addons` 和 `python -B tools/gallery.py`。用 `python -B work/atrium/surfacetest.py` 和 `python -B work/atrium/surfacetest.py --life` 测试两套包。[生存模式测试](../../work/atrium/surfacetest.js)分别通过 36 次放置与挖取、96 次旋转、12 次灯光开关，支撑方块保留，周围无额外显示实体。
3. 在备好本项目预览依赖的工作区运行 `python -B work/atrium/surfacepreview.py`。上图由[离线渲染器](../../work/atrium/surfacepreview.py)读取实际模型、材质和可见性条件生成。脚本遍历 672 种摆放与亮灭组合，核对可见面数和支撑位置。服务端只能确认逻辑状态，客户端还需核对斜看时是否穿墙、遮挡、选框偏移和实际光照。
