"""Render the same discrete stage cues the handbook sends to Bedrock."""
import subprocess
import imageio_ffmpeg
import numpy as np

import noel_views as nv
import views
from common import read
from PIL import Image
from noel_troupe import AIM, EYE, FOV, perform
from noel import restore_town
from noel_program import DIR, program

def render(test=False):
    restore_town()
    score = program()
    blockmap = dict.fromkeys(score['blocks'])
    data = nv.geometry(read(DIR/'live.json'), blockmap)
    origin = data['grid'].shape[1]//2
    # Restrict light propagation work to the building and nearby ring of trees.
    o = origin
    data['grid'] = data['grid'][o-48:o+48, o-210:o-114]
    arrays = [np.ascontiguousarray(data[k]) for k in ('grid','pal','tex','pix','quad')]
    native = views.native
    native.grid_size(*arrays[0].shape[:2])
    ptrs = [a.ctypes.data for a in arrays]
    cells = [(x+48,z+210,y-61) for x,y,z in score['cells']]
    blocks = list(blockmap.values())
    folder = DIR/'viz'/'recital'
    folder.mkdir(exist_ok=True)
    def shot():
        native.bake(*ptrs,len(arrays[-1]),72)
        eye = (EYE[0]+48-160,EYE[1],EYE[2]+210-160)
        aim = (AIM[0]+48-160,AIM[1],AIM[2]+210-160)
        return views.develop(views.shoot(eye,aim,FOV,width=960,aa=2,quality=1,
                                         daylight=.05,exp=1.08,fog=.00035),glow=.105)
    timeline = {0:[]}
    start = 0
    for frames,duration in zip(score['runs'],score['durations']):
        for tick,delta in frames:
            timeline.setdefault(start+tick,[]).extend(delta)
        start += duration
    for name,at in zip(('curtain','snow','clock','chapel','fir'),(0,490,1800,3400,4500)):
        timeline.setdefault(at,[])
    out = []
    for tick in sorted(timeline):
        delta = timeline[tick]
        for j in range(0,len(delta),2):
            arrays[0][cells[delta[j]]] = blocks[delta[j+1]]
        if test and tick not in (0,490,1800,3400,4500):
            continue
        img = shot()
        if test:
            perform(img,tick-score["durations"][0])
        name = f's{tick:04}.png'
        img.save(folder/name, compress_level=1)
        out.append((tick,name))
        if tick in (0,490,1800,3400,4500):
            print(name,flush=True)
    assert all(arrays[0][pos]==blocks[base] for pos,base in zip(cells,score['base']))
    if test:
        return
    # Stage blocks change discretely. Reuse each background until the next
    # cue but sample the dancers at 20 fps, including their final bows.
    frames = dict(out)
    command = [imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y',
        '-f','rawvideo','-pix_fmt','rgb24','-s','960x540','-r','20','-i','pipe:0',
        '-i',str(DIR/'recital.ogg'),'-af',f'adelay={score["durations"][0]*50}:all=1,apad',
        '-t',str(start/20),'-c:v','libx264','-threads','5','-crf','18',
        '-pix_fmt','yuv420p','-preset','fast','-c:a','aac','-b:a','160k',
        '-movflags','+faststart',str(DIR/'theatre.mp4')]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for tick in range(start):
            if tick in frames:
                with Image.open(folder/frames[tick]) as source:
                    base=source.convert("RGB")
            frame=base.copy()
            perform(frame,tick-score['durations'][0])
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('Video encoding failed')
    print('Preview saved',start/20,'seconds',start,'frames')


if __name__=='__main__':
    import sys
    render('test' in sys.argv)
