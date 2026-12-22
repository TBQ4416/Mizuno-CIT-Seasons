# 指南针打开空白页，或者灰色列表盖住地图

星灯雪镇 1.4.1，基岩版 26.70，核对 Windows 客户端 1.26.7101.0 的原版界面定义。漫游手册使用 `@minecraft/server 2.13.0-beta` 和 `@minecraft/server-ui 2.0.0`，冬夜配乐与导览图为 1.3.1。

## 症状与判断

1.3.0 在总菜单中打开大地图。Windows 实机截图里的地图已经加载，中央却出现了星灯广场、冬青花房、银湾渔港等灰色按钮和滚动条，顺序正好对应表单的前几个选项。上版的区域检查和模拟点击都通过了，它们只检查了我们新加的按钮，无法发现客户端还绘制了原版列表。

1.4.0 为消除重叠，替换了 `third_party_server_screen` 的内容根节点，同时在地图之外又按标题决定是否显示整张图。实机反馈为使用指南针后整页空白。对比成品发现，21 张操作页的标题和资源均存在，地图纹理也能读取。原来的测试直接读取地图节点，绕过了界面根节点，不能证明游戏已经把它挂到屏幕上。两处改动同时撤回，尚不能从反馈区分是入口还是外层判断导致空白。

## 恢复已经显示过地图的入口

1.4.1 的[地图生成器](../../work/atrium/noel_map.py)保留原版屏幕，按 [Bedrock Wiki 的表单示例](https://wiki.bedrock.dev/json-ui/modifying-server-forms.html)向 `main_screen_content.controls` 追加一个普通面板。在面板内的 `factory` 声明 `name: server_form_factory`，`long_form` 直接指向地图，`custom_form` 直接指向搜索。地图容器没有额外的可见性判断，只有单页检查精确标题。对比 1.3.0 成品，地图挂载配置和尺寸相同，另加了搜索分支。

所有图形页面使用「星灯雪镇 · 」开头的标题。原生长表单、滚动内容、动态列表与按钮分别按相同规则避开地图。原生列表原有的 `#form_button_contents` 绑定必须保留。搜索页复用原版输入面板，只排除同名的原版外框。

若地图空白，退出界面并站直，用指南针点头顶方块的底面。根据 [PlayerInteractWithBlockBeforeEvent.blockFace](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/playerinteractwithblockbeforeevent?view=minecraft-bedrock-stable) 选择不含地图前缀的原版文字表单。先去掉空行再建立按钮与回调，保证两者的序号一致。下次点墙或地面恢复图形地图。文字模式只在当前玩家会话中临时使用，退出时清理，不影响设备偏好。

[漫游手册](../../work/atrium/noel_menu.js)首次按玩家保存设备，之后指南针直接打开总图。天气、个人设置、音量、集章和展品列表用同一个侧栏。注意地图会点击传送，点天气和时间会立即改变全镇设置。打开设置或翻页不应写入世界状态。

- 总图序号 0–13 对应 12 个镇内地标和两块建造地，14–23 对应工具，24 根据当前地点或指向的展品切换，25 打开详图。
- 侧栏 0–4 是当页操作，5–7 分别是上页、返回总图、下页，8–19 是镇内地标。测试同名条目时，用「九馆索引」里的银湾渔港打开馆内目录，再点地图上的银湾渔港传送。按文字找第一个匹配项会漏掉其中一种情况。
- 详图前三项依次为缩小、上一页、下一页。左侧编号和右侧同名地点共用从 3 开始的 `collection_index`。传送取决于 [ActionFormData](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server-ui/actionformdata?view=minecraft-bedrock-stable) 返回的选项序号，不能只改图上的字。

## 让地名少挡住房屋

[图稿生成器](../../work/atrium/noel_map_art.py)读取[离线导览](../../outputs/水野四季馆/Mizuno_Christmas_Atlas_1.2.0.html)的俯视图，用短引线把小牌子放在地标旁，保留水野木纹和物品图标。在 1600 × 940 底图上，电脑地名牌高 43、点击范围高 59，手机牌高 50、点击范围高 84。它们跟随画布缩放。放大切到街区，缩小回总图，支持翻页，不支持双指连续缩放或拖拽。对照[电脑总图](../../outputs/水野四季馆/Christmas_atlas_pc.jpg)、[手机总图](../../outputs/水野四季馆/Christmas_atlas_phone.jpg)、[设置侧栏](../../outputs/水野四季馆/Christmas_atlas_settings.jpg)和[街区详图](../../outputs/水野四季馆/Christmas_atlas_detail.jpg)。预览用示例文字填入动态位置，游戏内的字形和大小会随设备变化。

## 复测与回退

1. 按[构建指南](../../CONTRIBUTING.md#雪镇内置装饰升级)生成成品。1.4.1 检查了 22 张界面的图像比例和 278 个按钮区域，未发现同一页重叠。用 [Mojang Creator Tools](https://github.com/Mojang/minecraft-creator-tools) 的 `res/latest/schemas/resource/ui/ui.json` 校验格式通过。
2. 运行 `node work/atrium/noel_map_test.cjs`。两版各有 66 个不同落点，16 页详图可以往返。检查标题匹配时只有一张地图可见，普通表单仍然使用原版布局。用[服务端测试](../../work/atrium/noel_test.js)模拟选择表单，131 次操作通过，覆盖底面文字入口与图形地图之间的切换、首次取消、指南针重试、侧栏设置、音量、晴雪、九馆集章、两处建造区和剧场。
3. 服务端没有渲染 UI。实机仍需核对设备选择、总图、侧栏和详图中央均无原版灰色列表，切换设备、缩放界面后文字与点击位置吻合。再试搜索输入、关闭键、鼠标和手机触控。若有冲突，检查叠加资源包是否另改了 `ui/server_form.json`。
4. 导入 1.4.1 会创建新世界。与 1.4.0 成品相比，世界数据库逐文件相同。个人建造进度不会自动迁移。如需回退，进入保留的旧存档，避免单独替换其中一份包。
