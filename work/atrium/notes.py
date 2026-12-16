"""Visitor hand-off and the reproducible record of the packaged edition."""
from common import *
WORLD=OUT/'Mizuno_Seasons_1.0.7.mcworld'
EXTRA=OUT/'Mizuno_CIT_1.2.13.mcaddon'
ROOM=OUT/'Mizuno_Gallery_1.2.13.mcworld'
HTML=OUT/'Mizuno_Seasons_Guide.html'
MP4=OUT/'Mizuno_Seasons_Tour.mp4'
heading='水野四季馆  ·  花时漫游'
def writeText(name,t):
 p=OUT/name;p.write_bytes((t.strip()+'\n').replace('\n','\r\n').encode('utf-8-sig'))
def opening():
 text=f"""{heading}
基岩版 26.70 起  /  展馆 1.0.7  /  装饰 1.2.13

先打开哪一个文件

只想快速试装饰，打开 {ROOM.name}。这是 27 × 36 格的独立暖木陈列馆，带装饰包和导览。
首次进入正对陶罐，手中拿着虞美人。点击陶罐插花，换到第 7 格或第 8 格换花，第 9 格空手取回。
第一排最左侧的两盆新芽可以分开插，分别点两边的盆口。想试壁挂，拿羽毛点方块即可翻页。
「壁挂试转」第一页从左到右依次是黑色枝形烛台、红饰松枝、《月下白鹿》、虞美人和红色郁金香。
第三排左侧是三款调料架。用壁挂旋转杖转一档，再潜行点击一次即可回正。
用羽毛或纸点方块翻页，指南针打开目录、返回茶室或切换到「壁挂试转」。潜行用指南针取样。
小馆换页时会清空展台、插花及框内物品，长期搭建请选展台以外的位置。下方九馆和音乐介绍适用于大地图。

想参观完整的九馆，打开 {WORLD.name} 就够了。
导入完成后，在「世界」里选择「{heading.replace('  ',' ')}」。
地图已内置水野工艺 1.21.110 原材质、装饰行为包与资源包、导览、十首分区配乐和一首隐藏曲。
若已玩过旧版，请把 1.0.7 导入为新世界。旧存档会保留原来的建筑和进度。
1.21.110 是材质包版本，地图用的是较新的方块和脚本功能。导入地图无需开启实验。

想把装饰带到其他世界，打开 {EXTRA.name}。导入后在该世界启用这套行为包和资源包。
更新旧存档建议先导出一个副本。若已有多个版本，使用 1.2.13 即可。
从 1.2.5 升级后，走近以前铺好的花窗，等附近区块加载，装饰包会补齐横铺的接缝。
从 1.2.7 升级后，旧天窗沿用原有连接状态，无需拆掉重铺。新版展馆已经内置 1.2.13。

想先看一圈，打开 {HTML.name}。所有图片、全景和歌曲都在文件里。
用浏览器拖动环顾，点击展区切换。点播放才会出声。网页的清单和音量与存档分别保存。
{MP4.name} 是 1.0.0 版参观短片。新版花窗和隐藏房间可在 1.0.7 地图和配套离线导览中查看。

从樱花树下出发

北     春芽温室      晴潮鱼市      麦香食街
       彩陶花窗馆    花时中庭      琥珀工坊
南     初雪玩具街    织光旅舍      暮色书院

· 手持指南针点方块可打开导览。瞄准装饰使用，可看同款详情、前往展品位置、领取或去庭院试摆。
· 选择「九馆地图」前往展区、小店和观景点。走遍九馆后可在地图页领取九馆纪念星。
· 潜行时用指南针点方块，传到筑梦庭院。照样再做一次，返回原来参观的位置和朝向。
  128 × 128 格草坪留给你自由建造。南侧木亭有试装墙、吊梁、材料箱与返回牌。建造会随存档保存。
· 在「音乐」里按 5% 调音量，0 为静音。默认 55%，可跟随展区换曲或固定一首循环。
  如果听不见，请同时检查游戏的主音量和音乐音量。在「参观设置」里还能调时间和防误拆。
· 地图默认单人创造模式，开启命令，关闭随机刻、自然刷怪、天气变化、火势蔓延和 TNT 爆炸。
  想做涉及生长或红石的其他测试时，可另存一份世界并自行调整规则。

圣诞彩球与花叶

· 小房间用指南针选「互动体验」，第一排最右边两件能装叶。大馆可从「材料与互动用品 → 彩球与树叶」领取样品。
· 拿原版树叶点彩球或花叶，装叶前后都能用两把旋转杖，潜行反转。拿剪刀点击取出树叶，保留原来两个角度。
· 可把金、红、白彩球和四款花叶混搭。接缝上整颗球或单侧花片会隐藏，拆开就会恢复。斜角按部件处理。
· 栅栏与门可按住连续放置。栅栏门接墙降低，拆墙回升，含水时可手动或红石开关。主世界木制款会燃烧，也可作燃料。
  下界砖栏和木栏仍可互连。门接墙时，另一端的玻璃片有时也会连上。

给陶罐插花

· 指南针 → 材料与互动用品 → 花器与鲜花，可领四件花器和四种花。搜索「插花」能找到全部 12 件展品。
· 陶罐、两色双耳罐、三款细颈陶瓶、发芽的小盆栽、浅编篮、浅水盆和三种木盆都能插花。
  陶器和木盆上面请空出一格。普通装饰旋转杖可以让花和花器一起旋转，取花后瓶塞或幼芽会恢复。
· 手持原版花点击容器，换花时直接拿另一朵来点。支持 22 种，包括四种郁金香、铃兰、玫瑰丛、向日葵和眼眸花。
  生存插入的花会保留自定义名称和说明。空手取回或换花时优先放入背包，背包满时掉在脚边。
  打破花器时生存放入的花也会掉出。创造插花不耗物品，取下时不会再产生物品。

先试这五处

1　彩陶花窗馆 → 琉璃露台 / 花窗仰望
   陶瓦廊有上下传送牌。上层目标落点为 -48.5  71  8.5，楼下为 -48.5  64  11.5。
   顶面和底面直接用 Mizuno 的原图。青色六面都能向四周连接，其余 12 色沿一条线连纹。
   单块显示 3 号图，两块用 2、0，三块用 2、1、0，再加一格就多一段 1 号图。
   成片时南北成列，列与列之间保留窗棂。东西向单排会自动转向。不同颜色之间各自收边。
   在「材料与互动用品」中领取「花窗天顶」或「连纹窗与栅栏」，到庭院试铺 3 × 3，再挖掉中心格。
2　麦香食街 → 麦穗烘焙坊与榛果咖啡馆
   试试 #444 吐司机、#521 手摇磨豆机和 #451 蛋糕。可分次吃的餐点吃完约 45 秒后补齐。
3　暮色书院 → 航图与信笺
   点击 #628 打字机看第三行浅灰字逐字出现。旁边的 #638 蓝色地球仪也能转动。
4　初雪玩具街 → 羊毛合奏厅
   在小兔乐队拿胡萝卜点 #182 棕兔玩偶，到雪人乐队拿雪球点 #206 迷你雪人，或带上音符盒听合奏。
5　织光旅舍 → 晨橡房
   手持床点 #1 原木床架，装上后按原版规则使用。潜行用剪刀可拆下无人使用的床。
   空手试试凳子、窗帘和台灯。想换个角度，从「材料与互动用品」领旋转杖。

两把旋转杖

· 从指南针的「材料与互动用品」领取，或在创造物品栏中搜索「壁挂旋转杖」。
· 普通旋转杖调整水平方向。新杖在墙面内转动装饰，正对装饰点击顺时针 22.5°，潜行点击逆时针。
  共 16 档，转满一圈回正。两把杖可交替使用，横向占多格的装饰仍然锁定。
· 所有壁挂直立时用原方块显示，保留原贴图、明暗和选取范围。1.2.10 的直立壁挂加载后自动恢复，无需重放。
  三款调料架全程使用方块。其他壁挂倾斜时才用显示实体，跨过 0° 时可能有轻微明暗差异。
· 枝形烛台、双烛摆件、壁挂火炬和悬臂烛灯倾斜时继续逐帧播放。用木棍点击可试灯。
· 合成壁挂旋转杖用木棍、金锭、紫水晶碎片各一，摆放顺序不限。命令 /give @s mzc:wall_rotator
· 竖向多格装饰整体旋转，仍点原占位格操作。物品框里的物品跟着转，空手可单独转物品。
  原版墙牌需要保持直立。已装入的告示牌先潜行空手取下，框回正后再装。

散场之后，还有一首

想自己找彩蛋的话，到羊毛合奏厅听完小兔们的演出，留心蓝白三角旗下的提示。

· 进门左手边，轻点唱片机（-87 64 53）或上方的牌子，进入暮潮听音室。
· 进屋自动循环播放《The End of the World》。面对钢琴，左牌原路返回，右牌从头重播。
  返回后恢复之前的选曲设置。用指南针打开音乐设置可调音量，或暂时停播这首曲子。
· 想自己演奏，坐到琴凳上，空手点黑白键。六个八度共 72 键。停播伴奏仍能弹琴，调到 0 则一同静音。
· 离线导览里，打开「初雪玩具街」的「羊毛合奏厅」取景图，点左上角「散场之后，还有一首」。
  可以环顾四周、暂停或拖动进度。返回合奏厅后，原曲回到进入彩蛋前的位置。弹琴功能在地图里。
· 原曲由 Arthur Kent 作曲、Sylvia Dee 作词。馆内为单独编配的纯器乐版，木管与弦乐接唱主旋律。
  配器使用 Versilian Studios 的 VSCO 2 Community Edition 乐器采样和合成音色，未使用歌手录音。

展品编号为导览与图鉴共用的编号。合并款会领取主物品，落地、挂墙或吊挂时按放置面变化。
展馆的防误拆仅用于防止手误。建议在筑梦庭院自由试建，避免直接改动展品。
"""
 writeText('入馆指南.txt',text)
def proof():
 from wallcheck import verify as check_wall
 wall=check_wall()
 from leafcheck import verify as check_leaf
 leafcases=check_leaf()
 leaves=read(WORK/'leaftest.json')
 rails=read(WORK/'railtest.json')
 assert [(x['phase'],x['forms'],x['actors']) for x in leaves]==[('rotate',7,3),('reload',7,0)]
 assert rails==dict(woods=11,masks=176,items=21,smelted=3)
 for name,label,stats in [('leaftest',o['phase'],o) for o in leaves]+[('railtest','build',rails)]:
  folder=WORK/'runs'/(WORK/(name+'.txt')).read_text()/label
  log=(folder/'console.log').read_text('utf8')
  assert 'SEASONS SUCCESS '+js(stats) in log and '1.2.13' in log and 'Quit correctly' in log
  assert not (folder/'issues.txt').read_text('utf8').strip()
 assert wall['walls']==read(WORK/'addon.json')['walls']==438 and wall['tall']==13
 runs=read(WORK/'walltest.json')
 assert [(p['phase'],p['actors']) for p in runs]==[('rotate',1),('reload',0)]
 for phase in runs:
  base=WORK/'runs'/(WORK/'walltest.txt').read_text()/phase['phase']
  t=(base/'console.log').read_text('utf-8')
  assert 'SEASONS SUCCESS '+js(phase) in t and '1.2.13' in t and 'Quit correctly' in t
  assert not (base/'issues.txt').read_text('utf-8').strip()
  if phase['phase']=='rotate':
   assert 'mzc:torch_5_wall lit and unlit views, fixed anchor and return to zero OK' in t
   for plant in ('spruce_leaves_2a','poppy_0_wall','red_tulip_0_wall'):
    assert plant+' native placement and return to zero OK' in t
 for suffix,version,cases,actors in [('', '1.2.9',4,3),('10','1.2.10',5,5)]:
  upgrade=read(WORK/f'wallupgrade{suffix}.json')
  assert upgrade==[dict(old=True,cases=cases,actors=actors),dict(old=False,cases=cases,actors=1)]
  for report,name,ver in zip(upgrade,('legacywall','upgradedwall'),(version,'1.2.13')):
   base=WORK/'runs'/(WORK/(name+suffix+'.txt')).read_text()/'upgrade'
   t=(base/'console.log').read_text('utf8')
   assert 'SEASONS SUCCESS '+js(report) in t and ver in t and 'Quit correctly' in t
   assert not (base/'issues.txt').read_text('utf8').strip()
 cert=read(WORK/'certificate.json');audit=read(WORK/'audit.json')
 match=read(WORK/'ctm_check.json');glass=read(WORK/'glass_lab.json');old=read(WORK/'legacy_updated.json')
 cap=read(WORK/'capcheck.json');gallery=read(WORK/'allcardsQA.json');boards=read(WORK/'sampleQA.json')
 forms=read(WORK/'forms.json');intro=read(WORK/'guideQA.json');film=read(WORK/'film/movie-proof.json')
 for log in ('rejoin','glasslab','release','checkrays','checkall'):
  base=WORK/'runs'/(WORK/(log+'.txt')).read_text()/{'rejoin':'legacy','glasslab':'panes','release':'world'}.get(log,'lab')
  assert (base/'issues.txt').exists() and not (base/'issues.txt').read_text('utf-8').strip(),log
  t=(base/'console.log').read_text('utf-8')
  assert 'Version: 1.26.70.3' in t and 'Quit correctly' in t,log
  if log=='release':assert t.lower().count('successfully found the block')==4
  else:assert 'SEASONS SUCCESS' in t,log
  if log=='checkrays':assert '"count":1052,"exact":1031,"wet":7,"bad":0'in t,log
  if log=='checkall':assert 'restocked mzc:cake_1' in t and 'both signs OK' in t and 'listening room, replay and return OK' in t
  assert ('1.2.8' if log in ('rejoin','glasslab') else '1.2.13') in t
 assert sha(WORLD)==cert['archive']['sha256']
 assert sha(EXTRA)==read(WORK/'addon.json')['sha256']
 assert sha(MP4)==film['sha256']
 small=read(WORK/'roomtest.json')
 assert small['vases']==12 and small['flowers']==1
 import vaseart
 vaseart.generate(check=True)
 from vasecheck import verify as check_vases
 combinations=check_vases()
 flowers=read(WORK/'vasetest.json')
 assert [(o['phase'],o['actors']) for o in flowers]==[('arrange',1),('reload',0)]
 for o in flowers:
  assert o['vases']==len(vaseart.VASES)==12 and o['flowers']==len(vaseart.FLOWERS)==22
  base=WORK/'runs'/(WORK/'vasetest.txt').read_text()/o['phase']
  t=(base/'console.log').read_text('utf8')
  assert 'SEASONS SUCCESS '+js(o) in t and '1.2.13' in t and 'Quit correctly' in t
  assert not (base/'issues.txt').read_text('utf8').strip()
 assert small['walls']==wall['walls'] and small['pages']==30 and small['art']==0
 base=WORK/'runs'/(WORK/'smallroom.txt').read_text()/'tour'
 assert not (base/'issues.txt').read_text('utf8').strip()
 t=(base/'console.log').read_text('utf8')
 assert 'SEASONS SUCCESS '+js(small) in t and '1.2.13' in t and 'Quit correctly' in t
 assert 'checked page 1 art=0' in t and 'checked page 30 art=0' in t
 checks=[WORLD,EXTRA,ROOM,HTML,MP4]
 assert all(p.is_file()for p in checks)
 assert len(cert['packs'])==5 and list(cert['packs'].values()).count([1,2,13])==2
 assert list(cert['packs'].values()).count([1,0,7])==2 and forms['passed']
 assert len(cert['music'])==11 and cert['music'][-1]['sha256']==sha(D/'score/sounds/music/seasons/coda.ogg')
 assert not intro['errs'] and not intro['requests'] and len(intro['records'])==10
 assert match['bad']==0 and not audit['rails']['errors'] and not audit['db']['missing_ids']
 assert old['already']==old['after']==old['match']==300
 assert cap['originals']==cap['decoded']==boards['textures']==95 and cap['horizontal']==832
 assert boards['rotated']==[36,36] and boards['pixels']==boards['actual']*256
 assert gallery['cards']==gallery['sights']==gallery['pages']==1059 and gallery['miss']==0
 checksums='\n'.join(sha(p)+'  '+p.name for p in checks)
 (OUT/'SHA256SUMS.txt').write_bytes((checksums+'\n').encode('ascii'))
 text=f"""{heading}  /  验收记录（展馆 1.0.7 · 装饰 1.2.13）
基岩版专用服务器 1.26.70.3  ·  本地隔离测试  ·  2026-12-17

成品复核
· 地图压缩包内 {cert['archive']['files']:,} 项。验证 LevelDB 可读，世界内 2 个行为包和 3 个资源包的标识与版本对应。
· 原材质包 {cert['mizuno']:,} 个文件逐个比对一致。独立装饰包 1.2.13 和地图内嵌版逐个文件一致。
· {audit['placed']:,} 个地图构件方块与保存的数据对照。展品陈列记录 {audit['placements']:,} 处。
· 图鉴 1,059 款，其中 980 个主款、79 个合并摆法。地图中 6 个兼容变体不另占图鉴编号。
· 原木轴向实核，X 轴 {audit['db']['axes']['x']:,}，Z 轴 {audit['db']['axes']['z']:,}，竖直 {audit['db']['axes']['y']:,}。
· 23 处小建筑使用分区配色。{audit['rails']['count']:,} 块连通栅栏的邻接状态符合预期。
· 发行地图解压后启动，重新查询了天窗、塔钟和自由草坪等 4 个点位。存档未带入测试玩家或实验选项。

暖木陈列馆小地图
· 从 1.2.5 小馆的空白平坦世界模板生成，保留 27 × 36 格房间和茶室，内置 1.2.13 装饰与小馆导览。
· 在副本中首次生成房间，检查开局准星、工具和补给箱。首屏核对 12 个容器，插入虞美人并翻页确认清理。模拟玩家倾斜画作后回正，再倾斜后换页。两次都确认显示实体已清除。
· 翻过 {small['pages']} 页，逐格核对 {small['walls']} 种壁挂及其竖向分件，再从互动体验页反向翻回。未在 Windows 客户端手动试玩。

彩球、树叶和栅栏
· 静态复核 7 款的 16 个水平角度、16 个墙面角度和 64 种相邻组合，共 {leafcases:,} 组，核对原贴图、剔除方向及显示层。
· 服务端模拟玩家共 {sum(o['clicks'] for o in leaves)} 次操作。先转再加叶、加叶再转、剪刀取回、存档重载和拆邻块恢复均通过。检查实体属性，未在客户端逐帧验证。
· 11 款栅栏共 {rails['masks']} 种连接布局和 {rails['items']} 款栅栏及门的放置测试通过。接墙高度、含水开关、红石、熔炉和原版对照测试通过。

花器与鲜花
· 静态检查 13 处盆口、22 种花和 16 个方向，共 {combinations:,} 种组合，核对几何与贴图引用、盆口中心和重合平面。
· 在隔离测试世界中完成 {sum(o['clicks'] for o in flowers)} 次模拟点击，逐一测试 12 件花器，另在陶罐上轮换全部 22 种原版花。
· 生存插花、取回、替换和满背包掉落均保留原物品名称与说明。创造插花不扣物品，取花不产生副本。
· 检查普通方块放置、瓶口遮挡和双盆分开插花，转过 90° 后换花只影响被点的盆。保存带花双耳罐，重启后核对花种和角度，再打破确认掉出一朵原花。

壁挂旋转杖
· 共 {wall['walls']} 种壁挂摆法，其中 {wall['tall']} 种为竖向多格。横向跨格的装饰继续锁定。
· 静态比对 {wall['views']} 种外观的 {wall['faces']:,} 个贴图面，检查四面墙上共 {wall['poses']:,} 个角度组合。
· 三款调料架共检查 {wall['nativePoses']} 个水平和墙面角度组合，复核方块材质和几何体。全包方块状态组合数为 {wall['permutations']:,}。
· 对照原动画贴图检查 {wall['animatedLayers']} 个动画图层的 {wall['frameChecks']} 个帧位置、播放间隔和各面的取样范围。倾斜时的单面剪裁材质单独核对。
· 隔离服中实际放置黑色枝形烛台、红饰松枝、虞美人、红色郁金香，确认回正时都用原方块，测试烛台开关及倾角。
· 从 1.2.10 升级的四件直立壁挂自动恢复原方块，另一件倾斜的烛台保留朝向、倾角和点亮状态。
· 在 1.2.9 保存三款调料架和一幅挂画，用 1.2.13 加载副本，确认方向、角度保留，调料架不再依赖旧显示实体。
· 隔离测试世界中模拟点击 {sum(p['clicks'] for p in runs)} 次，核对正转、潜行反转、16 步回正、两把旋转杖交替使用及落地装饰排除。
· 检查壁灯开关、双格挂画、物品框和时钟的状态。保存重启后角度保留，拆除后未留下显示实体。

连接玻璃
· Java 原包 13 组规则和 {cap['originals']} 张玻璃 PNG 已核对，贴图逐字节一致。南北和东西两种铺法各测 1 至 32 格，合计 {cap['horizontal']} 组，每组检查顶面和底面。
· 静态枚举 13 色共 {cap['patterns']:,} 种邻接情形，检查 {cap['checks']:,} 个可见面、{cap['columns']:,} 组竖纹和 {cap['seams']:,} 组接边像素。
· 1.2.8 的玻璃专项回归记录沿用至本版，连接代码和贴图保持不变。服务端另测 {glass['count']:,} 种平面排列，含跨区块、挖空、更换颜色和多层叠放，共 {glass['hits']:,} 次状态核对。
· 重新读档核对 {match['cells']:,} 个玻璃与陶瓦坐标，状态不符 {match['bad']} 处。
· 从 1.2.5 独立测试世界升级，未拆除的平台中 {old['already']} / 300 块玻璃在模拟玩家走近后连纹正确，12 组竖窗保持原顺序。
· 连接只发生在相同的玻璃之间。12 种竖窗保留侧边窗棂，青色才是六面都按周边拼接的款式。

参观与互动
· 在发行地图副本中用模拟玩家测试指南针往返和朝向、试放打字机、九馆传送与印章、展品防误拆、塔钟校时、露台上下与餐点补齐。
· 展品视线检测共 1,059 个目标。1,031 个命中指定坐标，21 个命中紧邻的同款方块。另有 7 个水草展品位于水池观察窗后，需隔玻璃观看。
· 另外通过脚本检查 {forms['screens']} 次菜单展示、{forms['idQueries']:,} 次检索。没有逐一真人操作每一项互动。
· 模拟玩家从羊毛合奏厅进入暮潮听音室，点按琴键与重播牌，返回原位置，保留原有选曲模式与九馆印章。
· 脚本检测六个八度共 72 个琴键的音高映射、停播和静音。十首分区配乐与一首彩蛋器乐改编共 {cert['seconds']:.3f} 秒。
· 《The End of the World》长 {cert['music'][-1]['seconds']:.3f} 秒。逐曲解码检查双声道音频，核对打包文件。

离线文件
· 浏览器离线读取全部 {gallery['cards']:,} 张图鉴卡、{gallery['plans']} 张位置图、{gallery['angles']} 张全景和 {gallery['posters']} 张取景图。核对 {gallery['pins']:,} 个标点，无越界。
· 另测独立的听音室全景和隐藏曲，核对播放、暂停、重播、音量、返回时的原曲进度和跨区切换。
· 试铺预览读取 {boards['textures']} 张实际玻璃贴图，核对 {boards['seen']:,} 组面向和邻接组合，复查 {boards['actual']:,} 个绘制出的格子。
· 1.0.0 版短片仅供参观路线参考。MP4 全片解码通过。1920 × 1080，24 帧每秒，{film['frames']:,} 帧，{film['seconds']:.2f} 秒。
· 展品图、全景和影片为离线渲染。没有启动 Windows 游戏客户端核对最终着色、设备声音和实际帧率。

文件 SHA-256
{checksums}
"""
 writeText('验收记录.txt',text)
 print(checksums)
if __name__=='__main__':
 opening()
 if 'final'in sys.argv:proof()

