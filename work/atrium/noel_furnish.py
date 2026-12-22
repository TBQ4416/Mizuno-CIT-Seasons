"""Apply the interior pass to the original authored scene before writing a private copy."""
from collections import defaultdict
import math

import numpy as np
import scene
import nav
from common import read
from inspectdb import xyzkey
from noel_score import DIR
import noel_migrate
import noel_dining
import noel_studios
import noel_lodgings
import noel_parlours


def _viewpoints(routes):
    # Compare identical rays before/after. Read current Life selection boxes,
    # including the migrated blocks, without altering the authored palette.
    places = {(i,x,y+63,z): {tuple(v[:3]) for v in cells}
              for i,x,y,z,_,_,cells in scene.placements}
    palette = [noel_migrate.convert(k, states) for k,states in scene.pal]
    result = []
    for r in routes:
        x,y,z = r['stand']
        u,v,w = r['aim']
        cells = places[r['i'],*r['loc']]
        result.append(nav.line((x,y-63+1.62,z), (u,v-63,w), cells, palette))
    return result


def _key(x,y,z):
    return xyzkey(x//16,z//16,y//16), (x%16,z%16,y%16)


def arrange():
    original = scene.V.copy()
    count = len(scene.placements)
    o = scene.origin()
    routes = read(DIR/'nav.json')
    assert len(routes)==1065
    rays = _viewpoints(routes)
    can = nav.walking()
    for group in (noel_dining, noel_studios, noel_lodgings, noel_parlours):
        group.furnish()
    assert not scene.overlap, scene.overlap[:5]
    for pos,(_,room,n) in scene.reserved.items():
        assert scene.peek(*pos)==n, (room,pos)
    reached = nav.walking()
    blocked = [(r['i'],r['room'],r['stand']) for r in routes
               if not reached[o+math.floor(r['stand'][0]),o+math.floor(r['stand'][2])]]
    print('Blocked stands:',blocked[:10],flush=True)
    occluded = [(r['i'],r['room'],r['loc'],a,b) for r,a,b in zip(routes,rays,_viewpoints(routes)) if b>a]
    print('Changed sight lines:',occluded[:10],flush=True)
    for n,x,y,z,*_ in scene.spots:
        assert scene.peek(x,y-1,z) and not scene.peek(x,y,z) and not scene.peek(x,y+1,z), (n,x,y,z)
    # No route other than a deliberately furnished square may be cut off.
    lost = np.argwhere(can & ~reached & (scene.V[:,:,3:5]==0).all(axis=2))
    print('Disconnected floor:',(lost[:10]-o).tolist(),flush=True)
    assert not blocked and not occluded and not len(lost)
    for i,x,y,z,q,room,cells in scene.placements[count:]:
        assert len(cells)==1, (i,room)
        mount = scene.C[scene.dk(i)]['mount']
        dx,dz = scene.normal(q)
        support = {'wall':(x-dx,y,z-dz), 'floor':(x,y-1,z), 'ceiling':(x,y+1,z)}[mount]
        assert scene.peek(*support), (i,room,support)
        if mount=='wall':
            assert not scene.peek(x+dx,y,z+dz), (i,room,'covered')
        if mount=='floor':
            block,state = scene.pal[scene.peek(*support)]
            if block.endswith('_slab'):
                assert state['minecraft:vertical_half']=='top', (i,room,support)
            if block.endswith('_stairs'):
                assert state['upside_down_bit'], (i,room,support)
    diff, refs = defaultdict(list), {}
    for a,b,c in np.argwhere(original != scene.V):
        x,y,z = int(a-o),int(c+61),int(b-o)
        old,new = int(original[a,b,c]),int(scene.V[a,b,c])
        name = scene.pal[old][0]
        assert name.startswith('minecraft:') and not name.endswith(('_sign',':barrel',':chest',':jukebox')), (x,y,z,name)
        assert -182<=x<=128 and -132<=z<=125 and 63<=y<=78, (x,y,z)
        section,pos = _key(x,y,z)
        diff[section].append((pos,old,new))
        # Templates include the exact state types and defaults of the shipping
        # pack. Use only states already present in the source, including CIT.
        if new not in refs:
            match = (original==new).argmax()
            i,j,t = np.unravel_index(match,original.shape)
            assert original[i,j,t]==new, scene.pal[new]
            refs[new] = _key(int(i-o),int(t+61),int(j-o))
    print('Interiors:',sum(map(len,diff.values())), 'cells,', len(refs), 'materials,',
          len(scene.placements)-count, 'extra decorations', flush=True)
    return diff, refs
