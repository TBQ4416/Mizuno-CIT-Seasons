from common import *
from guidebuild import GUIDE,SCORE
import base64
GUIDEPATH=OUT/'Mizuno_Seasons_Guide.html'
folio=WORK/'folio'
def b64(path):return base64.b64encode(path.read_bytes()).decode('ascii')
story=[
 '穿过钟楼下的石拱门，沿着地砖上的青色花纹走到樱树边。两侧木梯通往环廊，回头还可以看见穹顶的四面大钟。',
 '先到花房看一排多肉，再沿着苗圃找垂下来的吊盆。池边的睡莲最适合从低处看，绕到花房外，还能比较挂墙与落地两种摆法。',
 '灯塔旁停着两只帆船，穿过码头就到鱼铺和果蔬商行。七款海草和海带藏在潮池的青色玻璃后，可在图鉴里查到摆放位置。',
 '循着条纹遮阳篷找面包房。点一次吐司机等面包弹起，再到咖啡馆转动磨豆机。可以分次享用的蛋糕吃完后会重新摆上桌。',
 '顺着木架、炉台和皮具铺看看工匠如何收纳东西。矿石陈列室的墙面留出了试挂画框的位置，屋外还有旧城石材架。',
 '在红毯尽头翻看桌上的摆设，试试打字机和会转的地球仪。出门沿着花径绕到观象台，能看见蓝色天窗下的星图。',
 '六间客房用了不同的木头和花窗。柜旁的箱子里备有床和剪刀，可以亲手装配床架。夜里沿长街向南走，尽头是大钟楼。',
 '从挂满彩球的雪松出发，去合奏厅找兔子和小雪人。试着分别拿胡萝卜、雪球和音符盒跟它们互动。',
 '坐在礼堂的木墩上看彩窗，再去陶瓦廊点牌子登上琉璃露台。十五扇九格天窗展示了十三种玻璃，从楼上楼下都能看清连纹效果。',
 '128 × 128 格草坪整片留空。边灯相隔 16 格，南侧长亭备有补给、试装墙和吊梁。潜行使用指南针对方块可返回刚才的参观位置。']
def dataset(short=False):
 a=read(WORK/'handbook.json');f=read(WORK/'folio.json')
 line=next(l for l in (RELEASE/'Mizuno_Catalog.html').read_text('utf-8-sig').splitlines()if l.startswith('const {items,groups'))
 old=json.loads(line.split('=',1)[-1].rstrip(';'))['items']
 assert len(old)==len(a['CATALOG'])==1059
 images=[];radii=[]
 for i,t in enumerate(a['CATALOG']):
  obj=old[i]
  assert obj['k']==t[0]
  images.append(obj['img']);radii.append(obj['size'])
 details={k:a[k]for k in ['CATALOG','CATEGORIES','NOTES','ROOMS','TRACKS','HALLS']}
 subprocess.run(['node','paneindex.cjs'],cwd=D,check=True)
 details.update(sizes=radii,story=story,views=f,glass=read(WORK/'panes.json'))
 assets={'thumb':images,'still':{},'pano':[],'audio':[]}
 for j,r in enumerate(f):
  for key,name in r['images']:
   assets['still'][key]=b64(folio/(key+'.webp'))
  assets['pano'].append(b64(folio/('all-'+r['anchor']+'.webp')))
  assets['audio'].append(b64(SCORE/('sounds/music/seasons/'+a['TRACKS'][j][0]+'.ogg')))
 return details,assets
def publish():
 details,assets=dataset()
 # The encore is only reachable from the piano photograph. Keep it out of
 # the regular ten-room panorama tour and the numbered soundtrack.
 assets['coda']={'still':b64(folio/'coda.webp'),'pano':b64(folio/'all-coda.webp'),
                 'audio':b64(SCORE/'sounds/music/seasons/coda.ogg')}
 sights=WORK/'sights'
 assets['sight']=[b64(sights/f'v{n+1}.webp')for n in range(len(details['CATALOG']))]
 assets['plan']=[b64(sights/f'plan{j}.webp')for j in range(9)]
 s=(D/'kiosk.html').read_text('utf-8-sig')
 sub={'/*STYLE*/':'album.css','/*PLAYER*/':'panorama.js','/*APP*/':'album.js','/*PANE*/':'pattern.js'}
 for k,p in sub.items():
  assert s.count(k)==1
  s=s.replace(k,(D/p).read_text('utf-8-sig'))
 s=s.replace('/*INDEX*/',js(details).replace('</','<\\/')).replace('/*MEDIA*/',js(assets))
 assert not re.search(r'(?:href|src)="https?://',s)
 preview=WORK/"guide.next.html"
 save(preview,s)
 os.replace(preview,GUIDEPATH)
 print(GUIDEPATH,GUIDEPATH.stat().st_size)
if __name__=='__main__':publish()

