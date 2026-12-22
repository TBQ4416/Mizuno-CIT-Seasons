"""Remap only the emissive channel of selected town light sources."""
import io
from pathlib import PurePosixPath
from common import Image

# Reference peak in Soft VV and new peak in the town, in 8-bit MER units.
# Give the smallest light sources more headroom than broad light panels.
VANILLA = {
    'torch_on':(25,119), 'soul_torch':(25,108), 'copper_torch':(25,104),
    'lantern':(37,112), 'soul_lantern':(37,98),
    'glowstone':(25,57), 'sea_lantern':(23,52), 'end_rod':(26,77),
    'shroomlight':(10,41), 'redstone_lamp_on':(26,62), 'pumpkin_face_on':(20,59),
    'campfire_log_lit':(12,61), 'soul_campfire_log_lit':(12,54),
    'furnace_front_on':(19,65), 'smoker_front_on':(19,63), 'blast_furnace_front_on':(19,64),
    'fire_0':(9,39), 'fire_1':(9,39), 'campfire':(9,44), 'soul_campfire':(9,40),
}


def limits(path):
    if not path.startswith('textures/blocks/'):
        return
    name = PurePosixPath(path).stem
    if name.endswith('_soft_mer') and '/mzc/' in path:
        name = name.removesuffix('_soft_mer')
        if name.endswith('_off'):
            return
        if name.startswith('cit_lantern_'):
            return 37, 124
        if name=='cit_torch_flame':
            return 37, 144
        if name.startswith('cit_torch_'):
            return 37, 86 if name in ('cit_torch_0','cit_torch_0a','cit_torch_1','cit_torch_7') else 116
        if name=='cit_glowstone_0' or name=='life_fire':
            return 37, 65
        if name.startswith(('cit_spruce_leaves_', 'cit_spruce_sapling_')):
            return 28, 76
        if name=='cit_ornament_0':
            return 28, 48
    if name.endswith('_soft_mers') and '/mzc/' not in path:
        name = name.removesuffix('_soft_mers')
        if name.endswith('candle_lit'):
            return 14, 93
        if name.endswith('copper_lantern'):
            return 37, 103
        if 'froglight_' in name:
            return 18, 40
        if 'copper_bulb_lit' in name:
            return 22, 58
        return VANILLA.get(name)


def emission(channel, peaks):
    if not peaks:
        return channel
    old, new = peaks
    assert channel.getextrema()[1] <= old
    # A curved lift keeps the transition at the edge of a flame gentle.
    return channel.point([min(255, round(g + (new-old)*(g/old)**1.55)) for g in range(256)])


def relight(data):
    touched = 0
    for key, raw in data.items():
        peaks = limits(key)
        if not peaks:
            continue
        with Image.open(io.BytesIO(raw)) as image:
            assert image.mode in ('RGB','RGBA')
            if not image.getchannel(1).getbbox():
                continue
            updated = Image.merge(image.mode, tuple(emission(c,peaks) if i==1 else c
                                                    for i,c in enumerate(image.split())))
            buf = io.BytesIO()
            updated.save(buf, format='PNG')
            data[key] = buf.getvalue()
            touched += 1
    print('Rebalanced emissive maps:', touched, flush=True)
