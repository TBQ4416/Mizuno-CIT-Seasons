from scene import *
from baker import *
from musicbook import BOOK,info
from keyboard import build_keys, key_sounds
GUIDE=D/'guide'; SCORE=D/'score'
ICONS=['lantern','seeds_wheat','boat_spruce','bread','leather','book_writable','bed_pink','snowball','amethyst_shard','brick']
def format_packs():
 save(GUIDE/'manifest.json',manifest('四季馆 · 漫游手册','guide','script',[{'uuid':uid('score'),'version':VERSION}]))
 save(SCORE/'manifest.json',manifest('四季馆 · 四季与暮潮','score','resources'))
 build_keys()
 sounds={}
 key_sounds(sounds)
 for slug in [*(rec[0] for rec in BOOK),'coda']:
  f='sounds/music/seasons/'+slug
  assert (SCORE/(f+'.ogg')).stat().st_size>700000
  sounds['seasons.music.'+slug]={'category':'music','sounds':[{'name':f,'stream':True,'load_on_low_memory':True,'volume':1.0}]}
 save(SCORE/'sounds/sound_definitions.json',{'format_version':'1.14.0','sound_definitions':sounds})
def xyz(x,y,z):return [x+.5,y+63,z+.5]
def data():
 nav=read(WORK/'nav.json')
 assert [n['i']for n in nav]==list(range(1,len(all_ids)+1))
 a=read(WORK/'HINTS.json')
 from vaseart import VASES
 from leafart import FORMS
 for k in FORMS:a[k]='装树叶 · 双杖可转 · 剪刀取叶 · 贴合面自动隐藏'
 for k in VASES:
  a[k]=('两盆可分插 · ' if k=='flower_pot_1' else '')+'插花 · 持花插入或换花 · 空手取回'
 pack=[]; use=['']; extra={};rooms=[]
 for i,k in enumerate(CAT,1):
  n=nav[i-1];d=CAT[k]
  m=index[d['主款 ID'][4:]]
  note=d['用法']
  if note not in use:use.append(note)
  if n['room']not in rooms:rooms.append(n['room'])
  pack.append([k,d['中文名称'],d['英文名称'],list(groups).index(d['分类']),m,n['zone'],rooms.index(n['room']),*n['loc'],n['stand'][0],n['stand'][2],*n['aim'],use.index(note),a.get(k,''),d['放置方式']])
 for k in all_ids[len(CAT):]:extra[k]=index[k.replace('_infested','')]
 places=[[]for _ in range(10)];dest={}
 for n,x,y,z,u,v,w in spots:
  target=[n,xyz(x,y,z),xyz(u,v,w)]
  if n in {r[2]for r in Z}:dest[n]=target
  elif n=='南门钟楼':places[6].append(target)
  else:
   j=zone(x,z);known=[r[0] for r in places[j]]
   if n in known:target[0]=n+' · 东'
   places[j].append(target)
 h=[]
 for j,(x,z,n,b,c,_,_,s)in enumerate(Z):
  assert (WORK/f'mizuno/textures/items/{ICONS[j]}.png').exists()
  h.append([n,c,s,ICONS[j],dest[n],places[j]])
 trays=[]
 foodlist=json.loads(re.search('const foods=(.*?);',(BP/'scripts/living.js').read_text('utf8'))[1])
 for i,x,y,z,q,r,cl in placements:
  k=dk(i)
  if k in foodlist and x<240:trays.append([x,y+63,z,k,pal[cl[0][3]][1],*foodlist[k][:2]])
 # Compact column intervals, only for intentional protection of the existing visit area.
 ranges=[]
 for x in range(-104,105):
  # Numpy has no bool/flatten ambiguity in the transition array.
  strip=(V[x+160,56:295,:]!=0)
  lines=np.diff(np.pad(strip,((0,0),(1,1))),axis=1)
  ranges.append('|'.join(''.join(chr(0x400+61+t) for t in np.flatnonzero(row))for row in lines))
 body=dict(CATALOG=pack,CATEGORIES=list(groups),NOTES=use,EXTRA=extra,ROOMS=rooms,HALLS=h,TRACKS=info(),PANELS=[[x,y+63,z,k]for x,y,z,k in portals],MEALS=trays,COLUMNS=ranges)
 shapes={'CATALOG':'[string,string,string,number,number,number,number,number,number,number,number,number,number,number,number,number,string,string][]',
 'HALLS':'[string,string,string,string,[string,number[],number[]],[string,number[],number[]][]][]','MEALS':'[number,number,number,string,Record<string, string|number|boolean>,number,boolean][]',
 'PANELS':'[number,number,number,string][]'}
 save(GUIDE/'scripts/data.js','\n'.join((('/** @type {'+shapes[k]+'} */\n') if k in shapes else '')+'export const '+k+'='+js(v)+';' for k,v in body.items())+'\n')
 save(WORK/'handbook.json',body)
 print(len(pack),len(rooms),'rooms',len(portals),'actions',len(trays),'meal states','aliases',extra)
if __name__=='__main__':
 restore();format_packs();data()
