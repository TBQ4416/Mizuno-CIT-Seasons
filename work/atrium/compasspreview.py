"""Offline samples of the travelling workshop, using recorded particle calls."""
import json
import subprocess

import numpy as np
from PIL import Image
from common import D, RP, ROOT, read
from creekpreview import SIZE, frame, unit


def tile(log, key, tick, tilt, height, zoom):
    base = key if key.startswith(('cartography', 'painting')) else 'book_13'
    scene = frame('pocket', base, tilt, height, 0, zoom=zoom).copy()
    eye = unit([.38, tilt, 1])
    right = unit(np.cross([0, 1, 0], eye))
    up = np.cross(eye, right)
    scale = SIZE*zoom/2
    for ev in log[key]:
        part = ev['id'][4:]
        if part == 'route_splash':
            continue  # Skip randomized spray in the still.
        age = (tick-ev['t'])/20
        effect = read(RP/f'particles/{part}.json')['particle_effect']
        c = effect['components']
        life = c['minecraft:particle_lifetime_expression']['max_lifetime']
        if not 0 <= age < life:
            continue
        v = ev.get('vars', {})
        a = ev['at']
        delta = np.array([a['x']-.5, a['y']-height, a['z']-.5])
        delta[1] += age*c['minecraft:particle_initial_speed'][1]+.5*age**2*c['minecraft:particle_motion_dynamic']['linear_acceleration'][1]
        b = c['minecraft:particle_appearance_billboard']
        uv = b['uv']
        u, w = (v['u'], v['v']) if part == 'route_chart' else uv['uv']
        du, dw = uv['uv_size']
        with Image.open(RP/(effect['description']['basic_render_parameters']['texture']+'.png')) as tex:
            sprite = tex.convert('RGBA').crop((u, w, u+du, w+dw))
        if part == 'route_bead':
            sprite = Image.fromarray((np.asarray(sprite)*[v['red'], v['green'], v['blue'], 1]).astype('uint8'))
        sx, sy = [v['radius']]*2 if part == 'route_bead' else b['size']
        sprite = sprite.resize((round(sx*2*scale), round(sy*2*scale)), Image.Resampling.NEAREST)
        if part == 'route_fish':
            sprite = sprite.rotate(-70+175*age, expand=True)
        if 'minecraft:particle_appearance_tinting' in c:
            sprite.putalpha(sprite.getchannel('A').point(lambda a: a*min(1, 5*(life-age))))
        scene.paste(sprite, (round((SIZE-sprite.width)/2+delta@right*scale),
                             round((SIZE-sprite.height)/2-delta@up*scale)), sprite)
    return scene


if __name__ == '__main__':
    log = json.loads(subprocess.check_output(['node', '--experimental-vm-modules', str(D/'wayfindercheck.mjs'), '--preview']))
    shots = [('cartography_table_0', 14, 1.8, .20, 1.39),
             ('cartography_table_0a', 14, 1.8, .20, 1.39),
             ('painting_decor_16a', 8, .57, .45, 1.4),
             ('北斗七星', 16, .31, .94, .965)]
    row = Image.new('RGB', (4*(SIZE+3)-3, SIZE), '#b0987b')
    for i, shot in enumerate(shots):
        row.paste(tile(log, *shot), (i*(SIZE+3), 0))
    row.save(ROOT/'docs/compass-preview.png')
