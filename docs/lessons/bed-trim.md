# 为什么床架装上床后会变浅

适用于基岩版 26.70，独立 CIT 1.0.2（`@minecraft/server 2.12.0`）、生活装饰 2.5.2（`2.13.0-beta`）、暖木陈列馆 2.5.2 和星灯雪镇 1.4.3。

## 定位

在同一光源旁并排放两张同款、同朝向的床架，手持原版床点其中一张，比较床柱与床尾横梁。用剪刀取下床后，空架应恢复原有外观。

[装床脚本](../../packs/BP/scripts/beds.js)把两格空架换成两格原版床，以便玩家正常睡觉。木架和铁艺外饰由 `mzc:bed_trim` 实体继续显示。核对[空架方块](../../packs/BP/blocks/bed_1.json)的贴图表和[装床后的实体](../../packs/RP/entity/bed_trim.entity.json)发现，六款都共用对应的 `cit_bed_N` 贴图，没有换成浅色款。原先的空架方块有侧面明暗和环境遮蔽，实体走另一套光照。光照差异是可能原因，客户端还需对照。

## 恢复原图颜色

生活装饰 2.5.1 和独立 CIT 1.0.1 给装床后的实体加了 0.86 倍的灰色乘色。该做法只压暗外框，放灯或切换时间仍会影响明暗。2.5.2 和独立 CIT 1.0.2 按两种状态分别处理。

- 空架的 `*` 和 `mat0` 都关闭 `face_dimming`，并将 `ambient_occlusion` 设为数值 0.0。参见 [1.21.130 材质变更](https://www.minecraft.net/en-us/article/minecraft-1-21-130-bedrock-changelog)和[方块材质字段](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/blockreference/examples/blockcomponents/minecraftblock_material_instances?view=minecraft-bedrock-stable)。不改背包图标、模型、两格碰撞和方块光照等级。
- 已安装的外框恢复 `entity_alphatest`，在[专用控制器](../../packs/RP/render_controllers/mzc_bed_trim.render_controllers.json)删除乘色并启用 [ignore_lighting](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/visualreference/render_controller.v1.8.0?view=minecraft-bedrock-stable)。只有床架走该控制器。原版床单、枕头和房间继续正常受光，暗处外框可能显得更亮。
- [雪镇柔光](../../work/atrium/noel_materials.py)把六张床架专用 MERS 图统一设为 (0, 0, 255, 0)，即无金属度、无自发光、最高粗糙度、无次表面散射。原画不变。空架仍由方块管线绘制，灵动视效下的雾、曝光和场景调色仍可能影响最终画面。

## 复测

- 运行 `npm run addons` 和 `npm run test:addons`。[成品检查](../../tools/test_addons.py)核对两种包内的六款材质、同款贴图、控制器和发光设置。[雪镇检查](../../work/atrium/noel_visual_test.py)验证原图和 MERS 四个通道。
- 运行 `python tools/gallery.py` 和 `node --experimental-vm-modules work/atrium/roomcheck.mjs`。已核对 1,024 个展项和六款床架的两半模型。
- 运行 `python -B work/atrium/bedroomtest.py`。[小房间测试](../../work/atrium/bedroomtest.js)在临时副本内检查 8 张陈列床架，六款各四个朝向共 24 组放置、锁定、装床、拆回和移除均通过。
- 服务端不绘制画面。客户端仍需在普通画面和灵动视效下，比较正午、午夜和旁边增减火把时的同款空架与外框，确认木纹不再额外压暗、床品照常受光且床架不会照亮地面。旧存档无须转换床架。雪镇另建新世界，保留原世界即可回退。
