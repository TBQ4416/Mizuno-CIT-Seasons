"""Town-only water. Preserve Mizuno's colour, alpha, frame counts and timing."""
from io import BytesIO

import numpy as np

from common import Image

WATER_ID = 'mzc:town_water'
SURFACES = {f'textures/blocks/water_{state}{suffix}_soft_{layer}.png'
            for state in ('still', 'flow') for suffix in ('', '_grey')
            for layer in ('mers', 'normal')}


def settings():
    # Keep the classic biome colour. In VV use less of its dark blue dye
    # and less sediment. Broad, slow waves break up the repeated tile.
    return {'format_version':'1.26.0', 'minecraft:water_settings':{
        'description':{'identifier':WATER_ID},
        'biome_water_color_contribution':.18,
        'particle_concentrations':{'chlorophyll':.30, 'suspended_sediment':.04, 'cdom':.13},
        'waves':{'enabled':True, 'depth':.36, 'direction_increment':83.0,
                 'frequency':.82, 'frequency_scaling':1.31, 'mix':.23, 'octaves':6,
                 'pull':.09, 'sampleWidth':.24, 'shape':1.22, 'speed':.64, 'speed_scaling':1.09},
        'caustics':{'enabled':True, 'frame_length':.14, 'scale':.36, 'power':1},
    }}


def surface(key, raw):
    """Balance the generated PBR layers against the second, procedural wave source."""
    assert key in SURFACES
    with Image.open(BytesIO(raw)) as source:
        width, height = source.size
        assert width == (32 if 'flow' in key else 16) and height == 512
        pixels = np.array(source)
    if key.endswith('_mers.png'):
        # Preserve the roughness pattern with a narrower, less matte range.
        pixels[..., 2] = np.rint(62 + (pixels[..., 2].astype(float)-82)*.30)
    else:
        # Smooth across the edges of each tile, never across animation frames.
        slope = pixels[..., :2].reshape(-1, width, width, 2).astype(float)-128
        smooth = slope
        for axis in (1, 2):
            smooth = (np.roll(smooth,1,axis) + 2*smooth + np.roll(smooth,-1,axis)) / 4
        slope = np.rint(.52*smooth + .20*slope).reshape(height,width,2)
        pixels[..., :2] = 128 + slope
        pixels[..., 2] = np.rint(128 + np.sqrt(127**2 - (slope**2).sum(axis=-1)))
    output = BytesIO()
    Image.fromarray(pixels).save(output, format='PNG')
    return output.getvalue()
