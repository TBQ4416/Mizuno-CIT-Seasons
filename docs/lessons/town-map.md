# 雪镇地图的地名挡住建筑，缩小后又不好点怎么办

适用于星灯雪镇 1.3.0，基岩版 26.70，漫游手册使用 `@minecraft/server 2.13.0-beta` 和 `@minecraft/server-ui 2.0.0`。内置「冬夜配乐与导览图」为 1.2.0。

## 复现与判断

用指南针点方块，打开「星灯大地图」，先看广场西侧的水晶球和彩陶花窗馆，再看旅舍附近的街道。在电脑和手机布局间切换，对照[电脑总图](../../outputs/水野四季馆/Christmas_atlas_pc.jpg)、[手机总图](../../outputs/水野四季馆/Christmas_atlas_phone.jpg)和[街区详图](../../outputs/水野四季馆/Christmas_atlas_detail.jpg)。

- 初稿把大块地名放在建筑上，紧邻的屋顶和道路被遮住。把图和按钮一起缩小，手指能点到的范围也会变小。现在用短引线连接地标与地名牌，在 1600 × 940 底图上电脑牌高 47、热区高 59，手机牌高 56、热区高 84。它们按画布等比例缩放，不是手机屏幕上的固定像素。
- 如果只看到文字列表，先检查是否加载了配套资源包，其他资源包是否也修改了 `ui/server_form.json`，再核对总图和详图的标题。普通表单应继续显示原版样式。原有「九馆地图」可单独使用。
- 如果地名正确却传错地点，先核对表单的按钮顺序。图上文字只负责显示，真正决定目的地的是 [ActionFormData](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server-ui/actionformdata?view=minecraft-bedrock-stable) 返回的选项序号。

## 实现与取舍

[图稿生成器](../../work/atrium/noel_map_art.py)读取[离线导览](../../outputs/水野四季馆/Mizuno_Christmas_Atlas_1.2.0.html)的俯视图和建造区小图，结合水野木纹与物品图标制作底图。游戏内靠资源包的 JSON UI 展示，不要求打开浏览器。放大切到所在街区，缩小回到总图，支持翻页，不支持双指连续缩放或拖拽。密集的楼层和相邻店门分到不同页，用编号和引线指向落点。

[地图生成器](../../work/atrium/noel_map.py)从同一份地点表生成传送数据和按钮。按 [Bedrock Wiki 的表单修改示例](https://wiki.bedrock.dev/json-ui/modifying-server-forms.html)，通过 `#title_text` 选择地图面板，用 `form_buttons` 下的 `collection_index` 触发原生点击。总图序号 0–13 对应地标，14–18 对应侧栏功能。详图前三项依次为缩小、上一页、下一页。左侧编号和右侧同名地点共享从 3 开始的序号，修改时必须成对核对。[手册](../../work/atrium/noel_menu.js)按玩家保存布局，取消选择不改已有偏好。建造区沿用原有往返逻辑。

## 复测与回退

1. 按[构建指南](../../CONTRIBUTING.md#雪镇内置装饰升级)重建。检查两个总图和 16 张详图的比例、按钮边界、区域重叠、索引和路径。用 [Mojang Creator Tools](https://github.com/Mojang/minecraft-creator-tools) 的 `res/latest/schemas/resource/ui/ui.json` 校验生成的表单。1.3.0 通过了这些静态检查。
2. 运行 `node work/atrium/noel_map_test.cjs`。两种布局均能走到 66 个不同落点。前后翻页与缩小只换画面，不传送。用[服务端测试](../../work/atrium/noel_test.js)模拟选择菜单，109 次操作通过，覆盖切换设备、九馆集章、水晶球、两处建造区往返和剧场。与 1.2.5 比较，所有世界数据库文件逐字节一致。
3. 服务端模拟只验证回调。仍需在客户端分别用鼠标和触屏点相邻地名、编号和关闭键，改变界面比例并复查高亮、文字清晰度和手柄焦点。两名玩家选不同布局并重进，确认偏好各自保留。
4. 导入新世界时保留原存档，个人建筑不会随新版迁移。如需回退，重新进入旧世界。不要在个人存档中单独替换手册或地图资源包。
