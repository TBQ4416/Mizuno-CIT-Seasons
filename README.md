# 水野四季馆 · 花时漫游

[小房间测试图](outputs/水野四季馆/Mizuno_Gallery_1.2.11.mcworld) · [展馆 1.0.5](outputs/水野四季馆/Mizuno_Seasons_1.0.5.mcworld) · [装饰 1.2.11](outputs/水野四季馆/Mizuno_CIT_1.2.11.mcaddon) · [入馆指南](outputs/水野四季馆/入馆指南.txt) · [共同开发](CONTRIBUTING.md) · [验收记录](outputs/水野四季馆/验收记录.txt)

![水野四季馆钟楼与中庭的离线渲染](outputs/水野四季馆/Seasons_central.jpg)

从中庭的樱树和钟楼出发，沿环廊走过温室、鱼市、面包房、木作间、书院和玩具街。九个展区共有 23 座小建筑、1,059 款装饰陈列与十首分区配乐。手持指南针点击方块可打开地图、查展品、取材料或调整音量。潜行使用指南针可往返 128 × 128 格的筑梦庭院。

## 选择下载文件

需要基岩版 **26.70 或以上**。两张地图可分别导入，均已内置装饰包。完整的水野四季馆另带水野工艺材质 1.21.110 和配乐。

| 文件 | 用途 |
| --- | --- |
| [Mizuno_Gallery_1.2.11.mcworld](outputs/水野四季馆/Mizuno_Gallery_1.2.11.mcworld) | 暖木陈列馆，约 8 MB，进门即可试转 |
| [Mizuno_Seasons_1.0.5.mcworld](outputs/水野四季馆/Mizuno_Seasons_1.0.5.mcworld) | 导入完整展馆 |
| [Mizuno_CIT_1.2.11.mcaddon](outputs/水野四季馆/Mizuno_CIT_1.2.11.mcaddon) | 在其他存档使用装饰，旧世界先备份 |
| [Mizuno_Seasons_Guide.html](https://github.com/TBQ4416/Mizuno-CIT-Seasons/releases/download/v1.0.0/Mizuno_Seasons_Guide.html) | 1.0.0 版离线导览，保留旧版天窗。新版导览可按[开发指南](CONTRIBUTING.md#全景导览与影片)生成 |
| [Mizuno_Seasons_Tour.mp4](https://github.com/TBQ4416/Mizuno-CIT-Seasons/releases/download/v1.0.0/Mizuno_Seasons_Tour.mp4) | 1.0.0 版参观短片，约 59 秒 |
| [SHA256SUMS.txt](outputs/水野四季馆/SHA256SUMS.txt) | 核对小房间、1.0.5 地图与配套导览、1.2.11 装饰包和原参观短片 |

## 暖木陈列馆 · 小房间测试图

只想试装饰时，单独导入 [暖木陈列馆](outputs/水野四季馆/Mizuno_Gallery_1.2.11.mcworld) 即可。27 × 36 格的房间保留茶室和三排展台，内置装饰包 1.2.11 和小馆导览。第一次进入会自动搭建房间。大展馆的环境材质和配乐没有随小馆打包。

- 进门正对《月下白鹿》，手中的壁挂旋转杖可以直接试用。用羽毛点方块翻到下一页，用纸点方块返回上一页。壁挂试转共 30 页。
- 首排从左到右是黑色枝形烛台、红饰松枝、《月下白鹿》、虞美人盆栽和红色郁金香花箱。用壁挂旋转杖点一下，再潜行点一下，能对比倾斜和直立的效果。
- 想比较旋转前后的颜色，去「壁挂试转」第一页第三排左侧。三款调料架并排放在一起，可以留一款不动，另两款各转一档对照。
- 用指南针点方块，可搜索全部 1,059 款装饰、回茶室或切回「壁挂试转」第一页。潜行用指南针点击展品可以取样。
- 换页会重置展台和框内物品。想保留自己的作品，请在展台外搭建。备用的两把旋转杖和点灯用的木棍在展区入口右侧的箱子里。

## 壁挂旋转杖

正对墙上的装饰，手持**壁挂旋转杖**点击一次，顺时针转 **22.5°**。潜行点击则逆时针转。共 16 档，转满一圈回到 0°。原来的装饰旋转杖仍用于调整水平朝向，两把杖可以交替使用。

- 在展馆用指南针打开「材料与互动用品」，直接领杖。其他世界可在工作台用木棍、金锭、紫水晶碎片各一个无序合成，或输入 `/give @s mzc:wall_rotator`。
- 支持 438 种壁挂摆法，包括 13 种竖向多格装饰。长挂画会整体转动，仍需瞄准原来占用的格子。横向跨格的装饰保持锁定。
- 三款调料架从 0° 到 337.5° 都用原方块的贴图和光照设置。木板和罐子的不同面仍会随角度受光。
- 所有壁挂直立时均使用原方块的光照、材质和选取范围。1.2.10 中已摆放的直立壁挂随区块加载自动恢复。除三款调料架外，壁挂倾斜时会切换到显示实体，经过 0° 时仍可能有明暗差别。
- 花叶倾斜时按单面规则绘制。黑色和金色枝形烛台、双烛摆件、壁挂火炬及悬臂烛灯按原动画帧速显示火焰。
- 展示框里的物品会随框一起转，空手点击可单独转动物品。招牌框装有原版告示牌时，先潜行空手取下告示牌。框回到 0° 后可以重新装入。

## 散场之后，还有一首

1.0.5 的初雪玩具街藏着一间小小的听音室。不需要集齐印章。旧世界不会自动增加建筑，请导入新版地图，原存档可以保留。

<details>
<summary>查看入口、曲目和演奏方法</summary>

在羊毛合奏厅里找蓝白三角旗下的唱片机（`-87 64 53`）。点击唱片机或提示牌，进入暮潮听音室。面对舞台，左边的牌子送你回到出发点，右边的牌子让乐曲从头开始。离开房间会恢复原来的选曲设置。

![暮潮听音室的月色与钢琴](outputs/水野四季馆/Seasons_coda.jpg)

房间里循环播放[《The End of the World》交响器乐版](work/atrium/score/sounds/music/seasons/coda.ogg)，约 3 分 19 秒。双簧管和单簧管先唱出主题，随后交给小提琴、长笛和大提琴。坐上琴凳，空手点黑白键可以弹奏六个八度。用指南针的音乐设置暂时停播配乐，琴键仍会发声。音量调到 0 则两者一起静音。

在 1.0.5 离线导览中选择「初雪玩具街 → 羊毛合奏厅」，点击取景图左上角的「散场之后，还有一首」可边听边环顾房间。

[原曲](https://www.bellandcomusic.com/the-end-of-the-world-chords.html)由 Arthur Kent 作曲，Sylvia Dee 作词。馆内的纯器乐版单独编配和合成，未使用演唱录音。使用了 Versilian Studios 的 [VSCO 2 Community Edition](https://versilian-studios.com/vsco-community/) 乐器采样。采样的 CC0 声明仅适用于这些采样，歌曲本身的权利归原权利人所有。

</details>

## 彩陶花窗馆

下图是琉璃露台十五扇天窗的开发版预览。[装饰包 1.2.11](https://github.com/TBQ4416/Mizuno-CIT-Seasons/blob/develop/outputs/水野四季馆/Mizuno_CIT_1.2.11.mcaddon) 直接使用 Mizuno 原包的 95 张玻璃连接贴图。从 1.2.7 升级时，旧天窗无需拆除重铺。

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
