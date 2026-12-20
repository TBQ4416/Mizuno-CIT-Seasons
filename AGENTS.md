# 本工程的协作约定

## 本地开发

- 本地调试和热更新时，直接修改 `%APPDATA%\Minecraft Bedrock\Users\Shared\games\com.mojang` 下的开发包。行为包在 `development_behavior_packs\MizunoSeasonsDev`，资源包在 `development_resource_packs\MizunoSeasonsDev`。
- 仅做本地修改时，改完并验证开发包即可。不用仓库副本覆盖 dev 目录，不改普通安装包和存档，不提交或推送。
- 需要打包或提交时，先核对差异，再将本次改动同步到仓库的 `packs/BP` 和 `packs/RP`。开发包与仓库包各自保留原有 UUID 和配套依赖，开发版名称前缀只留在本地。

## BP 和 RP 的 manifest.json 版本号

项目版本写作 `[a, b, c]`，表示项目开发进度。每次更新按影响最大的改动升一次版本，较低位归零。

| 改动范围 | 更新规则 | 从 1.2.33 升至 |
| --- | --- | --- |
| 全局重构 | `a` 加 1，`b`、`c` 归零 | 2.0.0 |
| 新增或删除功能、组件 | `b` 加 1，`c` 归零 | 1.3.0 |
| 微调或修复 Bug | `c` 加 1 | 1.2.34 |

同步更新配套 BP、RP 的 `header.version`、各项 `modules[].version` 和按 UUID 引用对方的 `dependencies[].version`。项目升版时保持 `format_version`、`min_engine_version` 和 Script API 依赖版本不变。仅修改文档时无需升版。

## 仓库交付

- 日常交付只更新独立装饰包和暖木陈列馆，在小房间里测试。大展厅（水野四季馆）暂时停留在 1.0.7，待用户提出需要后再更新。
- 用户要求后续在这个工作区完成的项目更新同步到公开仓库 [TBQ4416/Mizuno-CIT-Seasons](https://github.com/TBQ4416/Mizuno-CIT-Seasons) 的 `develop` 分支。先检查 `git status -sb`、远端地址和分支。保持其他人的未提交修改及提交历史完整。
- 更新完成后运行与变更有关的检查，只暂存本次交付范围的文件。核对差异，提交后检查远端 `develop` 是否已包含提交。本机启用了限定目标的 post-commit 钩子。若尚未同步，使用普通 `git push origin develop`。网络或权限异常要说明本地提交与远端状态。用户要求仅保留本地时可设置 `MZC_NO_PUSH=1` 跳过自动推送。
- 遇到协作者的新提交先取回并检查。禁止强制推送、覆盖他人更改或擅自改动仓库可见性。稳定版本通过单独的合并或发布流程更新。没有发布要求时保留 `main` 和现有发行版。
- 开发入口见 [CONTRIBUTING.md](CONTRIBUTING.md)。保留材质来源、模型索引与包 UUID。不要提交服务端程序、个人世界、凭据、游戏设置、运行日志和依赖缓存。新加文件时留意根目录采用白名单。
