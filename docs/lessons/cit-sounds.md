# 玻璃奶瓶、铁锅和木桌为什么听起来都像木头

适用于独立 CIT 1.2.0（Script API 2.12.0）与生活装饰 2.7.0（2.13.0-beta）。基岩版资源核对使用 1.26.70.3 的官方样例和 1.26.71.1 的原版方块定义。

## 定位

在同一块地面上依次放下玻璃牛奶瓶、带盖汤锅和橡木桌架，分别挖掉。独立 CIT 1.1.0 的资源包给这三件都分配了 `wood`。960 个装饰方块 ID 中有 639 个沿用了木声，其余只用到布、草和玻璃。按原料名分配也会出错，例如 `milk_bucket_1` 展示玻璃瓶，`milk_bucket_2` 展示金属奶罐。

## 按摆件选声音

在[声音规则](../../tools/cit_sounds.py)的 `RULES` 中按物件主体和接触面选择音效。带砧板的肉用木板声，餐盘用较清脆的方解石声近似陶瓷，金属锅用铁声，提灯用灯笼声。绵羊玩偶保留布声，点按时原有的羊叫仍由[玩偶互动](../../packs/BP/scripts/plush.js)负责。

| 物品 | 原生组 | 放置事件 | 破坏事件 |
| --- | --- | --- | --- |
| 玻璃牛奶瓶 | `glass` | `place.stone` | `random.glass` |
| 带盖汤锅 | `iron` | `place.iron` | `break.iron` |
| 橡木桌架 | `wood` | `place.wood` | `dig.wood` |
| 白色绵羊玩偶 | `cloth` | `place.cloth` | `dig.cloth` |
| 陶罐 | `calcite` | `place.calcite` | `break.calcite` |
| 雪人 | `snow` | `place.snow` | `dig.snow` |

原生声音组名与事件名并不总能互推。例如 `glass` 使用石材落地声和玻璃碎裂声。查阅 Mojang 的[方块声音事件](https://github.com/Mojang/bedrock-samples/blob/v1.26.70.3/resource_pack/sounds.json)可见，`terracotta` 仅定义环境音，`decorated_pot` 使用专用的 `break_pot` 和 `shatter_pot`。普通自定义方块要同时核对 `place` 和 `break`，再确认[声音定义](https://github.com/Mojang/bedrock-samples/blob/v1.26.70.3/resource_pack/sounds/sound_definitions.json)存在对应样本。

生成器只改[资源包方块表](../../packs/RP/blocks.json)的 `sound`。按[微软的方块声音说明](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/blockreference/examples/blocksjsonfilestructure?view=minecraft-bedrock-stable#properties)，客户端也会用该组决定踩踏声。[基岩版 1.26.50 的说明](https://learn.microsoft.com/en-us/minecraft/creator/documents/update1.26.50?view=minecraft-bedrock-stable#block-sounds)指出，资源包的设置优先于行为包的 `minecraft:sound`。无需另外监听脚本放置或破坏事件，避免重复播放。方块 ID、旋转状态和持久化数据不受影响。

## 扩展与复测

1. 将新主款加入[创意栏目录](../../packs/BP/item_catalog/crafting_item_catalog.json)，在 `RULES` 中确认它只匹配一条规则。墙面、吊挂和窗帘变体沿用[主款对照](../../work/atrium/build/TAKE.json)的声音。新增原生组时在 `SOUNDS` 登记中文用途、放置和破坏事件。未分类、重复匹配、失效规则或与[拆包范围](../../tools/addons.py)不符都会中止生成。
2. 在项目根目录运行 `python -B tools/cit_sounds.py`，再用 `python -B tools/cit_sounds.py --check` 核对。持有 Mojang 样例时加 `--vanilla <resource_pack目录>` 交叉检查事件和声音样本。该目录需包含 `sounds.json` 和 `sounds/sound_definitions.json`。
3. 运行 `npm run addons` 后，分别执行 `python -B tools/cit_sounds.py --check --pack dist/packs/CIT` 和 `python -B tools/cit_sounds.py --check --pack dist/packs/Life` 核对两套目录。

此次源文件检查覆盖 881 件主款和 79 个变体。602 件主款和 75 个变体更换了声音组，另外 283 个 ID 保持原声。31 组的 62 个放置或破坏事件均有原版样本。已核对 CTM、3D 和原版绑定没有变化。客户端仍需试听上表物品，比较桌放与壁挂、完整多格与受阻放置、破坏与旋转微调，确认响度适宜且没有额外的重复声。
