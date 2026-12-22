"""Render the in-game atlas from the web atlas, using the pack's own artwork."""
import base64
import io
import json
import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from common import OUT, RP

W, H = 1600, 940
PAPER = '#f5e8c6'
INK, GREEN, RED, GOLD = '#412d23', '#234d44', '#903d36', '#e7bf73'
FONTS = Path('C:/Windows/Fonts')


def atlas():
    raw = (OUT/'Mizuno_Christmas_Atlas_1.2.0.html').read_text('utf8')
    start = raw.index('const data=')+len('const data=')
    data = json.JSONDecoder().raw_decode(raw, start)[0]
    def decode(encoded):
        return Image.open(io.BytesIO(base64.b64decode(encoded))).convert('RGB')
    ground = decode(raw.split('id="ground" src="data:image/jpeg;base64,')[1].split('"',1)[0])
    assert data['bounds'] == [-201,-199,408,374] and ground.size == (2448,2244)
    return data, ground, [decode(p['picture']) for p in data['plots']]


@lru_cache(None)
def texture(path):
    return Image.open(RP/('textures/'+path+'.png')).convert('RGBA')


@lru_cache(None)
def font(size, bold):
    return ImageFont.truetype(str(FONTS/('msyhbd.ttc' if bold else 'msyh.ttc')), size)


def box(cx, cy, w, h):
    return (round(cx-w/2),round(cy-h/2),w,h)


class Page:
    def __init__(self, phone=False):
        self.image = Image.new('RGB',(W,H),INK)
        self.pen = ImageDraw.Draw(self.image)
        self.phone = phone
        self.areas = []
        tile = texture('blocks/planks_spruce').resize((176,176),Image.Resampling.NEAREST)
        for i in range(0,W,176):
            for j in range(0,H,176):
                self.image.paste(tile,(i,j))
        self.rect((5,5,W-10,H-10),None,INK,5)
        self.rect((19,19,W-38,H-38),PAPER,INK,5)
        self.rect((26,26,W-52,H-52),None,'#c39452',3)
        self.rect((37,37,953,866),'#e2d8b9',INK,5)
        for x in (14,W-15):
            for y in (14,H-15):
                self.pen.ellipse((x-6,y-6,x+6,y+6),GOLD,INK,2)

    def rect(self,area,fill,edge=None,border=2,r=0):
        x,y,w,h=area
        self.pen.rounded_rectangle((x,y,x+w-1,y+h-1),r,fill,edge,border)

    def label(self,x,y,string,size,color=INK,bold=True):
        face=font(size,bold)
        a,b,c,d=self.pen.textbbox((0,0),string,font=face)
        self.pen.text((round(x-(a+c)/2),round(y-(b+d)/2)),string,font=face,fill=color)

    def icon(self,x,y,path,n):
        image=texture('items/'+path).resize((n,n),Image.Resampling.NEAREST)
        self.image.paste(image,(x-n//2,y-n//2),image)

    def chip(self,area,title,size,color=GREEN,icon=None):
        x,y,w,h=area
        self.rect((x-2,y+3,w+4,h+2),INK,r=10)
        self.rect(area,color,INK,3,9)
        self.rect((x+5,y+5,w-10,h-10),None,GOLD,2,6)
        if icon:
            self.icon(x+int(h*.52),y+h//2,icon,int(h*.64))
        self.label(x+w/2+(h*.32 if icon else 0),y+h/2-1,title,size,PAPER)
        return area

    def background(self,picture):
        self.image.paste(picture.resize((943,856),Image.Resampling.LANCZOS),(42,42))
        self.rect((42,42,943,856),None,GOLD,3)

    def compass(self,x=108,y=130):
        p=self.pen
        p.ellipse((x-43,y-43,x+43,y+43),PAPER,INK,3)
        p.ellipse((x-35,y-35,x+35,y+35),None,GOLD,2)
        for i in range(4):
            def pt(dx,dy):
                a=i*math.pi/2
                return (round(x+dx*math.cos(a)-dy*math.sin(a)),round(y+dx*math.sin(a)+dy*math.cos(a)))
            p.polygon([pt(0,-39),pt(10,0),pt(0,0)],RED if i==0 else GREEN)
            p.polygon([pt(0,-39),pt(-10,0),pt(0,0)],GOLD)
        self.label(x,y-60,'N',28,INK)

    def head(self,name,subtitle):
        self.icon(1073,110,'map_filled',94)
        self.label(1292,113,name,59 if len(name)<=5 else 46,GREEN)
        self.label(1261,191,subtitle,30,'#735236')
        self.pen.line((1026,233,1540,233),'#bc9155',3)
        self.close=(1471,61,82,82)
        self.chip(self.close,'×',54,RED)

    def overview(self,data,ground,plots):
        self.background(ground)
        self.compass()
        mobile=self.phone
        for i,(name,x,z,*_) in enumerate(data['places']):
            px=round(42+(x+201)*943/408)
            py=round(42+(z+199)*856/374)
            cy=py+(48 if z<=0 else -48)
            cx=px
            if i==9:  # Glass dome, to the west of the flower-window gallery.
                cx,cy=(141,428)
            if i==11:cy=py-39
            if i==10:cy=py+12
            size=29 if mobile else 24
            width=size*len(name)+24
            height=56 if mobile else 47
            self.pen.line((px,py,cx,cy),INK,9)
            self.pen.line((px,py,cx,cy),GOLD,4)
            self.pen.ellipse((px-12,py-12,px+12,py+12),GOLD,INK,4)
            area=box(cx,cy,width,height)
            self.chip(area,name,size,RED if i in (0,9,10,11) else GREEN)
            self.areas.append(box(cx,cy,width+(25 if mobile else 12),84 if mobile else 59))
        self.head('星灯雪镇','轻触地名传送   /   手机' if mobile else '点击地名传送   /   电脑')
        self.label(1096,278,'所在区域',31,INK)
        self.rect((1200,246,340,68),'#e9d4aa','#c19a68',2,7)
        self.location=(1200,246,340,68)
        for i,plot in enumerate(plots):
            x=1023+i*270
            if mobile:
                area=(1023,330+112*i,518,101)
                self.chip(area,data['plots'][i]['name'],42,GREEN,'snowball' if i==0 else 'brick')
                self.areas.append(area)
                continue
            area=(x,334,248,200)
            self.rect(area,INK,r=5)
            self.image.paste(plot.resize((238,131),Image.Resampling.LANCZOS),(x+5,339))
            self.chip((x,459,248,75),data['plots'][i]['name'],33,GREEN)
            self.areas.append(area)
        labels=['店铺与景点','查找展品','集章册','返回导览']
        icons=['book_normal','spyglass','nether_star','door_spruce']
        for i,title in enumerate(labels):
            area=(1023+(i%2)*270,562+(i//2)*105,248,90)
            self.areas.append(self.chip(area,title,32 if mobile else 30,'#704529',icons[i]))
        self.areas.append(self.chip((1023,784,518,99),'＋  放大所在区域',43 if mobile else 39,RED))
        return self


def spaced(points):
    # Fit numbered touch targets to the actual landings, with leaders when
    # two adjacent doors would otherwise land under the same finger.
    pos=[]
    for x,y in points:
        cand=((round(x+r*math.cos(t*math.pi/12)),round(y+r*math.sin(t*math.pi/12)))
              for r in range(0,414,9) for t in range(24))
        a,b=next((a,b) for a,b in cand if 99<=a<=925 and 101<=b<=840 and
                 all(abs(a-u)>=115 or abs(b-v)>=115 for u,v in pos))
        pos.append((a,b))
    return pos


def detail(ground,plots,entry,number,total):
    title,zone,stops,center,span=entry
    page=Page()
    cx,cz=center
    if zone==9:
        page.background(plots[0 if cz<0 else 1])
        targets=[(514,752)]
    else:
        ratio=943/856
        x0,z0=cx-span*ratio/2,cz-span/2
        patch=ground.crop(tuple(round(v*6) for v in
                          (x0+201,z0+199,x0+201+span*ratio,z0+199+span)))
        page.background(patch)
        targets=[(round(42+(pos[0]-x0)*856/span),round(42+(pos[2]-z0)*856/span))
                 for _,pos in stops]
    page.head(title,f'街区详图   /   {number:02}  ·  {total:02}')
    page.label(1281,270,'点地图编号或地名前往',30,GREEN)
    page.areas.append(page.chip((1023,788,518,98),'−  缩小回全镇',42,RED))
    page.areas.append(page.chip((1023,680,247,90),'‹  上一页',38,'#704529'))
    page.areas.append(page.chip((1293,680,247,90),'下一页  ›',38,'#704529'))
    page.pins=[]
    for i,((label,_),(x,y),(a,b)) in enumerate(zip(stops,targets,spaced(targets),strict=True)):
        color=RED if i==0 else GREEN
        if abs(a-x)+abs(b-y)>20:
            page.pen.line((x,y,a,b),INK,10)
            page.pen.line((x,y,a,b),GOLD,5)
        page.pen.ellipse((a-35,b-33,a+35,b+37),INK)
        page.pen.ellipse((a-33,b-33,a+33,b+33),color,GOLD,5)
        page.label(a,b,str(i+1),39,PAPER)
        page.pins.append(box(a,b,110,110))
        h=min(104,360//len(stops))
        area=(1023,303+i*h,518,h-8)
        page.areas.append(page.chip(area,f'{i+1}   {label}',min(40,h-26),color))
    return page
