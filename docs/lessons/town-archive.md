# 雪镇优化后得到 brpak，怎样生成并核对 brarchive

适用于[星灯雪镇 1.0](../town.md)（开发构建 1.4.3）、生活装饰 2.5.2、Windows BDS 1.26.70.3、`@minecraft/server` 2.13.0-beta 和 `@minecraft/server-ui` 2.0.0。验证对象是[正式版地图](../../outputs/水野四季馆/Mizuno_Snow_Town_1.0.0.mcworld)和[归档版地图](../../outputs/水野四季馆/Mizuno_Snow_Town_1.0.0_brarchive.mcworld)。

## 输出模式和保护范围

按[微软包优化说明](https://learn.microsoft.com/en-us/minecraft/creator/documents/bedrockserver/pack-optimization?view=minecraft-bedrock-stable)准备包含五个包的输入目录。在 26.70 上省略模式会得到 `.brpak`，试用 `output_mode` 或 `output_format` 也没生成目标归档。根据 [26.70 更新说明](https://www.minecraft.net/en-us/article/minecraft--bedrock-edition-26-70-changelog)和实测，将配置项写成 `"mode": "brarchive"`，用 `PackOptimizerConfigPath` 传给专用服务器。

保持 [Bedrock Wiki 说明的世界文件结构](https://wiki.bedrock.dev/documentation/file-types)，只优化内置包。BDS 合并小文件、精简 JSON，再由外层 ZIP 压缩。按[归档格式](https://github.com/bedrock-crustaceans/brarchive/blob/main/FORMAT.md)可以直接读出文件名和数据，无需密钥。此方式不提供加密或防提取能力，不能在包里放秘密信息。

## 构建与回读

在仓库根目录运行[打包脚本](../../work/atrium/noel_brarchive.py)。第一条需要本地 Windows BDS，可用 `--server` 指定程序路径。第二条只用 Python 标准库。

```powershell
python work/atrium/noel_brarchive.py
python work/atrium/noel_brarchive.py --verify
```

脚本要求源文件的 SHA-256 与 1.0 正式版相同。构建只在临时目录处理两个行为包和三个资源包，完整回读通过后才替换归档版。升级地图时须先核对新版本的源文件、包数量和优化格式。

- [Mojang Creator Tools 的存储过滤规则](https://github.com/Mojang/minecraft-creator-tools/blob/main/app/src/storage/StorageUtilities.ts#L134-L146)将 `brarchive` 和 `__brarchive` 列入忽略项。仅检查外层文件名无法确认内容齐全。
- 逐项核对归档和散文件。BDS 给 68 个结构、33 个语言文件、18 个音频文件和 1 个材质文件写入零长度索引，这些路径必须有原始散文件。对同时存在两份的 JSON，两份都要检查。
- 世界数据库、世界设置、脚本、音频和图像须逐字节相同。包清单只允许新增 `header.pack_optimization_version` 为 `0.1.0`。精简 JSON 时有 18 份文件的小数末位发生变化，检查相对误差不超过 `2e-15` 且单精度表示相同。模拟改动一段脚本、一份音频、世界设置或清单版本，四次均被拒绝。

## 实测与回退

外层 ZIP 从 32,345 项减至 599 项，含 326 个归档，下载大小从 74,521,264 降至 61,216,342 字节。从用户提供的 1.0 地图和仓库同版地图分别构建，两份归档的 [SHA-256](../../outputs/水野四季馆/SHA256SUMS-dev.txt) 相同。解压后的逻辑字节数从 111,375,959 增至 119,817,805，包含索引和保留的散文件。未测客户端导入速度、实际磁盘占用或运行内存。

- 用[复开检查](../../work/atrium/noel_delivery.py)的 `check_world` 在临时世界加载成品。1,024 个雪原区块、15 个方块探针通过，开服前后均核对到 19,570 处装饰，未发现额外积雪。
- 在另一份临时世界中，用正式版导览源文件注入[模拟玩家测试](../../work/atrium/noel_test.js)，将带测试入口的导览包重新归档后运行。晴天、降雪、恢复晴天的切换，两个自由建造区、20 种材料双向转换、电脑和手机导览传送均通过。还验证了九馆集章、54 位居民、10 只宠物、12 位舞伴、五个演出时间点的舞台和灯光状态及谢幕复位。交付文件不含测试入口。
- 客户端还需复核导入、指南针界面、灵动视效和实际听感。两版都创建新世界，没有旧存档迁移步骤。遇到兼容问题时保留已有世界，另行导入普通正式版即可，个人建造进度不会随重导自动转移。
