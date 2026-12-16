"""Shopfronts along side routes. Windows, little tables and sample shelves name the shops from the other approach."""
from rooms import *
# Each side window tells the story of a different trade. Keep the six-block centre of every road clear.
fixtures_by_shop=[
 ('花房外摆','清晨第一束花',818,268, [286,288,290], 'lime',645),
 ('新苗交换架','取一颗种子',818,274, [315,317,326],'pink',314),
 ('今日上岸','灯塔边的渔获',819,278, [433,437,435],'light_blue',204),
 ('林间果篮','来自北边农庄',818,266, [372,380,388],'green',643),
 ('麦香出炉','面包与小麦',811,270, [440,407,442],'orange',499),
 ('窗边慢饮','磨一杯咖啡',816,276, [518,521,522],'brown',496),
 ('今日暖锅','一锅慢炖',830,268, [525,488,505],'red',501),
 ('果园小饮','葡萄和糖霜',812,280, [392,523,395],'purple',497),
 ('木工修补','开盖的小木箱',831,278, [576,575,579],'brown',643),
 ('赤炉作坊','古老的天平',813,270, [578,494,574],'red',642),
 ('出行寄存','行囊与旅行',829,274, [575,576,578],'orange',644),
 ('城南石料','矿物与器皿',828,278, [582,581,580],'gray',642),
 ('交换书窗','留下你读过的书',822,280, [610,606,613],'purple',644),
 ('投递信件','海风寄来的信',823,272, [626,636,633],'light_blue',640),
 ('林间草药','月桂和研钵',825,276, [592,600,319],'green',645),
 ('观星一隅','寻找北极星',817,280, [603,639,608],'blue',640),
 ('旅人小憩','等一杯热茶',821,268, [518,516,519],'pink',644),
 ('旅人小憩','雨后的下午',821,272, [315,517,516],'light_blue',644),
 ('雪绒布偶','在这里碰个面',826,276, [165,184,171],'cyan',210),
 ('寄往初雪','驯鹿的礼物袋',827,266, [211,219,212],'red',217),
 ('临窗素描','水彩与陶罐',827,274, [202,588,618],'blue',645),
 ('陶匠的小院','新烧的花瓶',828,270, [586,589,587],'orange',644),
 ('玻璃与黄铜','暖色折光',824,280, [142,134,132],'pink',645)]
def avenues():
 assert len(fixtures_by_shop)==len(footprints)
 for idx,(i,n,x,z,q,r,d,h,spec)in enumerate(footprints):
  title,line,brand,petal,table,colour,picture=fixtures_by_shop[idx]
  assert all(C[dk(k)]['mount']=='floor'and C[dk(k)]['count']==1 for k in table)
  wood='dark_oak' if i in (4,5,8)else 'spruce'
  cx,cz=Z[i][:2]
  face=min([1,3],key=lambda t:(x-cx)*normal((q+t)%4)[0]+(z-cz)*normal((q+t)%4)[1])
  # The side nearest to a public gallery. Pick out the window by projecting a shallow striped canopy.
  a=L(x,z,q+face,n+' · '+title).sub(0,r+1)
  for u in [-4,4]:
   a.col(u,0,1,4,wood+'_log');a.p(u,1,0,PLINTH);a.p(u,4,0,TRIM)
   a.p(u,5,0,slab(wood))
   a.d(131 if i in (2,4,8)else 143,u,3,1)
  a.beam(-3,4,0,3,0,wood)
  for u in span(-3,3):
   a.p(u,5,0,(colour if u%2 else 'white')+'_wool')
   a.p(u,4,1,(colour if u%2 else 'white')+'_wool')
   if abs(u)==3:a.p(u,3,1,HANG)
   if abs(u)==1:a.d([235,235,231,233,229,237,235,239,231][i],u,3,0)
  a.d(picture,0,3,0)
  a.d(brand+25*(idx%6),2,3,0)
  a.sign(-2,3,0,n+'\n'+line,wood='darkoak',glow=True)
  for u in (-3,3):
   a.d(petal,u,2,0)
   a.p(u,1,0,'spruce_planks')
  if idx in (4,5,6,7,12,13,16,17):
   # Cafe/rest area with two genuinely usable stools.
   for u in (-2,2):
    a.d(33,u,1,0,0)
   a.p(0,1,0,slab(wood,True))
   for u in (-1,1):a.stair(u,1,0,wood,3 if u==1 else 1,True)
  else:
   for u in span(-2,2):a.p(u,1,0,BAR if abs(u)==2 else wood+'_planks')
   for u in (-2,2):a.d(315 if u<0 else 319,u,2,0)
  a.row(table,-1,2,0)
  for sign in (-1,1):
   t=sign*(d-1)
   if d>=8:a.d(314,t,4,0)
   a.p(t,1,0,'chiseled_sandstone');a.d(295 if i!=7 else 219,t,2,0)
  # Back streets are quieter: low ivy trellises, paired lanterns and recessed plinths.
  for j,width,delta in [(4-face,d,r),(2,r,d)]:
   b=L(x,z,q+j,n+' · 后廊').sub(0,delta+1)
   for u in (range(-14,15,14) if width>16 else [0]):
    b.beam(u-3,4,0,u+3,0,wood)
    for t in [-3,3]:
     b.p(u+t,1,0,'chiseled_stone_bricks')
     b.col(u+t,0,2,3,wood+'_fence')
     b.p(u+t,5,0,slab(wood))
    if j==2:
     b.box(u-2,1,0,u+2,1,0,'spruce_planks')
     for v in range(-2,3):b.p(u+v,2,0,'azalea_leaves_flowered' if (idx+v)%3 else 'azalea_leaves')
     b.p(u,3,0,HANG)
    else:
     for v in [-2,2]:b.p(u+v,3,0,HANG)
     b.d(354 if i!=7 else 210,u,3,0)
     for v in [-1,1]:b.d(33,u+v,1,0)
   for t in (-width+2,width-2):
    b.p(t,1,0,'chiseled_sandstone')
    b.d([petal,278][int(t>0)]-1,t,2,0)
def workshop_finish():
 s=hall(9)
 # A continuous veranda with teal ridge tiles, lanterns, alternating woods and a blossom garden behind.
 for j in [-20,0,20]:
  a=s.sub(j,75,2,'筑梦庭院')
  accent=['orange','cyan','lime'][j//20+1]
  flag=[233,231,235][j//20+1]
  for side in [-1,1]:
   for z in [-4,4]:
    for dx in [-1,1]:
     a.stair(side*8+dx,5,z,'spruce',1 if dx<0 else 3,True)
    a.hang(side*6,z,5,4)
   a.col(8*side,0,1,7,'spruce_log')
   a.d(314,side*8,3,5)
   a.p(8*side,1,5,TRIM);a.d(315,8*side,2,5)
   for z in span(-4,4):
    g=11-abs(z)
    a.col(side*9,z,6,g,'spruce_planks')
    a.p(side*9,g+1,z,'dark_prismarine')
    if abs(z)<=2:a.col(9*side,z,7,8,'glass')
    if z==0:a.p(side*9,9,z,LAMP)
   a.hang(side*5,5,6,4)
   for k in range(3,8):a.p(side*k,6,5,'dark_oak_planks')
  a.box(-8,7,5,8,7,5,'dark_prismarine')
  for u in range(-8,9):
   a.p(u,6,5,'spruce_planks')
   a.p(u,12,0,'dark_prismarine')
   if -4<=u<=4:
    a.p(u,5,5,(accent if u%2 else 'white')+'_wool')
    a.d(flag+1,u,4,5)
   if abs(u)==8:a.p(u,13,0,slab('dark_prismarine'))
  a.p(0,6,5,TRIM)
  a.d([827,833,831][j//20+1],0,6,6)
  if j!=0:a.sign(0,5,6,'试装墙\n壁挂 · 窗帘' if j<0 else'吊挂试装架\n灯串 · 植物',wood='darkoak',glow=True)
  else:a.sign(0,5,6,'筑梦庭院\n补给 · 返回',wood='darkoak',glow=True)
 for x in (-31,-19,-8,0,9,21,32):
  tree(s,x,85,1,'cherry'if x%2 else'bloom',7+abs(x%3),3)
 for x in (-10,10):
  s.beam(x,6,71,x,79,'dark_oak')
  for z in (-4,4):
   s.p(x,5,75+z,HANG)
   s.p(x,1,75+z,'chiseled_sandstone')
   s.d(294,x,2,75+z)
 # Low seated areas at the ends, clear of the 128x128 grass rectangle.
 for side in [-1,1]:
  a=s.sub(33*side,76,3 if side<0 else 1)
  a.flat(-4,-3,4,3,0,'stone_bricks')
  a.box(-4,1,-3,4,1,-3,'spruce_fence')
  for k in [-4,4]:lantern(a,k,-3)
  for k in [-3,0,3]:
   a.p(k,1,-2,'chiseled_sandstone')
   a.d(315,k,2,-2)
  for k in [-2,-1,1,2]:a.d(33,k,1,-1)
  a.d(219,0,1,-1)

