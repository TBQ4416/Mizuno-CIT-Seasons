# 怎样把彩球和花叶直接套在树叶上，挖回时各掉一件

适用于独立 CIT 1.3.0（`@minecraft/server` 2.12.0）、生活装饰与暖木陈列馆 2.8.0（2.13.0-beta）。最低基岩版为 26.70。服务端测试环境为 1.26.71.1。

## 两种装配顺序

原先必须先摆放空装饰，再手持树叶装入。直接对树冠点击会把装饰放到邻格。现在手持[三款圣诞彩球和四款花叶](../../packs/BP/scripts/leaf_data.js)中的任一款右击已有树叶，即可原地套上。潜行时仍可单独放置装饰。含水或已经套过装饰的树叶不能再次装配。生存模式还会保留改名或带自定义数据的物品。

[装配脚本](../../packs/BP/scripts/leaf.js)在 [playerInteractWithBlock](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/playerinteractwithblockbeforeevent?view=minecraft-bedrock-stable) 中识别首次点击。进入可写阶段后重新检查玩家、距离、维度、手持槽位和原方块，确认这个位置还没有装饰。一位玩家先成功，后到的点击就不会再扣料。

两种顺序最终都用原版树叶和一个 `mzc:leaf_trim` 实体。直接套叶保留原树种，设置持久状态防止自然消失，生存只扣一件装饰。反向装入只扣一片树叶。手持剪刀右击取回树叶并留下装饰，背包已满时把树叶放到地面。彩球按 16 向放置，四款花叶按四向放置。两把杖都能继续使用。

## 破坏时核对新掉落

对同一款已装饰的树叶分别徒手挖掘、用剪刀破坏、使用精准采集和时运。直接让树叶走原版掉落，徒手时可能只有树苗或没有任何掉落。无条件再补一片树叶，剪刀和精准采集又会多出一片。

1. 在 [playerBreakBlock 前事件](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/playerbreakblockbeforeevent?view=minecraft-bedrock-stable) 记录玩家、维度、坐标、装饰实体和格内已有掉落的 ID。取消或超时的记录自动失效。
2. 在[破坏成功的后事件](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/playerbreakblockafterevent?view=minecraft-bedrock-stable) 比对原树种和实体。保留这次掉落的一片正确树叶，缺少时才补发。移除这次破坏产生的树苗、木棍等原版副产物，返还对应装饰一件。已有掉落和命名物品不参与处理。创造模式或关闭方块掉落时只清理显示。
3. 首轮测试发现，后台巡检有时会先看到空气，提前清除装饰。破坏所在刻跳过这个实体的巡检，让后事件处理它。另因 [setProperty](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/entity?view=minecraft-bedrock-stable#setproperty) 的新值到下一刻才可读，同刻操作优先读取刚写入的款式和角度，避免取到默认彩球。

## 复测、升级和回退

构建后运行 `python -B work/atrium/leaftest.py --cit` 和 `python -B work/atrium/leaftest.py`。用 `--direct` 可单独执行新装配测试。[模拟玩家](../../work/atrium/leaftest.js)核对七款装饰、十一种树叶、两人同格点击、重复点击、潜行绕过、改名物品、满背包、关闭掉落、创造模式、工具耐久、双杖和重开后的状态。直接套叶和两种顺序的双掉落均已通过。模拟玩家空手点击原版树叶未触发交互事件，潜行空手取叶仍需客户端确认。剪刀取叶已验证。

两套包各完成 131 次点击和两次重开。另用脚本模拟同一刻内第二位玩家紧接着破坏，并让属性读取始终返回默认值，七款都返还了原树叶和正确装饰。这项时序边界由模拟验证，未在真实联机客户端复现。

沿用现有方块、实体、树种属性和款式编号。升级前备份世界，成对更新行为包和资源包，无需重放已有装饰。回退使用配套旧包和升级前备份，旧版没有直接套叶和保证双掉落的处理。
