# 已添加可替换组件，为什么蕨丛和斜放藤蔓仍挡住方块

适用于独立 CIT 1.2.1（`@minecraft/server` 2.12.0）和生活装饰 2.7.1（2.13.0-beta）。最低基岩版为 26.70，以下结果来自 1.26.71.1 的隔离服务端。

## 从同一株藤蔓的不同位置复现

1. 在「藤蔓与庭院」的[长垂藤簇](../../packs/BP/blocks/vine_5.json)上启用 [minecraft:replaceable](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/blockreference/examples/blockcomponents/minecraftblock_replaceable?view=minecraft-bedrock-stable)。先保留 1.2.0 的显示实体定义，斜放一株长垂藤簇。
2. 在生存模式手持三块石头，分别点击两株相同藤蔓的顶段和末段。预期点击的那一格变成石头，其余分段消失，手里还剩两块。
3. 末段符合预期。顶段原地不动，手中仍有三块。把普通垂藤用壁挂旋转杖转一格，也能在显示实体所在格复现。

## 检查显示实体

原尺寸和倾斜模型各用一个实体显示。把普通草叶放在试验格，没有实体时可以直接覆盖。在同一格中心生成零宽、零高、无重力且不参与物理碰撞的普通自定义实体后，石头无法放下。去掉碰撞箱、缩放至零或移到格角都没解决。把实体挪到下方会把阻挡风险转给邻格。

[原尺寸实体](../../packs/BP/entities/full_model.json)和[壁挂实体](../../packs/BP/entities/wall_art.json)保留自己的标识符、属性和渲染控制器，采用 `minecraft:snowball` 的 [runtime_identifier](https://learn.microsoft.com/en-us/minecraft/creator/documents/entitybehaviorintroduction?view=minecraft-bedrock-stable)。同一格对照试验中它能留在原位，允许原生放置。两者没有投射组件。其他装饰用的画布、黑板和抽屉从普通玻璃外壳模板生成，避免继承这个设置。运行时标识的内部行为可能随引擎改变，升级基岩版时需重测显示和覆盖。

只有[创意栏](../../packs/BP/item_catalog/crafting_item_catalog.json)的 `leaves` 组使用这个方块组件。[检查工具](../../tools/cit_replaceable.py)把方块声明和名单逐项对照，[成品检查](../../tools/test_addons.py)再比对两套成品的创意分组。松枝、铃兰花束和苔球小苗均在组外。替换、扣料和多格联动由引擎执行，脚本不拦截点击或代放方块。覆盖可能跳过 [onBreak](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/blockcustomcomponent?view=minecraft-bedrock-stable#onbreak)，保留[原尺寸](../../packs/BP/scripts/full_model.js)和[壁挂](../../packs/BP/scripts/wall.js)已有的实体巡检，清理失去对应方块的显示。

## 1.3.0 已覆盖但模型还留在原地

独立 CIT 1.3.0 和生活装饰 2.8.0 的脚本依赖与上文相同。1.2.1 用石头覆盖斜放的三格垂藤，石头已出现，顶段的实体仍可能留到下一次巡检。五个对照样例在覆盖发生的游戏刻末尾都还能找到实体。只监听旧方块的破坏会遗漏 `minecraft:replaceable`，只监听新方块的自定义组件又无法处理原版石头。

现在[显示索引](../../packs/BP/scripts/view_cells.js)按维度和坐标记录活动模型的所有分段，在 [playerPlaceBlock](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/worldafterevents?view=minecraft-bedrock-stable#playerplaceblock) 成功后按落点移除原显示。即使从最下段覆盖，也能定位顶段实体。新装饰可能先接管同一格，登记新模型时先清理旧记录，旧记录退出时只释放自己持有的格子。命令覆盖、区块卸载等情形保留原巡检。

[时序测试](../../work/atrium/viewtiming.js)按顶、中、末段分别覆盖长垂藤簇，另测蕨丛、倾斜花叶、花叶换蕨丛、蕨丛再换款及最终覆盖。独立包和整包都在放置回调中完成清理。该测试只验证服务端，客户端复核时还需观察模型消失和新方块显示的先后。

## 复测与升级

运行 `npm run addons` 和 `npm run test:addons`，然后分别执行 `python -B work/atrium/replacetest.py` 和 `python -B work/atrium/replacetest.py --life`。[模拟玩家](../../work/atrium/replacetest.js)使用快捷栏中的石头。独立 CIT 和生活装饰都通过了 25 款植物共 39 个分段、两种倾斜摆放，以及 11 个组外对照。每次成功覆盖只用一块石头，原株其余分段和显示实体均消失，支撑方块保持原样。

黄花和蓝花桦叶、白花和粉花橡叶仍支持装入原版树叶。用 `python -B work/atrium/leaftest.py` 复测[叶片互动](../../work/atrium/leaftest.js)，四款都可以装叶、双杖微调、用剪刀取回树叶并再次装叶。测试普通覆盖时用石头，避开该专用互动。

在独立 CIT 1.2.0 的临时世界中放下斜向蕨丛、原尺寸画、倾斜黄花桦叶和倾斜挂画。升级到 1.2.1 后再停服重开，四个显示实体的标识和角度都保持原值。再次进入后用石头覆盖蕨丛与桦叶，两者各扣一块石头并清除各自的显示实体，两幅画保持原样。

旧世界请先备份，配对更新行为包和资源包。没有移除物品、方块或角度状态。覆盖多格植物会移除整株，想保留时先挖取。回退请恢复旧包和更新前备份。客户端仍需观察远近距离下原尺寸模型、倾斜壁饰与贴图是否正常。
