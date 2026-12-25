# 斜向放下的 CIT 装饰为什么只有四个朝向

适用于基岩版 26.70 起的独立 CIT 1.1.0（`@minecraft/server` 2.12.0）、生活装饰和暖木陈列馆 2.6.0（2.13.0-beta）。服务端复测版本为 1.26.71.1。

## 定位

在旧版中，分别以 0° 和 22.5° 的水平视角放下同款花盆。两只花盆的 `minecraft:cardinal_direction` 都是 `south`，`mzc:turn` 默认为 0。旋转杖可以让其中一只转过 22.5°。[花盆定义](../../packs/BP/blocks/flower_pot_0.json)已经提供四组子角度，原来的放置流程只交给引擎选主方向。

## 成品测试通过，游戏里的白羊仍只有四向

独立 CIT 和生活装饰整包有各自的包 UUID。只更新整包开发目录，使用独立 CIT 的世界仍会加载原先的独立包。曾在客户端看到同一排白色绵羊玩偶朝向相同。只读核对世界的 `world_behavior_packs.json` 和 `world_resource_packs.json` 后，发现它们都引用独立 CIT 1.0.0。本机同 UUID 的开发包也停在 1.0.0，[白羊方块](../../packs/BP/blocks/white_wool_0.json)缺少 `mzc:mount`。

先按[独立 BP 清单](../../packs/modules/CIT/BP/manifest.json)和[独立 RP 清单](../../packs/modules/CIT/RP/manifest.json)的 `header.uuid` 找到两个开发目录。目录名可能缩写或附带数字。核对版本、互相引用的依赖和本地差异后，再同步对应版本的改动。保留本地编辑，避免把整包的脚本入口和 Beta API 依赖带入独立包。

在基岩版专用服务器 1.26.71.1 中，用模拟玩家对同一格分别放下白羊，测得以下结果。转角以第一只白羊为 0°。

| 水平视角 | 独立 CIT 1.0.0 | 独立 CIT 1.1.0 |
| --- | --- | --- |
| 0° | 0° | 0° |
| 22.5° | 0° | 22.5° |
| 43° | 0° | 45° |
| 67.5° | 90° | 67.5° |

在临时世界只安装 1.1.0 并保留 1.0.0 引用时，服务端报告找不到旧版包，跳过加载，白羊物品无法解析。两个引用均为 1.1.0 时测试通过。Windows 客户端重新进入世界后，复查两份引用均已指向 1.1.0，创意栏可见白羊。仅凭这次观察无法确定其他客户端是否也会自动升级引用。

先备份世界，重启游戏，在世界编辑页确认配对的行为包和资源包都已启用。如果提示缺包，先为副本重新选择配套版本。回退时使用原备份和匹配的旧包。不要在缺包状态下进入并保存原世界。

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

## 1.2.1 只限制放下时的角度

独立 CIT 1.2.1 和生活装饰 2.7.1 沿用上面的脚本接口。以 43° 的视角从上方放置遮阳篷时，通用规则会把它斜放 45°，点墙面又会自动贴墙。若将整组加进旋转杖的锁定名单，已经放下的壁饰也会失去手动微调。

[放置名单](../../packs/BP/scripts/heading.js)单独保留引擎选出的主方向，子角度取 0，点墙仍优先使用支撑面。31 款遮阳篷、33 款柜门与壁架、55 款挂画与壁饰、4 款花叶共 123 个 ID。其中 7 幅宽画原本就要四向放置。加上其余横向占格的 11 款，合计 134 个 ID 初始四向，826 个 ID 保持 16 向。水平杖和壁挂杖分别仍可调整 942 和 438 个 ID。旧摆件、物品和角度记录无需迁移，降版后新放置的装饰恢复原规则。

复测时用同一个斜视角分别点地板和墙面。黄花、蓝花桦叶与白花、粉花橡叶应取主方向，白桦木与橡木的普通和长垂叶仍应斜放。水平杖调一格再用壁挂杖调一格，潜行逆转后应依次恢复先前角度。

## 复测

1. 执行 `npm run addons`、`npm run test:addons` 和 `python tools/gallery.py`。[成品检查](../../tools/test_addons.py)核对方块组件、脚本归属及独立包的 2.12.0 依赖。
2. 执行 `python -B work/atrium/facingtest.py --cit` 和 `python -B work/atrium/facingtest.py`。[模拟玩家](../../work/atrium/facingtest.js)在独立包与小馆副本中分别检查花盆和白羊的全部 16 档、白羊 43° 斜放、±11.25° 分界及两侧、双格树、移动后保持方向、旋转杖正反转、三格吊挂与阻挡、四面挂苹果和画、双格灯串与床架。Windows 开发环境将 `--cit` 换成 `--cit-dev`，可在测试前按 UUID 核对本机独立包的版本和全部构建文件，整个过程只读本机开发目录。
3. 运行 `python -B work/atrium/roomtest.py` 和 `python -B work/atrium/bedroomtest.py`。小馆 30 页共 438 件壁挂和 24 组床架放置、装床、拆回均已通过。独立 CIT 另在关闭实验且未装 GameTest 的临时世界中启动并放置斜向方块，未报错。

服务端只核对方块状态。客户端仍需观察有明显正面的椅子、挂画和吊盆，确认斜向时的正面、接缝与选框。
