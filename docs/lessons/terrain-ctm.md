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

### 1.2.2 保持连纹，普通平面物品仍有显示限制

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
- [Attachable](https://learn.microsoft.com/en-us/minecraft/creator/documents/attachables) 可把物品模型绑定到手部并按 `context.is_first_person` 分视角制作动作。本机原版锄头没有对应的独立持物模型。[MCPE-125871 的社区讨论](https://mojira.dev/MCPE-125871)也指出控制器修改的适用范围。接管原版锄头会影响其他场景及材质包，因此 1.2.2 没有采用这种方式。

#### 回归方法

[hoetest.py](../../work/atrium/hoetest.py) 在隔离服逐刻读取目标和相邻土径的 ID 与两项贴图状态。覆盖空手、换锄、移开准星、两人同时瞄准、离线、观察者、遮挡、其他玩家改动以及生存与创造模式锄地。断言成功使用时只扣一次耐久，创造模式不扣。原生事件数单独记录，不作为画面已修复的证据。

客户端复测时分别使用第一和第三人称，先沿土径边缘移动准星，确认表面稳定，再和原版草方块对照锄地动作。若继续探索第一人称持物模型，需要同时验证空闲、行走、挖掘、附魔光效、切槽和其他资源包的兼容性。

### 1.3.0 用手持挂件接收玩家的动作

CTM 1.3.0、生活装饰 2.4.0 和本地开发版 1.14.0 改用七个玩家专用的 [Attachable 定义](../../packs/RP/attachables/mzc/ctm)。它们覆盖原版锄头的手持显示，不创建对应的自定义物品。瞄准、切槽、移开视线时不改写土径。此改动也会影响玩家拿着锄头闲置、行走、挖掘和使用原版方块的画面。

1. [共用几何](../../packs/RP/models/entity/mzc/ctm/hoe.geo.json)按当前贴图的透明轮廓生成厚度，枢轴放在 16×16 纹理中心。木、金物品标识符使用 `wooden` 和 `golden`，贴图名使用 `wood` 和 `gold`。独立包沿用当前资源栈的物品贴图，整包使用自带的水野贴图。附魔时使用[原版持物渲染控制器](https://github.com/Mojang/bedrock-samples/blob/v1.26.70.3/resource_pack/render_controllers/item_default.render_controllers.json)。
2. 主手绑定到玩家的 `rightItem`，它是 `rightArm` 的子骨骼。[原版长矛](https://github.com/Mojang/bedrock-samples/blob/v1.26.70.3/resource_pack/models/entity/spear.geo.json)也使用物品槽绑定。[挂件动画](../../packs/RP/animations/mzc_ctm_hoe.animation.json)只设定持姿，继承手臂运动。锄地成功后仍由脚本调用一次[原有挥锄动作](../../packs/RP/animations/mzc_ctm_till.animation.json)。不在挂件上重复播放挥动，不把脚本动作当作原生 `UseItem` 事件。
3. 依据 [Oreville 的兼容指南](https://guides.orevillestudios.com/Creators-23fd7015059881aa8dd8cecb7f948f58)，挂件用 `parent_setup` 声明持物位置与手部可见性，读取持有者公开的 `actions_and_stuff` 标记。普通玩家按 `context.is_first_person` 分配两种姿势。没有复制第三方模型、动画、控制器或贴图，也没有覆盖全局 `player.entity.json`。

**复测。** 使用 `python work/atrium/hoetest.py` 对照七种材料的普通与效率附魔锄头，检查原版物品 ID、附魔、单次耐久和土径状态。使用 `npm run test:addons` 核对各包归属、纹理引用和持姿分支。

**客户端仍需验证。** 先单独启用 CTM，再把 CTM 资源包放在 Actions & Stuff 上方试一次。使用同一把锄头交替耕作原版草方块与连纹土径，检查第一、第三人称握点、刃尖轨迹、切槽、连续耕作与附魔光效。若第三方包的同名挂件优先生效，实际持姿会取决于该包。隔离服和离线投影都不能代替游戏画面。此版本没有新物品和存档状态，退回配套的 CTM 1.2.2 可恢复之前的原版持物显示。

### 1.3.1 的轨迹检查漏掉了什么

CTM 1.3.1、生活装饰 2.4.1 和本地开发版 1.14.1 根据两段录像计算挂件与手臂的局部变换。原版静止时锄刃左缘约在 1280 像素宽画面的第 975 像素，1.3.0 约在第 903 像素。修正握姿后，旧测试抽取 608 个进度点比较原生和脚本两套轨迹。两者之间最大投影差约 1.2 像素，玩家仍能看到跳帧、重影或锄头消失。

这个检查没有覆盖相邻画面的位移、父骨和挂件在实际客户端的求值顺序，以及切槽和连续挥动时的中断。旧曲线采用平方根起手，极短时间内位移很大。脚本还可能在原生挥动结束后从旧进度恢复。两者都值得消除，现有证据无法把全部画面问题归因于其中一个。下面的版本已移除旧生成器和投影检查。

### 1.3.2 用 Blockbench 关键帧驱动两种地面的挥锄

适用于 CTM 1.3.2、生活装饰 2.4.2 和本地开发版 1.14.2。测试环境为基岩版 26.71、BDS 1.26.71.1 和 `@minecraft/server` 2.13.0-beta。

- 对照 [Java 的第一人称持物实现](https://github.com/mahtomedi/minecraft/blob/main/src/main/java/net/minecraft/client/renderer/ItemInHandRenderer.java#L271-L296)和 [Java 1.20.4 手持物模型](https://github.com/misode/mcmeta/blob/1.20.4-assets/assets/minecraft/models/item/handheld.json)，把静止握姿与挥动分开。前一个链接是相邻版本的公开代码。参考本机 Actions & Stuff 的挂件、持姿与动作分工，未引入第三方玩家定义和动画资源。
- 在 [Blockbench 源文件](../../sources/blockbench/hoe.bbmodel)里手工制作 0.30 秒动作。位置和旋转各有 9 个关键帧，使用 Catmull-Rom 插值，第一帧与最后一帧都为零偏移。预览模型用下界合金锄的像素方块表现轮廓。游戏中七种材料各自使用当前资源栈的贴图和单个纹理网格。
- 原版草地、挖掘和空挥都可能产生[玩家挥动进度](https://github.com/Mojang/bedrock-samples/blob/v1.26.70.3/resource_pack/entity/player.entity.json#L100-L107)。当时的挂件控制器用它触发一次动作，交给引擎自行播放。独立骨骼上的 Molang 只处理玩家[默认第一人称攻击变换](https://github.com/Mojang/bedrock-samples/blob/v1.26.70.3/resource_pack/animations/player_firstperson.animation.json#L3-L20)的叠加问题，挂件不再用进度查表。其他玩家动作、第三人称和 Actions & Stuff 走各自的持姿分支。
- [土径交互脚本](../../packs/BP/scripts/terrain_placement.js)保留原方块与物品检查，耕地成功后仅调用一次 [playAnimation](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/playanimationoptions)。动作结束、出现原生挥动或换成其他物品 ID 时停止。连续使用同名锄头时无法仅凭物品 ID 区分槽位。原版手臂与挂件的第一人称动作使用同一份导出关键帧。第三人称和 Actions & Stuff 保留原有主姿势，插值随新动作统一。
- 不替换玩家实体、物品 ID 或瞄准中的土径。更换其他持物资源包可能改变同名挂件的优先级。回退时使用配套 1.3.1 包和对应测试世界备份，已有存档没有新增迁移步骤。

**编辑和检查。** 用 Blockbench 打开源文件，编辑 `mzc_arm` 轨道，导出 Bedrock 动画。也可使用 [Blockbench MCP 的本地模式](https://github.com/jasonjgardner/blockbench-mcp-plugin/blob/97a8a80d3a37bf95c5e136d93d2c7da399fff753/headless/README.md)调用 `bbmodel_export_bedrock_animation`。使用同名导出文件时执行以下命令。

```powershell
python tools/build_hoe_motion.py dist/blockbench-hoe/hoe.stroke.animation.json --write
python tools/check_hoe_pose.py
npm run addons
npm run test:addons
```

[导入工具](../../tools/build_hoe_motion.py)只复制已有关键帧并保留分视角条件。若改动时间点，同时调整第三人称和 Actions & Stuff 的对应键。[静态检查](../../tools/check_hoe_pose.py)核对单网格、骨骼层级、触发分支、关键帧一致性和收尾。MCP 模型检查通过，已查看五个姿势的渲染。BDS 分别加载 CTM 加 3D 和生活装饰，每套由两名模拟玩家完成 16 次耕作回归。庭园副本验证了八个关键方块。

**校验边界。** [Mojang 26.70.3 的模式文件](https://github.com/Mojang/bedrock-schemas/tree/v1.26.70.3/schemas)可检查动画和控制器文档外层。模型数值向量、挂件中的映射和条件会产生类型提示，同类提示也能在该版原版长矛、蜜蜂、弓与钻石头盔上复现。保留[微软挂件示例](https://learn.microsoft.com/en-us/minecraft/creator/documents/attachables)支持的写法。尚未在客户端验证新版本的实际观感。复测时用同一把锄头在两种地面交替锄地，检查连续点击、快速换槽、空挥、附魔、窄臂皮肤、第三人称及叠加 Actions & Stuff 的情况。

### 1.3.3 第一人称和第三人称都看不见锄头

CTM 1.3.2 的客户端实测中，两种视角都看不见锄头。修正在 CTM 1.3.3、生活装饰 2.4.3 和本地开发版 1.14.3 交付。基岩版 26.71 的内容日志提供了两条独立线索。此前的模型检查只覆盖了 Blockbench 工程，隔离服也不会编译客户端的持物动画。

1. 七个挂件各有两行跨实体读取失败，合并后的脚本又各报一次，合计 21 条 Molang 错误。客户端要求 `??` 左侧是直接变量，不能是 `(c.owning_entity -> v.attack_time)` 这样的表达式。按照[原版长矛](https://github.com/Mojang/bedrock-samples/blob/v1.26.70.3/resource_pack/animations/spear.animation.json#L3-L18)和 [Oreville 的挂件示例](https://guides.orevillestudios.com/Creators-23fd7015059881aa8dd8cecb7f948f58)，直接读取玩家的公开变量。玩家动画自身的 `v.actions_and_stuff ?? 0.0` 仍使用直接变量。
2. 土径动作另报一次 `Precomputed cubic interpolation requires keyframes have constant data`。原先把视角分支写进了 14 个 Catmull-Rom 关键帧，导致整段动画无法预计算。[导入工具](../../tools/build_hoe_motion.py)现在将挂件的关键帧转成 JSON 数字，只给固定值保留曲线插值。玩家手臂的条件表达式使用普通数组和线性插值。两者共用九个姿势和相同的时间点，中间运动可能略有不同。

这次保留五骨层级和贴图绑定，日志没有证明子骨不能显示网格。用[静态检查](../../tools/check_hoe_pose.py)回查旧包能检出这两类问题，新包对同样的规则均无命中。此检查不替代客户端编译和显示验证。

**复测顺序。** 重新加载世界，先不操作方块，用普通锄头检查两种视角下的静止显示，再检查附魔锄头和切槽。交替耕作原版草方块和连纹土径，核对内容日志没有新增上述错误。叠加 Actions & Stuff 的情况单独测试。若日志已清空但仍不可见，再对照直接绑定手槽的单骨结构。此修订未变更方块或存档数据。需要回退时使用配套包和对应存档备份。

### 1.3.4 从能显示的单骨模型排查持物消失

CTM 1.3.3 修正了客户端日志里的两种编译错误，玩家复测时两个视角仍看不到锄头。由此只能确认那两项修正不足以恢复显示。这一轮将 CTM 升至 1.3.4、生活装饰升至 2.4.4、本地开发版升至 1.14.4。基岩版 26.71 和脚本模块保持不变。

**参考包核查。** 本机参考包为 Actions & Stuff 1.13.0 RTX V1.1。沿下界合金锄的挂件检查渲染控制器，3D Tools 开关同时选择几何和贴图。关闭时，手槽绑定骨直接携带一个纹理网格。开启时，独立的立体锄头由该骨下的 9 个立方体构成，使用配套图集。挂件用 `c.is_first_person` 区分两套持姿，挥动轨道另行驱动手臂和持物骨骼。这里仅参考分工，没有引入该包的几何、贴图和动画。

1. 将[游戏模型](../../packs/RP/models/entity/mzc/ctm/hoe.geo.json)恢复到 1.3.1 备份。唯一骨骼 `mzc_hoe` 同时声明 `binding` 和 `texture_meshes`，与[原版长矛的绑定方式](https://github.com/Mojang/bedrock-samples/blob/v1.26.70.3/resource_pack/models/entity/spear.geo.json)相同。保留 1.3.1 的第一人称静止姿势和原来的第三人称持姿，继续使用修正后的持有者变量读取方式。
2. [七个挂件](../../packs/RP/attachables/mzc/ctm)按视角直接分发持姿，另有 Actions & Stuff 兼容分支。撤下五骨补偿和独立挥动控制器。普通草地、挖掘和空挥跟随玩家，连纹土径只触发一次[玩家手臂动作](../../packs/RP/animations/mzc_ctm_till.animation.json)。两种地面的动作幅度可能有差异。把手臂关键帧再放到已经跟随手臂的锄头上会叠加位移。
3. 用 `python tools/build_hoe_motion.py` 直接核对[源工程](../../sources/blockbench/hoe.bbmodel)，也可传入 Blockbench 的 Bedrock 动画导出文件。加 `--write` 只更新土径动作的 `rightarm` 轨道。[检查脚本](../../tools/check_hoe_pose.py)要求绑定与网格在同一根骨上，持姿不读取攻击进度，手臂仍有九个手工关键姿势。

**验证边界。** 已核对几何与 1.3.1 一致、土径挥动与 1.3.3 一致，两个组合各通过 16 次服务端耕作。仍需在客户端先单独启用 CTM 确认两种视角的静止显示，再对照原版草方块与连纹土径的动作，最后检查与 Actions & Stuff 叠加的情况。没有新存档状态，回退使用同版配套包和测试世界备份。

### 1.4.0 让草方块和连纹土径共用第一人称挥锄动作

CTM 1.4.0、生活装饰 2.5.0 和本地开发版 1.15.0 保留 1.3.4 的单骨挂件，增加玩家第一人称控制器分支。验证环境为 Bedrock 26.71、BDS 1.26.71.1 和 `@minecraft/server` 2.13.0-beta。

**复现与原因。** 用同一把锄头交替耕作草方块和连纹土径。1.3.4 的挂件只显示持姿，前者沿用游戏手臂动作，后者由脚本在耕作成功后播放手工动作。隔离服记录显示，原版草方块在变成耕地的同一刻产生一次 `UseItem` 挥动，自定义土径没有该事件。用脚本给原版再补一次挥动容易让两段动作重叠。仅把控制器挂到单骨挂件上也无法直接驱动玩家的 `rightarm`。

**控制器与关键帧。** [原版玩家](https://github.com/Mojang/bedrock-samples/blob/v1.26.70.3/resource_pack/entity/player.entity.json#L144-L147)已经注册了 `first_person_attack_rotation_item`。在核对的[原版控制器](https://github.com/Mojang/bedrock-samples/blob/v1.26.70.3/resource_pack/animation_controllers/player.animation_controllers.json#L77-L98)中，普通攻击只调用 `first_person_attack_rotation`，没有使用前一个别名。利用[按标识符覆盖资源](https://learn.microsoft.com/en-us/minecraft/creator/documents/overwritingassets)可以保留玩家实体和根控制器。

1. 在[独立控制器文件](../../packs/RP/animation_controllers/mzc_ctm_player_hoe.animation_controllers.json)中覆盖 `controller.animation.player.first_person_attack` 的普通分支。主手匹配七种原版锄头时选择已注册的物品动画，其他物品继续走原版手臂动画，两条条件互斥。保留原版 VR 状态和切换条件。
2. [手工动作](../../sources/blockbench/hoe.bbmodel)由[导入工具](../../tools/build_hoe_motion.py)一次写入[两条玩家动画](../../packs/RP/animations/mzc_ctm_till.animation.json)。原版入口按玩家的 `v.attack_time` 推进，土径入口在脚本确认耕作后播放 0.30 秒，出现原生攻击或切换工具时停止。两者在普通第一人称下共用九个时间点、相同的位移和旋转及线性插值。挥动速度改变时，原版入口仍跟随游戏进度。没有生成额外姿势，也没有使用脚本逐帧控制模型。
3. 原版草方块的交互、权限、耐久和掉落留给游戏。挂件仍只处理持姿。第三人称沿用原版与脚本原有分工。控制器按物品识别原生挥动，因此持锄挖掘和空挥也会用这套动作。覆盖同名控制器、物品动画或玩家实体的资源包可能改变结果，尤其是带自有玩家控制器的 Actions & Stuff。

**复测。** 改动关键帧后运行 `python tools/build_hoe_motion.py --write`，再执行 `python tools/check_hoe_pose.py` 和 `npm run test:addons`。检查控制器互斥、七种物品、VR 分支、九个关键姿势和分包归属。使用[耕作回归测试](../../work/atrium/hoetest.js)分别验证 CTM 加 3D 和生活装饰。每套完成 32 次耕作，其中草方块 16 次原生挥动，连纹土径 0 次原生挥动。检查普通和附魔工具、侧面使用、创造模式、无效目标、耐久、物品 ID 和相邻土径状态。服务端结果无法证明客户端最终画面。实机需在同一视野下交替锄地，再检查快速切槽、其他工具、第三人称和资源包优先级。游戏升级时重新核对玩家动画别名。回退使用配套的 1.3.4 包和对应备份，本次没有新增存档状态。

## 复测与回退

1. 执行 `node work/atrium/capcheck.cjs`，验证 274,432 种玻璃邻接组合，逐面核对石英映射，抽样检查土径权重。执行 `npm run test:addons` 核对图集路径和分包归属。
2. 使用隔离 BDS 运行 [terraintest.py](../../work/atrium/terraintest.py)。临时世界验证直接放置、铲土、锄地、上方遮挡、拆除邻居、单台阶与双层切换以及三层立柱。另用模拟玩家验证精准采集，错误工具挖双层石英无掉落，精准采集镐仍掉两个原版石英台阶，剩一次耐久的锄头在耕作后损坏。
3. 在测试种子 161227 的村庄附近检查 X 160–303、Z 752–895、Y 36–155。首次加载 81 个区块，靠近前有 1,585 格自定义土径和 1 格原版土径。模拟玩家靠近后为 1,586 和 0，矮草均为 2,814 株。未在客户端核对实际着色、声音或透明面。
4. 在黑曜石底板上分别铺设 9×9 的原版和自定义土径，以强度 3 爆炸。单次原版炸掉 53 格并掉落 18 份泥土，自定义炸掉 51 格并掉落 22 份泥土，均未掉落自定义物品。爆炸有随机性，该对照只验证掉落类型和衰减现象。普通活塞均能推动一格，推动后两者各自保留原 ID。
5. 使用旧世界前备份存档。切换或停用不同组合时恢复备份，避免原包无法识别新增 ID。无需删除区块。

参考 [微软自定义方块图集示例](https://learn.microsoft.com/en-us/minecraft/creator/documents/addcustomdieblock)、[方块材质实例](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/blockreference/examples/blockcomponents/minecraftblock_material_instances)、[放置后事件](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/playerplaceblockafterevent)、[列搜索特征](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/featuresreference/examples/features/minecraft_search_feature)和 [OptiFine CTM 规则](https://github.com/sp614x/optifine/blob/master/OptiFineDoc/doc/ctm.properties)。
