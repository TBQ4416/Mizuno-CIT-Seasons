# 双层台阶、土径和竖向连纹怎样保留原版操作

初始版本为 CTM 1.1.0、生活装饰 2.2.0、本地开发版 1.12.0。CTM 1.2.0、生活装饰 2.3.0、本地开发版 1.13.0 补齐物品栏转换，尝试脚本挥锄。CTM 1.2.2、生活装饰 2.3.2、本地开发版 1.13.2 撤回瞄准时切换方块的实验。测试环境为 Bedrock Dedicated Server 1.26.71.1 和 @minecraft/server 2.13.0-beta。

## 用原版操作的结果决定是否替换

复现时先放一块石英台阶，再在同格补上另一半。对照服的第一次放置事件返回 `minecraft:quartz_slab`，第二次返回 `minecraft:quartz_double_slab`。先把背包里的台阶换成自定义整块，会绕开半砖朝向、含水与合并条件。单层台阶只在原版放置成功后处理最终 ID。背包中实际出现的双层物品则直接按原版双层 ID 一比一转换。原版石英块、平滑石英、单层台阶不参与。

[图集](../../packs/RP/textures/terrain_texture.json)登记贴图，[连纹脚本](../../packs/BP/scripts/ctm.js)用相邻面和相关对角格判定形状。双层石英沿用青色玻璃验证过的六面映射。砂岩、红砂岩、对应两种錾制砂岩、錾制石砖以及白桦、红砖、下界砖、红色下界砖和苔石砖双层台阶仅按上下两格决定侧面。相邻原版同种方块也参与判断。已经存在的石材不会被整片改写。虫蚀錾制石砖留给引擎处理蠹虫。

玻璃的棕、淡灰、黄绿、品红、粉红五色在 Java 模型里另有端面。使用几何中的 `pane_up` 和 `pane_down` 材质槽后，水平方向不再影响这五色。旧方案保留的两个水平状态会让每色占用 192 种排列。精简为 4 种上下连接值，合计减少 940 种排列，避开[官方排列数量警告](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/blockreference/examples/blockstatesandpermutations)。在测试世界用旧版摆出两层黄绿色玻璃，保存后换包，原 ID 和上下连接值保留，多余状态消失。

## 原版道路的两个处理时机

- [生成规则](../../packs/BP/feature_rules/ctm_path_pass.json)在主世界 final_pass 从高度图附近向下搜索。唯一允许替换的方块是 `minecraft:grass_path`。新区块与重新生成的区块都会运行这条规则。
- 世界生成不保证回调放置组件，村庄道路也可能晚于搜索出现。[靠近处理](../../packs/BP/scripts/terrain_placement.js)按距离检查最多 5×5 个已加载区块，每两刻至多搜索一个 16×32×16 区域，取出最多 20 个匹配坐标，写入前重新读方块。同一高度段在 1,200 刻内共用结果。只筛原版和自定义土径，不改矮草或蕨。区块未加载时不会强制加载。
- 新生成世界中，无玩家时可见自定义道路的默认状态。靠近后按水平邻接修正。先定 47 种形状，再对第 0、2、14、24、25、27、38 款按 2∶1∶1 用坐标选图。每种额外款占一个状态，共 61 张顶面图。直接把所有纹理放入同一随机池会破坏边界。
- 铲子沿用原版交互和扣耐久。锄头只在顶部为空、点击非底面且玩家有相应权限时转换成原版耕地，重新读取选中槽再处理耐久和耐久附魔。水分、作物生长和踩踏由原版耕地接管。生存和创造模式以外未模拟锄地。
- 仅判断 `isSolid` 会漏掉玻璃、半砖、栅栏等。用原版对照服验证后，结合液体阻挡信息和少量例外判定顶部覆盖。普通采掘掉泥土，精准采集掉原版土径。爆炸使用带衰减的掉落表。第三方特殊覆盖物、所有爆炸场景与基岩版内部寻路规则尚未逐项验证。

## 为什么土径在手上仍是原版，锄地时也没有挥手

旧版把 12 个地形 ID 从分包的物品栏检查中单独排除。拿到土径后，背包仍是原版 ID，放置完成才改成连纹方块。新版本将它们全部登记到[物品表](../../packs/BP/scripts/model_materials.js)，生成[原版几何与材质的物品视图](../../tools/ctm_items.py)。土径沿用 15 像素高的几何，手持时显示普通顶面，落地后才按邻接选图。两套 ID 的转换、工作台开关、放置回退和工具掉落都经过公共处理，旧的地形专用反向转换已移除。

### 1.2.2 保持连纹，第一人称挥锄仍有限制

**可复现条件。** 在国际基岩版 26.71 使用铁锄分别右键原版土径和自定义土径。玩家报告自定义土径在第一人称看不到锄头挥动，第三人称看起来正常。两种视角需要分开检查。脚本调用成功、引擎报告挥手、玩家看到锄头运动，分别代表三种不同的结果。

**取舍。** CTM 1.2.1 曾在玩家瞄准时把目标格临时改为原版土径，能产生原版事件，但会切换贴图，可能触发方块更新。1.2.2 恢复 1.2.0 的[土径脚本](../../packs/BP/scripts/terrain_placement.js)，删除了瞄准替换、目标缓存和移开后的回写。仅在确认锄地成功后变为耕地。保持已有的音效和独立骨骼动作，不覆盖全局玩家控制器、原版锄头模型或贴图。

#### 脚本与引擎对照

在 Bedrock Dedicated Server 1.26.71.1 的一次性世界里，用同一模拟玩家、铁锄和相同点击位置重复对照。表中的事件指 [`playerSwingStart`](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/playerswingstartafterevent) 的 `UseItem` 来源。每次实验前后各用一次原版土径校验监听器。

| 操作 | 结果 | 原生事件 |
| --- | --- | --- |
| 点击原版土径 | 两次都变耕地，每次扣 1 点耐久 | 每次 1 个 |
| 点击自定义土径，由脚本处理 | 变耕地，扣 1 点耐久 | 0 个 |
| 给测试方块增加 `grass`、`dirt` 等标签 | 未获得原生锄地行为 | 0 个 |
| 仅挂 `onPlayerInteract` | 回调触发，原版锄头没有耕地，且可能拦截普通放置 | 0 个 |
| 调用自定义动作、指定控制器、第一或第三人称原版骨骼动作 | 请求可发送 | 0 个 |
| `/playanimation` 和含 Molang 计时表达式的命令 | 两条命令均返回成功 | 0 个 |

当前 [Script API 类型声明](https://registry.npmjs.org/@minecraft/server/-/server-2.13.0-beta.1.26.71-stable.tgz)没有为真实玩家提供主动挥手或重放指定方块上工具操作的方法。测试中使用的 [SimulatedPlayer](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server-gametest/simulatedplayer) 只能用于隔离测试。`minecraft:interact` 中可配置挥手的接口是[实体组件](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/entityreference/examples/entitycomponents/minecraftcomponent_interact)。在独立测试包里尝试旧式 `minecraft:on_interact` 和 `swing` 响应，引擎在 1.19.70、1.20.80 和 1.26.70 方块格式上均报告无效或弃用。实验定义没有打包。

#### 动画控制器与 Molang

- [原版玩家控制器](https://github.com/Mojang/bedrock-samples/blob/v1.26.70.3/resource_pack/animation_controllers/player.animation_controllers.json#L159-L178)依据 `variable.attack_time` 进入第一人称攻击动作。[第一人称动画](https://github.com/Mojang/bedrock-samples/blob/v1.26.70.3/resource_pack/animations/player_firstperson.animation.json#L3-L40)区分了手臂和物品骨骼。默认分支驱动 `rightarm`，文件中的旧 `rightitem` 动作没有在该分支调用。仅看到动作定义并不能说明本机正在播放它。
- [Molang 的挥动时长查询](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/molangreference/examples/molangconcepts/queryfunctions/query_modified_swing_duration)返回时长，`variable.attack_time` 提供进度。`query.anim_time` 可用来给自定义骨骼计时。没有证据表明给局部变量赋值或调用 [playAnimation](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/entity#playanimation) 能启动原版平面物品的第一人称使用动作。服务端没有事件也不能证明客户端完全没有播放骨骼动画。
- [Attachable](https://learn.microsoft.com/en-us/minecraft/creator/documents/attachables) 可把物品模型绑定到手部并按 `context.is_first_person` 分视角制作动作。本机原版锄头没有对应的独立持物模型。[MCPE-125871 的社区讨论](https://mojira.dev/MCPE-125871)也指出控制器修改的适用范围。接管整套原版锄头的持物模型会影响其他场景及材质包，无法保证原有外观，因此未采用。

#### 回归方法

[hoetest.py](../../work/atrium/hoetest.py) 在隔离服逐刻读取目标和相邻土径的 ID 与两项贴图状态。覆盖空手、换锄、移开准星、两人同时瞄准、离线、观察者、遮挡、其他玩家改动以及生存与创造模式锄地。断言成功使用时只扣一次耐久，创造模式不扣。原生事件数单独记录，不作为画面已修复的证据。

客户端复测时分别使用第一和第三人称，先沿土径边缘移动准星，确认表面稳定，再和原版草方块对照锄地动作。若继续探索第一人称持物模型，需要同时验证空闲、行走、挖掘、附魔光效、切槽和其他资源包的兼容性。

## 复测与回退

1. 执行 `node work/atrium/capcheck.cjs`，验证 274,432 种玻璃邻接组合，逐面核对石英映射，抽样检查土径权重。执行 `npm run test:addons` 核对图集路径和分包归属。
2. 使用隔离 BDS 运行 [terraintest.py](../../work/atrium/terraintest.py)。临时世界验证直接放置、铲土、锄地、上方遮挡、拆除邻居、单台阶与双层切换以及三层立柱。另用模拟玩家验证精准采集，错误工具挖双层石英无掉落，精准采集镐仍掉两个原版石英台阶，剩一次耐久的锄头在耕作后损坏。
3. 在测试种子 161227 的村庄附近检查 X 160–303、Z 752–895、Y 36–155。首次加载 81 个区块，靠近前有 1,585 格自定义土径和 1 格原版土径。模拟玩家靠近后为 1,586 和 0，矮草均为 2,814 株。未在客户端核对实际着色、声音或透明面。
4. 在黑曜石底板上分别铺设 9×9 的原版和自定义土径，以强度 3 爆炸。单次原版炸掉 53 格并掉落 18 份泥土，自定义炸掉 51 格并掉落 22 份泥土，均未掉落自定义物品。爆炸有随机性，该对照只验证掉落类型和衰减现象。普通活塞均能推动一格，推动后两者各自保留原 ID。
5. 使用旧世界前备份存档。切换或停用不同组合时恢复备份，避免原包无法识别新增 ID。无需删除区块。

参考 [微软自定义方块图集示例](https://learn.microsoft.com/en-us/minecraft/creator/documents/addcustomdieblock)、[方块材质实例](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/blockreference/examples/blockcomponents/minecraftblock_material_instances)、[放置后事件](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/playerplaceblockafterevent)、[列搜索特征](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/featuresreference/examples/features/minecraft_search_feature)和 [OptiFine CTM 规则](https://github.com/sp614x/optifine/blob/master/OptiFineDoc/doc/ctm.properties)。
