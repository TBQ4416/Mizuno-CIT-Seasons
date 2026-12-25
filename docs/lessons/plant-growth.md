# 放置植物时保留水，让骨粉沿用原版生成

适用于 3D 1.1.0、生活装饰 2.1.0、热更新开发包 1.11.0。测试环境为基岩版专用服务器 1.26.71.1，使用 `@minecraft/server` 2.13.0-beta。

## 水中落点

在泥土上放一格水，用矮草或蕨点水底和旁边的侧面。旧版会把水换成模型并扣一件。原版对照组保留水和物品。方块上已有的 [液体检测组件](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/blockreference/examples/blockcomponents/minecraftblock_liquid_detection?view=minecraft-bedrock-stable) 控制含水及接触液体后的行为，实测仍允许挤掉已有水源。

[放置守卫](../../packs/BP/scripts/plant_growth.js)从材料表取得九款自定义矮草和蕨，在[放置前事件](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/playerplaceblockbeforeevent?view=minecraft-bedrock-experimental)校验实际落点。水源、流水或[含水方块](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/block?view=minecraft-bedrock-experimental#iswaterlogged)会取消当次放置，不手动补水或退还物品。仅在主款的模型选择组件里拦截会漏掉直接持有的编号变体。岸边干地仍能种植，原有选框和偏移不变。

## 让游戏决定骨粉长出什么

[早期的骨粉教程](https://discord.com/channels/523663022053392405/1081883254317129728)给出了同时检查空气和支撑方块的思路。固定范围内再抽一次是否长草，会改变原版群系的花种和密度，还可能覆盖玩家种下的植株。

1. 玩家手持骨粉与原版方块交互时，用 [getBlocks](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/dimension?view=minecraft-bedrock-experimental#getblocks) 保存附近已加载的空气格。水平方向各看 8 格，高度向下 8 格、向上 9 格，并按维度边界裁切。这个范围只用于观察，不指定游戏的扩散半径。
2. 让原版执行施肥。用[交互成功事件的 beforeItemStack](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/playerinteractwithblockafterevent?view=minecraft-bedrock-experimental)识别最后一份骨粉，核对玩家、维度、目标坐标和游戏刻。未配对记录会清理。个人原版模式直接跳过选款。
3. 仅检查先前为空气、现在为原版矮草或蕨的格子。[placeFeature](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/dimension?view=minecraft-bedrock-experimental#placefeature) 调用已有的[矮草](../../packs/BP/features/mix_short_grass.json)或[蕨](../../packs/BP/features/mix_fern.json)特征。每株只抽一次。保留原版的结果可能返回 false，重试会扭曲分布。矮草采用 8∶1∶1，蕨采用 4∶1∶1∶1，第一项保留原版并交给资源包随机选图。
4. 立体款可能让相邻苍白苔藓地毯的侧边从 `none` 变为 `short`。保留四邻有这种地毯或邻块未加载处的原版植株。无需改写地毯状态。

## 回归与边界

在配置好的隔离服环境运行 `python work/atrium/planttest.py`，另运行 `python work/atrium/placementtest.py` 复测连续种植。覆盖水源、侧面、流水、含水海草、改名变体、岸边干地、末份骨粉、创造模式、花卉、旧植株、个人开关和直接催高。

隔离副本另做了 64 次施肥对照，包含 32 次草方块、6 次苔藓、22 次苍白苔藓和 4 次虞美人。在选款前后核对同一次施肥的方块坐标和种类，将新模型 ID 对应回矮草及蕨后结果一致，其他方块状态未变化。768 次已存在植株的观察中，有 7 次原版自行把矮草催高，测试应允许这种原生变化。

这里处理玩家施肥后的新生植株。发射器不会触发玩家交互事件，自动施肥保留原生结果。直接对已有立体草蕨施肥仍沿用[直接催高逻辑](../../packs/BP/scripts/placement.js)，不能据此承诺所有触发路径与原版逐刻一致。客户端的贴图、动作和音效还需目视复核。
