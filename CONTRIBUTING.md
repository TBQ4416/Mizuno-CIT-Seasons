# 共同开发

## 分支和权限

仓库已公开。可以直接下载或克隆。有写权限的协作者可以向 `develop` 推送。其他参与者请先 Fork，在自己的仓库提交修改，然后向本仓库的 `develop` 发起 Pull Request。请使用自己的 GitHub 账号登录 Git，勿共享口令、令牌或含凭据的远端地址。

```powershell
git clone --branch develop https://github.com/TBQ4416/Mizuno-CIT-Seasons.git
Set-Location Mizuno-CIT-Seasons
git status -sb
git pull --ff-only
```

小改动可直接在 `develop` 上协作。较大的功能建议从它切出 `feature/简短名称`，以 `develop` 为目标提交 PR。发布前再从 `develop` 向 `main` 提交 PR。多人修改同一件装饰时，请先约定谁改源模型，谁改脚本。

## 最快打包路径

使用 Python 3.11+ 和 Node.js 20+，在仓库根目录执行以下命令。详细的单包构建、从三个目录合包和图标生成命令见[构建说明](docs/addons.md)。

```powershell
npm ci
python -m pip install Pillow nbtlib==2.0.4
npm test
npm run addons
npm run test:addons
```

- `npm run addons` 在 `dist` 生成 CIT、CTM、3D、水野材质包、水野柔光和生活装饰整包，展开目录在 `dist/packs`。
- `python tools/project.py addon --pack cit` 只导出 CIT。材质版分别用 `mizuno`、`soft`。省略 `--pack` 会生成生活装饰整包。`combine` 合并三个含行为包的模块并从共用源补齐材质。
- `npm run test:addons` 检查六套目录与安装包、材质兼容性和模拟发行。旧命令 `python tools/project.py check` 供核对历史交付使用。
- 用 `python tools/gallery.py` 生成与整包同版的暖木陈列馆。[星灯雪镇](#重建星灯雪镇)保留独立发行时的整包和材质版本。历史大展厅水野四季馆保持原样。

## 暖木陈列馆小地图

独立 CIT 1.4.0 与生活装饰 2.9.0 共用[分层功能核对表及构建方法](docs/addons.md#维护-cit-功能核对表)。调整装饰时同步核对[放置与破坏音效](docs/lessons/cit-sounds.md)和[模型尺寸、双杖及旧档回归](docs/lessons/cit-size.md)。安装独立 CIT 开发包后，运行 `python -B work/atrium/facingtest.py --cit-dev` 按 UUID 和文件内容确认实际部署版本。

六款[三面装饰](docs/lessons/cit-surfaces.md)由 `python -B tools/cit_surfaces.py` 从原生模型生成。添加 `--check` 可只读检查。调整后运行 `python -B work/atrium/surfacepreview.py` 重绘对照图，构建后运行 `python -B work/atrium/surfacetest.py` 和 `python -B work/atrium/surfacetest.py --life` 核对六个支撑面、旋转、灯光、扣料和掉落。

运行 `python -B work/atrium/viewtiming.py` 和 `python -B work/atrium/viewtiming.py --life`，在放置成功的游戏刻检查显示实体。运行 `python -B work/atrium/leaftest.py --cit` 和 `python -B work/atrium/leaftest.py`，复测[直接套叶、双掉落与存档恢复](docs/lessons/cit-leaf-wrap.md)。只测套叶和掉落可追加 `--direct`。

调整「藤蔓与庭院」分组或显示实体时，构建后运行 `python -B work/atrium/replacetest.py` 和 `python -B work/atrium/replacetest.py --life`，验证生存模式[原地覆盖与整株清理](docs/lessons/cit-plant-placement.md)。调整郁金香花箱后用 `python -B tools/cit_tulip_ao.py --check` 核对各方向的花叶和箱体材质。

运行 `python -B work/atrium/facingtest.py` 在小馆副本检查 16 向放置、旋转杖、吊挂、贴墙和床架。构建独立 CIT 后，加 `--cit` 在仅加载独立包和测试脚本的平坦世界复测同一组操作，核对稳定版 Script API 2.12.0。详见[角度与组件覆盖](docs/lessons/cit-facing.md)。

在根目录运行 `python tools/gallery.py` 即可在 `dist` 建立独立的测试地图。加 `--check` 核对当前交付文件，加 `--output` 写入成品目录。此路径使用 1.2.5 暖木陈列馆的平坦世界模板和分类顺序、当前装饰包与 `work/atrium/room.js`。保留空的 `db/`，首次进入时用脚本生成房间。

新增装饰的底部消息统一调用 `packs/BP/scripts/feedback.js` 的 `feedback(player, text)`。消息直接显示，小馆玩家还会收到一次性标签 `mzc_gallery_feedback`。导览每 6 刻检查并移除标签，为该玩家保留至少 80 刻的阅读时间。连续消息会重新计时。持续瞄准同一维度、位置和类型的展品时，导览会一直等到准星移开。

使用 Node.js 22 运行 `node --experimental-vm-modules work/atrium/roomcheck.mjs` 检查菜单、分类、翻页、取样、展台清理、双人消息隔离和准星提示恢复。按下文准备基岩版测试服务器后，运行 `python work/atrium/roomtest.py` 在小馆成品的临时副本内检查初次生成、插花、工具、试转与全部壁挂展位，以及 5 款绿植和 4 幅画的单格摆放与旋转。运行 `python work/atrium/bedroomtest.py` 核对茶室和展台的 8 张床架，再逐款检查四个朝向的放置、旋转锁定、原版床安装、剪刀拆回和破坏。测试优先读取 dist 中的同版本小馆。开发版小馆按整包依赖开启 Beta API，GameTest 只加入测试副本。

服务器能检查两格的状态，实际显示还需在客户端确认。进入小房间后，用指南针回茶室，绕两张床架查看床头、床尾与中间的接缝，再切到床架展台逐款检查。

## 原版方块放置测试

从根目录运行 `python work/atrium/placementtest.py` 和 `python work/atrium/railtest.py`。使用独立的 Windows 测试服 `work/server/dedicated`、空白允许列表和 `requirements.txt` 中的 Python 依赖。GameTest 仅用于临时世界，CTM、3D 和整包使用 `@minecraft/server` 2.13.0-beta，独立 CIT 使用稳定版 2.12.0。

放置测试从 `packs/BP/blocks` 中的 `mzc:je_`、`mzc:ctm_` 和带有 `mzc:ctm` 组件的定义反推预期结果，逐个试放 75 种会转换的原版物品，并检查 84 个目标 ID 能否解析。另测 20 项原版行为和矮草、蕨各连续种植 18 格。增加新款时请同时检查 `packs/BP/scripts/model_materials.js`、物品栏视图、配方和数量断言。

运行 `python work/atrium/terraintest.py` 检查台阶、墙和土径。用 `python work/atrium/hoetest.py` 检查两人瞄准、切换物品、移开视线和断开连接时土径保持原状。第一人称挥锄需在客户端另行确认。

## 原版方块随机纹理

`packs/RP` 已整合水野工艺 1.21.110 的完整材质和 Java 随机款。整包沿用原有的包 UUID、图标和中英文装饰名称。合入新材质时按键合并 `blocks.json`、`textures/terrain_texture.json` 和 `textures/flipbook_textures.json`，保留 `mzc:` 方块、`mzc_` 贴图和仍在使用的动画。相同纹理在普通石砖、虫蚀变种与旧版石砖索引中使用相同的顺序和权重。

运行 `python tools/check_random_textures.py` 检查权重、路径、切面、双格上下半与水生动画。进入游戏时只启用本项目的配套 BP 和 RP，在不同坐标连续放置多块砂砾和蛋糕，再观察高海草接缝及海带茎错帧。服务器测试无法验证客户端选图。

旧地图的展品编号仍由 `work/atrium/build/CAT.json` 和 `HINTS.json` 保存。构建小馆时按现有 BP 过滤已撤下的展品。复现已发布的星灯雪镇和四季馆时应使用对应历史版本的代码和资源，避免引用已移除的方块。

运行 `python work/atrium/roomtest.py` 在暖木陈列馆副本中验证茶室里的原版书架和陶瓦不被替换、玩家新放的青色玻璃能连纹，以及[个人开关](docs/decor.md#原版方块自动转换)只影响后续放置。

## 画里的小街

指南针第二项「会动的画」以搜索页形式展示 42 幅画，独立于常规翻页顺序。`/scriptevent mzc:gallery canvas` 进入第一页。新增画先检查原方块材质、方向与分件，再将动作加入 `canvaswide.py`、`canvasnight.py`、`canvasmini.py` 或 `canvasoils.py`。保留原五幅的编号，运行 `python -B work/atrium/canvasart.py` 生成方块组件、画作清单、动画资源和导览提示。每个动作有 30 帧，首尾帧透明，替换原画局部的动画须完整覆盖活动区域。同步核对小馆顺序与测试预期，用 `canvaspreview.py` 生成三页预览。

从根目录运行 `python -B work/atrium/printtest.py`，在暖木陈列馆临时副本内逐一点击 59 个画作分件，检查定位、跨格去重、提前收起和换页清理。画面光照和斜视效果仍需基岩版客户端确认。

首展 `STREET` 摆出 15 件样品。指南针搜索「小街」或运行 `/scriptevent mzc:gallery street` 回到此页。保留原来的 `home` 命令返回茶室。

- 用 `canvasart.py`、`drawerart.py`、`shopart.py`、`homeart.py` 的 `--check` 核对素材和 233 件装饰的组件。`street.py` 在带 `mzc:wall_view` 的排列里也写入互动组件，以便收起或转过角度后仍可点击。未新增方块状态。
- `mzc:drawer_store` 只在有存货时保留，两个物品格通过 [Container.swapItems](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/container?view=minecraft-bedrock-stable#swapitems) 与手中物品交换。换展前先检查展台存货，切勿将存储实体加入临时动画清理列表。`mzc:drawer_slide` 仅负责显示。
- 在项目根目录使用 `node --experimental-vm-modules work/atrium/homecheck.mjs` 检查便笺和篷布。用同样方式运行 `canvascheck.mjs`、`drawerviewcheck.mjs`、`shopcheck.mjs` 检查其余互动。离线动图分别通过 `canvaspreview.py`、`drawerpreview.py`、`awningpreview.py`、`shoppreview.py` 生成。
- 用 `python -B work/atrium/hometest.py` 与 `python -B work/atrium/drawertest.py` 在临时小馆副本检查展品、存取和换展。`python -B work/atrium/drawerreload.py` 用同一份临时存档启停两次服务端，核对两个物品格的持久性。模拟玩家没有表单界面。客户端复查时，用两名玩家分别编辑便笺，并测试重新进世界后能否取回抽屉物品。

## 口袋游园会

游园会 `POCKET` 共 33 件。从小街翻一页到达，随后按 15、15、3 件顺序翻页。`/scriptevent mzc:gallery pocket` 回到游园会第一页，`/scriptevent mzc:gallery 游园` 则在三页内循环。保留旧专题 ID 和已有存档的翻页位置。

- `peek.js` 在每轮开始时按玩家方位选择左、中、右，点击时从准星或触屏落点判断。每只桶最多一个显示实体，每人同时只能玩一局。成绩写入玩家的对应款式记录。切到其他互动、退出或换展时会清理。
- `pup.js` 用一个短时存在的无碰撞实体播放摇尾和三种表演。 `bubbles.js` 让金边和命中判定共用第 14 至 30 刻，超时前一刻的点击先于自动结束结算。
- `keepsake.js` 按玩家脚下两格的水平坐标计算矩形。圆形施工图以四邻接边界计数。背包统计只读，个人计数器按玩家持久保存。配色卡和图纸共用 `mzc:keepsake` 粒子，每个箱子只刷新当前页，间隔 4 刻，最多 60 刻。换页或卸载时停止旧页刷新。

`peekart.py` 和 `pupart.py` 生成 64×64 的实体图集，各面单独映射，修改时检查脸颊两侧的纹路和手中物件。配色样片从 `work/atrium/inputs/original.mcpack` 读取，按 `keepsake.js` 中材料名的顺序排列。预览通过 `pocketshelf.py` 读取同一个材质包的砂岩、橡木和云杉材质。

生成脚本去掉 `--check` 即可重建对应资源和组件。改动提示时同步更新 `build/HINTS.json`。成品测试在临时地图中记录交互消息、音效调用、粒子调用及换展后显示实体的清理情况。

```powershell
foreach ($part in "peek","pup","bubbles","keepsake") {
    python "work/atrium/${part}art.py" --check
    node --experimental-vm-modules "work/atrium/${part}check.mjs"
}
python work/atrium/peekpreview.py
python work/atrium/puppreview.py
python work/atrium/bubblespreview.py
python work/atrium/keepsakeart.py --check --preview
python work/atrium/pockettest.py
```

## 互动图案对照

在根目录运行 `python -B work/atrium/interactionpreview.py`，读取 1.2.27 和 1.2.28 两个独立包的图集，用同一份画板落点和相同的图案尺寸生成对照图。旧版四芒星使用当时的颜色乘数。图中不模拟游戏光照。

## 小小创作室

`room.js` 用 `STUDIO` 列出专题的 15 件，`STUDIO_ALL` 加入其余 11 件。用 `/scriptevent mzc:gallery studio` 回到创作室，或用 `/scriptevent mzc:gallery 创作` 进入两页搜索。换展会移除展位内的画板和盆景实体。已保存的个人画作、录音、阅读分支和结局按世界、玩家和款式隔离。

- `chalk.js` 在输入事件发生时把视线投到画面上，触屏取点击位置。斜放或壁转时，五幅画使用较宽的选区。点击后的绘制、井字棋和熄灯逻辑共用一块画板。每行按五进制存为 0 到 15624 的整数。木框、粉笔笔触和熄灯格共用 `mzc_chalk.png`，改图时保留 UV 和色号顺序，以兼容已有画作。
- `topiary.js` 按玩家视角将三根枝条排为左、中、右。枝条高度存在原盆器上的独立实体中。两个模块都用[基岩版同步实体属性](https://learn.microsoft.com/en-us/minecraft/creator/documents/introductiontoentityproperties?view=minecraft-bedrock-stable)驱动模型，原方块排列数量不变。
- `beat.js` 只记录同一件装饰上的音区和相邻点击间隔。回放在模拟刻上调度。单次误触不覆盖已保存的乐句。
- `story.js` 用低两位保存分支，随后四位记录结局。离开书本再回来或停顿六秒后，先显示书签所在的选项，下一次点击才选择。

修改后同步 `build/HINTS.json`。四个生成器去掉 `--check` 可更新组件和对应资源。两个预览脚本按包内素材生成动图。以下两项服务器测试需要已打包的小房间，分别检查全部 26 件和跨重启状态。

```powershell
foreach ($part in "chalk","topiary","beat","story") {
    python "work/atrium/${part}art.py" --check
    node --experimental-vm-modules "work/atrium/${part}check.mjs"
}
python work/atrium/chalkpreview.py
python work/atrium/topiarypreview.py
python work/atrium/studiotest.py
python work/atrium/studioreload.py
```

## 雪夜集市

`room.js` 中的 `FAIR` 定义集市的 15 件展品。查询「雪夜」会把 `FAIR_EXTRAS` 中的另外 29 件接在后面，形成独立翻页的结果。可用 `/scriptevent mzc:gallery fair` 回集市。普通专题的下一页仍是旅人工坊。

- `winter.js` 按雪人下半格的位置去重，壁挂使用 `wallPose` 计算出发点。
- `soda.js` 中的接冰判定和滑动位置共用一个时间轴。两次命中窗口分别为第 27–41 刻与第 71–85 刻，100 刻后结束。
- `lantern.js` 的花火连击按玩家与方块记录。相邻点击至少间隔 4 刻，60 刻后重置。粒子舞台面向开始互动的玩家。两部短片各有 16 帧，每帧停留 3 刻。

下列命令检查互动、生成素材的一致性与小房间成品。调整展品时一并更新 `build/HINTS.json`。三个生成器去掉 `--check` 后能重建组件和粒子。服务器测试先从创作室翻到集市，再搜索「雪夜」并逐页操作全部 44 件。

```powershell
foreach ($name in "winter","soda","lantern") {
    python -B "work/atrium/${name}art.py" --check
    node --experimental-vm-modules "work/atrium/${name}check.mjs"
}
python -B work/atrium/fairtest.py
python -B work/atrium/fairpreview.py
```

## 旅人工坊

`work/atrium/room.js` 的 `TRAVEL` 数组定义旅人工坊的 15 件展品。目录名为 `travel_demo`，也可用 `/scriptevent mzc:gallery travel` 返回。空手入口同时处理原生方块组件及互动事件，测试时要检查一次点击只触发一次。

- `handcraft.js` 和 `handcraftart.py` 负责 14 件木工、油漆和建筑装饰。铺地按两个端点的方块坐标算水平矩形。运行 `python -B work/atrium/travelpreview.py` 从包内模型和粒子图集生成动图。
- `wayfinder.js` 和 `wayfinderart.py` 负责 12 件旅行用品。主世界出生点使用世界默认坐标。路标和秒表按玩家暂存，退出时清理。地图指针采用世界方向，星图面向读者。`mzc_chart.png` 的 19 帧依次绘制北斗七星、仙后座和猎户座，每两刻刷新一次。星图画完后再保持十次刷新，重复点击会停止上一张图的刷新。
- `voyage.js` 和 `voyageart.py` 负责 13 件书信和宝箱。猜宝石按开局视角固定三条轨迹，用方块点击位置或视线投影判断选择。首次交互后 62 刻可以猜，等候 200 刻无人选择则结束。切换展品、拆除、退出均会终止回调。

三个生成器均支持 `--check`。修改时同步 `work/atrium/build/HINTS.json`。在根目录运行以下检查。

```powershell
node --experimental-vm-modules work/atrium/handcraftcheck.mjs
node --experimental-vm-modules work/atrium/wayfindercheck.mjs
node --experimental-vm-modules work/atrium/voyagecheck.mjs
python -B work/atrium/traveltest.py
python -B work/atrium/compasspreview.py
```

服务器测试在成品小房间副本内检查 39 件展品的音效、粒子调用、提示顺序、换展与中断。客户端复核时，留意油漆绘图的逐帧变化、蓝宝石的位置和金贝壳交换时的轨迹。

## 炉边小厨

炉边小厨的展品由 `work/atrium/room.js` 中的 `SHOWCASES` 和 `KITCHEN` 指定。专题目录名为 `kitchen_demo`，保留原来的 `kitchen` 分类。新装饰不要求其他展品配合。可用 `/scriptevent mzc:gallery kitchen` 回到专题页。

- `stoveart.py` 和 `stove.js` 为三件厨具生成 12 个活动模型。每件仅增加一个取值 0 或 1 的姿势状态，共增加 48 个排列。立方体随原骨骼旋转，活动姿势定期检查是否需要复位。
- `orchardart.py` 和 `orchard.js` 处理 11 件果蔬装饰。七张粒子贴图从 `inputs/original.mcpack` 原样提取，放在独立目录，不覆盖物品栏图标。
- `kitchenart.py` 和 `kitchen.js` 处理其余 21 件。煎蛋的飞行时间与可接取窗口共用同一份时长。回放和计时只保留在当前游戏内，按维度与坐标隔离。三个生成器都支持 `--check`，修改提示后同步更新 `work/atrium/build/HINTS.json`。

运行 `python -B work/atrium/kitchenpreview.py` 生成五格厨房动图。运行 `node --experimental-vm-modules work/atrium/kitchencheck.mjs` 测试接取时机、多人占用、计时、报时和 16 个方向的餐具演奏。打包后运行 `python -B work/atrium/kitchentest.py`，在小房间副本验证 35 件装饰的交互、姿势、换展与中断。脚本测试会记录粒子与声音调用。客户端还应实看汤锅掀开时的盖底、煎蛋落下和绿色提示的同步，以及手持旋转杖时是否能正常转动。

## 花溪邮局

花溪邮局的展品由 `work/atrium/room.js` 的 `CREEK` 指定，羽毛翻到茶香与星光，纸返回。独立包的 `garden.js`、`pond.js`、`post.js` 分别处理花园、鱼桶与钓竿、书桌。每件装饰都能单独触发。四季小诗和四封来信各自按玩家临时轮换，退出后重置。1.2.18 的 `mzc:post_*` 属性保留在旧存档里，脚本已停止读写。

`work/atrium/` 下的 `gardenart.py`、`pondart.py`、`postart.py` 从原有模型派生 64、72、64 个动作姿势，分别运行时可加 `--check` 只做比对。当前自定义方块排列总数为 65,530，距 65,536 仅余 6。下次增加状态前先运行 `python work/atrium/wallcheck.py` 复核。没有独立姿势的花卉共用粒子和音效逻辑。

运行 `python -B work/atrium/posecheck.py`，按方块状态选出炉边小厨、花溪邮局和茶香与星光的静止与动作模型。脚本应用方块、骨骼和立方体的旋转后，按[基岩版模型范围](https://learn.microsoft.com/en-us/minecraft/creator/documents/customblockoversized?view=minecraft-bedrock-stable)检查尺寸和与本格的重叠量。蓝蝶和黄蝶在最高点仍有 1.75 像素留在本格内。另逐帧检查三款蝴蝶的左右翼。打包时会自动运行，模拟玩家的状态检查不能代替客户端渲染验收。

桶内静态鲑鱼仅含前半身。跳跃时 `pondart.py` 用挂鱼的后身、同一张原贴图上的完整尾鳍和镜像胸鳍补全模型。运行 `python -B work/atrium/pondcheck.py` 检查 5 款鱼在 3 个姿势、16 个朝向下的几何、桶口间隙和鲑鱼衔接处。

更新小房间后运行 `python -B work/atrium/creektest.py`。它在临时副本里用模拟玩家检查 37 件展品，先核对翻页时四首诗的顺序、持续瞄准时的消息和移开再看时的提示，再检查卷轴、信件、鱼桶、钓竿、花卉、换展和拆除。再运行 `python -B work/atrium/momenttest.py` 检查茶香与星光的互动。运行 `python -B work/atrium/creekpreview.py` 可从包内姿势重绘 README 的动图，不含客户端粒子和光照。

## 茶香与星光

新展台入口在 `work/atrium/room.js` 的 `MOMENTS`。准星提示由 `work/atrium/build/HINTS.json` 提供。茶会、炼金、桌上机关分别由 `packs/BP/scripts` 下的 `teatime.js`、`alchemy.js`、`workshop.js` 控制。保留方块组件的 `onPlayerInteract`，有的空手操作只会经过该入口。声音 ID 可对照 [Mojang 原版声音定义](https://github.com/Mojang/bedrock-samples/blob/main/resource_pack/sounds/sound_definitions.json)。

炼金粒子从 `mzc_alchemy.png` 读取七种宝石色四芒星。`variable.gem` 从 0 到 6，每格 16×16，取格内偏移 (3, 3) 的 9×9 区域。用下面的命令检查图集和 16 个角度下的粒子数量、铃声与轮换顺序，并按脚本调用记录生成动图。第一条去掉 `--check` 可重建图集。

```powershell
python -B work/atrium/alchemyart.py --check
node --experimental-vm-modules work/atrium/alchemycheck.mjs
python -B work/atrium/alchemypreview.py
```

改动原模型后运行 `python work/atrium/momentart.py`，可加 `--check` 只核对。5 款桌上机关使用 60 个派生姿势，静止时仍用原模型。非零姿势才开启[方块计时](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/blockreference/examples/blockcomponents/minecraftblock_tick?view=minecraft-bedrock-stable)，动画被卸载中断时可复位。

运行 `node --experimental-vm-modules work/atrium/workshopcheck.mjs` 验证 16 个朝向的回声琴和天平，包括回声琴三轮记忆挑战、输赢、退出、多人占用和超时。打包小房间后运行 `python work/atrium/momenttest.py`，检查模拟玩家空手互动、音效与粒子调用、坩埚独立轮换的七种效果和切换展台。测试副本记录成功的脚本调用，画面和音色仍需客户端确认。

## Blockbench 编辑

在 [编辑目录](outputs/1.2.5/Blockbench) 找到模型，以原文件名保存。索引以初始 1.2.5 版本为基准。请使用根目录下的新工具，原目录内的 Repack.cmd 只用于旧基线。

```powershell
python tools/edit_models.py
python tools/edit_models.py --apply
python tools/gallery.py
```

第一条命令仅预览。第二条将现有索引登记过的模型及 PNG 改动应用到当前包，保留 1.2.8 玻璃逻辑。发生同文件冲突时，先和同伴核对改动。提交时把改过的模型、`packs` 派生文件和生成的 `tools/model-state.json` 放在同一提交。新增方块还需要维护 ID、注册、翻译和图鉴。顶面和底面直接引用 `packs/RP/textures/blocks/mzc/ctm` 中的原图。修改连接规则时只需在 `work/atrium/roofpane.py` 调整原图编号和模型朝向，并同步试铺预览与测试。

## 树叶装饰与栅栏

在 `work/atrium` 下改动七款树叶装饰后，依次运行 `python leafart.py`、`python wallart.py`、`python leafcheck.py` 和 `python wallcheck.py`。保留 `FORMS` 顺序及每款的方块 ID。在 Windows 基岩版 26.71 的小房间中，给这些超出格边的模型指定 [方块剔除规则](https://wiki.bedrock.dev/blocks/block-culling) 会使附近藤蔓等装饰也消失。1.2.15 移除了这些模型的 `culling` 引用，保留树叶层和原有四套水平模型。单独直立的空装饰沿用原模型，普通墙面不会触发切换。

七款空装饰由 `mzc:wall_view` 在放置、状态变化及每 10 至 20 个游戏刻检查邻格。遇到树叶或其他花叶、彩球时复用 `mzc:wall_art`。此时 `mzc:turn=4` 也允许壁挂角为零。分开后，直立款按原水平角度恢复原模型，倾斜款保留显示实体。装叶后改由 `mzc:leaf_trim` 保存两种角度。两种显示实体均用 [part_visibility](https://learn.microsoft.com/en-us/minecraft/creator/documents/animations/animationrendercontroller?view=minecraft-bedrock-stable) 隐藏贴合处的球或花片。方向表依次为西、东、下、上、北、南。显示实体按树叶、七款装饰和常用完整方块判断邻接，特殊方块的局部外形不在这张表内。

`python leafpreview.py` 使用实际模型和纹理绘制接缝示例。`python leaftest.py` 用模拟玩家测试双杖、消耗和返还、遮挡与跨存档恢复。`python roomtest.py` 在小房间对四款花叶和四款藤蔓逐件转一档再回正。服务端只能核对方块和显示实体的状态。请在客户端打开「壁挂试转」第 11 页，查看第三排白花橡叶、短藤蔓和相邻展品，再把花叶上下叠两格，沿水平方向补一格，检查拼接、装叶、剪叶和拆开后的显示。

`python railcheck.py --write` 根据 1.2.8 的方块定义更新栅栏和门，保留原模型、ID 和已有状态。同名物品接管创造分类和放置。参见 [Bedrock Wiki 的自定义栅栏](https://wiki.bedrock.dev/blocks/custom-fences)、[方块放置物品](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/itemreference/examples/itemcomponents/minecraft_block_placer?view=minecraft-bedrock-stable)和 [26.70 更新说明](https://www.minecraft.net/en-us/article/minecraft--bedrock-edition-26-70-changelog)。栅栏门通过 `onNeighborChanged` 更新接墙高度。`python railtest.py` 检查所有连接组合、放置、含水、红石、接墙和燃料。可另用 [Mojang Creator Tools](https://github.com/Mojang/minecraft-creator-tools) 在独立副本中检查包结构。

## 插花模型与交互

在 `work/atrium` 运行 `python vaseart.py` 同步花器、物品索引和渲染资源，`python vaseart.py --check` 校验生成结果。保留已发布的花种索引和口位顺序。基础模型来自现有的四个水平角度版本，空器沿用原几何。插花状态下才移除瓶塞、隐藏对应的芽或铺上泥土。双盆用状态值的低两位分别记录两处盆口，花种由持久实体按槽位保存。按 [Bedrock Wiki 双花盆示例](https://wiki.bedrock.dev/blocks/precise-interaction#double-flower-pot-example) 分开检查两个盆。把准星射线或触屏点击方向转回模型坐标，取最先碰到的盆身或花茎。改动盆口位置后请运行 `vasetest.py` 核对全部 16 个角度下的两朵花，再运行 `roomtest.py` 检查小馆插花页第一排的红色郁金香与矢车菊。每个花朵实体只保存一件物品，禁止漏斗提取。同步更新小馆的 `VASE_ORDER`、展台位置、图鉴和测试。

实现参考微软的[方块交互事件](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/playerinteractwithblockbeforeevent?view=minecraft-bedrock-stable)、[自定义方块组件](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/blockcustomcomponent?view=minecraft-bedrock-stable)、[实体库存](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/entityreference/examples/entitycomponents/minecraftcomponent_inventory?view=minecraft-bedrock-stable)和[渲染控制器](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/visualreference/render_controller.v1.8.0?view=minecraft-bedrock-stable)。在下文的隔离测试环境用 `python vasetest.py` 验证实际物品交换、旋转、存档重载和掉落。

## 壁挂模型与旋转

修改壁挂方块、模型或材质绑定后，在 `work/atrium` 执行 `python wallart.py`，一并提交生成的方块状态、模型、控制器和 `wall_data.js`。三款调料架共用 60 个倾斜几何体，保留四种水平子朝向和 `mzc:wall_roll` 的 16 档墙面角度。0° 复用原几何体，所有角度共用方块的材质与光照。1.2.9 的旧投影随区块加载迁移，保留方向并清除旧显示实体。

其他壁挂的 `mzc:turn` 值 0 至 3 对应原方块的水平子朝向，4 只用于倾斜投影。回正时先恢复整组方块，再清理旧实体和角度记录。读到 1.2.10 直立投影或没有角度数据的粘贴副本时也执行同一恢复流程。

[实体动画贴图](https://wiki.bedrock.dev/visuals/animated-entity-texture)需要单独选帧。`wallart.py` 按 `flipbook_textures.json` 的原帧速为每个动画层生成几何数组，每帧只在原图上移动 UV 窗口。双烛摆件的两层分别计时。当前支持顺序播放、无插值的竖向帧表。新增帧重排或插值动画需扩展生成器和测试。

花叶正反面已分别标好 UV。倾斜投影的 `mzc_wall_cutout` 继承 `entity_alphatest` 并移除 `DisableCulling`，避免共面的正反两侧同时写入。参见[微软材质文件说明](https://learn.microsoft.com/en-us/minecraft/creator/documents/material-files?view=minecraft-bedrock-stable)和[渲染控制器数组](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/visualreference/render_controller.v1.8.0?view=minecraft-bedrock-stable)。

改动前可查阅 [Bedrock Wiki 多向旋转](https://wiki.bedrock.dev/blocks/n-way-rotation)、[微软方块材质说明](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/blockreference/examples/blockcomponents/minecraftblock_material_instances?view=minecraft-bedrock-stable)和 [Mojang 的 Creator Tools](https://github.com/Mojang/minecraft-creator-tools)。扩展原生模型时请核算所有方块状态组合，避免超过 65,536 的发布预算。

执行 `python wallart.py --check` 可检查生成文件是否同步。`python wallcheck.py` 检查贴图面、四种朝向和 16 档角度。服务端环境就绪后，`python walltest.py` 会在隔离世界模拟点击、重启读档及拆除清理。`python wallupgrade.py` 分别用 1.2.9 与 1.2.10 装饰包创建旧档副本，检查调料架、挂画、烛台和花叶的角度及显示。若输出目录缺少历史装饰包，构建和测试会尝试从本地 Git 的 HEAD 读取。手工复测时，面对四个方向的墙分别检查正转和潜行反转，尝试在挂画、钟、展示框和壁灯上交替用两把杖。

## 回归检查

使用 Node.js 22 与 npm。浏览器测试需要本机安装 Chrome。它离线打开仓库中的星灯雪镇导览，检查搜索、地标、建造场、人物志和剧场入口。

```powershell
npm ci --ignore-scripts
npm test
npm run test:guide
npm run test:browser
```

`npm test` 会先用 `check_art.py` 将所有玻璃 PNG 与 Java 原包逐字节比对，再遍历同色连接、内角、竖纹和接边。导览检查包含模拟表单和检索。涉及引擎行为的改动仍需在基岩版中验证。

## 测试环境

Windows x64，使用 Python 3.11、Node.js 22。请在干净副本中操作，完整构建会写入导览数据与发行目录。将独立的 Bedrock Dedicated Server 1.26.70.3 测试安装放在 `work/server/dedicated`，包含 `bedrock_server.exe`、原始 `server.properties`、空的 `worlds` 目录与内容为 `[]` 的 `allowlist.json`。服务端需和工程在同一支持硬链接的卷上。不可使用运行中的服务器或含真实玩家存档的目录。测试程序临时使用本机回环地址及空白允许名单，退出时恢复配置。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## 重建星灯雪镇

### 雪镇内置装饰升级

重建雪镇 1.4.3 的地图与光影时，在已准备好下方构建环境和展位数据的工作区先运行 `npm run addons`，再运行 `python -B work/atrium/noel_delivery.py retexture check test`，再运行 `python -B work/atrium/noel_visual_test.py` 和 `node work/atrium/noel_map_test.cjs`。脚本以 1.2.3 为固定输入并校验摘要，直接生成日月、灯光、水面与天气雾。保留世界数据库，从 `dist` 嵌入新构建的生活装饰，更新世界名称、漫游手册、地图界面与包引用。从仓库内的雪镇 1.4.2 回读并校验雪夜书院的《月光》，保留全部录音的原始字节。地图取自仓库内的离线导览 1.2.0，用本机微软雅黑渲染文字，详见[地图界面](docs/lessons/town-map.md)。另见[雪镇光照与体积雾](docs/lessons/town-soft.md)。

如需从 1.2.2 底图同时重建内饰和光影，运行 `python -B work/atrium/noel_delivery.py rooms check test`。脚本在临时副本上更新方块、手册中的保护范围和餐点数据，核对舞会、其他录音和装饰包。展位编号、传送位置与视线沿用 1.2.0 离线导览。验证方法见[室内陈设与导览](docs/lessons/town-rooms.md)。另运行 `node work/atrium/noel_audio_test.cjs` 检查多人播放、重试和出入场。

服务端检查生成 `live.json` 后，在已编译渲染器的环境中运行 `python -B work/atrium/noel_room_views.py`。检查 `work/atrium/build/noel/viz/` 下八张室内预览，连同验证过的地图复制到 `outputs/水野四季馆`。

完整构建从仓库内未经游玩的 1.0.2 底图重建。按[测试环境](#测试环境)准备 Windows 基岩版专用服务器 1.26.70.3、Python 和 Node.js。保留仓库的原版图册、柔光 1.1.8 和底图，勿使用玩家世界。舞会用下节的 GeneralUser GS 音源与 TinySoundFont 重奏，视频需要编译下节的渲染器。先准备两项工具，再在根目录依次运行以下命令，遇到失败先检查原因再继续。

```powershell
npm ci
npm run addons
npm run test:addons
python tools/project.py textures
python -B work/atrium/noel.py plan nav
python -B work/atrium/noel_concert.py
node work/atrium/noel_dance_test.cjs
python -B work/atrium/noel_delivery.py decor check weather test
node work/atrium/noel_walk_test.cjs
python -B work/atrium/noel_cast.py
python -B work/atrium/noel_preview.py test
python -B work/atrium/noel_preview.py
python -B work/atrium/noel_atlas.py
npm run test:browser
```

- `plan nav` 用底图的选框重算旧路线。旧款式的 ID 在新包中已经停用。迁移时保留 1,059 个公开编号，开放 6 个原本隐藏的展位。
- `decor` 核对底图摘要，将临时副本内的方块和状态迁移至生活装饰 2.5.2，重铺剧场舞池、更新两块播放牌并布置室内陈设。嵌入整包、雪镇柔光 1.2.4、漫游手册 1.4.2 和冬夜配乐与导览图 1.3.2。保留其他区域音乐、原版世界图标和手动降雪设置。详见[展位迁移](docs/lessons/town-life.md)和[柔光适配](docs/lessons/town-soft.md)。
- `check` 从成品解压到独立目录，核对两个内置装饰包与整包逐文件一致。服务端复开前后核对所有展位、水槽、告示牌及雪层。`weather` 和 `test` 从同一成品另取副本，用模拟玩家测试指南针、底面文字入口、天气、材料和两个建造区。后者还会走访九区、集章并观看完整剧场。个人开关与整包共用 `mzc_keep_vanilla` 标签。
- 交付世界启用 Beta API，供生活装饰使用 `@minecraft/server 2.13.0-beta`。模拟选择菜单的代码、GameTest 测试模块和模拟玩家均只添加到临时副本中。
- `noel_atlas.py` 复用原始图册底图和曲目未变的九段试听，从新生成的 `orbit.ogg` 截取前 20 秒作为书院试听。输出图册 1.2.1，保留 1.2.0 供游戏内地图取图。整场视频需要先运行 `check` 生成方块状态，再运行 `noel_preview.py` 重绘。验证通过后，将 `work/atrium/build/noel/` 中的 `Mizuno_Christmas_1.4.3.mcworld`、`Christmas_ballroom.jpg` 和 `castdemo/Christmas_cast_ballroom.jpg` 复制到 `outputs/水野四季馆`，与新图册一同登记在 `SHA256SUMS-dev.txt`。保留正式版图册与校验清单。

### 原始场景与影音制作

下列命令用于维护原始场景和重绘预览。仅重建新版雪镇时，准备好纹理、编译器、音源及渲染库即可回到上节，跳过原始场景烘焙。烘焙旧场景需要与原始 1.0.2 底图配套的历史方块定义。预览使用 Visual Studio C++ 生成工具和中文字体，按本地安装位置调整 `compile.cmd`。

```powershell
npm ci
python tools/project.py textures
Set-Location work/atrium
python soft_vv.py
New-Item -ItemType Directory -Path build/viz -Force
.\compile.cmd
# 合成舞会曲目或重制分区音乐共用的本地音源和渲染库
New-Item -ItemType Directory -Force -Path build/noel/samples
python -m pip install --no-user --no-deps --target build/noel/samples/py tinysoundfont==0.3.7
Invoke-WebRequest -Uri 'https://raw.githubusercontent.com/mrbumpy409/GeneralUser-GS/684543d5e5efaef08d02be50dcda8d552478fa60/GeneralUser-GS.sf2' -OutFile build/noel/samples/GeneralUser-GS.sf2
python noel_score.py
python noel_concert.py
python noel.py plan nav guide
node noel_walk_test.cjs
python noel.py cast
python noel_views.py
python noel_troupe.py
python noel_preview.py
python noel_atlas.py --redraw
```

- `noel.py` 在独立的 `build/noel` 目录生成街区、房间、路网和导览。五格宽的主路净空、标牌支撑、装饰覆盖率、水晶球连通性、传送落点和两块建造地净空均有检查。`noel_sight.py` 用地形检查主镇和两片建造场，覆盖相邻和对角方向的视线缺口。
- `cast` 在隔离世界分批写入方块，并回读 LevelDB。渲染器使用这次存档的方块状态。`test` 在副本中让模拟玩家选择菜单、盖章、进出水晶球和听音室、操作打字机、在两处分别放木板与装饰、切换场地后返回。测试脚本与表单代选仅用于该副本。
- `noel_spots.py` 定义居民、小动物、步行路线和舞者位置。`noel_life.py`、`noel_cast.py` 和 `noel_pets.py` 把角色写入地图内的手册和配乐包。角色仅在附近加载，离开后不会写入世界存档。用 Node.js 运行 `noel_walk_test.cjs`，逐刻核对同路两人的间距与步速。服务端测试会走访九个展区，核对 54 位居民、动物和行人移动。
- `noel_musicbook.py` 按地图顺序列出十首分区曲。渔港、书院和玩具街的乐谱分别在 `noel_santa_lucia.py`、`noel_moon.py`、`noel_sugar.py`，其余七首在曲目表文件内。音符以四分音符为时间单位。`noel_music.py` 校验 [S. Christian Collins 的 GeneralUser GS](https://github.com/mrbumpy409/GeneralUser-GS) 音源哈希，按声部渲染、混响并将尾音接回开头。音源和构建依赖仅存于本地，地图只带完成的 OGG，游玩和试听都无需安装音源。
- 分区音乐使用传统旋律和古典作品重新配器，参考了[《桑塔·露琪亚》原谱](https://imslp.org/wiki/Santa_Lucia_(Cottrau,_Teodoro))、[德彪西《月光》钢琴谱](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=1778)、[《糖梅仙子之舞》总谱](https://www.mfiles.co.uk/scores/Sugar-Plum-Fairy.htm)、[《奇异恩典》曲调](https://abcnotation.com/tunePage?a=trillian.mit.edu%2F~jc%2Fmusic%2Fabc%2Fhymn%2FAmazing_Grace_G%2F0000)和[《卡农》旋律谱](https://sheetmusic.lyco.org.au/Pachelbel%20-%20Canon%20in%20D/Pachelbel%20-%20Canon%20in%20D%20-%20Violin%201.pdf)。改曲目时请一并检查 `noel_atlas.py` 的试听起点，重新生成手册、离线导览和地图，核对成品内音乐事件、曲名与音频。剧场和隐藏听音室各自独立。
- `noel_concert.py` 用 90 小节合成 144 秒器乐曲。`noel_timing.py` 定义换景小节，舞步和时长的核对见[舞会计时和通行](docs/lessons/town-ballroom.md)。`noel_program.py` 从舞台初始方块生成开合幕和三次换景数据。`test` 会中断一次开幕，再以正常速度观看整场，检查四幕、舞步、谢礼和复位。含进场前的展区检查，测试约四分钟。预览由 `noel_preview.py` 和 `noel_troupe.py` 按相同的时间表及舞者骨骼生成，用 `imageio-ffmpeg` 编码后内嵌到离线导览中。
- 星灯雪镇的三个资源包都声明 `pbr`，最低引擎版本统一为 `[1, 26, 70]`。`noel_score.py` 生成冬夜配乐与导览图 1.3.2 清单，漫游手册引用同一版本。`noel_materials.py` 从独立柔光包生成雪镇专用版本。地图资源包优先级从高到低为冬夜配乐与导览图、雪镇柔光和生活装饰。生活装饰提供地形图集和动画配置，雪镇柔光提供装饰灯同名纹理集。原始材质、独立装饰包和 UUID 保持不变。
- `noel_views.py` 和 `noel_atlas.py --redraw` 生成预览、世界图标和离线地图。不要把测试世界或服务端文件加入 Git。

### 雪镇群系与天气

星灯雪镇的漫游手册 1.4.2 使用[原版降水](https://learn.microsoft.com/en-us/minecraft/creator/commands/commands/weather)。默认晴天，关闭天气循环。玩家在「参观设置」选择「下雪」或「晴天」后，脚本对主世界调用 [Dimension.setWeather](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/dimension#setweather)。点选后立即生效。只翻页、返回或切换个人偏好不会改动天气。水晶球和舞台仍用个人飘雪特效。

基岩版 26.70 在晴天加载积雪平原时也可能铺雪。雪镇专用的 [群系定义](work/atrium/ice_plains.biome.json) 沿用 [Mojang 积雪平原样例](https://github.com/Mojang/bedrock-samples/blob/main/behavior_pack/biomes/ice_plains.biome.json) 的气温、降水和标签，将 [雪层厚度范围](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/biomesreference/examples/components/minecraftbiomes_climate) 设为零。此文件仅放入雪镇漫游手册。不要用定时清雪脚本，以免清掉玩家放置的雪。

在 `work/atrium` 已具备雪镇本地构建数据的情况下，可以用 `python noel_delivery.py winter weather check` 从当前交付地图生成候选文件并验证。日常升级沿用 1.0.2 已转换的群系，在独立副本上验证天气。

- `noel_climate.py` 将超平坦预设和现有区块的 [Data3D](https://minecraft.wiki/w/Bedrock_Edition_level_format) 同步到积雪平原（基岩版 `minecraft:ice_plains`，编号 12）。只接受本工程已验证过的平原或积雪平原调色板，保留高度图和其余数据库记录，关闭后重新打开逐条比对。
- `weather` 在临时副本中启用 GameTest，在广场落点铺两层雪。模拟玩家核对群系、提交天气表单并往返两处建造场，服务端依次查询初始晴天、降水和放晴，核对手放雪层仍在。
- `check` 在无实验的成品副本中加载镇内六处地点和一处镇外新地形。复开前后扫描所有主世界子区块的实际方块，包括屋顶上方和副层，发现任何 `minecraft:snow_layer` 即报错。保留景观原有的完整雪块 `minecraft:snow`。玩家已导入的世界不会随交付文件变化，测试时请导入新副本。

### 水野柔光材质

单独生成材质时，在仓库根目录安装 Node.js 依赖（`npm ci`），进入 `work/atrium` 后运行 `python soft_vv.py`。它核对 `inputs/original.mcpack` 的 SHA-256，读取原图像素，由 `vv_materials.cjs` 用 pngjs 编码数值图层。颜色、透明度、动画顺序和原来的两张熔岩法线均保留。独立成品写入 `outputs/水野四季馆/Mizuno_Craft_Soft_VV_1.1.8.mcpack`。

- 按微软的[材质集格式](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/texturesetsreference/texturesetsconcepts/texturesetsintroduction)生成 2,789 组 MERS。通道依次控制金属度、自发光、粗糙度与次表面散射。最后一项为零时 RGB 仍有意义，避免用会清除透明像素颜色的工具处理数值贴图。1,320 张新增法线只用于方块。原版界面、字体和天空不参与生成。
- [动画帧](https://wiki.bedrock.dev/blocks/flipbook-textures.html)在各自边界内循环采样。静水两种各 32 帧、流水两种各 16 帧。保留原动画映射，用[水体设置](https://learn.microsoft.com/en-us/minecraft/creator/documents/vibrantvisuals/watercustomization)关闭额外程序波浪，保留轻微水下焦散。按[局部光照文档](https://learn.microsoft.com/en-us/minecraft/creator/documents/vibrantvisuals/lightingcustomization)为八种光源调色，保留游戏光照等级。
- `soft_vv.verify()` 从成品核对原文件、材质引用、尺寸、每帧水面梯度和代表光源的发光范围。[Mojang Creator Tools](https://github.com/Mojang/minecraft-creator-tools) 0.23.1 校验时可把整个包放在一层 `mizuno/` 目录内再检查，避免直接读取根目录时误报依赖路径。目录复检仍报告原包的原版贴图覆盖率、`texts/language_names.json`，以及工具尚未识别的新版 `local_lighting/local_lighting.json`。不要为消除这些提示删除原有语言数据或新版光照配置。
- 已有本地雪镇构建数据时，重建材质和导览地图可在 `work/atrium` 运行 `python noel_delivery.py retexture check`。这会从现有交付地图生成候选文件，核对未改动的文件及世界数据库，再用临时服务端世界检查。实际画面应在支持 Vibrant Visuals 的客户端检查，重点看黄昏的灯桥、白天的积雪、水面的灯影和夜间观景台的月晕。用指南针切换下雪和晴天，检查远雾变化。

## 玻璃与展示模型

在仓库根目录执行 `python tools/project.py textures`，再进入 `work/atrium` 执行下列检查。涉及游戏的测试需要上面的专用服务器。

```powershell
node --experimental-vm-modules control.mjs
python wallart.py --check
python leafart.py --check
python leafcheck.py
python leaftest.py
python railcheck.py
python railtest.py
python vaseart.py --check
python vasecheck.py
python vasetest.py
python walltest.py
python wallupgrade.py
```

如需单独复现 1.2.8 的历史玻璃升级，可在 `work/atrium` 运行下列命令。输出目录必须为空或尚未创建。之后还可用 `legacycheck.py`、`migrate.py`、`glasslab.py` 依次检查旧存档与跨区块连接。

```powershell
$env:MZC_PACK_ROOT = 'build/rebuild128'
try {
    python roofpane.py
} finally {
    Remove-Item Env:MZC_PACK_ROOT
}
# 当前版本还需检查玻璃端面、石英和土径，使用现行 packs。
node capcheck.cjs
```

## 听音室与配乐

雪镇沿用 `keyboard.py` 的琴键、`guide` 中的交互模板和 `score` 中的采样。修改后需重建手册和地图，分别检查听音室及剧场的进入、离开与音量恢复。雪镇曲目在 [雪镇导览](docs/town.md#雪镇曲目表) 中列出。

仅在需要重新合成《The End of the World》交响器乐版时，于 `work/atrium` 下运行 `python nocturne.py`。首次运行会由 `ensemble.py` 从 [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) 下载 83 个乐器采样，按 `ensemble.json` 核对 SHA-256 并缓存在 `build/coda_samples`。程序输出 `score/sounds/music/seasons/coda.ogg`。

## 正式版文件

### 星灯雪镇独立发行

[星灯雪镇 1.0](https://github.com/TBQ4416/Mizuno-CIT-Seasons/releases/tag/snow-town-v1.0.0) 单独提供地图与离线导览。对应的[开发提交](https://github.com/TBQ4416/Mizuno-CIT-Seasons/tree/91bbc5ca4af4f9ff59deb7cf812033d36fdc0e7f)含实际使用的构建工具、内置包和验证脚本。地图沿用该提交的 1.4.3 存档，仅将 `levelname.txt` 与 `level.dat` 中的世界名版本改为 1.0.0。离线导览沿用 1.2.1，标题和页脚改为独立发行名称，并标明生活装饰 2.5.2。没有变更包 UUID、脚本依赖或配套包版本。

下载地图和导览后，按[独立校验清单](outputs/水野四季馆/SHA256SUMS-Snow-Town-1.0.0.txt)比对 SHA-256。测试时导入新世界，核对指南针、下雪与转晴、舞会和建造区传送。光影与声音仍需客户端检查。

### 装饰包整套发行

每次正式 Release 必须有对应的 Git Tag。整套发行用生活装饰的三段版本，例如 `v2.9.0`。若只更新独立包或地图，整包版本未变且原标签已发布，给新一轮使用未占用的 `v2.9.0-r2`、`v2.9.0-r3` 等标签。禁止移动旧标签。重发编号只用于区分发行批次，包和地图仍按各自影响升版。

1. 在已安装依赖的工作区执行 `npm run release:build`，生成并验证六个安装包，重建暖木陈列馆，刷新图鉴、指南及发行目录。已构建时可用 `npm run release:prepare` 刷新预览，`npm run release:check` 回读。重发时给后两条命令都追加 `-- --tag v2.9.0-r2`。这些命令不会创建 Tag 或发布。
2. 在 `dist/release/<Tag>/` 检查 `RELEASE.md`。五个独立包、生活装饰整包、暖木陈列馆、星灯雪镇共八个产品文件，另附[自动生成的玩家资料](#装饰图鉴与入馆指南)、[协作者维护的资料](#协作者的发行附件)、`versions.json` 和 `SHA256SUMS.txt`。清单记录版本关系、脚本依赖、文件名和摘要。星灯雪镇直接复用已验证的正式地图，更新雪镇时同步核对[锁定的文件与版本](tools/release.py)。花时漫游及重复压缩版本不随整套发行。
3. 仅在获准发行后，从已与远端同步的干净 `main` 构建并核验。登录有写权限的 GitHub CLI，执行 `npm run release:draft -- --tag v2.9.0`，按实际批次替换标签。工具检查同名标签与发行记录，在该提交创建附注 Tag，仅推送这一条标签。中断重试可复用指向同一提交的 Tag。
4. [草稿工具](tools/release_draft.py)使用 [gh release create](https://cli.github.com/manual/gh_release_create) 的 `--verify-tag --draft`，以生成的说明为正文，上传当次清单中的全部附件，逐一比对远端摘要。失败时检查保留的 Tag 和草稿，避免重复发布。确认升级提示、更新亮点、各包版本和客户端复测记录后再发布草稿，并更新首页与玩家指南的下载链接。

### 装饰图鉴与入馆指南

每次准备发行都会生成 `Mizuno_Catalog_<整包版本>.html` 与 `Mizuno_Visitor_Guide_<整包版本>.txt`。两份文件都标出当次 Tag。`versions.json` 的 `companions[].covers` 记录各自适用的产品版本。重发时同名文件由各自的 Tag 目录隔开。核验及创建草稿前会重新生成并逐字节比对，过期文件无法上传。

已有六个安装包和小馆时，`npm run guides:sync` 同步发行预览及仓库里的[图鉴](outputs/水野四季馆/Mizuno_Catalog.html)和[入馆指南](outputs/水野四季馆/入馆指南.txt)。开发阶段随源文件提交这两份快照。只检查预览用 `npm run release:prepare`，不会覆盖仓库快照。`npm run test:catalog` 用本机 Chrome 断网检查桌面与手机布局、全部图片、筛选、获取指令和互动演示。可用 `MZC_BROWSER=msedge` 改用 Edge，重发版在命令后加 `-- dist/release/v2.9.0-r2`。

修改说明文字请编辑[指南模板](tools/visitor_guide.py)和[图鉴界面](tools/catalog.html)。新玩法在[功能登记表](tools/cit_features.py)和小馆提示中维护。改动地图的菜单、指令或玩法后请复核操作说明。图标来源、展位与指令的对应规则见[图鉴更新经验](docs/lessons/release-guides.md)。

### 协作者的发行附件

星灯雪镇 1.0.0 默认附带[原版离线导览与专用校验文件](https://github.com/TBQ4416/Mizuno-CIT-Seasons/releases/tag/snow-town-v1.0.0)。整套发行会另行生成总校验清单。图鉴和入馆指南自动加入，不用重复登记。旧圣诞馆图册保留在对应历史版本。

协作者可把 HTML、TXT、表格或其他配套文件放在 `docs/` 或 `outputs/` 内可提交的位置，连同[附件清单](tools/release_assets.json)一起提交。每个文件增加一条记录，填写供玩家阅读的 `title`、所配产品 `product`（与 `versions.json` 的产品键一致）、对应产品版本 `version` 和仓库相对路径 `path`。例如给 CIT 1.4.0 添加说明时可登记以下内容。

```json
{"title":"装饰操作说明","product":"CIT","version":"1.4.0","path":"docs/CIT_Guide.txt"}
```

可用 `filename` 指定下载文件名，用 `sha256` 锁定已发行附件的原始内容。重新执行 `npm run release:prepare` 和 `npm run release:check`，核对发行正文、`versions.json` 的 `companions` 及总校验清单。缺件、重名、摘要不符或与所配产品版本不符时停止。只放入预览目录的文件不会自动上传。

原始素材在 `sources/java` 和 `work/atrium/inputs/original.mcpack`。历史移植脚本存档 `sources/porting-scripts.zip` 记录早期转换工具，部分依赖当时的临时目录，仅供查阅。当前开发以 `packs` 为准。

## 同步

常规协作可以手动提交并推送。先用 `git status -sb` 和 `git diff --cached --stat` 检查范围，选择本次修改，不要加入服务器、缓存、用户目录和凭据。

```powershell
git push origin develop
git fetch origin
git status -sb
```

开发者可以选择把 [post-commit 示例](tools/hooks/post-commit) 安装到自己克隆的 `.git/hooks/post-commit`，已有钩子请先人工合并。仅在目标远端和跟踪分支匹配时，钩子才会把 `develop` 的本地提交普通推送到同名分支。它不会提交文件，也不会操作 `main`。其他分支与其他克隆默认不自动同步。

本次只需保留本地提交时，在当前 PowerShell 中设置 `$env:MZC_NO_PUSH='1'`，结束后用 `Remove-Item Env:MZC_NO_PUSH` 清除。下次成功推送将包含先前未推送的提交。网络或认证失败时保留本地提交。若远端已更新，先 `git fetch origin` 和 `git log --left-right --oneline HEAD...origin/develop`，核对并合并后再推送。禁止强制覆盖他人的提交。
