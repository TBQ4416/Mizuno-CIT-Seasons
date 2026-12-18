"""Moving ink for the twelve 18 by 22 prints, in source pixel coordinates."""
import math


def heart(base, pen, t):
    # The second beat follows the first a little more softly.
    pulse=max(0, 4-abs(t-5), 3-abs(t-11), 4-abs(t-19), 3-abs(t-25))
    w=pulse//2
    black=base.getpixel((6,6))
    paper=base.getpixel((4,6))
    pen.rectangle((5,6,12,12),paper)
    for y in range(6-w,13+min(1,w)):
        inset=round((3+w)*max(0,y-9)/(3+min(1,w)))
        pen.line((5-w+inset,y,12+w-inset,y),black)
    pen.point((5-w,6-w),paper)
    pen.point((12+w,6-w),paper)
    pen.line((8,6-w,9,6-w),paper)
    if pulse:
        pen.line((6-w,8-w,6-w,9-w),"#c98c64")
        pen.point((7-w,7-w),"#fad68c")
        if pulse>=2:
            pen.line((7,9,10,9),"#bb4841")
            pen.line((8,10,9,10),"#bb4841")
            for x in (7,10):pen.point((x,8),"#bb4841")
    # A little brass pulse travels along the nameplate.
    x=5+(t%14)//2
    pen.line((x,14,x,15),"#bd7451")
    pen.point((x+1,15),"#f6ce82")


def fuse(base, pen, t):
    # A paper fuse sputters out with a curl of smoke.
    ink=base.getpixel((5,7))
    paper=base.getpixel((3,3))
    if t<=18:
        h=min(3,t,19-t)
        x=8+int(h>1)
        pen.line((8,7,8,7-h),ink)
        pen.point((x,7-h),"#c26938")
        for side in (-1,1):
            pen.point((x+side*(1+t%2),7-h+(t//2%2)*2-1),"#d6a051")
        if 11<=t<=18:
            pen.line((6,10,7,10),ink)
            pen.line((10,10,11,10),ink)
            pen.line((7,13,10,13),paper)
            pen.line((8,14,9,14),paper)
    else:
        for j in range(2):
            k=t-19-3*j
            if k<0 or k>=9:continue
            y=6-k//3
            x=8+round(math.sin(k*.67)*2)
            pen.line((x,y,x+1,y),"#a09990" if k<6 else "#d4cbbf")
        if t<22:
            pen.line((7,11,10,11),paper)
            pen.line((5,14,12,14),ink)


def dancers(base, pen, t):
    # Two cut-paper dancers take turns jumping over their own shadows.
    pen.rectangle((3,3,14,18),base.getpixel((3,3)))
    for j,(x,y,ink,eye) in enumerate([(10,5,(10,5),(9,6)),(7,8,(7,8),(6,9))]):
        shade=base.getpixel(eye)
        color=base.getpixel(ink)
        k=(t+7*j)%14
        leap=(0,0,0,1,2,2,2,1,0,0,0,0,0,0)[k]
        if j:leap+=int(leap==2)
        pen.line((x-1,y+10,x+1,y+10),"#d3d0cd" if not j else "#444444")
        y-=leap
        pen.rectangle((x-1,y,x+1,y+4),color)
        for side in (-1,1):
            pen.point((x+side,y+1),shade)
            arm=-1 if (side==1) ^ (t//7%2==1) else 1
            if 3<=k<=6:arm=-1
            pen.line((x+side,y+3,x+3*side,y+3),color)
            pen.line((x+3*side,y+3,x+3*side,y+3+arm*2),color)
            foot=side*(2+int(leap>0))
            pen.line((x,y+5,x+foot,y+5),color)
            pen.point((x+foot,y+6-int(leap>0)),color)
    if 6<=t<=22:
        x=4+int(t%5==0)
        y=6-t//8
        pen.line((x,y,x,y+2),"#444444")
        pen.point((x+1,y),"#444444")
        pen.point((x-1,y+2),"#444444")


def peek(base, pen, t):
    ink=base.getpixel((5,7))
    # The whole stamp leans towards the glance.
    gaze=1 if 3<=t<=10 else -1 if 13<=t<=20 else 0
    dx=gaze if 6<=t<=9 or 16<=t<=19 else 0
    pen.rectangle((5,7,12,14),base.getpixel((3,3)))
    pen.rectangle((5+dx,7,12+dx,14),ink)
    y=10 if gaze else 11
    for x in (6+dx,11+dx):
        if t in (11,12,21) or x>9 and t in (24,25):
            pen.line((x-1,y,x+1,y),"#666258")
            continue
        pen.line((x-1,y,x+1,y),base.getpixel((5,11)))
        pen.point((x+gaze,y),base.getpixel((6,11)))
    if 22<=t<=27:
        pen.line((8,13,9,13),"#f4efe9")
        for x in (7,10):pen.point((x,12),"#f4efe9")
    if gaze:
        x=8+4*gaze
        pen.line((x,5,x+gaze,5-int(dx!=0)),ink)
        if dx:pen.point((x-gaze,4),ink)


def loom(base, pen, t):
    # Brass and rust threads follow the original woven diamond paths.
    colors=("#b78357","#efb763","#f8dc9c","#bf7852")
    for y in range(21):
        for x in range(17):
            radius=abs(x-8)+abs(y-10)
            phase=t-radius
            if not 0<=phase<10:continue
            if base.getpixel((x,y))[0]>150:
                pen.point((x,y),colors[phase//3])
            elif (x%8,y%6) in ((0,2),(4,5)) and phase<6:
                r=int(1<=phase<=4)
                pen.line((max(0,x-r),y,min(16,x+r),y),"#ffc777")
                pen.line((x,y-r,x,y+r),"#ffc777")


def waves(base, pen, t):
    # Roll the woven crests back and forth. A goldfish breaks the surface.
    for y in range(2,20):
        step=round(3*math.sin(math.tau*t/29)*math.sin(y*.45))
        for x in range(18):
            pen.point((x,y),base.getpixel(((x-step)%18,y)))
    x=round(t*.78)-2
    y=13-round(7*math.sin(t*math.pi/29))
    for u,v in ((-2,-1),(-2,1),(-1,0),(0,0),(0,-1),(0,1),(1,0),(2,0)):
        if 0<=x+u<18:
            pen.point((x+u,y+v),"#5a4837" if u==1 else "#f7ce76" if v==1 else "#df8e46")
    for j in range(3):
        k=t-7*j
        if 0<k<9:
            pen.point((2+5*j,12-k//2),"#f2e5c9")


def sprout(base, pen, t):
    k=min(t,29-t)
    green=base.getpixel((9,10))
    # The top leaf unfolds first, then a flower opens in its place.
    pen.rectangle((10,3,11,4),base.getpixel((0,0)))
    pen.line((9,6,9,5-min(k,2)),green)
    pen.line((10,4,11,4),green)
    x=9+round(math.sin(t*.4))
    pen.line((9,4,x,3),green)
    r=min(2,k//3)
    for dx,dy in [(-1,0),(1,0),(0,-1),(0,1)]:
        pen.line((x,3,x+r*dx,3+r*dy),"#c36952")
    if k>=9:
        for dx in (-1,1):
            for dy in (-1,1):pen.point((x+dx,3+dy),"#e58e66")
    pen.point((x,3),"#ffd176")
    if 12<=t<=26:
        pen.point((12+round(math.sin(t*.55)),3+(t-12)//2),"#d67155")


def coast(base, pen, t):
    # The car follows the seafront road while the moon stays over the palms.
    colors={y:base.getpixel((2,y)) for y in range(13,19)}
    dx=round(3*math.sin(2*math.pi*t/29))
    for y in range(13,19):
        pen.line((5,y,13,y),colors[y])
        for x in range(5,14):
            p=base.getpixel((x,y))
            if p in (base.getpixel((8,13)),base.getpixel((6,18))):
                pen.point((x+dx,y),p)
            elif p==base.getpixel((8,14)) and y==14:
                pen.point((x+dx,y),p)
    if 3<=t<=26:
        for x in (7,11):
            pen.point((x+dx,17),"#ad8864" if t%3==0 else "#403448")
        pen.point((5+dx,15),"#fbe4a4")
        pen.point((13+dx,15),"#d8664f")
    for y in (19,20):
        pen.line((0,y,17,y),base.getpixel((17,y)))
        pen.line((5+dx,y,13+dx,y),"#332c37")
    for j in range(3):
        x=(t+5*j)%17
        pen.line((x,19+j%2,x+1,19+j%2),"#dee2bd")


def coupe(base, pen, t):
    # Warm chrome catches the sunlight, then the tyres take a little bump.
    shift=(t+1)//2
    for y in (1,2,3,4,18,19,20):
        for x in range(1,17):
            pen.point((x,y),base.getpixel((1+(x+shift)%16,y)))
    hop=t in (6,7,8,20,21)
    if hop:
        for y in range(6,18):
            for x in range(1,17):
                pen.point((x,y),base.getpixel((x,y+1)))
        pen.line((3,18,10,18),"#383324")
    x=3+t%14
    y=10+(x-4)//4-int(hop)
    if x<14:
        pen.line((x-1,y,x+1,y),"#ffc97b")
        pen.line((x,y-1,x,y+1),"#ffe9a3")
        pen.point((x,y),"#fff9da")


def lemon(base, pen, t):
    # Spin the cut face and squeeze out a drop of juice.
    angle=t*math.pi/14
    for y in range(9,16):
        for x in range(8,15):
            if (x-11)**2+(y-12)**2>10:continue
            ray=math.atan2(y-12,x-11)
            color="#fff2a5" if abs(math.sin(3*(ray-angle)))<.45 else "#eec14a"
            if (x-11)**2+(y-12)**2>=9:color="#fff2a5"
            pen.point((x,y),color)
    pen.point((11,12),"#fff9cd")
    for j in range(2):
        k=t-j*7-4
        if not 0<=k<13:continue
        x=6+k//2+j*2
        y=6-round(4*math.sin(k*math.pi/12))+j
        pen.point((x,y),"#fff2a5")
        if 2<k<10:pen.point((x,y+1),"#edc052")


def amber(base, pen, t):
    # The street sign lights in succession as a frothy head rises in the glass.
    for y in (11,13,15,17):
        if y-10<=t<=39-y:
            pen.line((2,y,7,y),"#edb167")
            pen.point((2+(t-y)%6,y),"#fff4af")
    rise=min(3,t//3,(29-t)//3)
    for x in range(10,16):
        top=6-rise-(t//4+x)%2
        pen.line((x,top,x,7),"#dfc88c")
        pen.point((x,top),"#fff2a5")
    for j,x in enumerate((11,13,14)):
        y=16-(t+j*4)%10
        pen.point((x,y),"#fff2a5" if j==1 else "#f1ba59")
    if 10<=t<=21:
        pen.line((15,7,15,7+min(4,t-10,21-t)),"#fff2a5")


def toast(base, pen, t):
    # Lift the stemmed glass to meet the bottle. Leave the label in place.
    rise=min(4,t//2,(29-t)//2)
    for y in range(12,20):
        pen.line((3,y,7,y),base.getpixel((1,y)))
    for y,width in enumerate((2,2,2,2,1,0,0,1),12):
        dx=round(rise*(20-y)/16)
        for x in range(5-width,6+width):
            pen.point((x+dx,y-rise),base.getpixel((x,y)))
    if 10<=t<=20:
        r=min(2,t-10,20-t)
        pen.line((10-r,6,10+r,6),"#fff5be")
        pen.line((10,6-r,10,6+r),"#fff5be")


SMALL=(3,3,15,19)
FACE=(0,0,18,22)
SCENES={
    "painting_4": ("心跳两拍",SMALL,heart,"note.bass",[(8,.8),(20,.67),(36,.8),(48,.67)]),
    "painting_4a": ("引线虚惊",SMALL,fuse,"note.hat",[(4,.75),(16,1),(28,1.26),(38,.67)]),
    "painting_4b": ("剪影双舞",SMALL,dancers,"note.banjo",[(8,1),(22,1.26),(36,1.5),(50,1.26)]),
    "painting_4c": ("左顾右盼",SMALL,peek,"note.xylophone",[(6,1.12),(26,.89),(46,1.5)]),
    "painting_4d": ("金线织锦",FACE,loom,"note.chime",[(4,.75),(18,1),(32,1.12),(46,1.5)]),
    "painting_4e": ("金鱼跃浪",FACE,waves,"note.flute",[(4,.75),(16,1),(28,1.33),(46,.89)]),
    "painting_4f": ("春芽初绽",FACE,sprout,"note.harp",[(4,.75),(12,.89),(20,1.12),(36,1.33)]),
    "painting_4g": ("滨海夜行",FACE,coast,"note.guitar",[(4,.67),(16,1),(26,1.12),(42,.89)]),
    "painting_4h": ("红车兜风",(1,1,17,21),coupe,"note.banjo",[(6,.75),(14,1.12),(28,1),(40,1.26)]),
    "painting_4i": ("柠香四溅",(1,1,17,21),lemon,"note.pling",[(10,1),(18,1.26),(26,1.12),(34,1.5)]),
    "painting_4j": ("琥珀泡沫",(1,1,17,21),amber,"note.harp",[(4,.67),(18,.84),(30,1),(40,1.26)]),
    "painting_4k": ("举杯相庆",(1,1,17,21),toast,"note.bell",[(14,.75),(28,1.12),(32,1.5)]),
}
