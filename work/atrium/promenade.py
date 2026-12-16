"""Short, score-timed in-engine-independent flight through the actual map."""
from look import *
import soundfile as sf, imageio_ffmpeg as ff,random
TEMP=WORK/'film'
TEMP.mkdir(exist_ok=True)
# Source tag, sections (in bars), sunlight, pan/tilt/dolly delta in blocks, focus shift and field of view.
shots=[
 ('central',2,1,(-8,2.5,-8),(-1,4.2,0),58,'水野四季馆','花时圆舞曲  ·  存档渲染巡游'),
 ('aisle',2,.89,(0,1.8,-7),(0,3,-3),71,'花时中庭','樱树长廊'),
 ('spring',1,.95,(-1.5,.18,.15),(-.4,0,0),65,'春芽温室','晨露花房'),
 ('flowers',1,.94,(1,.72,2),(-1,-.24,0),57,'春芽温室','睡莲池'),
 ('light',2,.96,(-4,1.68,-3.3),(0,-1.8,0),51,'晴潮鱼市','晴潮灯塔'),
 ('street',1,1,(0,.7,-5),(-1.5,.3,0),57,'麦香食街','沿街小铺'),
 ('sugar',1,.98,(1,.14,1.58),(0,0,.2),49,'麦香食街','麦穗烘焙坊'),
 ('coffee',1,.94,(.6,-.2,-1.4),(0,.15,-.05),52,'麦香食街','榛果咖啡馆'),
 ('workbench',1,.89,(.52,.32,1.95),(0,.27,-.5),52,'琥珀工坊','木作间'),
 ('studys',1,.75,(-1,.38,-2),(.05,.6,-1),55,'暮色书院','星尘图书室'),
 ('i628',1,.69,(.46,-.1,.62),(0,0,0),50,'暮色书院','打字机'),
 ('frame',1,.84,(-1.6,.32,-.4),(-.3,.2,-1),61,'彩陶花窗馆','虹彩礼堂'),
 ('roof',1,1,(2.5,-1.25,.46),(1,0,1),61,'彩陶花窗馆','琉璃露台  ·  顶面连纹'),
 ('ceiling',1,.96,(1,.05,1.7),(.4,0,.3),72,'彩陶花窗馆','仰望花窗  ·  底面连纹'),
 ('field2',1,.89,(3.5,-1.6,3.8),(1,0,1),57,'筑梦庭院','自由建造  ·  128 × 128'),
 ('bedroom',1,.64,(-1.2,.3,1.55),(0,.32,0),59,'织光旅舍','晨橡房'),
 ('festival',1,.14,(0,.3,3.6),(0,.83,0),61,'织光旅舍','两翼灯火'),
 ('piano',1,.49,(.9,-.1,-1.2),(-1,0,-.2),51,'初雪玩具街','羊毛合奏厅'),
 ('bells',1,.12,(-1.55,.72,-.3),(.5,1.4,0),55,'初雪玩具街','平安夜雪松'),
 ('atnight',2,.045,(0,3.6,8),(0,2.6,0),55,'水野四季馆','钟楼夜色  ·  晚安')
]
FPS=24
def renderfilm(row,u,width=256,aa=1,q=0):
 tag,count,s,delta,pan,zoom,*_=row
 eye,aim,*_=views[tag]
 # Continuous gentle push, with an ease in and out while the foreground moves.
 k=u-.5-.058*math.sin(math.tau*u)
 eye=np.array(eye)+np.array(delta)*k
 aim=np.array(aim)+np.array(pan)*k
 return develop(shoot(eye,aim,zoom,width=width,aa=aa,quality=q,threads=7,daylight=s,exp=.83 if s<.5 else .78,fog=.00052))
def review():
 start=time.time()
 for idx in range(2):
  width=240;h=round(width*9/16)
  out=Image.new('RGB',(width*3,10*(h+1)),'#fff')
  for y,row in enumerate(shots[idx*10:idx*10+10]):
   for x,k in enumerate([0,.5,1]):out.paste(renderfilm(row,k,width),(width*x,(h+1)*y))
  out.save(TEMP/('rush%d.jpg'%idx),quality=91)
 print(time.time()-start)
 print(sum(t[1]for t in shots))
 for i in (0,1,5,10,18):
  t=time.time();renderfilm(shots[i],.5,1280,2,1)
  print(i,time.time()-t)
if __name__=='__main__' and len(sys.argv)==1:
 init();catalog();review()


def musiccut():
 # Play an A-A' miniature using this map's actual studio recording. Cut at equal bar phases.
 src,rate=sf.read(D/'score/sounds/music/seasons/bloom.ogg',dtype='float32',always_2d=True)
 rng=random.Random(2746396)
 tempo=[1+(.018 if j in [3,7]else -.006)+(.042 if j==7 else 0)+rng.uniform(-.009,.009)for j in [n%8 for n in range(-4,36)]]
 marks=np.rint(np.cumsum([0]+tempo)*(180/73)*rate).astype(int)
 assert len(src)==marks[-1]
 a=marks[12];b=marks[28];t=int(.32*rate)
 f=np.sin(np.linspace(0,np.pi/2,t))[:,None]**2
 # Preserve the downbeat in the second phrase.
 audio=np.concatenate([src[:a-t],src[a-t:a]*(1-f)+src[b-t:b]*f,src[b:]]).astype('f')
 audio[:rate//3]*=np.linspace(0,1,rate//3)[:,None]
 audio[-rate*2:]*=np.cos(np.linspace(0,np.pi/2,rate*2))[:,None]**2
 sf.write(TEMP/'theme.wav',audio,rate)
 timing=np.r_[marks[:12],marks[28:]-(b-a)]/rate
 assert len(timing)==sum(r[1]for r in shots)+1
 return np.rint(timing*FPS).astype(int)
@lru_cache(None)
def label(rowid,w):
 row=shots[rowid]
 scale=w/1280
 w2=int(630*scale);h2=int(200*scale)
 sub=Image.new('RGBA',(w2,h2))
 d=ImageDraw.Draw(sub)
 # A soft linear tint within the lower-left corner only, plus an ivory title and brass rule.
 y,x=np.mgrid[0:h2,0:w2]
 alpha=.74*np.clip(1-(x/w2)**1.5,0,1)*np.sin(np.clip(y/h2*1.65,0,1)*math.pi/2)**2
 sub.paste((21,28,21,255),(0,0,w2,h2),Image.fromarray(np.uint8(alpha*255)))
 title=ImageFont.truetype('C:/Windows/Fonts/STZHONGS.TTF',int((39 if rowid in (0,len(shots)-1)else 34)*scale))
 small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',round(16*scale))
 def dot(a,b):return round(a*scale),round(b*scale)
 d.line([dot(48,83),dot(48,145)],fill='#f8ca7b',width=max(2,int(2.25*scale)))
 d.text(dot(65,102),row[-2],fill='#fffcf0',font=title,anchor='lm',stroke_width=1,stroke_fill='#4a3e29')
 d.text(dot(67,141),row[-1],fill='#ffe7ba',font=small,anchor='lm')
 return sub
def with_label(im,i,u):
 tag=label(i,im.width)
 visibility=min(1,u*14,(1-u)*14)
 if visibility>=.001:
  if visibility<1:
   tag=tag.copy();tag.putalpha(tag.getchannel('A').point(lambda a:round(a*visibility)))
  im.paste(tag,(0,im.height-tag.height),tag.getchannel('A'))
 if i==0 and u<.112 or i==len(shots)-1 and u>.79:
  x=u/.112 if i==0 else (1-u)/.21
  im=Image.blend(Image.new('RGB',im.size,(8,15,14)),im,.5-.5*math.cos(math.pi*x))
 return im
MOVIE=OUT/'Mizuno_Seasons_Tour.mp4'
def master(width=1920,test=False):
 start=time.time();h=round(width*9/16)
 marks=musiccut();dur=marks[-1]/FPS
 print('total',marks[-1],dur,flush=True)
 if test:
  with_label(renderfilm(shots[0],.63,960,2,1),0,.63).save(TEMP/'start.jpg',quality=94)
  return
 last=0
 for i,row in enumerate(shots):
  mark=last+row[1];n=marks[mark]-marks[last];last=mark
  path=TEMP/('%02d-%s.mp4'%(i,row[0]))
  flags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS
  if path.is_file():continue
  dest=TEMP/(path.stem+'.temp.mp4')
  command=[ff.get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{h}','-r',str(FPS),'-i','pipe:0','-vf','scale=out_color_matrix=bt709,format=yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:v','libx264','-crf','16','-threads','4','-preset','medium','-an',str(dest)]
  p=subprocess.Popen(command,stdin=subprocess.PIPE,creationflags=flags)
  for k in range(n):
   u=k/(n-1)
   im=with_label(renderfilm(row,u,width,2,1),i,u)
   p.stdin.write(im.tobytes())
  p.stdin.close();assert p.wait()==0
  dest.replace(path)
  print(i,row[0],n,round(time.time()-start,2),'s',flush=True)
 save(TEMP/'clips.txt',''.join("file '%02d-%s.mp4'\n"%(i,row[0]) for i,row in enumerate(shots)))
 output=TEMP/'tour.mp4'
 subprocess.run([ff.get_ffmpeg_exe(),'-y','-loglevel','error','-f','concat','-safe','0','-i',str(TEMP/'clips.txt'),'-i',str(TEMP/'theme.wav'),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-metadata','title=水野四季馆 · 花时漫游 | 存档离线渲染','-movflags','+faststart',str(output)],check=True,creationflags=flags)
 subprocess.run([ff.get_ffmpeg_exe(),'-v','error','-xerror','-i',str(output),'-f','null','-'],check=True,creationflags=flags)
 output.replace(MOVIE)
 print(sha(MOVIE),MOVIE.stat().st_size)
if __name__=='__main__' and len(sys.argv)>1:
 init();catalog();master(test=sys.argv[1]=='test')

