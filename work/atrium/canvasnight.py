"""Night gallery. Frames are drawn over a fresh copy of each source print."""
import math


def fade(src, dst, amount):
    return tuple(round(a+(b-a)*amount) for a,b in zip(src[:3],dst[:3]))+(255,)


def tea(base,pen,t):
    # The blackboard eraser makes room for a steaming teacup.
    bottom=min(26,4+min(t,29-t)*3)
    for y in range(5,bottom+1):
        for x in range(4,12):
            pen.point((x,y),base.getpixel((x,5)))
    if bottom<26:
        pen.line((4,bottom,11,bottom),"#807f79")
        pen.line((4,bottom-1,11,bottom-1),"#c19b58")
        return
    cream="#e9e2d6"
    drawing=[(4,20,11,20),(5,18,9,18),(4,14,4,17),(9,14,9,17),
             (4,14,9,14),(10,15,11,15),(11,16,11,16),(10,17,10,17)]
    for line in drawing[:min(8,(min(t,29-t)-7)*2)]:
        pen.line(line,cream)
    if 11<=t<=18:
        pen.line((5,15,8,15),"#d6ae64")
        for j in range(min(5,t-9,20-t)):
            for x in (6,8):
                pen.point((x+round(math.sin(t*.88+j)),12-j),cream if j<2 else "#b7b4a8")


def cactus(base,pen,t):
    # A warm sun sinks behind the prickly pear. Each arm opens in turn.
    radius=min(2,t//3,(29-t)//3)
    cy=4+round(4*math.sin(t*math.pi/29))
    for y in range(max(3,cy-radius),cy+radius+1):
        for x in range(3,8):
            if (x-5)**2+(y-cy)**2<=radius**2+1 and base.getpixel((x,y))[0]>190:
                pen.point((x,y),"#f5cd80" if y>cy else "#fbe39d")
    for x,y,delay in [(7,7,4),(10,11,7),(4,14,10),(11,22,12)]:
        age=min(t,29-t)-delay
        if age<0:continue
        pen.point((x,y),"#bf4a38")
        if age>=1:
            pen.point((x,y-1),"#f9afa0")
            pen.point((x-1,y),"#de6650")
            pen.point((x+1,y),"#e66d58")
        if age>=2:
            pen.point((x-1,y-1),"#ffb494")
            pen.point((x+1,y-1),"#f79986")
            pen.point((x,y),"#ffe69c")


def dusk(base,pen,t):
    # Sunset over a distant steeple. The tower occludes the moving clouds.
    phase=math.sin(math.pi*t/29)
    sun=3+round(23*phase)
    for y in range(3,29):
        for x in range(3,13):
            ink=base.getpixel((x,y))
            if ink[0]==34:continue
            if y<=21:
                ink=base.getpixel((3+(x-3+t//3)%10,y))
                night=fade((32,37,67),(195,103,72),((y-3)/18)**2)
                if ink[0]==255:night=fade(night,(253,203,138),.45)
                color=fade(ink,night,phase)
                if (x-6)**2+(y-sun)**2<=7:
                    color=fade((255,242,164),(254,164,87),phase)
                pen.point((x,y),color)
            elif ink[0]<120:
                pen.point((x,y),fade(ink,(38,36,57),phase))
    if phase>.73:
        for x,y in [(9,23),(11,23),(7,27),(5,26),(9,25)]:
            pen.point((x,y),"#ffe5a0")
        for x,y in [(4,6),(9,9),(11,5),(6,12)]:
            pen.point((x,y),"#ffebc7")


def rift(base,pen,t):
    # The figure dissolves from the feet up, leaving only its gaze.
    cut=min(t,29-t)*3-6
    for y in range(4,28):
        for x in range(4,12):
            if base.getpixel((x,y))[0]>64:continue
            offset=cut-(27-y)-(x*7+y*3)%5
            if offset<0:continue
            pen.point((x,y),("#6c2866" if y<10 else "#92428b" if y<21 else "#712783")
                      if offset>1 else "#ae4597" if offset else "#f55dff")
    for j in range(19):
        age=(t*2+j*5)%37
        if age>=19:continue
        x=8+round(4*math.sin(j+age*.33))
        y=27-age-j%6
        pen.point((x,y),"#f55dff" if age<12 else "#ae4597")
    if 3<=t<=26:
        pen.line((5,7,10,7),"#161616" if cut<22 else "#6c2866")
        if t not in (5,6,21,22):
            x=5+int(10<t<18)
            for xx in (x,x+4):
                pen.line((xx,7,xx+1,7),"#ffaaf6")


def beacon(base,pen,t):
    # Lights climb the iron lattice, followed by the sweep of the beacon.
    age=min(t,29-t)
    for y in range(3,29):
        for x in range(3,13):
            c=base.getpixel((x,y))
            if c[0]>=180 and y<25:
                ink=fade((40,44,74),(126,112,144),(y-3)/22)
                if c[0]>220:ink=fade(ink,(198,170,179),.2)
                pen.point((x,y),fade(c,ink,min(1,age/7)))
            elif c[0]<160 and y>=26-age*2 and (x+y)%2==0:
                pen.point((x,y),"#f0ac4b" if y%4 else "#ffda82")
    if 11<=t<=19:
        angle=math.pi*(t-11)/8
        for x in range(3,13):
            for y in range(3,12):
                u,v=x-8,y-5
                if u*math.cos(angle)+v*math.sin(angle)<0:continue
                if abs(u*math.sin(angle)-v*math.cos(angle))<.7+.12*abs(u):
                    pen.point((x,y),"#d5b979" if abs(u)<3 else "#8d8294")
        pen.point((8,5),"#fff1b2")


def bouquet(base,pen,t):
    # An open window nudges the bouquet. The falling petal catches the light.
    for y in range(5,19):
        bend=round(math.sin(t*math.pi/10)*(19-y)/9)
        if not bend:continue
        for x in range(3,13):
            sx=x-bend
            pen.point((x,y),base.getpixel((sx,y)) if 3<=sx<13 else "#230902")
    if 5<=t<=26:
        y=6+t-5
        x=11+round(math.sin(t*.73))
        pen.point((x,y),"#f1ec9f")
        if t%5<3:pen.point((x-1,y),"#b29f23")
        pen.point((6+round(math.sin(.45*t)),22),"#a6aaeb")


def sky(base,pen,t):
    # Trace the seven stars, then let a long, tapering meteor cross the sky.
    dim=.54*math.sin(math.pi*t/29)
    for y in range(1,31):
        for x in range(1,31):
            pen.point((x,y),fade(base.getpixel((x,y)),(28,56,101),dim))
    stars=[(5,6),(9,5),(12,7),(15,10),(23,11),(21,16),(15,15),(15,10)]
    for j,(x,y) in enumerate(stars[:-1]):
        age=t-2*j
        if age<0 or t>26-j:continue
        if age>=2 and t<22-j:
            pen.line((x,y,*stars[j+1]),"#b1d5b0")
    for j,(x,y) in enumerate(stars[:-1]):
        age=t-2*j
        if age<0 or t>27-j:continue
        if age<4:
            pen.line((x-1,y,x+1,y),"#eaeeb4")
            pen.line((x,y-1,x,y+1),"#eaeeb4")
        pen.point((x,y),"#ffffff")
    for j in range(10):
        x=29-2*(t-13)+j
        y=14+round((29-x)*.44)
        if not 1<=x<=30:continue
        if j<2:pen.line((x,y-1,x,y+1),"#f0f2b4")
        pen.point((x,y),fade((255,255,255),fade(base.getpixel((x,y)),(28,56,101),dim),j/10))


def tiger(base,pen,t):
    # Separate ear flicks follow the moth, then the lids close over the irises.
    for side,delay in [(0,5),(1,17)]:
        twitch=t-delay
        if not 0<=twitch<5:continue
        for y in range(3,9):
            slip=round((9-y)*(1,2,3,2,1)[twitch]/6)
            for u in range(2,11):
                x=u if not side else 32-u
                sx=x+(-slip if side else slip)
                pen.point((x,y),base.getpixel((sx,y)) if u+slip<11 else base.getpixel((1,1)))
    for x in (11,20):
        if t in (10,11,12,24,25):
            pen.line((x-1,15,x+2,15),"#372f2e")
            pen.line((x-1,14,x+2,14),"#d3cbb6")
        elif 2<t<24:
            pen.line((x,15,x+1,15),"#498a70")
            pen.point((x+int(t>14),15),"#221b19")
    if 2<=t<=27:
        x=1+round((t-2)*1.12)
        y=20+round(2*math.sin(t*.62))
        wing=1 if t%4<2 else -1
        pen.point((x,y),"#905935")
        for u in (x-1,x+1):
            if 1<=u<=30:
                pen.line((u,y,u,y-wing),"#edb95d")
                pen.point((u,y-wing),"#ffe69c")


SCENES={
    "painting_2":("粉笔午茶",(3,3,13,29),tea,"note.harp",[(0,.75),(12,1),(24,1.12),(34,1.25)]),
    "painting_2a":("沙丘花开",(3,3,13,29),cactus,"note.guitar",[(8,.75),(14,1),(20,1.25),(24,1.5)]),
    "painting_2b":("暮色钟楼",(3,3,13,29),dusk,"note.bell",[(0,.67),(16,1),(32,.89)]),
    "painting_2d":("紫夜遁影",(3,3,13,29),rift,"note.bass",[(4,1),(14,.67),(24,.5),(46,1)]),
    "painting_2e":("铁塔巡灯",(3,3,13,29),beacon,"note.chime",[(4,.75),(12,1),(20,1.25),(28,1.5)]),
    "painting_2f":("蓝瓶落英",(3,3,13,29),bouquet,"note.harp",[(4,1.33),(14,1.12),(26,.89),(46,.75)]),
    "painting_3":("星河飞渡",(1,1,31,31),sky,"note.chime",[(0,.67),(8,.89),(16,1),(24,1.33),(40,1.5)]),
    "painting_3a":("白虎追蝶",(1,1,31,31),tiger,"note.flute",[(4,1),(12,1.12),(26,.89),(38,1)]),
}
