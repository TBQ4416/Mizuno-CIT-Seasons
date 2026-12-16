# 水野四季馆 · 花时漫游

[展馆 1.0.1](outputs/水野四季馆/Mizuno_Seasons_1.0.1.mcworld) · [装饰 1.2.8](outputs/水野四季馆/Mizuno_CIT_1.2.8.mcaddon) · [入馆指南](outputs/水野四季馆/入馆指南.txt) · [共同开发](CONTRIBUTING.md) · [验收记录](outputs/水野四季馆/验收记录.txt)

![水野四季馆钟楼与中庭的离线渲染](outputs/水野四季馆/Seasons_central.jpg)

从中庭的樱树和钟楼出发，沿环廊走过温室、鱼市、面包房、木作间、书院和玩具街。九个展区共有 23 座小建筑、1,059 款装饰陈列与十首分区配乐。手持指南针点击方块可打开地图、查展品、取材料或调整音量。潜行使用指南针可往返 128 × 128 格的筑梦庭院。

## 选择下载文件

需要基岩版 **26.70 或以上**。1.21.110 是内置水野工艺材质的版本。仅参观时导入地图即可，世界内已经启用了全部五个包。

| 文件 | 用途 |
| --- | --- |
| [Mizuno_Seasons_1.0.1.mcworld](outputs/水野四季馆/Mizuno_Seasons_1.0.1.mcworld) | 导入完整展馆 |
| [Mizuno_CIT_1.2.8.mcaddon](outputs/水野四季馆/Mizuno_CIT_1.2.8.mcaddon) | 在其他存档使用装饰，旧世界先备份 |
| [Mizuno_Seasons_Guide.html](https://github.com/TBQ4416/Mizuno-CIT-Seasons/releases/download/v1.0.0/Mizuno_Seasons_Guide.html) | 1.0.0 版离线导览，保留旧版天窗。新版导览可按[开发指南](CONTRIBUTING.md#全景导览与影片)生成 |
| [Mizuno_Seasons_Tour.mp4](https://github.com/TBQ4416/Mizuno-CIT-Seasons/releases/download/v1.0.0/Mizuno_Seasons_Tour.mp4) | 1.0.0 版参观短片，约 59 秒 |
| [SHA256SUMS.txt](outputs/水野四季馆/SHA256SUMS.txt) | 核对 1.0.1 地图与配套导览、1.2.8 装饰包和原参观短片 |

## 彩陶花窗馆

琉璃露台的十五扇天窗可从上下两面观察。装饰包 1.2.8 直接使用 Mizuno 原包的 95 张玻璃连接贴图。升级 1.2.7 的存档时，旧天窗可沿用已经保存的连接状态。

- 青色沿用 47 张原图，六个面都能向四周连接。
- 另外 12 色的顶面和底面用同款竖窗的四张原图。单格用 `3`，两格用 `2、0`，三格用 `2、1、0`，再加一格就在中间多用一张 `1`。
- 东西向单排会转向。成片时优先沿南北方向连接，保留每列间的窗棂。异色玻璃分别收边。

| 从露台向下看 | 从室内向上看 |
| --- | --- |
| ![顶面](outputs/水野四季馆/Seasons_roof.jpg) | ![底面](outputs/水野四季馆/Seasons_ceiling.jpg) |

## 参与制作

- [main](https://github.com/TBQ4416/Mizuno-CIT-Seasons/tree/main) 保存通过验收的稳定版本。[develop](https://github.com/TBQ4416/Mizuno-CIT-Seasons/tree/develop) 是共同开发分支。
- 玩家互动脚本与方块定义在 [packs/BP](packs/BP)，模型、贴图、动画和本地化在 [packs/RP](packs/RP)。
- [Blockbench 工程](outputs/1.2.5/Blockbench) 有 1,453 个编辑文件。使用 [回写工具](tools/edit_models.py) 将改动更新到当前包。
- [work/atrium](work/atrium) 包含建筑、地图生成、导览脚本、配乐、渲染器和测试程序。[开发指南](CONTRIBUTING.md) 介绍本地测试与打包方法。
- [sources](sources) 保留 Java 输入和历史移植脚本。原始资源包说明见 [Mizuno 的说明](outputs/1.2.5/Blockbench/Mizuno-原包说明.txt)。

原画与材质来自 Mizuno’s 16 Craft，相关权利归各自作者所有。使用或再分发前请阅读[原作者的说明及使用条款](outputs/1.2.5/Blockbench/Mizuno-原包说明.txt)，并保留署名和原始说明。仓库中的图片和短片为基于地图数据的离线渲染。最终画面以游戏客户端为准。
