# 雪镇接入生活装饰后，怎样让随机木板沿用柔光材质

适用于星灯雪镇 1.1.0、生活装饰 2.5.0 和地图内的雪镇柔光 1.2.0。地图面向基岩版 26.70 及以上版本，生活装饰依赖 `@minecraft/server` 2.13.0-beta 和 `@minecraft/server-ui` 2.0.0。柔光图层由构建工具生成，不依赖脚本逐帧切换贴图。

## 从贴图路径复现

在[生活装饰地形图集](../../packs/RP/textures/terrain_texture.json)中查找 `oak_planks`。橡木板有 16 款底色，其中一款的路径是 `textures/blocks/oak_planks/3`。解开[独立柔光 1.1.8](../../outputs/水野四季馆/Mizuno_Craft_Soft_VV_1.1.8.mcpack)，找不到该路径的底色和对应的 `3.texture_set.json`。检查全部随机选项，249 条独立路径里有 231 条缺少配套柔光，迁移后的栅栏顶面另有 6 条。

只调资源包顺序无法补齐缺失的图层。[微软的纹理集规则](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/texturesetsreference/texturesetsconcepts/texturesetsintroduction?view=minecraft-bedrock-stable#resource-stack-behavior)要求同一纹理集引用的图片与定义放在同一包内。两个包里同名的纹理集也不会拼合。柔光原有地形图集还有 8 个键与整包不同，海带等 9 项动画的绑定也有差异。直接让旧图集覆盖生活装饰会丢掉变体配置。

## 保留整包选款规则

[雪镇柔光构建脚本](../../work/atrium/noel_materials.py)先检查生活装饰是否完整包含旧地形图集的键、方块定义及动画路径。检查通过后，地图内只让生活装饰提供这三张表。加载顺序为配乐、生活装饰、雪镇柔光。雪镇柔光沿用原柔光包的 UUID，保留灯光、水面和 2,789 套原有材质。独立柔光包保持原样。

新增路径在雪镇柔光里附带与生活装饰逐字节一致的底色，并通过[材质生成器](../../work/atrium/vv_materials.cjs)生成 MERS 和法线。MERS 的四个通道依次控制金属度、自发光、粗糙度和次表面散射，见[灵动视效资源包说明](https://learn.microsoft.com/en-us/minecraft/creator/documents/vibrantvisuals/vvresourcepacks?view=minecraft-bedrock-stable)。数字文件名会回退到父目录判断材质，让 `oak_planks/3` 采用木材参数，`gravel/1` 采用土石参数。睡莲透明占位图没有可见表面，省略法线。

## 复测与回退

1. 按[雪镇构建说明](../../CONTRIBUTING.md#雪镇内置装饰升级)打包。运行[成品检查](../../work/atrium/noel_delivery.py)时，`noel_materials.verify` 会读取世界里的资源包顺序、图集、原图和伴随贴图，核对图层尺寸、通道和亮度范围。
2. 离线构建得到 3,026 套纹理集，新增 237 张 MERS 和 236 张法线。抽查橡木板第 3 号图的粗糙度为 215 至 223，砂砾第 1 号图为 234 至 242，两者的金属度和自发光均为零。两种材质的参数已有区别。
3. 服务端加载测试不能验证客户端着色。仍需在支持灵动视效的设备上新导入地图，切换普通画面和灵动视效，检查木桥上不同木板的反光、海带动画、睡莲透明处及港口的水面，留意缺图、整片发亮或动画停帧。
4. 请将 1.1.0 作为新世界导入，保留原有个人存档。回退时打开原存档或重新导入 1.0.2，避免将新版生活装饰的方块和物品带回旧包。
