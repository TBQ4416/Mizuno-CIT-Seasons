# 雪镇随机木板、装饰和灯具怎样共用柔光材质

适用于星灯雪镇 1.2.1 至 1.4.3、生活装饰 2.5.0 至 2.5.2 和地图内的雪镇柔光 1.2.1 至 1.2.4。地图面向基岩版 26.70 及以上版本，生活装饰依赖 `@minecraft/server` 2.13.0-beta 和 `@minecraft/server-ui` 2.0.0。柔光图层由构建工具生成，不依赖脚本逐帧切换贴图。

## 独立水野材质与柔光

适用于水野材质包和水野柔光 1.3.0、生活装饰 2.9.0。水野材质以基岩版 1.21.110 移植版为基础，柔光面向 26.70 及以上版本。两款独立材质均为纯资源包，无脚本依赖，整包使用 Script API 2.13.0-beta。

**怎样判定整包是否包含随机纹理完整版 1.2.0。** 先按路径统计 `terrain_texture.json` 中各个 `variations` 选项，再比较权重、动画和图片。原版 140 个地形键、223 条随机路径、42 条动画和 56 项方块表记录均在整包中。134 个地形键相同，五个台阶键增加石头随机变化，睡莲改由 3D 模型控制。两种下界木板各 16 张底色已经调色。整包共有 249 条随机路径，保留了该版本的全部路径，不能凭路径断言两个包逐像素相同。

**为何要分别提取图集和底图。** 只按图集选图会漏掉界面、实体与未引用的方块底图。只按本地图集键筛选动画也会漏掉游戏内置键。用[原始 1.21.110 资源包](../../work/atrium/inputs/original.mcpack)锁定文件范围、图标与语言列表，从共用源取图，加入非模型专用的随机变体。保留全部原版动画和两条幽匿动画。排除三张模型专用睡莲贴图，恢复平面睡莲 3 比 4 权重，3D 与整包仍使用包含第三种开花造型的模型。见[提取规则](../../tools/material_packs.py)。

**怎样复测。** 运行 `npm run addons` 和 `npm run test:addons`，检查[独立模块与整包的共同键](../../tools/test_addons.py)。两个独立材质均有 148 个地形键、246 条随机路径和 44 条动画。普通版保留 1.2.0 全部 3,944 个文件路径，增加石头、末地石和幽匿的 22 张图。柔光版从这份普通版直接生成 [PBR 与光照](../../tools/soft_materials.py)，实测 3,059 套纹理集。回读安装包逐项核对底色字节、MERS、法线尺寸及纹理集引用。灵动视效设置遵循[微软资源包说明](https://learn.microsoft.com/en-us/minecraft/creator/documents/vibrantvisuals/vvresourcepacks?view=minecraft-bedrock-stable)。

以上结果来自离线检查。客户端仍需核对木板颜色、水草动画、平面与立体睡莲、灵动视效下的水面和下界发光材质。普通版沿用随机纹理 1.2.0 的 UUID，柔光版沿用旧柔光 1.1.8 和雪镇内置柔光 1.2.4 的 UUID。安装前保留旧包和世界备份，回退时恢复原组合。星灯雪镇沿用独立发行存档，无需重新导入新柔光。

## 从贴图路径复现

在[生活装饰地形图集](../../packs/RP/textures/terrain_texture.json)中查找 `oak_planks`。橡木板有 16 款底色，其中一款的路径是 `textures/blocks/oak_planks/3`。解开[独立柔光 1.1.8](../../outputs/水野四季馆/Mizuno_Craft_Soft_VV_1.1.8.mcpack)，找不到该路径的底色和对应的 `3.texture_set.json`。检查全部随机选项，249 条独立路径里有 231 条缺少配套柔光，迁移后的栅栏顶面另有 6 条。

只调资源包顺序无法补齐缺失的图层。[微软的纹理集规则](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/texturesetsreference/texturesetsconcepts/texturesetsintroduction?view=minecraft-bedrock-stable#resource-stack-behavior)要求同一纹理集引用的图片与定义放在同一包内。两个包里同名的纹理集也不会拼合。柔光原有地形图集还有 8 个键与整包不同，海带等 9 项动画的绑定也有差异。直接让旧图集覆盖生活装饰会丢掉变体配置。

## 保留整包选款规则

[雪镇柔光构建脚本](../../work/atrium/noel_materials.py)先检查生活装饰是否完整包含旧地形图集的键、方块定义及动画路径。检查通过后，地图内只让生活装饰提供这三张表。1.2.1 的资源包优先级从高到低为配乐、雪镇柔光、生活装饰。雪镇柔光沿用原柔光包的 UUID，保留灯光、水面和 2,789 套原有材质。独立柔光包保持原样。

新增路径在雪镇柔光里附带与生活装饰逐字节一致的底色，并通过[材质生成器](../../work/atrium/vv_materials.cjs)生成 MERS 和法线。MERS 的四个通道依次控制金属度、自发光、粗糙度和次表面散射，见[灵动视效资源包说明](https://learn.microsoft.com/en-us/minecraft/creator/documents/vibrantvisuals/vvresourcepacks?view=minecraft-bedrock-stable)。数字文件名会回退到父目录判断材质，让 `oak_planks/3` 采用木材参数，`gravel/1` 采用土石参数。睡莲透明占位图没有可见表面，省略法线。

## 1.2.1 如何补齐自定义装饰

1.2.0 已声明 PBR，生成材质时却跳过了 `textures/blocks/mzc/`。按地形图集去重后，该目录有 2,034 张底色。1,985 张没有纹理集，另 49 张用了生活装饰的发光贴图，绿色通道峰值达到 255。只检查清单或随机木板会漏掉这两种问题。

1.2.1 在雪镇柔光包中补齐 1,985 套 MERS，新增的这些贴图不自发光。按材质分类后，1,038 张使用微弱法线，横纵通道偏离中性值 128 最多 7。连接玻璃、画中文字和透明轮廓等保留平面，避免边沿出现假凹凸。其余 49 张沿用装饰原有的 MER。只把非零自发光按 37/255 缩放并保留最小值 1，金属度、粗糙度和原有发光位置不变。雪镇柔光包优先提供这 49 套同名纹理集，同时让生活装饰继续提供模型、界面和动画绑定。

[雪原群系](https://github.com/Mojang/bedrock-samples/blob/main/resource_pack/biomes/ice_plains.client_biome.json)指定了 `minecraft:cold_color_grading`。按[微软调色说明](https://learn.microsoft.com/en-us/minecraft/creator/documents/vibrantvisuals/colorgradingtonemappingcustomization)在[地图调色配置](../../work/atrium/noel_grading.py)中沿用该标识，保留色温，降低中间调对比度和饱和度，开启高光调节并将增益设为 0.96。此处不改变降雪和方块光照等级。

本机 Creator Tools 0.23.1 的旧水面和点光源规则会误报两个既有字段。[水面说明](https://learn.microsoft.com/en-us/minecraft/creator/documents/vibrantvisuals/watercustomization)从 1.26.0 起支持 `biome_water_color_contribution`，[灯光说明](https://learn.microsoft.com/en-us/minecraft/creator/documents/vibrantvisuals/lightingcustomization)从 1.21.120 起使用 `local_lighting/local_lighting.json`。两份文件都与独立柔光包逐字节一致。

## 1.2.1 复测与回退

1. 按[雪镇构建说明](../../CONTRIBUTING.md#雪镇内置装饰升级)打包。运行[成品检查](../../work/atrium/noel_delivery.py)时，`noel_materials.verify` 会读取世界里的资源包顺序、图集、原图和伴随贴图，核对图层尺寸、通道和亮度范围。
2. 成品中应有 5,060 套纹理集，包括先前 3,026 套和 2,034 套自定义方块材质。先前的随机贴图等新增了 237 张 MERS 和 236 张法线。抽查橡木板第 3 号图的粗糙度为 215 至 223，砂砾第 1 号图为 234 至 242，两者的金属度和自发光均为零。两种材质的参数已有区别。
3. 服务端加载测试不能验证客户端着色。仍需在支持灵动视效的设备上新导入地图，切换普通画面和灵动视效，检查木桥上不同木板的反光、海带动画、睡莲透明处及港口的水面，留意缺图、整片发亮或动画停帧。
4. 请将 1.2.1 作为新世界导入，对照 1.2.0 查看雪幕剧场的吊灯和雪地、球壳青色连接玻璃与彩陶墙面。回退时打开原存档或重新导入 1.2.0。

## 1.2.4 如何增强灯芯泛光并保留雪地层次

在 1.2.3 的雪幕剧场门口，对比吊灯、木梁和门外积雪，再把指南针的「参观设置 → 场景时间」从「夕阳」切到「夜色」。上一版把 49 张装饰发光贴图的峰值统一限制在 37/255 以内，小面积火苗也受影响。单改调色会连带改变浅色木材和积雪。只写全局光照也会受到[群系专用光照](https://learn.microsoft.com/en-us/minecraft/creator/documents/vibrantvisuals/lightingcustomization)的覆盖。

雪镇柔光 1.2.2 用[发光曲线](../../work/atrium/noel_glow.py)分别调整 55 张原版和 34 张自定义 MER 或 MERS 的绿色通道。装饰火苗的峰值从 37 调至 144，装饰灯笼从 37 调至 124，海晶灯从 23 调至 52。零值保持为零，避免灯框也发亮。光晕由[灵动视效的渲染管线](https://learn.microsoft.com/en-us/minecraft/creator/documents/vibrantvisuals/introvibrantvisuals)根据光照和曝光呈现。上述数值是贴图通道值，不能推算屏幕上光晕的半径。

[雪镇群系配置](../../work/atrium/noel_grading.py)在 `minecraft:ice_plains` 绑定四个独立标识，分别控制方向光、[天空散射](https://learn.microsoft.com/en-us/minecraft/creator/documents/vibrantvisuals/atmosphericscustomization)、调色和[体积雾](https://learn.microsoft.com/en-us/minecraft/creator/documents/vibrantvisuals/volumetricfoglightshaftscustomization)。保留水面和水下环境音。正午日光为暖白，日落转杏金，午夜提高银蓝月光和月亮周围的散射。天空曲线首尾同色，防止跨正午时跳变。地面附近的雾偏灰蓝，从 Y=60 起下降，到 Y=128 消散。客户端群系不修改天气和积雪规则。

### 校验与复测

- 本机 Creator Tools 0.23.1 与 Bedrock Schemas 1.26.60 的规则仍将环境光和天空强度视为常量。微软光照文档说明从 1.26.0 起可用关键帧。保留曲线，按每个时间点单独校验数值，两套规则均通过。Creator Tools 的旧点光源规则不认 `minecraft:local_light_settings`，此项用 Bedrock Schemas 校验。后者把雾标识要求为布尔值，此处沿用游戏自带雪原的字符串类型，并用 Creator Tools 的雾规则检查。
- 对 1.2.3 底图运行[更新步骤](../../CONTRIBUTING.md#雪镇内置装饰升级)。[成品对比脚本](../../work/atrium/noel_visual_test.py)实测 89 张发光图仅绿色通道发生变化，日月曲线、群系引用和水面引用均通过检查。世界数据库、行为包和配乐逐文件一致。服务端重载核对 19,570 个模型，九馆、天气切换和舞会流程通过。
- 客户端观感仍需实机确认。对照旧世界，在同一视频设置下检查午后雪纹、夕阳边缘、夜间月晕和远处树梢，再从水晶球观景台观察雾层。确认灯框仍暗，关闭的灯没有光晕。另行导入新版，回退时打开原存档即可。

## 1.2.5 水面像灰板时先检查什么

用灵动视效斜看水面，观察水底的灯和天空倒影。准星可能落在隔着水的装饰玻璃上，不能只按准星提示判断。1.2.4 沿用了关闭程序波的配置。它有动画法线，但静水灰度版的粗糙度均值约 86/255，流水灰度版约 87/255，高于本机原版的约 22 和 15。大面积模糊的倒影和重复的细纹都可能加重灰板感。只调水底焦散无法改变水面波纹。

[水体生成器](../../work/atrium/noel_water.py)把四套水面材质的粗糙度收在 57 至 65 之间。法线平滑时只在每一帧内部循环取样，以免把下一帧的内容混进来。保留水野底色、透明度、帧序和普通模式水色，给灵动视效另配六层慢速浅波，降低悬沙和溶解有机物浓度。见[微软水体参数](https://learn.microsoft.com/en-us/minecraft/creator/documents/vibrantvisuals/watercustomization)。保留一定粗糙度，让灯光倒影仍有柔和的边缘。水面改动不涉及玻璃和冰。

雪天用 `distance.weather` 和 `volumetric.density.weather`，只在降水时提高低空雾密度。后者从 Y=66 起减淡，到 Y=124 消散。晴天沿用 1.2.4 的密度曲线。无需命令叠加雾层，也不改群系的积雪规则。Creator Tools 0.23.1 尚未收录天气体积雾及水色混合参数，字段按 [Mojang 雾格式](https://mojang.github.io/bedrock-samples/Fogs.html)和[微软雾参考](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/fogsreference/fogs)核对。

运行 `python -B work/atrium/noel_delivery.py retexture check weather` 和 `python -B work/atrium/noel_visual_test.py`。已核对两套静水各 32 帧、两套流水各 16 帧的尺寸、接缝和变化，水面不自发光。与 1.2.4 逐文件对比，有 32,300 项完全相同，17 项变化仅涉及水面、天气雾、群系引用和版本信息。服务端在雪原完成晴天、降水、转晴测试，手工雪层高度不变。客户端仍需对照旧世界检查斜视水面的灰白反光、灯影波动及远树在转晴后的清晰度。用新版新建世界，保留旧存档便可回退。

## 1.4.3 白天室内墙面和深色木梁泛白

在雪镇 1.4.2 开启灵动视效，晴天正午站在青墙与深木梁下，沿梁向远处看。反馈截图中，几种材质都蒙着灰蓝色。对照[雪镇群系参数](../../work/atrium/noel_grading.py)，晴天空气的最大雾密度为 0.039，Y=60 至 128 逐渐减淡，室内楼层仍在浓雾段。白天天空补光强度为 0.96。按[微软体积雾说明](https://learn.microsoft.com/en-us/minecraft/creator/documents/vibrantvisuals/volumetricfoglightshaftscustomization)与[天空间接光说明](https://learn.microsoft.com/en-us/minecraft/creator/documents/vibrantvisuals/lightingcustomization)，两者都可能降低室内对比度。仅凭截图无法区分各自的影响。只改床架材质也无法处理整间屋子的泛白。

雪镇柔光 1.2.4 把晴天雾密度上限降至 0.010，正午天空强度调到 0.82。保留雪天密度 0.103、午夜天空强度 0.88 和所有灯芯亮度。同一群系室内外共享晴天雾，夜间和室外也会更清透。六张[床架材质](bed-trim.md)另行处理。没有改墙面、木梁底色或全局曝光。

运行 `python -B work/atrium/noel_delivery.py retexture check weather` 和 `python -B work/atrium/noel_visual_test.py`。与 1.4.2 对比，32,345 个文件中有 29 个发生变化，世界数据库、导览、音频和其他材质保持一致。雪原服务端已通过晴天、降水、转晴测试，不能直接验证光照。客户端需同机位对比两版正午墙面、午夜灯光和下雪时远处的树线。用 1.4.3 新建世界并保留旧存档，回退时直接打开旧世界。
