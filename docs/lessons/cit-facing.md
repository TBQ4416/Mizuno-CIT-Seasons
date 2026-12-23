# 斜向放下的 CIT 装饰为什么只有四个朝向

适用于基岩版 26.70 起的独立 CIT 1.1.0（`@minecraft/server` 2.12.0）、生活装饰和暖木陈列馆 2.6.0（2.13.0-beta）。服务端复测版本为 1.26.71.1。

## 定位

在旧版中，分别以 0° 和 22.5° 的水平视角放下同款花盆。两只花盆的 `minecraft:cardinal_direction` 都是 `south`，`mzc:turn` 默认为 0。旋转杖可以让其中一只转过 22.5°。[花盆定义](../../packs/BP/blocks/flower_pot_0.json)已经提供四组子角度，原来的放置流程只交给引擎选主方向。

## 写入朝向

[摆放组件](../../packs/BP/scripts/mount.js)在 [beforeOnPlayerPlace](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/blockcustomcomponent?view=minecraft-bedrock-stable#beforeonplayerplace) 中选好款式后，修改 [permutationToPlace](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/blockcomponentplayerplacebeforeevent?view=minecraft-bedrock-stable#permutationtoplace)。玩家走动、展台生成和读档均不会重新计算。没有新增状态，已有装饰和背包物品无需迁移。回退到上一版会恢复原来的放置规则，已摆好的角度仍使用原有模型。

参考工程以北为正面。这里的基础模型朝 +Z，玩家水平视角为 0° 时看向南方，需要用 `south` 旋转 180°，才能让模型正面朝向玩家。[角度函数](../../packs/BP/scripts/heading.js)把水平视角除以 22.5°，就近取整后加 8 档，按 16 取模。它与[旋转杖](../../packs/BP/scripts/rotate.js)共用同一套主方向与子角度换算。

| 玩家水平视角 | 主方向 | `mzc:turn` | 子模型角度 |
| --- | --- | --- | --- |
| 0° | south | 0 | 0° |
| 22.5° | south | 1 | +22.5° |
| 45° | south | 2 | +45° |
| 67.5° | west | 3 | −22.5° |
| 90° | west | 0 | 0° |

直接把余数 3 当作主方向上的 +67.5° 会差一个直角。[第 4 个模型](../../packs/RP/models/blocks/mzc/flower_pot_0_r3.geo.json)实际使用 −22.5°，所以先切到下一主方向。吊挂补段沿用首段的主方向和子角度，原先写死的 0 会阻止斜放时补齐。放置前若空间被占用，则取消整组放置。

独立 CIT 的 960 个方块 ID 中有 942 个支持 16 向。点击墙面放置壁挂款时，按支撑面贴齐。18 个横向占格的床架、宽画、灯串和百叶窗保留原有定位。其中灯串仍通过摆放组件选择悬吊款和壁挂款。3D 模块的草蕨也有 `mzc:turn`，不参与 CIT 摆放。

## 复测

1. 执行 `npm run addons`、`npm run test:addons` 和 `python tools/gallery.py`。[成品检查](../../tools/test_addons.py)核对方块组件、脚本归属及独立包的 2.12.0 依赖。
2. 执行 `python -B work/atrium/facingtest.py --cit` 和 `python -B work/atrium/facingtest.py`。[模拟玩家](../../work/atrium/facingtest.js)在独立包与小馆副本中分别检查全部 16 档、±11.25° 分界及两侧、双格树、移动后保持方向、旋转杖正反转、三格吊挂与阻挡、四面挂苹果和画、双格灯串与床架。
3. 运行 `python -B work/atrium/roomtest.py` 和 `python -B work/atrium/bedroomtest.py`。小馆 30 页共 438 件壁挂和 24 组床架放置、装床、拆回均已通过。独立 CIT 另在关闭实验且未装 GameTest 的临时世界中启动并放置斜向方块，未报错。

服务端只核对方块状态。客户端仍需观察有明显正面的椅子、挂画和吊盆，确认斜向时的正面、接缝与选框。
