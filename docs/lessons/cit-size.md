# 蕨丛和画作为什么偏小，斜放后怎样保持原尺寸

适用于独立 CIT 1.2.0（Script API 2.12.0）、生活装饰和暖木陈列馆 2.7.0（2.13.0-beta）。测试环境为基岩版专用服务器 1.26.71.1。

## 先区分三种情况

把羽状蕨丛放在空地上，用普通旋转杖逐次转动。1.1.0 的原生几何正放时宽约 30 像素，Java 原模宽 48 像素。换成嫩绿小树，正放时尺寸正确，斜放时树冠和树干一起变小。长垂藤则需要把三段拼起来测量，单看第一格会漏掉下面两段。

根据[微软的自定义方块尺寸说明](https://learn.microsoft.com/en-us/minecraft/creator/documents/customblockoversized?view=minecraft-bedrock-stable#custom-block-limitations)，每格的几何跨度上限为 30 像素，另有相对于原点的范围及与本格的重叠要求。直接把 48 像素的单格几何写进方块会超过限制。

[尺寸统计](../../tools/cit_size_audit.py)按原图鉴的方块 ID 匹配 Java 素材，展开父模型、立方体旋转、分件偏移和骨骼变换，再对照[历史旋转记录](../../outputs/1.2.5/Blockbench/rotation.json)。统计覆盖 960 个方块 ID、4,046 个分件和子角度组合。无立体元素的物品图标不推算 Java 体积。结果列在[核对表](../../outputs/1.2.5/Mizuno_CIT_Checklist.xlsx)的“尺寸核对”页。

| 判定 | 方块 ID 数 | 处理 |
| --- | ---: | --- |
| Java 原模至少一轴超出 30 像素 | 78 | 其中 68 个按格拆分，9 个缩放，1 个只裁透明边 |
| 原生模型正放已缩小 | 9 | 舒展枝叶盆栽、四款蕨丛与四幅画在所有朝向恢复 |
| 仅斜向缩小 | 7 | 嫩绿小树、蕨类盆栽三种摆法、繁茂草丛和两款垂藤在斜放时切换 |
| 任一斜向追加缩放 | 11 | 包括上述 7 个与已经缩小的四款蕨丛 |

蕨类盆栽的地面款和壁挂款只有旋转后超限，所以核对页收录 80 个 ID。实际需恢复尺寸的有 16 个 ID，合并摆法后是 14 件主款。繁茂草丛的透明裁边没有丢掉可见图案。按格拼接且尺寸正确的款式保留原占格，没有重复放大。

## 方块保留交互，实体显示完整模型

[生成器](../../work/atrium/fullart.py)以没有附加旋转的几何为基准，把竖向各段沿原偏移拼好，逆转主体缩放，按原材质分成 34 个渲染层。每个摆件最多用一个无重力、无碰撞的显示实体，多段共用一个旋转中心。原方块继续负责选框、放置、材料消耗、挖掘和掉落。外扩部分可能伸进邻格，操作时仍要点原方块。

- 1.2.0 的[显示脚本](../../packs/BP/scripts/full_model.js)在所有分件一致且实体创建成功后设置 `mzc:full` 隐藏原生几何。拆除或换展后清理旧实体。一个位置发现重复实体时只留一个。正常角度无须放大的款式回到原方块显示。1.3.0 调整了玩家放置时的顺序。
- 壁挂蕨类盆栽斜放时沿用[壁挂投影](../../packs/BP/scripts/wall.js)。四幅画由 30×30 恢复到 32×32，倾斜时在原有壁挂投影上按同一比例缩放。[动画叠层](../../work/atrium/canvasart.py)同步调整大小和位置，沿用原来的画面和贴图。整包方块排列由 65,184 增至 65,520，距离 65,536 只余 16 个，扩展前需重新计算。
- 仅加入方块计时器时，1.1.0 旧档里的蕨丛在等待 85 刻后仍没有创建实体，原方块此前没有排入计时队列。现在复用[玻璃摆件的附近方块检查](../../packs/BP/scripts/glass.js)，按类型过滤玩家附近已加载的区域，补齐旧档显示。没有为每个玩家再开一轮全世界扫描。

## 1.3.0 放置时先闪过小模型

独立 CIT 1.3.0 仍使用稳定版 Script API 2.12.0，生活装饰和暖木陈列馆 2.8.0 使用 2.13.0-beta。基岩版专用服务器为 1.26.71.1。以 22.5° 视角放下羽状蕨丛、玻璃瓶或长垂藤簇，观察首次放置与后续转动。1.2.1 将首次生成也排入维护队列。旧包的 6 次放置在玩家放置事件触发时都没完成显示切换，稍后在同一游戏刻内才完成。只统计等待了几刻会漏掉这段先后关系。

参考工程的 3D 物品在生成实体时就指定初始角度。本项目仍由原生方块负责占格、材料和掉落。[放置组件](../../packs/BP/scripts/mount.js)在 [beforeOnPlayerPlace](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/blockcustomcomponent?view=minecraft-bedrock-stable#beforeonplayerplace) 选好款式和方向后，直接提交原尺寸模型的隐藏状态或玻璃外壳状态。这个阶段不生成实体，避免放置取消时留下孤立模型。

放置成功的 [onPlace](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/blockcustomcomponent?view=minecraft-bedrock-stable#onplace) 直接同步原尺寸、玻璃和壁挂显示。多格尚未齐全才排队复查，生成失败时恢复普通模型。读档、命令替换和异常恢复仍走原有维护流程。覆盖植物时的清理见[原地替换](cit-plant-placement.md)。

运行 `python -B work/atrium/viewtiming.py` 与 `python -B work/atrium/viewtiming.py --life`。[时序测试](../../work/atrium/viewtiming.js)在玩家放置事件和同一刻的后续回调各取一次样。两套包各通过 8 次带实体的放置和 6 次普通覆盖，放置受阻时未生成实体或扣料。此处测量方块状态、实体种类、位置和数量。[setProperty](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/entity?view=minecraft-bedrock-stable#setproperty) 写入值到下一刻才对脚本可读，网络传输与客户端实际渲染帧仍需目视确认。本次没有改变方块 ID 或状态定义。

另在关闭全部实验且没有 GameTest 的临时世界加载独立 CIT 1.3.0，通过稳定版 2.12.0 脚本放置蕨丛、玻璃瓶和白花橡叶。蕨丛与玻璃瓶都有对应实体，在花叶旁添加和移除原版树叶时投影能正确切换。清空测试位置后无残留实体，服务端未报告内容错误。

## 重建与验证

在根目录执行，前三个美术脚本去掉 `--check` 可重建对应文件。修改原几何、贴图或尺寸后按顺序重跑。显示款式按固定顺序编号，新增款式追加在末尾。

```powershell
python -B tools/cit_size_audit.py
python -B work/atrium/fullart.py --check
python -B work/atrium/wallart.py --check
python -B work/atrium/canvasart.py --check
python -B work/atrium/wallcheck.py
python -B work/atrium/fullcheck.py
node --experimental-vm-modules work/atrium/canvascheck.mjs
npm run addons
npm run test:addons
python -B tools/gallery.py
python -B work/atrium/fulltest.py --cit
python -B work/atrium/fulltest.py
python -B work/atrium/fullreload.py
```

[几何校验](../../work/atrium/fullcheck.py)按实际渲染控制器核对 406 个贴图面、256 个水平方向、1,280 组墙面组合和四幅画的 120 帧。[模拟玩家测试](../../work/atrium/fulltest.js)核对 336 个分件状态、双杖切换、去重、临时移除后恢复与拆除。首次连续操作时模拟玩家第二次点击没有触发，改为每次重新瞄准并留出松手间隔，游戏端的点击逻辑保持不变。

[旧档测试](../../work/atrium/fullreload.py)用独立 CIT 1.1.0 创建临时世界，放置斜向蕨丛、画作与三格垂藤，并在箱子里存入三组带名称的物品。升级至 1.2.0 后模拟玩家靠近，三件均恢复显示。关闭服务端并重开同一副本后，依然只有三个显示实体，方块 ID、朝向、箱中物品名称与数量均正确。

旧档先备份，启用配套的行为包和资源包。升级后靠近摆件即可刷新。回退请使用旧版包及升级前备份。服务端无法检查实体与地形的受光差异、远距离裁剪或相邻摆件遮挡，客户端还需在明暗两处观察斜放蕨丛、三格藤蔓和播放中的大画。
