"""Certify the snow ridges from the assembled scene, without saving world data."""
import math

import numpy as np
from scipy.ndimage import label

from scene import V, origin, pal, spots


_ROCK = {'minecraft:' + name for name in (
    'stone', 'andesite', 'dirt', 'grass_block', 'snow', 'packed_ice', 'smooth_basalt'
)}
_NEIGHBOURS = np.ones((3, 3), dtype=bool)


def _enclosure(name, bounds, core, views, eye, opaque):
    x0, z0, x1, z1 = bounds
    a, b, c, d = core
    o = origin()
    world = V[x0+o:x1+o, z0+o:z1+o]
    assert world.shape[:2] == (x1-x0, z1-z0), (name, 'scene bounds', V.shape)
    eye = max([eye] + [y + 1.62 for _, _, y, _ in views])
    assert -2 < eye < world.shape[2]-2, (name, 'eye height', eye)

    # A ray reaching the original flat grass (top at -2) never goes above
    # the observer's eye. A column of solid terrain covering this entire
    # interval stops it. Any unobstructed ray must therefore trace a path of
    # 8-connected open cells, even when it runs exactly through grid corners.
    # Flood from a padded exterior instead of sampling discrete viewing angles.
    rock = opaque[world]
    blocked = rock[:, :, :math.floor(eye)+3].all(axis=2)
    regions, _ = label(np.pad(~blocked, 1, constant_values=True), _NEIGHBOURS)
    outside = regions[1:-1, 1:-1] == regions[0, 0]
    for title, x, y, z in views:
        assert x0 <= x < x1 and z0 <= z < z1, (title, 'outside map', x, z)
        assert not outside[x-x0, z-z0], (title, 'open ridge', x, y, z, eye)

    # Protect the entire playable area, including plaza paths, the globe,
    # the south station and every corner of both building plots.
    assert x0 <= a < c <= x1 and z0 <= b < d <= z1, (name, 'bad core bounds')
    open_area = outside[a-x0:c-x0, b-z0:d-z0]
    if open_area.any():
        x, z = np.argwhere(open_area)[0]
        raise AssertionError((name, 'open ridge', a+int(x), b+int(z), eye))
    # Catch untouched flat grass trapped *inside* an otherwise sealed ring.
    # Solid hills may be hollow inside, so do not require a filled foundation
    # under every slope. Branches over an empty column do not count as cover.
    bare = ~outside & (world[:, :, 0] == 0) & ~rock.any(axis=2)
    if bare.any():
        x, z = np.argwhere(bare)[0]
        raise AssertionError((name, 'exposed flat ground', x0+int(x), z0+int(z), int(bare.sum())))
    print(f'{name}: 360° enclosed through eye y={eye:g}, {len(views)} viewpoints')


def verify_rim():
    """Check each landscape independently, including every guide viewpoint."""
    o = origin()
    opaque = np.array([block in _ROCK for block, _ in pal])
    views = [point[:4] for point in spots]
    _enclosure('Town', (-o, -o, o, o), (-201, -201, 202, 202),
               [p for p in views if p[1] < 240], 27 + 1.62, opaque)
    _enclosure('Yard', (288, -96, 480, 96), (308, -76, 460, 87),
               [p for p in views if p[1] >= 240 and p[3] >= -96], 12, opaque)
    _enclosure('East', (288, -223, 480, -96), (320, -208, 448, -112),
               [p for p in views if p[1] >= 240 and p[3] < -96], 12, opaque)
