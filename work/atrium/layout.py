from spring import *
from summer import *
from autumn import *
from winter import *
from heart import *
from cast import vanilla_check
from streets import avenues,workshop_finish
from coating import refresh,assert_surface
from lumber import match_grain
from finish import finish
from coda import build_coda
def build():
 structure();orchard();front();studio();bloom();port();feast();forge();study();lodging();snow();art();centre();signage();avenues();workshop_finish();finish();build_coda()
 # Clear wildflowers where later paths and pools replaced their turf.
 wild={'short_grass','poppy','dandelion','oxeye_daisy','azure_bluet','pink_tulip','white_tulip','blue_orchid','cornflower','lily_of_the_valley','orange_tulip'}
 for x,z,j in np.argwhere(np.isin(V,[n for n,(k,v) in enumerate(pal) if k[10:] in wild])):
  if j>0 and name(V[x,z,j-1]) not in ('grass_block','moss_block','dirt'):V[x,z,j]=0
 for a in spots:
  if a[0]=='风色画室':a[3]=-4
 match_grain();refresh();assert_surface();vanilla_check();assert check() and not catalog()
 assert not V[480:608,96:224,3:].any()
 assert np.all(V[480:608,96:224,2]==B('grass_block'))
 for x,y,z,txt,g,f in labels:
  if f<0:j=at(x,y-1,z)
  else:
   u,w=normal([3,4,2,5].index(f));j=at(x-u,y,z-w)
  if j in passthru:print('support',x,y,z,txt,j)
 dump()
if __name__=='__main__':build()
