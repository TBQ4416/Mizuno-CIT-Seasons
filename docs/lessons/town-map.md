# 为什么灰色按钮还盖在雪镇地图上

星灯雪镇 1.4.0，基岩版 26.70，核对 Windows 客户端 1.26.7101.0 的原版界面定义。漫游手册使用 `@minecraft/server 2.13.0-beta` 和 `@minecraft/server-ui 2.0.0`，冬夜配乐与导览图为 1.3.0。

## 症状与判断

1.3.0 在总菜单中打开大地图。Windows 实机截图里的地图已经加载，中央却出现了星灯广场、冬青花房、银湾渔港等灰色按钮和滚动条，顺序正好对应表单的前几个选项。上版的区域检查和模拟点击都通过了，它们只检查了我们新加的按钮，无法发现客户端还绘制了原版列表。

原版 `main_screen_content` 已有一个 `server_form_factory`，上版往旁边又加了一个来画地图。只给原版 `long_form` 追加标题判断后，截图中仍然能看到它的滚动内容。缩小地名牌或调整地图层级都不能消除两个表单入口。

## 让地图成为导览首页

[地图生成器](../../work/atrium/noel_map.py)给 `third_party_server_screen` 指定独立内容根节点，里面只保留一个表单工厂。按 [Bedrock Wiki 的标题绑定示例](https://wiki.bedrock.dev/json-ui/modifying-server-forms.html)，让普通表单与雪镇页面使用相反的可见条件。再给原版列表内容和动态按钮各加一道判断，保留其他表单的用途。仅将「星灯雪镇 · 查找展品」的原生输入控件放进图册右栏，保留键盘输入和分类筛选。

[漫游手册](../../work/atrium/noel_menu.js)首次按玩家保存设备，之后指南针直接打开总图。天气、个人设置、音量、集章和展品列表用同一个侧栏。注意地图会点击传送，点天气和时间会立即改变全镇设置。打开设置或翻页不应写入世界状态。

- 总图序号 0–13 对应 12 个镇内地标和两块建造地，14–23 对应工具，24 根据当前地点或指向的展品切换，25 打开详图。
- 侧栏 0–4 是当页操作，5–7 分别是上页、返回总图、下页，8–19 是镇内地标。测试同名条目时，用「九馆索引」里的银湾渔港打开馆内目录，再点地图上的银湾渔港传送。按文字找第一个匹配项会漏掉其中一种情况。
- 详图前三项依次为缩小、上一页、下一页。左侧编号和右侧同名地点共用从 3 开始的 `collection_index`。传送取决于 [ActionFormData](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server-ui/actionformdata?view=minecraft-bedrock-stable) 返回的选项序号，不能只改图上的字。

## 让地名少挡住房屋

[图稿生成器](../../work/atrium/noel_map_art.py)读取[离线导览](../../outputs/水野四季馆/Mizuno_Christmas_Atlas_1.2.0.html)的俯视图，用短引线把小牌子放在地标旁，保留水野木纹和物品图标。在 1600 × 940 底图上，电脑地名牌高 43、点击范围高 59，手机牌高 50、点击范围高 84。它们跟随画布缩放。放大切到街区，缩小回总图，支持翻页，不支持双指连续缩放或拖拽。对照[电脑总图](../../outputs/水野四季馆/Christmas_atlas_pc.jpg)、[手机总图](../../outputs/水野四季馆/Christmas_atlas_phone.jpg)、[设置侧栏](../../outputs/水野四季馆/Christmas_atlas_settings.jpg)和[街区详图](../../outputs/水野四季馆/Christmas_atlas_detail.jpg)。预览用示例文字填入动态位置，游戏内的字形和大小会随设备变化。

## 复测与回退

1. 按[构建指南](../../CONTRIBUTING.md#雪镇内置装饰升级)生成成品。1.4.0 检查了 22 张界面的图像比例和 278 个按钮区域，未发现同一页重叠。用 [Mojang Creator Tools](https://github.com/Mojang/minecraft-creator-tools) 的 `res/latest/schemas/resource/ui/ui.json` 校验格式通过。
2. 运行 `node work/atrium/noel_map_test.cjs`。两版各有 66 个不同落点，16 页详图可以往返。检查标题匹配时只有一张地图可见，普通表单仍然使用原版布局。用[服务端测试](../../work/atrium/noel_test.js)模拟选择表单，128 次操作通过，包括首次取消、指南针重试、侧栏设置、音量、晴雪、九馆集章、两处建造区和剧场。
3. 服务端没有渲染 UI。实机仍需核对设备选择、总图、侧栏和详图中央均无原版灰色列表，切换设备、缩放界面后文字与点击位置吻合。再试搜索输入、关闭键、鼠标和手机触控。若有冲突，检查叠加资源包是否另改了 `ui/server_form.json`。
4. 导入 1.4.0 会创建新世界。与 1.3.0 成品相比，世界数据库逐文件相同。个人建造进度不会自动迁移。如需回退，进入保留的旧存档，避免单独替换其中一份包。
