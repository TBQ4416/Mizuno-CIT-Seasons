# 为什么床架装上床后会变浅

适用于基岩版 26.70，独立 CIT 1.0.1（`@minecraft/server 2.12.0`）、生活装饰 2.5.1（`2.13.0-beta`）、暖木陈列馆 2.5.1 和星灯雪镇 1.4.2。

## 定位

在同一光源旁并排放两张同款、同朝向的床架，手持原版床点其中一张，比较床柱与床尾横梁。用剪刀取下床后，空架应恢复原有外观。

[装床脚本](../../packs/BP/scripts/beds.js)把两格空架换成两格原版床，以便玩家正常睡觉。木架和铁艺外饰由 `mzc:bed_trim` 实体继续显示。核对[空架方块](../../packs/BP/blocks/bed_1.json)的贴图表和[装床后的实体](../../packs/RP/entity/bed_trim.entity.json)发现，六款都共用对应的 `cit_bed_N` 贴图，没有换成浅色款。空架方块有侧面明暗和环境遮蔽，实体走另一套光照。光照差异是可能原因，客户端还需对照。

## 只调整装床后的外框

保留贴图、床品和方块定义。选用内置的 `entity_alphatest_change_color` 材质，在[床架渲染控制器](../../packs/RP/render_controllers/mzc_bed_trim.render_controllers.json)里将红绿蓝系数都设为 0.86，透明度为 1。按[微软材质文档](https://learn.microsoft.com/en-us/minecraft/creator/documents/material-files?view=minecraft-bedrock-stable)的 `USE_COLOR_MASK` 规则，原图透明度决定乘色比例。六张贴图都完全不透明，所以校正覆盖整个外框。保留场景光照，只应用一次校正。0.86 是本版的初始取值，不代表各个角度的屏幕亮度都降低相同比例。

## 复测

- 运行 `npm run addons` 和 `npm run test:addons`。[成品检查](../../tools/test_addons.py)核对独立包和整包中的材质、六款贴图、透明通道和乘色设置。
- 运行 `python tools/gallery.py` 和 `node --experimental-vm-modules work/atrium/roomcheck.mjs`。暖木馆目录有 1,024 项，整包还有 20 个单独核对的地形方块。六款床架都应列在目录里。
- 运行 `python -B work/atrium/bedroomtest.py`。[小房间测试](../../work/atrium/bedroomtest.js)在临时副本中检查 8 张陈列床架，逐款验证 4 个朝向的放置、锁定、装床、拆回和移除。本版已通过 8 张陈列床架和 24 组装拆测试。服务端不绘制画面。
- 实机分别在普通画质和灵动视效下，固定视角、光源与时间，比较装床前后的深色木柱、浅色横梁和金属边。若某一画质下偏暗，先检查叠加材质包是否覆盖床架控制器、贴图或透明通道。调整时只改专用控制器，避免同时影响空架。
