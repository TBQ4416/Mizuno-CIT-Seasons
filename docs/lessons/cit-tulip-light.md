# 怎样只关闭郁金香花叶的环境光遮蔽

适用于基岩版 26.70 起的独立 CIT 1.2.1（`@minecraft/server` 2.12.0）和生活装饰 2.7.1（2.13.0-beta）。此调整由方块材质实现，服务端复测版本为 1.26.71.1。

## 从混色款检查

在同一堵墙旁摆放[红橙混色花箱](../../packs/BP/blocks/red_tulip_0a.json)和[壁挂款](../../packs/BP/blocks/red_tulip_0a_wall.json)。原先所有材质的 `ambient_occlusion` 都是 0.5。按[模型面](../../packs/RP/models/blocks/mzc/red_tulip_0a.geo.json)的 `material_instance` 追踪，默认槽和 `mat0`、`mat1` 属于箱体和土层。只改默认槽会遗漏花叶，统一改所有槽又会让木箱丢失遮蔽。混色款的两组交叉平面分别使用 `mat2` 和 `mat3`。

按[材质实例字段](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/blockreference/examples/blockcomponents/minecraftblock_material_instances?view=minecraft-bedrock-stable)将花朵贴图对应槽的 `ambient_occlusion` 设为数值 0.0。保留 `face_dimming`、箱体与土层的 0.5 以及原贴图。倾斜壁挂款沿用原有实体渲染，方块材质的环境光遮蔽只作用于方块模型。

## 复测

运行 `python -B tools/cit_tulip_ao.py --check`。[检查脚本](../../tools/cit_tulip_ao.py)逐面核对花叶平面和箱体。独立包与整包均通过 16 个方块 ID、64 个子模型和 24 个花叶材质槽的检查。客户端还需在日照和墙角阴影下观察两种花色及木箱明暗。没有新增或删除方块状态，已有花箱无需重新放置，回退到旧包会恢复旧光照。
