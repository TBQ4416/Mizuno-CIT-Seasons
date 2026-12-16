from look import *
BOOKDIR=WORK/'folio'
BOOKDIR.mkdir(exist_ok=True)
ZONES=[
 # Anchor, panorama, lead and other scenery from saved states
 ('aisle','樱树长廊',.87,[('central','南门钟楼'),('balcony','樱树环廊'),('dome','穹顶观景台'),('atnight','钟楼夜色')]),
 ('spring','晨露花房',1,[('flowers','睡莲池'),('tulips','郁金香苗圃'),('glasshouse','窗外樱花')]),
 ('light','晴潮灯塔',.98,[('sail','沿岸木栈道'),('fish','海风鲜铺'),('reef','潮池观察窗')]),
 ('street','麦香食街',1,[('sugar','麦穗烘焙坊'),('coffee','榛果咖啡馆'),('pies','甜品柜台')]),
 ('amber','工坊长街',.87,[('workbench','木作间'),('iron','赤炉锻造厂'),('stone','矿石陈列室')]),
 ('studys','星尘图书室',.68,[('i628','打字机'),('i638','地球仪'),('spy','星轨观象台')]),
 ('night','织光长街',.23,[('inn','旅舍门廊'),('bedroom','晨橡房'),('festival','两翼灯火')]),
 ('bells','平安夜雪松',.12,[('piano','羊毛合奏厅'),('snowy','迷你雪人'),('souvenirs','冬青礼物屋')]),
 ('frame','虹彩礼堂',.99,[('roof','琉璃露台'),('ceiling','花窗仰望'),('h8p8','十七色陶瓦廊')]),
 ('kit','试装木亭',.99,[('field2','试装墙与吊梁'),('plot','自由建造草坪'),('yard','木亭全景')])]
def direction(tag):
 eye,aim,_,*rest=views[tag]
 x,y,z=np.array(aim)-eye
 return [round(math.atan2(x,-z),5),round(math.atan2(y,math.hypot(x,z)),5)]
def still(tag,level=1,size=1440,aa=2,quality=2,night=False):
 eye,aim,fov,*opts=views[tag]
 kwargs=dict(daylight=.04 if night else level,fog=.0005,exp=.78 if level>.6 else .83)
 return develop(shoot(eye,aim,fov,width=size,height=round(size*9/16),**kwargs,aa=aa,quality=quality))
def panorama(tag,level=1,size=3584,aa=2,quality=1):
 eye,aim,*_=views[tag]
 x,y,z=eye
 return develop(shoot(eye,[x,y,z-1],width=size,height=size//2,aa=aa,ortho=-1,quality=quality,exp=.77,daylight=level,fog=.0005))
def check():
 out=Image.new('RGB',(1152,5*290),'#292a24')
 for j,(tag,title,lev,_)in enumerate(ZONES):
  im=panorama(tag,lev,576,1,0);out.paste(im,(576*(j%2),290*(j//2)))
 out.save(VIZ/'ptest.png')
def recital():
 # The hidden tour has its own entry point, outside the ten-stop index.
 frame('coda',(136.5,4.05,-129.7),(136.25,4.38,-142),77)
 still('coda',.35,1600,3).save(BOOKDIR/'coda.webp',quality=91,method=4)
 panorama('coda',.35,3840,2,2).save(BOOKDIR/'all-coda.webp',quality=90,method=4)
 frame('coda_keys',(139.6,4.58,-132.1),(135.8,3.62,-139.2),79)
 still('coda_keys',.34,1680,3).save(OUT/'Seasons_coda.jpg',quality=95,subsampling=0)
def collection(mode):
 start=time.time()
 meta=[]
 for j,(tag,title,lev,shots)in enumerate(ZONES):
  record=dict(anchor=tag,angle=direction(tag),images=[])
  for idx,(key,name) in enumerate([(tag,title),*shots]):
   if mode in ('all','flat'):
    im=still(key,lev,size=1600 if not idx or key in ('central','roof','ceiling')else 1344,night=key in ('atnight','festival'))
    im.save(BOOKDIR/(key+'.webp'),quality=88,method=4)
   record['images'].append([key,name])
  if mode in ('all','pano'):
   im=panorama(tag,lev,3840,2,2)
   im.save(BOOKDIR/('all-'+tag+'.webp'),quality=88,method=4)
  meta.append(record)
  print(j,tag,round(time.time()-start,2),flush=True)
 save(WORK/'folio.json',meta)
if __name__=='__main__':
 init();catalog()
 if len(sys.argv)<2:check()
 elif sys.argv[1]=='coda':recital()
 else:
  collection(sys.argv[1])
  if sys.argv[1]=='all':recital()

