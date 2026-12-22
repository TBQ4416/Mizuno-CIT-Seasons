"""Vibrant Visuals profiles bound to the town's ice plains client biome."""
from soft_vv import LIGHT, WATER, lighting
import noel_water

BIOME = 'biomes/ice_plains.client_biome.json'
GRADE = 'color_grading/mzc_town.json'
SKY = 'atmospherics/mzc_town.json'
LIGHTING = 'lighting/mzc_town.json'
FOG = 'fogs/mzc_town.json'
OLD_GRADE = 'color_grading/cold_color_grading.json'


def _profile(version, kind, name, **body):
    return {'format_version': version, 'minecraft:'+kind+'_settings': {
        'description': {'identifier': 'mzc:town_'+name}, **body}}


def biome():
    # Keep the vanilla sounds and classic water colour. The climate
    # lives in the behavior pack and is independent of these visual bindings.
    components = {
        'minecraft:fog_appearance': {'fog_identifier': 'mzc:town_mist'},
        'minecraft:water_appearance': {'surface_color': '#14559b'},
        'minecraft:ambient_sounds': {
            'underwater_addition': {'asset':'ambient.underwater.additions', 'chance':.01},
            'underwater_loop': 'ambient.underwater.loop',
        },
    }
    for kind, target in [('lighting','mzc:town_light'), ('atmosphere','mzc:town_sky'),
                         ('color_grading','mzc:town_grade'), ('water',noel_water.WATER_ID)]:
        key = kind+'_identifier'
        components['minecraft:'+key] = {key:target}
    return {'format_version':'1.21.120', 'minecraft:client_biome': {
        'description':{'identifier':'minecraft:ice_plains'}, 'components':components}}


def grade():
    # A little cool fill in dark wood, parchment midtones, cream highlights.
    # Generic keeps the hue of very bright emissive texels.
    return _profile('1.21.90', 'color_grading', 'grade', color_grading={
        'temperature': {'enabled':True, 'temperature':7100, 'type':'color_temperature'},
        'midtones': {'contrast':[1.11]*3, 'gain':[1.016,1.0,.978], 'gamma':[2.2]*3,
                     'offset':[0.0]*3, 'saturation':[1.035]*3},
        'shadows': {'enabled':True, 'shadowsMax':.36, 'gain':[.989,1.015,1.048],
                    'saturation':[.96]*3},
        'highlights': {'enabled':True, 'highlightsMin':2.2, 'gain':[1.012,.993,.956],
                       'saturation':[1.01]*3},
    }, tone_mapping={'operator':'generic'})


def _day(noon, evening, night, morning):
    # VV time starts and ends at noon. Interpolate through the two blue hours.
    return {'0.0':noon, '0.135':noon, '0.245':evening, '0.355':night, '0.5':night,
            '0.645':night, '0.755':morning, '0.865':noon, '1.0':noon}


def sky():
    return _profile('1.21.40', 'atmosphere', 'sky',
        horizon_blend_stops={'min':0.0, 'max':.25, 'start':_day(.76,.49,.29,.51),
                             'mie_start':_day(.50,.94,.96,.91)},
        rayleigh_strength=_day(8.6,5.3,4.6,5.9),
        sun_mie_strength=_day(.015,.72,0.0,.61),
        moon_mie_strength={'0.0':0.0,'0.24':0.0,'0.32':.075,'0.5':.12,
                           '0.68':.075,'0.76':0.0,'1.0':0.0},
        sun_glare_shape=_day(.01,.058,0.0,.045),
        sky_zenith_color=_day('#7E9FB5','#827E9D','#242D46','#8999AF'),
        sky_horizon_color={
            '0.0':'#D7DCD4','0.16':'#DCD9C9','0.224':'#FFC896','0.255':'#F5AE87',
            '0.304':'#A18292','0.37':'#57617F','0.50':'#465B75','0.63':'#5B6881',
            '0.699':'#B595AC','0.753':'#F5C2AB','0.82':'#E5D9C4','1.0':'#D7DCD4',
        })


def daylight():
    # Use the scale of the shipped 26.70 lighting, not physical outdoor lux.
    sun = {'illuminance': {'0.0':94.0,'0.055':94.0,'0.22':26.0,'0.28':1.0,
                           '0.292':0.0,'0.708':0.0,'0.72':1.0,'0.78':28.0,
                           '0.945':94.0,'1.0':94.0},
           'color': _day('#FFF1DC','#FFAF68','#ED8C71','#FFC092')}
    moon = {'illuminance': {'0.0':0.0,'0.205':0.0,'0.257':.31,'0.36':.45,
                            '0.5':.48,'0.64':.45,'0.743':.31,'0.795':0.0,'1.0':0.0},
            'color': _day('#D9E0EC','#E2D9E3','#B1CDF5','#D1DFEE')}
    return _profile('1.26.0', 'lighting', 'light',
        directional_lights={'orbital':{'sun':sun, 'moon':moon, 'orbital_offset_degrees':0.0},
                            'flash':{'illuminance':10.0, 'color':'#E45DFF'}},
        ambient={'color':_day('#FFF8EC','#FFE7D2','#CDD9F1','#F5E5DF'),
                 'illuminance':_day(.024,.022,.026,.022)},
        sky={'intensity':_day(.82,.83,.88,.87)}, emissive={'desaturation':.035})


def mist():
    # Retain ice plains' underwater transition. Air has no distance cutoff.
    # Rooms near Y=64 share outdoor air. Keep clear air thin at that height
    # and let the separate precipitation profile carry the snow haze.
    water = {'fog_start':0.0, 'fog_end':60.0, 'fog_color':'#14559b', 'render_distance_type':'fixed'}
    water['transition_fog'] = {'init_fog':{**water, 'fog_end':.01}, 'min_percent':.25,
                               'mid_seconds':5, 'mid_percent':.60, 'max_seconds':30}
    # Bedrock selects weather density during precipitation. This is
    # distinct from powder_snow, which applies inside a block.
    weather = {'fog_start':.29, 'fog_end':.82, 'fog_color':'#A3B4C4', 'render_distance_type':'render'}
    return _profile('1.21.90','fog','mist',distance={'water':water, 'weather':weather}, volumetric={
        'density':{
            'air':{'max_density':.010, 'max_density_height':60.0, 'zero_density_height':128.0},
            'weather':{'max_density':.103, 'max_density_height':66.0, 'zero_density_height':124.0},
        },
        'media_coefficients':{'air':{'scattering':[.031,.035,.040], 'absorption':[.001]*3}},
        'henyey_greenstein_g':{'air':{'henyey_greenstein_g':.63}},
    })


def profiles():
    local = lighting()
    # Retain existing light types and the number of point lights.
    for name, color in [('lantern','#FFCF8C'), ('torch','#FFD29A'), ('candle','#FFD6A0')]:
        local['minecraft:local_light_settings']['minecraft:'+name]['light_color'] = color
    return {BIOME:biome(), GRADE:grade(), SKY:sky(), LIGHTING:daylight(), FOG:mist(),
            LIGHT:local, WATER:noel_water.settings()}
