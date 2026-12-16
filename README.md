# 水野四季馆 · 花时漫游

[下载 1.0.0 地图与装饰包](https://github.com/TBQ4416/Mizuno-CIT-Seasons/releases/tag/v1.0.0) · [入馆指南](outputs/水野四季馆/入馆指南.txt) · [共同开发](CONTRIBUTING.md) · [验收记录](outputs/水野四季馆/验收记录.txt)

![水野四季馆钟楼与中庭的离线渲染](outputs/水野四季馆/Seasons_central.jpg)

从中庭的樱树和钟楼出发，沿环廊走过温室、鱼市、面包房、木作间、书院和玩具街。九个展区共有 23 座小建筑、1,059 款装饰陈列与十首分区配乐。手持指南针点击方块可打开地图、查展品、取材料或调整音量。潜行使用指南针可往返 128 × 128 格的筑梦庭院。

## 选择下载文件

需要基岩版 **26.70 或以上**。1.21.110 是内置水野工艺材质的版本。仅参观时导入地图即可，世界内已经启用了全部五个包。

| 文件 | 用途 |
| --- | --- |
| [Mizuno_Seasons_1.0.0.mcworld](https://github.com/TBQ4416/Mizuno-CIT-Seasons/releases/download/v1.0.0/Mizuno_Seasons_1.0.0.mcworld) | 导入完整展馆 |
| [Mizuno_CIT_1.2.7.mcaddon](https://github.com/TBQ4416/Mizuno-CIT-Seasons/releases/download/v1.0.0/Mizuno_CIT_1.2.7.mcaddon) | 在其他存档使用装饰，旧世界先备份 |
| [Mizuno_Seasons_Guide.html](https://github.com/TBQ4416/Mizuno-CIT-Seasons/releases/download/v1.0.0/Mizuno_Seasons_Guide.html) | 下载后用浏览器离线浏览全景、查找装饰、试铺玻璃和试听音乐 |
| [Mizuno_Seasons_Tour.mp4](https://github.com/TBQ4416/Mizuno-CIT-Seasons/releases/download/v1.0.0/Mizuno_Seasons_Tour.mp4) | 约 59 秒的 1080p 离线渲染短片 |
| [SHA256SUMS.txt](outputs/水野四季馆/SHA256SUMS.txt) | 核对四个发行文件 |

## 彩陶花窗馆

下图是琉璃露台十五扇天窗的开发版预览。[装饰包 1.2.8](https://github.com/TBQ4416/Mizuno-CIT-Seasons/blob/develop/outputs/水野四季馆/Mizuno_CIT_1.2.8.mcaddon) 直接使用 Mizuno 原包的 95 张玻璃连接贴图。从 1.2.7 升级时，旧天窗无需拆除重铺。

- 青色沿用 47 张原图，六个面都能向四周连接。
- 另外 12 色的顶面和底面用同款竖窗的四张原图。单格用 `3`，两格用 `2、0`，三格用 `2、1、0`，再加一格就在中间多用一张 `1`。
- 东西向单排会转向。成片时优先沿南北方向连接，保留每列间的窗棂。异色玻璃分别收边。

| 从露台向下看 | 从室内向上看 |
| --- | --- |
| ![琉璃露台俯视，彩色玻璃按列连纹](outputs/水野四季馆/Seasons_roof.jpg?v=1.2.8) | ![花窗馆内仰视，窗棂与花纹从下方可见](outputs/水野四季馆/Seasons_ceiling.jpg?v=1.2.8) |

## 参与制作

- [main](https://github.com/TBQ4416/Mizuno-CIT-Seasons/tree/main) 保存通过验收的稳定版本。[develop](https://github.com/TBQ4416/Mizuno-CIT-Seasons/tree/develop) 是共同开发分支。
- 玩家互动脚本与方块定义在 [packs/BP](packs/BP)，模型、贴图、动画和本地化在 [packs/RP](packs/RP)。
- [Blockbench 工程](outputs/1.2.5/Blockbench) 有 1,453 个编辑文件。使用 [回写工具](tools/edit_models.py) 将改动更新到当前包。
- [work/atrium](work/atrium) 包含建筑、地图生成、导览脚本、配乐、渲染器和测试程序。[开发指南](CONTRIBUTING.md) 介绍本地测试与打包方法。
- [sources](sources) 保留 Java 输入和历史移植脚本。原始资源包说明见 [Mizuno 的说明](outputs/1.2.5/Blockbench/Mizuno-原包说明.txt)。

原画与材质来自 Mizuno’s 16 Craft，相关权利归各自作者所有。使用或再分发前请阅读[原作者的说明及使用条款](outputs/1.2.5/Blockbench/Mizuno-原包说明.txt)，并保留署名和原始说明。仓库中的图片和短片为基于地图数据的离线渲染。最终画面以游戏客户端为准。
