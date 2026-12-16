from views import *
def frame(id,eye,target,fov=60,**kwargs):views[id]=(eye,target,fov,kwargs)
def block(id,x,y,z,u,v,w,fov=58,**kwargs):
 frame(id,(x+.5,y,z+.5),(u+.5,v,w+.5),fov,**kwargs)
def halls():
 for j,t in enumerate(read(WORK/'handbook.json')['HALLS']):
  for num,(name,at,aim) in enumerate([t[4],*t[5]]):
   x,y,z=at;a,b,c=aim
   frame('h'+str(j)+'p'+str(num),(x,y-63+1.62,z),(a,b-63,c),62)
def picks():
 for row in read(WORK/'nav.json'):
  x,y,z=row['stand'];a,b,c=row['aim']
  frame('i'+str(row['i']),(x,y-63+1.62,z),(a,b-63,c),53)
def compositions():
 block('hall',0,3.1,24,0,11,0,66)
 block('balcony',0,16,19,0,14,0,75)
 block('dome',14,20,17,0,15,0,76)
 block('sky',.2,6,.3,0,40,-11,75)
 block('gate',18,9,144,0,16,99,54)
 block('central',0,8,143,0,17,102,56)
 block('pond',-23,3.4,121,-1,11,98,65)
 block('wide',52,43,172,2,23,32,40,fog=.00039)
 block('glasshouse',-63,4.5,-55,-79,5.7,-78,59)
 block('leaf',-75,3.3,-76,-80,2,-82)
 block('lily',-61,4.6,-45,-50,2,-50,60)
 block('sail',0,4,-53,-17,7,-78,54)
 block('lighthouse',-12,4,-50,-18,7,-77)
 block('fish',12,3.1,-83,17,2,-78)
 block('reef',-17,3,-49,-15.5,2,-43,62)
 block('corner',69,3.3,-62,53,5,-79,58)
 block('pies',45,3.3,-76,51,2.1,-81,54)
 block('grind',74,3.1,-83,80,2.2,-77)
 block('amber',63,3.1,6,80,7,-13,58)
 block('work',45,3,-10,50,2.4,-17)
 block('iron',74,3,-13,80,3,-17)
 block('stone',84,3,11,76,2.9,18)
 block('court2',65,4,68,49,7,47)
 block('books',46,3.4,54,51,2,46,62)
 block('map',75,3,46,81,2.4,51)
 block('skyroom',82,3,75,79,3,83,63)
 block('night',4,3,80,-14,5,65,60)
 block('bedroom',-12,3,79,-20,2.4,77,59)
 block('stage',-78,3.1,53,-80,1.8,47,64)
 block('bells',-63,4.3,67,-78,6,81)
 block('snowy',-68,3.8,90,-80,7,80)
 block('colours',-65,3.2,2,-52,4,15,64)
 block('clay',-60,3.8,14,-47,2.5,17)
 block('frame',-74,3.2,20,-82,4.5,14,64)
 block('quilt',-50,17,7,-49,7,15,60)
 block('prism',-56,13,8,-47,6,16,66)
 block('up',-51,2,10,-48,7,15,82)
 block('up2',-49,1.4,11,-49,7,15,94)
 block('under',-48.95,1.5,15,-49,7,15.05,98)
 block('over',-49,17.5,14.9,-49,7,15,68)
 block('roomwindow',-49,4,6,-49,3.6,15,77)
 block('kit',384,3,62,384,4,76,53)
 block('workshop',407,11,44,383,3,74,45)
 block('plot',420,39,84,382,2,-13,44,fog=.0008)
 block('field2',357,8,52,379,4,75,54)
 block('eaves',384,18,99,384,0,40,47,fog=.0006)
def grid(codes,output='test',w=396,columns=4,**kw):
 h=round(w*9/16);rows=math.ceil(len(codes)/columns)
 bg=np.ones((rows*(h+22),columns*w,3),'uint8')*26
 for j,key in enumerate(codes):
  x=j%columns*w;y=(j//columns)*(h+22)
  eye,aim,fov,*opts=views[key]
  a={**(opts[0]if opts else {}),**kw}
  buf=develop(shoot(eye,aim,fov,width=w,height=h,**a))
  bg[y:y+h,x:x+w]=np.asarray(buf)
 img=Image.fromarray(bg)
 p=ImageDraw.Draw(img);f=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',16)
 for j,key in enumerate(codes):p.text((j%columns*w+4,(j//columns+1)*(h+22)-22),key,'white',f)
 img.save(VIZ/(output+'.png'))
 print(output,len(codes),flush=True)
def setup():
 halls();picks();compositions()
if __name__=='__main__':
 init();setup()
 if len(sys.argv)>1:grid(sys.argv[2:],sys.argv[1])
 else:
  for j,p in enumerate([['h0p0','hall','balcony','dome','sky','entry','gate','central','pond','wide','glasshouse','leaf'],['lily','sail','lighthouse','fish','reef','corner','pies','grind','amber','work','iron','stone'],['court2','books','map','skyroom','night','bedroom','stage','bells','snowy','colours','clay','frame'],['kit','workshop','plot','field2','eaves','h7p3','h1p3','h3p2']]):
   grid(p,'test'+str(j),w=340,exp=.86)
