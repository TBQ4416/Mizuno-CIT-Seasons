from look import *
def icons():
 init();catalog()
 for path,cam,size,opt in [
  (D/'guide/pack_icon.png','clock',256,dict(fog=0,exp=.74)),
  (D/'score/pack_icon.png','balcony',256,dict(fog=0,exp=.76,daylight=.32)),
  (WORK/'world_icon.jpeg','central',800,dict(fog=.0001,exp=.74,daylight=.90))]:
  eye,aim,fov,*_=views[cam]
  if cam=='central':fov=59
  if cam=='clock':fov=38
  im=develop(shoot(eye,aim,fov,width=size,height=size if size==256 else 450,aa=3,quality=3,**opt))
  im.save(path,quality=92,subsampling=0)
if __name__=='__main__':icons()

