"""Little scenes for the ten framed oils. Coordinates are in the print, not the frame."""
from math import cos, pi, sin


LANDSCAPE=(4,4,26,22)
PORTRAIT=(4,4,22,26)


def motif(pen,x,y,rows,inks,box=PORTRAIT):
    # Let visitors enter and leave through the edges without painting the gilding.
    l,u,r,b=box
    for j,row in enumerate(rows,y):
        for i,c in enumerate(row,x):
            if c!=' ' and l<=i<r and u<=j<b:
                pen.point((i,j),inks[c])


def pasture(base,pen,t):
    # Two black-faced lambs cross the foreground path. The smaller one bounds
    # after its mother while she stops for a mouthful of grass.
    wool=dict(w="#f6f1cb",s="#ded5a5",d="#393f1d")
    for delay,y in [(0,15),(6,18)]:
        a=t-delay
        if a<0:continue
        x=26-round(min(a,10)*1.45+max(0,a-13)*1.75)
        grazing=10<=a<=13
        hop=bool(delay) and a in (4,5,6,15,16,17)
        legs=" d  d" if a%4<2 or grazing else "  dd "
        if hop:legs="d    d"
        shape=["  ww ","dwwww","dswsw",legs]
        if grazing:shape=["  ww "," wwww","dswsw","dd  d"]
        if delay:shape=shape[1:]
        motif(pen,x,y-int(hop),shape,wool,LANDSCAPE)


def fruit(base,pen,t):
    # A field mouse slips out from under the bowl, takes a berry, then
    # carries it back off the right edge. Its tail trails the direction of travel.
    ink=dict(d="#2a251f",b="#96704e",l="#caaa83",p="#d48e68",
             w="#ead4a3",r="#b75832",h="#ed9050")
    a=min(t,29-t)
    x=26-min(12,round(a*1.25))+max(0,t-25)
    left=t<15
    bob=int(a%4<2 and a<10)
    rows=["  bb   ","  pbll "," ldbblb","pwllbbb","  d  d "]
    if 14<=t<=15:
        rows=[" bb bb "," blllb "," ldbdl "," bpwpb ","  d d  "]
    y=16-bob
    for j in range(5):
        u=x+6+j if left else x-j
        motif(pen,u,y+3+round(sin(j*.8+t*.5)),["p"],ink,LANDSCAPE)
    motif(pen,x,y,rows if left else [s[::-1] for s in rows],ink,LANDSCAPE)
    if 3<=t<=13:
        motif(pen,12,15+min(4,(t-3)//2),["hr","rr"],ink,LANDSCAPE)
    elif t in (14,15):
        motif(pen,x+2,y+3,["hr","rr"],ink,LANDSCAPE)
    elif t>=16:
        motif(pen,x+7,y+2,["hr","rr"],ink,LANDSCAPE)


def kettle(base,pen,t):
    # A crockery cup slides along the table. Two steam ribbons curl at
    # different speeds, thinning and breaking up at their tips.
    ink=dict(w="#fbdfa1",b="#cd9352",d="#67391f",h="#f7d083",t="#703a1c")
    x=26-min(11,2*min(t,29-t))
    motif(pen,x,15,[" wwwww "," wtttwb"," bwwhbw","  bbbb ","hwwwwwh"," ddddd "],ink,LANDSCAPE)
    for j in range(2):
        for n in range(min(11,(t-2)*2,(28-t)*2-j)):
            q=.69*n-.52*t+j*2.7
            u=x+2+j*2+round(sin(q)*(.6+n/11))
            if n>6 and (t-n+j)%7==0:continue
            motif(pen,u,14-n,["w" if n<3 else "h" if n<7 else "b"],ink,LANDSCAPE)


def butterfly(base,pen,t):
    # Follow an arc to the red bloom in front of the house. Fold the wings
    # on landing, pause, then dart away over the roof.
    if t<13:
        x=24-round(17*t/13)
        y=9+round(5*t/13-2.6*sin(t*.5))
    elif t<19:
        x,y=7,14
    else:
        x=7+round((t-18)*1.7)
        y=14-round(7*sin((t-18)*.23))
    ink=dict(d="#513722",r="#b4481d",o="#e06e2c",g="#fff09c")
    wide=["dg gd","rodor"," odo "]
    slim=[" r r "," odo ","  d  "]
    wing=["  do ","  dr ","  d  "] if 13<=t<=18 else (wide if t%4<2 else slim)
    motif(pen,x-2,y-2,wing,ink)


def bouquet(base,pen,t):
    # Stagger the buds into a spiral of open blossoms.
    for j,(x,y,petal,shade) in enumerate([
        (9,16,"#fff2cb","#d4b476"),(8,11,"#fb8760","#b2512b"),
        (12,8,"#fff4bf","#ebc94a"),(17,10,"#ef7d4f","#ae3b21"),
        (16,16,"#ffe36b","#c78132"),(12,13,"#f88360","#b43c1d")]):
        size=min(t-j*2,29-t-j)
        if size<=0:continue
        ink=dict(p=petal,s=shade,o="#79432a",y="#f5cd45")
        if size<3:flower=["p","s"]
        elif size<6:flower=[" p ","pyp"," s "]
        else:flower=[" p p "," spp ","ppoyp"," spp "," s s "]
        h=len(flower)//2
        motif(pen,x-h,y-h,flower,ink)


def bee(base,pen,t):
    # The bee visits both sunflower centres and takes a loop under the second.
    ink=dict(w="#faf2d9",c="#c7d9be",b="#351c0d",y="#ffcf42",p="#fff5a3")
    if t<8:x,y=3+t,6+t//2
    elif t<12:x,y=9,9
    elif t<18:x,y=t-2,9-round(3*sin((t-11)*.5))
    elif t<21:x,y=16,9
    else:
        a=(t-21)*.35
        x=16+round(5*sin(a))+(t-21)//2+max(0,t-26)
        y=9+round(4*(1-cos(a)))
    for j in (0,1,2):
        if t in range(9,16) or t in range(19,26):
            k=(t-9)%10
            motif(pen,(9 if t<=15 else 16)+j*2-2,10+k//2+j,["p"],ink)
    body=[" ww  "," cw  ","bybyb"," byb "] if t%2 else ["     ","wwc  ","bybyb"," byb "]
    motif(pen,x-2,y-3,body,ink)


def vase(base,pen,t):
    # A blue tit on the table stretches up towards the white vase.
    ink=dict(d="#23313b",w="#efe6c1",a="#66848b",b="#3d515e",o="#cf8b52",g="#eac570")
    x=5-max(0,9-t,t-20)
    hops=int(t in (4,5,8,9,20,21,24,25))
    y=17-hops
    right=t<18
    face=["   aa  ","   wdo ","  aww  "," bbag  ","abbgg  ","  do   "]
    if 12<=t<=15:
        face=["       ","       ","  aaaa "," bbagwd","abbggwo","  do   "]
    if t%5<2:face[3]="abbag  " if t<12 or t>15 else "abbagwd"
    motif(pen,x if right else x-1,y,face if right else [row[::-1] for row in face],ink)


def petals(base,pen,t):
    # A breath of air scatters apricot petals. Each petal turns in flight,
    # catches on the tabletop and tumbles over its edge.
    for j,(x,y) in enumerate([(8,9),(17,7),(11,11),(18,13),(13,7),(9,16),(15,9)]):
        k=t-2*j
        if not 0<=k<=17:continue
        u=x+round(2.3*sin(k*.55+j)-k/6)
        v=y+round((24-y)*(k/14)**1.4)
        if k==15:v=24
        if k>=16:v=24+(k-15)
        shape=(["ps"],["p","s"],["sp"],[" p","s "])[(j+k//2)%4]
        motif(pen,u,v,shape,dict(p="#fee7bf",s="#da8f55"))


def smile(base,pen,t):
    # A small daisy tucks into the braid. Her eyes follow it before a wink.
    if 3<=t<=10:
        for x in (10,14):
            pen.point((x,11),"#f5e9d3")
            pen.point((x+1,11),"#546325")
    if t in (2,11,12,22,23):
        pen.line((10,11,11,11),"#875534")
        if t!=2:pen.line((14,11,15,11),"#875534")
    if 10<=t<=23:
        pen.point([(10,12),(15,12)],"#d99770")
        pen.point([(11,12),(14,12)],"#9f7457")
    if 12<=t<=17:pen.line((14,11,15,11),"#875534")
    x=16+max(0,9-t,t-20)
    y=10-round(2*sin(pi*t/10)) if t<10 or t>20 else 10
    ink=dict(y="#e6b34c",w="#fff3cf",s="#d3c498",g="#788b48")
    motif(pen,x-1,y-1,[" w  ","wywg"," sg "],ink)


def hat(base,pen,t):
    # The sitter grows a dashing feather, tips his hat, then bows.
    quill=dict(w="#ead6a2",h="#be9856",s="#8d6335")
    plume=["ww     ","hww    "," hww   ","  shw  ","    sh ","     s "]
    n=min(6,t,29-t)
    a=min(1,max(0,t-7),max(0,21-t))
    if a:
        # Lift the brim on the left without disturbing the sitter's face.
        for x in range(6,18):
            dy=2 if x<11 else 1
            for y in range(6,10):
                pen.point((x,y-dy),base.getpixel((x,y)))
            pen.line((x,10-dy,x,9),base.getpixel((x,10)) if x<10 else "#54462d")
        pen.point([(11,11),(16,11)],"#ce9e5b")
    if n:
        motif(pen,5+6-n,5+6-n-a,plume[-n:],quill)
        # A moving highlight follows the curve of the band.
        if 5<t<24:
            x=10+round(6*sin(pi*(t-5)/19))
            y=9-a
            pen.point((x,y),"#ead6a2")
            pen.point((x-1,y),"#967548")
    if 14<=t<=18:
        for x in (11,15):pen.line((x,12,x+1,12),"#5a4424")
        pen.point([(12,14),(15,14)],"#ab8347")
        pen.line((13,15,14,15),"#a76c3e")


SCENES={
    "painting_5":("牧野归羊",LANDSCAPE,pasture,"note.flute",[(2,.75),(14,1),(30,.89),(46,.75)]),
    "painting_5a":("偷果小鼠",LANDSCAPE,fruit,"note.guitar",[(4,1.12),(16,1.33),(28,1.68),(40,1.33)]),
    "painting_5b":("暖茶初沏",LANDSCAPE,kettle,"note.harp",[(8,.75),(14,1.12),(34,1)]),
    "painting_6":("庭前访蝶",PORTRAIT,butterfly,"note.flute",[(4,1.33),(18,1.5),(26,1.12),(40,1.33)]),
    "painting_6a":("繁花次第",PORTRAIT,bouquet,"note.chime",[(4,.75),(10,.94),(16,1.12),(24,1.5)]),
    "painting_6b":("向阳采蜜",PORTRAIT,bee,"note.guitar",[(6,1),(12,1.26),(22,1.5),(34,1.26),(42,1)]),
    "painting_6c":("山雀探瓶",PORTRAIT,vase,"note.flute",[(6,1.5),(10,1.68),(22,1.33),(38,1.5)]),
    "painting_6d":("暮色落英",PORTRAIT,petals,"note.harp",[(2,1.33),(14,1.12),(24,1),(36,.75)]),
    "painting_6e":("簪花一笑",PORTRAIT,smile,"note.chime",[(6,1),(20,1.26),(32,1.5)]),
    "painting_6f":("提帽致意",PORTRAIT,hat,"note.bass",[(4,.89),(14,1.12),(30,1),(44,.75)]),
}
