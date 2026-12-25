"""Render the updated interiors from the authored scene and checked Bedrock states."""
import numpy as np
import noel_views as nv
import scene
import noel_ballroom
import noel_furnish
import noel_migrate
from common import read
from noel import DIR, restore_town


CAMERAS = [
    ('cafe',(106.8,3.05,-112.3),(114,3.1,-110),92),
    ('bakery',(77.9,3.15,-107.8),(81.5,3,-115),85),
    ('library',(85,3,86),(79,3,80),86),
    ('gifts',(-85.9,3.2,82.6),(-79,2.8,80),93),
    ('bloom',(-111.5,3.2,-106.7),(-110.5,3,-113),94),
    ('suite',(-10.5,3.55,98.3),(-18,2.75,96.3),94),
    ('press',(116.1,3.25,-85),(111,3,-78),86),
    ('craft',(85.8,3,-9.9),(80,2.7,-15),84),
]


def postcards():
    restore_town()
    noel_ballroom.arrange()
    noel_furnish.arrange()
    live = read(DIR/'live.json')
    # Limit the stills to the rooms in view. The renderer does not implement
    # all of the interactive templates used at the materials demonstration.
    keep = np.zeros(scene.V.shape[:2], bool)
    o = scene.origin()
    for _,title,x,z,q,r,d,*_ in scene.footprints:
        if not any(abs(eye[0]-x)<=max(r,d) and abs(eye[2]-z)<=max(r,d)
                   for _,eye,_,_ in CAMERAS):
            continue
        a,b = (r,d) if q%2==0 else (d,r)
        keep[x+o-a:x+o+a+1,z+o-b:z+o+b+1] = True
    scene.V[~keep] = 0
    scene.labels[:] = [a for a in scene.labels if keep[a[0]+o,a[2]+o]]
    def included(key):
        x,_,z = map(int,key.split(','))
        return keep[x+o,z+o]
    live = {k:v for k,v in live.items() if included(k)}
    scene.pal[:] = [noel_migrate.convert(k,v) for k,v in scene.pal]
    nv._bake(nv.geometry(live))
    nv.VIZ.mkdir(parents=True, exist_ok=True)
    for name,eye,aim,fov in CAMERAS:
        image = nv.frame(eye, aim, fov, width=1600, aa=3, quality=1,
                         daylight=.047, exp=1.06, fog=.00055, glow=.11)
        image.save(nv.VIZ/f'Christmas_{name}.jpg', quality=92, subsampling=0)
        print('Saved',name,flush=True)


if __name__ == '__main__':
    postcards()
