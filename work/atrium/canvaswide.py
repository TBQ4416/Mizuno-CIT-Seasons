"""Wide prints. The three framed panels occupy an L on their source sheet."""
import math


def train(base,pen,t):
    # Two passes of the eraser, with a chalk locomotive drawn underneath.
    width=min(28,4*t,4*(29-t))
    paper=lambda x: 2<=x<2+width
    for x in range(2,2+width):
        pen.line((x,3,x,12),base.getpixel((x,3)))
        if x%3==0:pen.point((x,12),"#8f897d")
    x=round(33-t*1.84)
    engine=("      #              ",
            "  .   .   ...        ",
            " ##   ##  # #   #####",
            "  #  ###### #   # # #",
            "   ##########...#####",
            "  #  o   o       o o ")
    for y,row in enumerate(engine):
        for dx,d in enumerate(row):
            if d!=' ' and paper(x+dx):
                pen.point((x+dx,6+y),{"#":"#eee5d6",".":"#b8b6ac","o":"#e6b66b"}[d])
    for s in range(4):
        a=x+5+s*2+(t%2)
        if paper(a):pen.point((a,max(3,6-s)),"#ccc6b9")


def plum(base,pen,t):
    # Buds open successively along the ink branch. A few petals break free.
    for i,(x,y) in enumerate([(4,7),(8,3),(12,9),(18,2),(23,5),(28,6)]):
        phase=t-2*i
        if 1<=phase<=14:
            for j,(u,v) in enumerate([(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(1,-1)]):
                if j<min(phase,15-phase):
                    pen.point((x+u,y+v),"#fffaf0" if j<4 else "#e6bdb6")
            pen.point((x,y),"#d29d54")
        if 9<=phase<=24:
            k=phase-9
            a=x+round(1.7*math.sin(.57*k)+k*.24)
            b=y+k*2//3
            if a<32 and b<16:
                pen.point((a,b),"#fffaf0")
                if b<15:pen.point((a,b+1),"#dfb7b0")


def motor(base,pen,t):
    # Whitewall tyres, a little bounce in the suspension and passing light.
    # Lift only the car ink from the poster. Fill the vacated pixels first.
    dx=round(-2*math.sin(math.pi*t/29))
    dy=-1 if t in (7,8,16,17,23) else 0
    body=[]
    for y in range(4,14):
        for x in range(3,29):
            r,g,b,a=ink=base.getpixel((x,y))
            if r>232 and 136<=g<193 and b<39:continue
            body.append((x,y,ink))
            pen.point((x,y),base.getpixel((x,3)))
    for x,y,c in body:pen.point((x+dx,y+dy),c)
    for x,y in ((14,11),(24,11)):
        a=math.pi*t/3
        pen.point((x+dx+round(math.cos(a)),y+dy+round(math.sin(a))),"#d39657")
    for j in range(3):
        x=30-(t*2+j*9)%29
        pen.line((max(1,x-3),2+j%2,x,2+j%2),"#ffdb82")
    for j in range(3):
        x=27+(t+j*3)%4
        pen.point((x,10+j),"#fff2c6")


def field(base,pen,t):
    # A ladybird climbs between the centre and the far yellow blossom.
    x=1+round(29*t/29)
    y=round(9+3*math.sin(.36*t)-3*math.sin(t*.12))
    if 8<=t<=19:
        for d in (-1,1):
            pen.line((x+d,y-1,x+2*d,y-1-(t%3)),"#fffbea")
    pen.rectangle((x-1,y,x+1,y+1),"#b84628")
    pen.point((x-1,y),"#4a3424")
    pen.point((x,y+1),"#4a3424")
    pen.point((x+2,y),"#342827")
    for j in (4,13,22,29):
        k=t-j+2
        if 0<=k<6:
            pen.point((j,8-k),"#fff7bb")


def autumn(base,pen,t):
    # Broad copper leaves tumble edge-on, then drift out of the frame.
    for j,(delay,centre) in enumerate([(0,6),(4,16),(9,25),(13,11)]):
        k=t-delay
        if not 0<=k<=16:continue
        x=centre+round(3*math.sin(.51*k+j))
        y=k-1
        sign=1 if k%8<4 else -1
        pen.line((x-sign,y+1,x+sign,y-1),"#69332a")
        if k%4:
            pen.line((x-1,y,x+1,y),"#e88231" if j%2 else "#ecad4f")
            pen.point((x,y-1),"#ffda79")
            pen.point((x,y+1),"#a34926")
            pen.point((x+sign,y-1),"#df6c2d")


PANELS=((0,0),(16,0),(0,16))


def trio(base,pen,t):
    # A breeze crosses the three pressed flowers, stems bending at the base.
    for i,(u,v) in enumerate(PANELS):
        k=t-5*i
        if not 0<k<18:continue
        bend=math.sin(k*.36)*math.sin(k*.175)*2
        for y in range(4,13):
            shift=round(bend*(12-y)/8)
            for x in range(3,11):
                px=x-shift
                pen.point((u+x,v+y),base.getpixel((u+px,v+y)) if 3<=px<11 else "#c3baab")
        if k>=7:
            pen.point((u+4+round(1.5*math.cos(k)),v+4+(k-7)*2//3),("#ffffff","#c37a5d","#82808a")[i])


def collage(base,pen,t):
    # The three panels play a canon, each sliding its own strips like a loom.
    for i,(u,v) in enumerate(PANELS):
        k=t-4*i
        if not 0<k<21:continue
        for y in range(16):
            shift=round(5*math.sin(k*math.pi/20))*(1 if y//4%2 else -1)
            for x in range(14):
                pen.point((u+x,v+y),base.getpixel((u+(x-shift)%14,v+y)))


SCENES={
    "painting_1":("粉笔列车",(2,2,30,14),train,"note.hat",[(6,.75),(12,1),(20,.75),(26,1),(34,.75),(40,1)]),
    "painting_1a":("梅枝初雪",(0,0,32,16),plum,"note.chime",[(4,1),(16,1.25),(28,1.5),(42,1.12)]),
    "painting_1b":("公路追风",(1,1,31,15),motor,"note.bass",[(4,.75),(14,1),(22,1.25),(32,1.5),(42,1.25),(50,1)]),
    "painting_1c":("瓢虫过田",(0,0,32,16),field,"note.banjo",[(6,1),(16,1.25),(24,1.12),(38,1.5)]),
    "painting_1d":("秋叶回旋",(0,0,32,16),autumn,"note.flute",[(2,1.25),(14,1.12),(28,1),(42,.75)]),
    "painting_7":("花笺传风",tuple((x+3,y+3,x+11,y+13) for x,y in PANELS),trio,"note.harp",[(4,.75),(14,1),(24,1.25),(44,1.5)]),
    "painting_7a":("三色轮奏",tuple((x,y,x+14,y+16) for x,y in PANELS),collage,"note.xylophone",[(6,.75),(14,1),(22,1.25),(30,1.5),(38,1.25),(46,1)]),
}
