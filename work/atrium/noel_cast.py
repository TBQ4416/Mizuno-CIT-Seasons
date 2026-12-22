"""Star Lantern Town. One client entity, residents, dancers and winter visitors."""
from math import cos, sin, radians
from functools import lru_cache
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


# Occupation, complexion, hair, coat, facing, braid, hair cut, headwear, tailoring.
CAST = [
    ('广场迎宾员', 'eab58c', '603323', '8f2432', 'fff0cc', 'dfb54d', 'braid', 'holly', 'cloak'),
    ('星灯修理师', 'ad6540', '34231e', '314655', 'ae6233', 'e7af40', 'crop', 'wool', 'satchel'),
    ('花匠', 'cf9068', '633327', '4e6839', 'f3dbaf', 'c76a62', 'bob', 'straw', 'apron'),
    ('育苗师', 'f3c4a0', 'aa5d2b', '587d69', 'e6b444', 'fff1ca', 'tail', 'kerchief', 'overalls'),
    ('船长', 'bb7959', 'bbb6a8', '223d4a', 'f1ebd6', 'dbad43', 'beard', 'captain', 'coat'),
    ('鱼贩', '915532', '2e211d', '356b74', 'd1824b', 'f0d590', 'curl', 'earflap', 'sailor'),
    ('面包师', 'efb987', '7a482b', 'f0dcc0', 'ae4136', 'd08a40', 'stash', 'toque', 'apron'),
    ('咖啡师', 'a36749', '342220', '643c2e', 'f2dab2', '689987', 'bun', 'band', 'apron'),
    ('铁匠', '894b33', '231b1b', '4d5053', '884e2e', 'ee984e', 'beard', 'goggles', 'smith'),
    ('木匠', 'd59669', '9a542a', '7d3526', '536856', 'edc773', 'crop', 'flat', 'overalls'),
    ('书院馆员', 'f0c4a5', '947762', '364e49', 'bba076', 'f8dfae', 'bun', 'stick', 'vest'),
    ('天文学家', '774431', 'c8b694', '45365c', '273953', 'f0c167', 'flow', 'star', 'cloak'),
    ('旅舍掌柜', 'd49a72', '42312c', '66253e', 'c8934f', 'ead5a2', 'stash', 'bowler', 'vest'),
    ('客房女侍', 'f1c29b', 'b37b43', '476382', 'ffedcf', 'a8504b', 'braid', 'bonnet', 'apron'),
    ('玩具匠', 'd29676', 'd7ceaf', '415533', 'a8322e', 'ebbd66', 'beard', 'pom', 'vest'),
    ('玩偶裁缝', '95573b', '442925', 'a35362', 'fff1d6', '658c80', 'curl', 'bow', 'dress'),
    ('彩陶师', 'be7b56', '2f2525', 'a75430', 'edd1a6', '466675', 'tail', 'wrap', 'smock'),
    ('花窗玻璃匠', 'e1a378', '683e2d', '27645f', '402e45', 'ebbf64', 'bob', 'beret', 'satchel'),
    ('冬莓舞者', 'bd825f', '452926', 'a21e37', 'f6dfb3', 'e7af3f', 'bun', 'crown', 'dress'),
    ('蓝羽舞者', '895037', '241e26', '22536a', '5c9d9a', 'f5db8f', 'crop', 'plume', 'coat'),
    ('冬青舞者', 'efbd94', '933e28', '285641', 'f3bf52', 'ffedc5', 'flow', 'wreath', 'dress'),
    ('胡桃卫士', 'd79a69', '422520', 'ecdfc4', '962b2b', 'd4a038', 'stash', 'bearskin', 'coat'),
]


_WINTER = [
    ('羽绒服', 'puffer', '9a3633 275162 b27632 435a48 824c68 376c78',
     'wool pom earflap beret band kerchief'),
    ('长外套', 'long', '66453c 2e5053 8d3636 ba8c5a 574d73 28374c',
     'bowler flat pom bow wool beret'),
    ('格纹呢', 'plaid', '835438 9d3a42 48603f 376375 8a5364 626b48',
     'flat band bow earflap wrap stick'),
    ('绒围巾', 'scarf', '34546a 643749 ba7247 644938 647f61 374149',
     'wreath pom bowler wool kerchief beret'),
    ('羊毛斗篷', 'cape', '8f2f3b 2e665e 583d66 704132 91566a 496052',
     'holly stick wool beret bow wreath'),
    ('双排扣', 'pea', '34445e c89963 464a38 336068 58372d 822e32',
     'earflap flat beret bowler pom wool'),
]
for group, (title, style, wool, hats) in enumerate(_WINTER):
    for slot, (colour, cap) in enumerate(zip(wool.split(), hats.split())):
        person = group*6+slot
        skin = ('f3c495','af714e','7c462f','d59263','eba980','a2654d')[(group+slot*5)%6]
        hair = ('412727','653830','a04c24','2c2220','b77c49','7e4b2c','483328','cec1ab')[(person*3+group)%8]
        cut = ('tail','curl','bob','braid','crop','stash','flow','bun','beard')[(person*5+group)%9]
        scarf = ('f8e7c8','dc9a49','ae2e35','608980','ecc06f','7f3a51','acc7bd')[(group+slot*3)%7]
        trim = ('ebbd64','eff1d7','c25141','eed7a7')[(group+slot)%4]
        CAST.append((title+f' {slot+1:02}',skin,hair,colour,scarf,trim,cut,cap,style))

# Alternate cuts within each district. Multiplication by 13 permutes all
# 36 coats so the two neighbours on a lane always have different silhouettes.
CAST[22:] = [CAST[22 + (13*i)%36] for i in range(36)]

# The six pairs have matching sashes, alternating light and dark silhouettes.
# Append only, so every original street and stage variant keeps its number.
CAST.extend([
    ('冬莓缎裙', 'b97051', '311e28', '982639', 'edc680', 'ffebbc', 'braid', 'holly', 'dress'),
    ('冬莓礼服', 'f0bd93', '763629', '364c3e', 'ac3246', 'edc680', 'crop', 'bowler', 'coat'),
    ('初雪舞裙', 'f1c99d', 'af7341', 'eee2c7', '5a8d92', 'e0bb65', 'bun', 'stick', 'dress'),
    ('冰湖礼服', '82432f', '342024', '25516a', '8dc2bd', 'f8e7ba', 'curl', 'flat', 'coat'),
    ('榛果丝绒', 'd39168', '4a2824', '743858', 'deb16c', 'f6dfa3', 'bob', 'bow', 'dress'),
    ('蜜糖短褂', 'a46141', '241d20', 'a96c38', '783851', 'f9d884', 'stash', 'beret', 'vest'),
    ('槲寄生裙', '864332', '2c2026', '347061', 'f5c894', 'eaa544', 'flow', 'wreath', 'dress'),
    ('松林礼服', 'efb17b', '9c532b', '72363a', '2b6558', 'fac768', 'crop', 'plume', 'coat'),
    ('月桂蓝裙', 'efb58d', '693126', '37517c', 'd4c6dd', 'f2d59e', 'tail', 'crown', 'dress'),
    ('暮雪燕尾', 'ba7750', '37231c', 'e2d0b4', '3c5178', 'c29046', 'beard', 'bowler', 'coat'),
    ('玫瑰绒裙', 'cc8657', '44242a', 'bd5d6a', '702e43', 'fff0c6', 'curl', 'band', 'dress'),
    ('紫杉短褂', 'f0c9a5', '825838', '403052', 'c6686f', 'efc279', 'bob', 'beret', 'vest'),
])


def rgb(value):
    return tuple(bytes.fromhex(value))


def shade(c, delta):
    return tuple(max(0, min(255, v+delta)) for v in c)


def mix(a, b, amount):
    return tuple(round(x*(1-amount)+y*amount) for x, y in zip(a, b))


CREAM = rgb('fff0cd')
BOOT = rgb('452c21')
DARK = rgb('2e1c1d')
BRASS = rgb('e6ad4d')
LEAF = rgb('506139')
BERRY = rgb('b53131')


class Tailor:
    """Standard 64px biped UVs, with a second strip for fitted accessories."""
    def __init__(self, i):
        self.i = i
        self.img = Image.new('RGBA', (128, 128))
        self.u, self.v, self.height = 0, 64, 0
        self.bones = {}
        for name, parent, pivot in [
                ('root', None, [0, 0, 0]), ('body', 'root', [0, 12, 0]),
                ('head', 'body', [0, 24, 0]), ('rightArm', 'body', [-5, 22, 0]),
                ('leftArm', 'body', [5, 22, 0]), ('rightLeg', 'root', [-2, 12, 0]),
                ('leftLeg', 'root', [2, 12, 0])]:
            b = dict(name=name, pivot=pivot)
            if parent:
                b.update(parent=parent)
            self.bones[name] = b

    def box(self, bone, origin, size, fabric, uv=None, inflate=0):
        """Paint every face, including end grain, cuffs, crown and soles."""
        w, h, d = size
        if uv is None:
            if self.u + 2*(w+d) > 128:
                self.u, self.v, self.height = 0, self.v+self.height, 0
            uv = [self.u, self.v]
            self.u += 2*(w+d)
            self.height = max(self.height, h+d)
        u, v = uv
        assert u+2*(w+d) <= 128 and v+d+h <= 128
        cube = dict(origin=origin, size=size, uv=uv)
        if inflate:
            cube['inflate'] = inflate
        self.bones[bone].setdefault('cubes', []).append(cube)
        for face, x0, y0, dx, dy in [
                ('top', d, 0, w, d), ('base', d+w, 0, w, d),
                ('side', 0, d, d, h), ('front', d, d, w, h),
                ('side', d+w, d, d, h), ('back', d+w+d, d, w, h)]:
            for y in range(dy):
                for x in range(dx):
                    color = fabric(face, x, y) if callable(fabric) else fabric
                    # Coarse wool highlights, with a darker hem and selvage.
                    light = (6 if y == 0 else -7 if y == dy-1 else 0)
                    light += ((x*17+y*11+self.i*19+x*y*3) % 9)-4
                    if x == dx-1 and dx > 2:
                        light -= 5
                    self.img.putpixel((u+x0+x, v+y0+y), shade(color, light))

    def make(self):
        title, *rest = CAST[self.i]
        skin, hair, coat, facing, trim = map(rgb, rest[:5])
        cut, hat, style = rest[5:]
        i = self.i
        eyes = (rgb('503826'), rgb('385259'), rgb('455637'), rgb('633428'))[i % 4]
        blush = mix(skin, BERRY, .34)
        fringe = ('32211223', '22321112', '43332124', '31122334', '32222223',
                  '32323233', '22111122', '32111223', '32111123', '23221122',
                  '33211233', '32111124', '31111233', '42233224', '32222223',
                  '33422234', '43211123', '41223334', '32111234', '22321112',
                  '43222234', '32211223')[i % 22]
        spectacles = i in (1, 10, 14, 24, 32, 37, 46, 57)

        def face(side, x, y):
            streak = shade(hair, (0, 8, -6, 3, 12)[(x*3+y//3+i) % 5])
            if side == 'top':
                return streak
            if side == 'base':
                return skin
            if side == 'back':
                return streak if y < (8 if cut in ('bob','flow','braid') else 6+x%2) else skin
            if side == 'side':
                return skin if y >= 4 and 2 <= x <= 5 else streak
            if y < int(fringe[x]):
                return streak
            if y == 3 and x in (1, 2, 5, 6):
                return mix(hair, DARK, .35)
            if y == 4:
                if x in (2, 5):
                    return eyes if not spectacles else DARK
                if x in (1, 6):
                    return CREAM
                if spectacles:
                    return BRASS if i != 10 else BOOT
            if spectacles and (y == 5 and x in (1, 2, 5, 6) or y == 4 and x in (0, 7)):
                return rgb('9e6c3f')
            if cut in ('stash','beard') and y == 6 and 2 <= x <= 5:
                return shade(hair, -12)
            if cut == 'beard' and (y == 7 or y >= 5 and x in (0, 7) or y == 6):
                return streak
            if y == 5 and x in (1, 6):
                return blush
            if y == 6 and x in (3, 4):
                return mix(skin, rgb('85332e'), .55)
            if x in (0, 7) and cut not in ('crop','stash') and y <= 4:
                return hair
            return skin

        self.box('head', [-4, 24, -4], [8, 8, 8], face, [0, 0])

        def head(x, y, z, w, h, d, c):
            self.box('head', [x,y,z], [w,h,d], c, inflate=.012*len(self.bones['head']['cubes']))

        if cut in ('flow', 'bob', 'braid', 'curl'):
            length = {'flow':9, 'bob':6, 'braid':5, 'curl':5}[cut]
            head(-4, 29-length, 3.2, 8, length, 2, hair)
            for side in (-1, 1):
                h = length-1+int(side==1 and cut!='braid')
                head(-4.65 if side < 0 else 3.65, 29-h, -3, 1, h, 6, hair)
                if cut == 'braid':
                    x = -4 if side < 0 else 2
                    head(x, 20, -3.7, 2, 5, 1, hair)
                    head(x, 20.8, -3.8, 2, 1, 1, facing)
                if cut == 'curl':
                    head(-5 if side < 0 else 3, 25.4, -3.8, 2, 2, 2, hair)
        elif cut in ('bun','tail'):
            head(-2, 28, 3.7, 4, 4, 3, hair)
            head(-1.5, 28.8, 5.4, 3, 1, 2, trim)
            if cut == 'tail':
                head(-1.5, 22, 4.6, 3, 7, 2, hair)
        elif cut == 'beard':
            head(-2, 23.6, -4.1, 4, 1, 1, shade(hair,-2))

        if hat in ('wool','earflap','pom'):
            color = facing if hat != 'wool' else coat
            head(-4.5,30,-4.5,9,3,9,color)
            head(-5,29.8,-5,10,1,10,trim if hat=='wool' else CREAM)
            head(-3,33,-3,6,1,6,color)
            if hat == 'earflap':
                for x in (-5,4):
                    head(x,26,-2,1,4,4,color)
            else:
                head(-1,34,-1,2,2,2,facing if hat=='wool' else CREAM)
        elif hat in ('straw','bowler','captain','flat','beret'):
            c = {'straw':rgb('c6883b'), 'bowler':rgb('43332c'), 'captain':coat,
                 'flat':rgb('765037'), 'beret':facing}[hat]
            if hat in ('straw','bowler'):
                w = 13 if hat == 'straw' else 11
                head(-w/2,30,-w/2,w,1,w,c)
                head(-4.5,31,-4.5,9,3,9,c)
                head(-4.6,31,-4.7,9,1,9,coat if hat=='straw' else trim)
            elif hat in ('captain','flat'):
                head(-4.5,30,-4.5,9,2,9,c)
                head(-4,29.8,-6,8,1,2,DARK if hat=='captain' else c)
                head(-5,32,-5,10,1,10,facing if hat=='captain' else c)
                head(-1,30.8,-5,2,1,1,BRASS)
            else:
                head(-4.5,30,-4.5,9,2,9,c)
                head(-5.4,31.5,-5,10,2,10,c)
                head(-2,33.5,-1,2,1,2,trim)
        elif hat == 'toque':
            head(-4.5,30,-4.5,9,3,9,CREAM)
            head(-5.5,33,-5.5,11,2,11,CREAM)
            head(-3,35,-3,6,1,6,CREAM)
        elif hat in ('bonnet','kerchief','wrap'):
            head(-4.5,30,-4,9,3,9,facing)
            head(-5,30,-4.6,10,1,9,CREAM if hat=='bonnet' else trim)
            head(-3,33,-3,6,1,7,facing)
            if hat != 'bonnet':
                head(-5,28,2,2,3,2,trim)
        elif hat == 'star':
            head(-6,30,-6,12,1,12,facing)
            for j,w in enumerate((9,7,5,3,1)):
                head(-w/2+j*.52,31+j*1.5,-w/2,w,2,w,coat if j!=1 else trim)
            head(-1,32,-5,2,2,1,BRASS)
        elif hat in ('goggles','band','stick','bow'):
            if hat == 'stick':
                head(-5,29,4,10,1,1,trim)
                head(4,29,3,2,2,2,BERRY)
            else:
                head(-4.5,29.7,-4.5,9,1,9,trim if hat!='goggles' else BOOT)
                if hat=='goggles':
                    for x in (-3.5,.5):
                        head(x,29,-5,3,2,1,BRASS)
                        head(x+.5,29.3,-5.2,2,1,1,rgb('527470'))
                else:
                    for x in (0,3):
                        head(x,30.2,-4.9,2,2,1,coat if hat=='bow' else facing)
                    head(2,30.7,-5,1,1,1,trim)
        elif hat in ('holly','wreath','crown'):
            head(-4.5,30,-4.5,9,1,9,trim if hat=='crown' else LEAF)
            if hat == 'crown':
                for x in (-4,-2,0,2,4):
                    head(x-.5,31,-4.5,1,2+(x==0),1,BRASS)
                head(-.5,31,-4.8,1,1,1,BERRY)
            else:
                for x in ((-4,2) if hat=='wreath' else (2,)):
                    head(x,31,-4.5,2,1,1,LEAF)
                    head(x+.5,30,-4.8,1,1,1,BERRY)
        elif hat in ('plume','bearskin'):
            head(-4.5,30,-4.5,9,5 if hat=='bearskin' else 3,9,DARK if hat=='bearskin' else coat)
            head(-4.5,30,-4.7,9,1,9,trim)
            head(-1,31,-4.8,2,2,1,BRASS)
            head(3,32,-4,2,4,2,facing)
            head(4,35,-3,2,2,2,CREAM if hat=='bearskin' else trim)
        else:
            raise ValueError(hat)

        uniform = style in ('coat','sailor','pea')
        apron = style in ('apron','smock','overalls','smith')
        skirt = style == 'dress' or i in (0, 2, 7, 10, 11, 13)
        lining = shade(coat,-18)
        waist = facing if i not in (6,7,13,16) else BOOT

        def torso(side, x, y):
            if side in ('top','base'):
                return coat
            if style=='plaid':
                return mix(coat, facing, .35) if (y%4==1 or x%4==0) else coat if y%4 else lining
            if style=='puffer':
                if x==3 and side=='front':
                    return trim if y==4 else lining
                return (lining,shade(coat,10),coat)[y%3]
            if style=='pea' and y>7:
                return trim if side=='front' and x in (2,5) and y==9 else coat
            if y in (8,9):
                return BRASS if side=='front' and x in (3,4) and y==8 else waist
            if y==11:
                return trim if uniform or skirt else lining
            if side=='back':
                if apron and (x==1+y//2 or 6-x==y//2):
                    return facing
                if style=='cloak':
                    return trim if abs(2*x-7)+2*abs(y-5)==5 else coat
            if side!='front':
                return coat if y<7 else lining
            d = min(x, 7-x)
            if style=='satchel' and x == 6-y*2//3:
                return rgb('985332')
            if apron:
                if y < 3:
                    return facing if d==1 else coat
                if d > 0 or y>=9:
                    if y==6 and 2<=x<=5:
                        return trim
                    if i==16 and (x+y*2)%5==0:
                        return coat if y%2 else trim
                    return facing if style!='smith' else rgb('734121')
            if uniform and x in (2,5) and y in (3,5,7):
                return trim
            if d>=2 and y < (d-1)*2:
                return CREAM if style != 'cloak' else facing
            if x==3 and 2<=y<=7:
                return trim if y%2 else lining
            if style=='vest' and d==0:
                return facing
            return lining if d==0 else coat

        self.box('body',[-4,12,-2],[8,12,4],torso,[16,16],inflate=.25 if style=='puffer' else 0)
        if i>=58:
            # Velvet collar, ribbon and brass clasp. Coat tails and pleats
            # meet the boots without hiding the side steps.
            self.box('body',[-4.5,22,-2.5],[9,1,5],facing,inflate=.06)
            for x in (-2,0):
                self.box('body',[x,20.5,-3.4],[2,2,1],facing,inflate=.02)
            self.box('body',[-.5,21,-3.8],[1,1,1],trim)
            if skirt:
                for x in (-4,3):
                    self.box('body',[x,8,-3.18],[1,3,1],facing,inflate=.03)
            elif uniform:
                for x in (-4,1):
                    self.box('body',[x,7,1.7],[3,5,1],coat)
                    self.box('body',[x,7,1.65],[3,1,1],trim,inflate=.03)
        elif i>=22:
            self.box('body',[-4.5,22,-2.5],[9,2,5],facing,inflate=.09)
            sx = -3 if i%2 else 1
            length = 8 if style=='scarf' else 5
            self.box('body',[sx,23-length,-3],[2,length,1],facing,inflate=.035)
            self.box('body',[sx,24-length,-3.1],[2,1,1],trim)
            if style in ('long','pea','plaid'):
                def hem(side,x,y):
                    if style=='plaid':
                        return torso(side,x,y)
                    if side=='front' and x == 4:
                        return lining
                    if side=='front' and style=='pea' and y==1 and x in (3,5):
                        return trim
                    return coat
                self.box('body',[-4.5,9,-2.5],[9,4,5],hem)
                self.box('body',[-4.5,8,-2.5],[9,1,5],lining)
            if style=='cape':
                self.box('body',[-5,15,1.5],[10,8,2],coat)
                self.box('body',[-5,14,1.5],[10,1,2],trim)
                self.box('body',[-6,20,-2.5],[12,2,5],coat,inflate=.04)
        elif style in ('cloak','satchel','sailor'):
            self.box('body',[-4.5,22,-2.5],[9,2,5],facing,inflate=.07)
            self.box('body',[-3,17,-3],[2,6,1],facing,inflate=.045)
            self.box('body',[-3,18,-3.1],[2,1,1],trim)
        else:
            self.box('body',[-2,21,-2.55],[4,1,1],trim if apron else facing)
            self.box('body',[-1,20,-2.65],[2,2,1],coat if apron else trim)
        if style in ('satchel','smith','overalls'):
            self.box('body',[-4,12,-3],[4,4,1],rgb('885030'))
            self.box('body',[-3,14,-3.1],[2,1,1],trim)
        if skirt:
            self.box('body',[-4.5,10,-2.5],[9,3,5],coat)
            self.box('body',[-5,8,-3],[10,3,6],coat)
            self.box('body',[-5,7,-3],[10,1,6],trim,inflate=.04)
            if apron:
                self.box('body',[-3,8,-3.1],[6,6,1],facing)
        if i in (18,19,20,21):
            for x in (-4, 2):
                self.box('body',[x,22,-2.3],[2,1,1],BRASS)

        def sleeve(side,x,y):
            if side=='top':
                return coat
            if side=='base' or y>=10:
                return lining if i>=22 else BOOT if i in (1,4,5,8,9,17,21) else skin
            if y==9 or y==7 and uniform:
                return trim if uniform or i>=18 else facing
            if y==8:
                return lining
            if style=='puffer':
                return (lining,shade(coat,10),coat)[y%3]
            if style=='plaid':
                return mix(coat,facing,.35) if (y%4==1 or x%4==0) else coat
            if y==1 and (uniform or style=='cloak'):
                return BRASS
            if y==5 and style in ('smith','overalls','smock'):
                return trim
            return coat if style!='vest' else CREAM

        def pants(side,x,y):
            if side=='base':
                return DARK
            if y==11:
                return DARK
            if y==8 and x==1 and side=='front':
                return BRASS
            if y>=7:
                return BOOT if i not in (4, 19, 21) else DARK
            if y==6:
                return trim if uniform or i>=18 else shade(BOOT,18)
            return CREAM if skirt else facing if style=='overalls' else lining if uniform else rgb('453c38')

        for name,x,u,v in [('rightArm',-8,40,16),('leftArm',4,32,48),
                           ('rightLeg',-4,0,16),('leftLeg',0,16,48)]:
            arm = name.endswith('Arm')
            self.box(name,[x,12 if arm else 0,-2],[4,12,4],sleeve if arm else pants,[u,v])
            if arm and (18<=i<=21 or i in (4,12)):
                self.box(name,[x,22,-2],[4,2,4],trim,inflate=.15)
            if not arm:
                self.box(name,[x,0,-3],[4,2,1],BOOT if i not in (4,19,21) else DARK)
        return dict(description=dict(identifier=f'geometry.seasons.resident_{i:02}',
                                     texture_width=128, texture_height=128,
                                     visible_bounds_width=3.6, visible_bounds_height=3.8,
                                     visible_bounds_offset=[0,1.3,0]),
                    bones=list(self.bones.values()))


def _dance(mode, lead, echo=False):
    """Pairs answer each other in mirror image, eight subdivisions per phrase."""
    slow, bow = mode == 0, mode == 2
    length = (3.2, 1.6, 3.2)[mode]
    bones = {}

    def keys(name, channel, values):
        bones.setdefault(name, {})[channel] = {
            f'{length*i/8:.2f}': [round(k, 3) for k in value] for i, value in enumerate(values)}

    def turn(name, values):
        keys(name, 'rotation', values)

    if bow:
        bend = (0, 5, 20, 33, 33, 21, 7, 0, 0)
        if echo:
            bend = (0, 0, 4, 17, 32, 35, 22, 7, 0)
        turn('body', [(a, 0, 0) for a in bend])
        turn('head', [(a*.33, 0, 0) for a in bend])
        for bone, side in [('rightArm',-1), ('leftArm',1)]:
            turn(bone, [(6-a*.9, 0, side*spread)
                        for a, spread in zip(bend, (22, 46, 30, 15, 15, 24, 33, 8, 5))])
    else:
        sway = (0,.6,1,.6,0,-.6,-1,-.6,0)
        hop = (0,.18,.32,.18,0,.18,.32,.18,0) if slow else (0,.45,1,.2,0,.45,1,.2,0)
        if echo:
            # The two dancers on stage right answer one movement later.
            sway = sway[6:8]+sway[:7]
            hop = hop[6:8]+hop[:7]
        keys('root', 'position', [(lead*x*(.6 if slow else 1.15), h, 0) for x,h in zip(sway, hop)])
        turn('root', [(0,lead*x*(6 if slow else 13),0) for x in sway])
        turn('body', [(h*3,lead*x*5,lead*x*(3 if slow else 6)) for x,h in zip(sway,hop)])
        turn('head', [(3-6*h, -lead*x*9, -lead*x*7) for x,h in zip(sway,hop)])
        for part, side in [('right',-1), ('left',1)]:
            wave = [lead*side*x for x in sway]
            turn(part+'Arm', [(10+18*h+(7 if slow else 19)*x, -side*6,
                                side*((36 if slow else 55)+(23 if slow else 43)*x+12*h))
                               for x,h in zip(wave,hop)])
            turn(part+'Leg', [(x*(10 if slow else 24), 0, side*max(x,0)*(8 if slow else 14))
                               for x in wave])
    return dict(loop='hold_on_last_frame' if bow else True, animation_length=length, bones=bones)


def _ball(mode, lead, delay):
    """Half-beat keys at 150 BPM, timed to the partner turns in noel_dance.js."""
    beats = (8, 4, 16, 16, 8)[mode]
    bones = {}
    for half in range(2*beats+1):
        beat = half/2
        def key(part, value, channel='rotation'):
            track = bones.setdefault(part, {}).setdefault(channel, {})
            track[f'{beat*.4:.2f}'] = [round(x, 3) for x in value]

        if mode == 2:
            # Alternating curtsy and bow; each couple rises before the next.
            local = max(0, min(10, beat-delay-(1 if lead<0 else 0)))
            bow = sin(radians(18*local))**2
            reach = sin(radians(36*local))
            key('body', [(19 if lead>0 else 37)*bow, lead*8*bow, 0])
            key('head', [12*bow, 0, 0])
            for part, side in [('right',-1),('left',1)]:
                key(part+'Arm', [10+bow*(8 if lead>0 else side*24), -side*7*bow,
                                 side*(14+(26 if lead>0 else 5)*bow+17*max(0, reach))])
                key(part+'Leg', [side*bow*(16 if lead>0 else 3),0,side*bow*4])
            continue

        step = lead*cos(radians(180*beat))
        lift = sin(radians(180*beat))**2
        lean = lead*sin(radians(360*beat/(4 if mode==1 else 8)))
        # In the bridge one partner turns while the other offers a hand.
        response = sin(radians(22.5*(beat-delay-(8 if lead<0 else 0))))
        jump = (.28, .68, 0, .18, .88)[mode]*lift
        key('root', [lean*.38, jump, 0], 'position')
        key('body', [3+3*jump, 7*lean, 4*lean])
        key('head', [3*step, -9*lean, -5*lean])
        for part, side in [('right',-1),('left',1)]:
            hand = side*lead
            if mode==0:
                front, spread = (48+lean*8, 15) if hand>0 else (12, 42-lean*18)
            elif mode==1:
                front, spread = (51+step*7, 16) if hand>0 else (16, 73+lean*27)
            elif mode==3:
                front = 17+28*max(0,-response) if hand>0 else 8
                spread = 23+110*max(0,response) if hand>0 else 48+16*response
            else:
                front, spread = 18+8*step, 68+hand*56*lean+12*lift
            key(part+'Arm', [front,-side*6,side*spread])
            stride = (13,22,0,12,24)[mode]
            key(part+'Leg', [side*step*stride, 0, side*max(0,side*lean)*11])
    return dict(loop='hold_on_last_frame' if mode==2 else True, animation_length=beats*.4, bones=bones)


@lru_cache(maxsize=None)
def _performance(i, mode):
    lead = 1 if i%2 == 0 else -1
    if 18 <= i <= 21:
        return _dance(mode, lead, i>=20)
    assert 58 <= i < 70
    pair = (i-58)//2
    return _ball(mode, lead, 2*min(pair,5-pair))


def sample(i, mode, seconds):
    """Sample the same linear keys used in Bedrock. Rotations in degrees, positions in pixels."""
    anim = _performance(i, mode)
    duration = anim['animation_length']
    t = min(seconds, duration) if mode == 2 else seconds % duration
    result = {}
    for name, channels in anim['bones'].items():
        values = dict(rotation=[0,0,0],position=[0,0,0])
        for channel, keys in channels.items():
            frames = list(keys.values())
            count = len(frames)-1
            j = min(count-1, int(count*t/duration))
            f = count*t/duration-j
            values[channel] = [a+(b-a)*f for a,b in zip(frames[j], frames[j+1])]
        result[name] = values
    return result


def _animations():
    # An unsynchronised nod and a short greeting roughly every 20 seconds.
    phase = 'q.life_time * 18.0 + q.variant * 137.0'
    greet = f'math.max(0.0, 9.0 * math.sin({phase}) - 8.0)'
    idle = dict(loop=True, bones={
        'body': {'rotation':[f'1.3 * math.sin({phase} * 4.0)',0,0]},
        'head': {'rotation':[f'2.5 * math.sin({phase} * 3.0)',
                             f'10.0 * math.sin({phase} * 1.4)',f'1.7 * math.cos({phase} * 2.0)']},
        'rightArm': {'rotation':[f'8.0 + 42.0 * {greet}',0,
                                 f'-5.0 - {greet} * (105.0 + 12.0 * math.sin(q.life_time * 540.0))']},
        'leftArm': {'rotation':[f'3.0 * math.sin({phase} * 3.0)',0,5]},
    })
    walk = dict(loop=True, animation_length=1.0, bones={
        'root': {'position':[0,'0.43 * math.abs(math.sin(q.anim_time * 360.0))',0]},
        'body': {'rotation':[2,'3.5 * math.cos(q.anim_time * 360.0)',0]},
        'head': {'rotation':[0,'-3.5 * math.cos(q.anim_time * 360.0)',0]},
    })
    for part, side in [('right',-1), ('left',1)]:
        walk['bones'][part+'Leg'] = {'rotation':[f'{side*28}.0 * math.sin(q.anim_time * 360.0)',0,0]}
        walk['bones'][part+'Arm'] = {'rotation':[f'{-side*21}.0 * math.sin(q.anim_time * 360.0)',0,side*5]}
    moves = {
        'idle': ('q.variant < 18 || (q.variant >= 22 && q.variant < 58 && q.mark_variant != 1)', idle),
        'walk': ('q.variant >= 22 && q.variant < 58 && q.mark_variant == 1', walk),
        **{f'dance_{mode}_{i-18}': (f'q.variant == {i} && q.mark_variant == {mode}', _performance(i,mode))
           for i in range(18,22) for mode in (0,1,2)},
    }
    # Reuse identical clips across pairs. Only bows and the call-and-response
    # bridge need the extra staggered tracks.
    for mode in range(5):
        for side in (0,1):
            pairs = ((0,5),(1,4),(2,3)) if mode in (2,3) else (range(6),)
            for group in pairs:
                ids = [58+side+2*k for k in group]
                condition = ' || '.join(f'q.variant == {i}' for i in ids)
                moves[f'ball_{mode}_{ids[0]}'] = (f'q.mark_variant == {mode} && ({condition})',
                                                _performance(ids[0],mode))
    return moves


def write_cast(rp: Path):
    """Install into the separate festival resource pack, leaving its manifest intact."""
    rp = Path(rp)

    def write(name, obj):
        file = rp/name
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')),encoding='utf-8')

    models, geometry, textures = [], {}, {}
    (rp/'textures/entity/seasons').mkdir(parents=True,exist_ok=True)
    for i in range(len(CAST)):
        t = Tailor(i)
        g = t.make()
        key = f'v{i:02}'
        models.append(g)
        geometry[key] = g['description']['identifier']
        textures[key] = f'textures/entity/seasons/resident_{i:02}'
        t.img.save(rp/(textures[key]+'.png'))
    write('models/entity/resident.geo.json', {'format_version':'1.12.0', 'minecraft:geometry':models})
    moves = _animations()
    names = {key:'animation.seasons.resident.'+key for key in moves}
    write('animations/resident.animation.json', dict(format_version='1.8.0',
          animations={names[key]:a for key,(q,a) in moves.items()}))
    controller = 'controller.render.seasons.resident'
    render = dict(arrays=dict(
        geometries={'Array.townsfolk':['Geometry.'+key for key in geometry]},
        textures={'Array.clothes':['Texture.'+key for key in textures]}),
        geometry='Array.townsfolk[q.variant]', materials=[{'*':'Material.default'}],
        textures=['Array.clothes[q.variant]'])
    write('render_controllers/resident.render_controllers.json',
          dict(format_version='1.10.0', render_controllers={controller:render}))
    desc = dict(identifier='seasons:resident', materials=dict(default='entity_alphatest'),
                textures=textures, geometry=geometry, animations=names,
                scripts=dict(animate=[{key:q} for key,(q,a) in moves.items()]),
                render_controllers=[controller])
    write('entity/resident.entity.json',
          {'format_version':'1.10.0','minecraft:client_entity':dict(description=desc)})


def portrait(i, scale=7):
    """Orthographic wardrobe proof using the actual north, side and top UVs."""
    t = Tailor(i)
    model = t.make()
    a, b = radians(14), radians(7)
    faces = []

    def point(x,y,z):
        h = sin(a)*x-cos(a)*z
        return (scale*(12+cos(a)*x+sin(a)*z),scale*(41-cos(b)*y+sin(b)*h),
                sin(b)*y + cos(b)*h)

    for bone in model['bones']:
        for cube in bone.get('cubes', []):
            f = cube.get('inflate',0)
            x,y,z = [q-f for q in cube['origin']]
            w,h,d = cube['size']
            u,v = cube['uv']
            ww,hh,dd = [q+2*f for q in cube['size']]
            for cols, rows, ox, oy, amount, face in [
                (w,h, u+d,v+d,0, lambda X,Y:point(x+ww*X,y+hh*(1-Y),z)),
                (d,h, u+d+w,v+d,-22,lambda X,Y:point(x+ww,y+hh*(1-Y),z+dd*X)),
                (w,d, u+d,v,11,lambda X,Y:point(x+ww*X,y+hh,z+dd*(1-Y))),
            ]:
                for j in range(rows):
                    for k in range(cols):
                        quad = [face((k+dx)/cols, (j+dy)/rows)
                                for dx,dy in [(0,0),(1,0),(1,1),(0,1)]]
                        color = t.img.getpixel((ox+k,oy+j))
                        assert color[3] == 255
                        faces.append((sum(p[2] for p in quad),[(round(x), round(y)) for x,y,z in quad],
                                      shade(color[:3],amount)))
    canvas = Image.new('RGBA',(24*scale,44*scale))
    draw = ImageDraw.Draw(canvas)
    for _, quad, color in sorted(faces, key=lambda q:q[0]):
        draw.polygon(quad, fill=color)
    return canvas


def preview(path: Path):
    """Single print-sized cast sheet, kept outside the resource pack."""
    font = lambda size: ImageFont.truetype('msyhbd.ttc',size)
    small, label, heading, title = [font(s) for s in (17,22,24,44)]
    paper, pine, gold, red = '#f5e9cd', '#233f38', '#d5a65c', '#8b3830'
    width = 6*210+90
    page = Image.new('RGB',(width,4900),paper)
    draw = ImageDraw.Draw(page)
    draw.rectangle((0,0,width,150),fill=pine)
    draw.text((width//2,56),'星灯雪镇 · 冬日人物志',font=title,fill='#f7e7c6',anchor='mm')
    draw.text((width//2,109),'小镇居民  18     /     舞台领舞  04     /     舞池舞伴  12     /     冬日行人  36',
              font=small,fill=gold,anchor='mm')
    for x in [70, width-70]:
        for j in range(-4,5):
            for dx,dy in ((j,0),(0,j),(j,j),(j,-j)):
                draw.rectangle((x+dx*6-2,75+dy*6-2,x+dx*6+2,75+dy*6+2),fill=gold)
    top = 155
    for group, first, end in [('小镇居民',0,18),('舞台领舞',18,22),('舞池舞伴',58,70),('冬日行人',22,58)]:
        draw.text((52,top+36),group,font=heading,fill=red,anchor='lm')
        draw.line((176,top+36,width-52,top+36),fill='#caa977',width=2)
        top += 62
        for i in range(first,end):
            col, row = (i-first)%6,(i-first)//6
            x = 150+col*210+(210 if first==18 else 0)
            y = top+row*367
            draw.rounded_rectangle((x-99,y,x+99,y+354),radius=12,fill='#fff8e6',outline='#dbcaab')
            draw.ellipse((x-57,y+280,x+57,y+296),fill='#e6d7bd')
            part = portrait(i)
            page.paste(part,(x-part.width//2,y),part)
            draw.text((x,y+320),CAST[i][0],font=label,fill=pine,anchor='mm')
            draw.text((x-85,y+14),f'{i:02}',font=small,fill=red)
        top += ((end-first+5)//6)*367
    draw.rectangle((0,top+10,width,top+22),fill=pine)
    assert top+22 <= page.height
    page.crop((0,0,width,top+22)).save(path,quality=94,subsampling=0)


if __name__ == '__main__':
    demo = Path(__file__).parent/'build/noel/castdemo'
    write_cast(demo/'rp')
    preview(demo/'Christmas_cast_ballroom.jpg')
