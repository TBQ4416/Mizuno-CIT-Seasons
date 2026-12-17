"""Layered foothills, a continuous alpine watershed and a second irregular skyline."""
from scene import *
from scipy.ndimage import gaussian_filter


def terrain():
    # Independent smooth noise fields in world space. A ridge follows the
    # landscape, not the grid of streets. Keep its saddles above the balloon.
    rand = np.random.default_rng(241222)
    x,z = np.mgrid[-224:224,-224:224]
    def roll(scale):
        v = gaussian_filter(rand.standard_normal(x.shape), scale)
        return v/v.std()
    slow, hills, cliff, grain = roll(19), roll(9), roll(4), roll(1.3)
    r = np.maximum(abs(x),abs(z))
    low = 8 + hills*2.7 + cliff*1.55 + grain*.65
    approach = np.clip((r-154)/19,0,1)
    crest = 207 + 3.8*np.tanh(hills) + np.sin(x*.094-z*.082)*1.5
    ridge = 46 + 6*np.tanh(slow) + 4*np.tanh(cliff) + 1.6*grain
    # An offset row of peaks and exposed stone buttresses over the tree line.
    spurs = 30+slow*6+cliff*3+grain*1.6-abs(r-184+hills*4)*.95
    peaks = 48 + 8*np.tanh(hills) + cliff*3+grain*2 - abs(r-215+slow*4)*2.5
    peak = np.maximum(peaks, np.maximum(ridge-abs(crest-r)*1.32, spurs))
    peak = np.maximum(peak,36-abs(crest-r)*1.2)
    # Leave the globe and its viewing corridor clear. The slope climbs behind
    # the existing village and curls around the pair of sheltered side windows.
    away = np.maximum(-x-189,abs(z)-28)
    peak = np.minimum(peak,np.where(x<-125, np.maximum(0,away)*2.3,80))
    peak = np.minimum(peak, np.maximum(0,np.maximum(x-186,-z-186))*2.4
                      + np.clip(np.maximum(148-x,z+152),0,40)*2.4)
    peak = np.minimum(peak, np.maximum(0,np.maximum(z-163,abs(x)-49))*2.2
                      + np.where(z<125,80,0))
    heights = np.rint(np.clip(np.maximum(low,peak)*approach,0,65)).astype(int)
    return heights


def alps():
    from noel_forest import _fir, _height
    grid=terrain()
    o=origin()
    assert o==224
    for x in range(-o,o):
        for z in range(-o,o):
            r=max(abs(x),abs(z))
            if r<138:
                continue
            if x<=-129 and x>=-189 and abs(z)<=28 or x>=149 and x<=187 and -187<=z<=-153:
                # Level pads will be occupied by the shell and hidden theatre.
                fill(x,-2,z,x,0,z,'snow')
                continue
            if r<161:
                grid[x+o,z+o]=_height(x,z)
                continue
            if z>=161 and z<=164 and abs(x)<=48:
                grid[x+o,z+o]=0
                continue
            h=int(grid[x+o,z+o])
            n=rng(x,h,z)
            slope=h-int(grid[max(x+o-1,0):x+o+2,max(z+o-1,0):z+o+2].min())
            rock = 'stone' if h<19 or n%4 else 'andesite'
            if slope>=3 and n%3==1:
                rock='smooth_basalt'
            if h>39 and n%9==1:
                rock='packed_ice'
            # Stone down to y=-2. On steep north faces the rock breaks through.
            fill(x,-2,z,x,h,z,rock)
            if slope<3 or h>=40 or n%5<2:
                depth=2 if slope<=1 and h>25 else 1
                fill(x,h+1-depth,z,x,h,z,'snow')
    # Smaller firs at the top, then a denser stand below. Avoid the faces of
    # the glass village, the station platform, the stage and all walkways.
    rand=random.Random(12182026)
    used=set()
    trees=0
    for _ in range(33500):
        x,z=rand.randint(-218,218),rand.randint(-218,218)
        if max(abs(x),abs(z))<142 or (x,z) in used:
            continue
        if (x<=-124 and abs(z)<=33 and x>=-193 or 143<=x<=192 and -192<=z<=-147
                or 128<=z<=166 and abs(x)<=52):
            continue
        y=int(grid[x+o,z+o])
        if y>37 or y>28 and rand.random()<.45:
            continue
        if at(x,y,z) not in ('snow','stone','andesite'):
            continue
        h=rand.choice([8,10,10,11,13,14,16,18]) if y<18 else rand.choice([7,9,10,11,13])
        _fir(x,y,z,h)
        trees+=1
        gap=5 if h>13 else 4
        used.update((x+a,z+b)for a in span(-gap,gap)for b in span(-gap,gap)if a*a+b*b<=gap*gap)
    print('Fir belt',trees,'peak',int(grid.max()))
