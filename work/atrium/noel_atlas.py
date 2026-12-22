"""Portable Christmas atlas. All gallery metadata and assets are embedded at build time."""
import argparse
import base64
import io
import json
import subprocess
from pathlib import Path

import imageio_ffmpeg

from common import OUT, RP, bp, read, js, save
from noel_migrate import TARGETS
from noel_score import DIR, SCORE, playlist

BASE_ATLAS = OUT/'Mizuno_Christmas_Atlas.html'
FILE = OUT/'Mizuno_Christmas_Atlas_1.2.1.html'
# Orthographic bounds in world blocks. North is up. Unit grid lines project
# to pixels at multiples of six, with each block centre three pixels inside.
BOUNDS = (-201, -199, 408, 374)
CENTRES = [(0, 0), (-96, -96), (0, -96), (96, -96), (96, 0),
           (96, 96), (0, 96), (-96, 96), (-96, 0)]


# Start at the pickup, the port refrain, or the first full round of the canon.
PREVIEW_START = dict(bloom=1.45, moss=1.8, tide=28.45, crumb=.75, amber=.75,
                     orbit=0, linen=1.95, wool=6.9, azure=1.3, draft=23.95)


def preview(slug, title):
    """An embedded 20-second excerpt. Keep the world audio untouched."""
    import soundfile as sf
    track = SCORE/'sounds/music/seasons'/f'{slug}.ogg'
    with sf.SoundFile(track) as source:
        assert source.title == title, f'Rebuild {slug}.ogg before exporting the atlas'
    clip = subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), '-loglevel', 'error', '-ss', str(PREVIEW_START[slug]),
        '-i', str(track), '-t', '20', '-map_metadata', '-1',
        '-af', 'afade=t=in:st=0:d=0.35,afade=t=out:st=18:d=2',
        '-codec:a', 'libmp3lame', '-b:a', '96k', '-f', 'mp3', 'pipe:1'
    ], stdout=subprocess.PIPE, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    assert 238000 <= len(clip.stdout) <= 244000, (slug, len(clip.stdout))
    return base64.b64encode(clip.stdout).decode('ascii')


def townfolk(original=None):
    from noel_cast import CAST, portrait
    # Preserve the 58 archival portraits and their variant numbers. Six
    # dancing couples occupy 58..69; each pair shares a colour and a wing.
    portraits = list(original['portraits']) if original else []
    assert len(CAST) == 70 and (not original or len(portraits) == 58)
    assert all(name == CAST[i][0] for i, (name, _) in enumerate(portraits))
    for i in range(len(portraits), len(CAST)):
        data = io.BytesIO()
        portrait(i, scale=5).save(data, "PNG", optimize=True)
        portraits.append([CAST[i][0], base64.b64encode(data.getvalue()).decode('ascii')])
    assert len({img for _, img in portraits}) == len(CAST)
    if original:
        return dict(original, portraits=portraits)
    from noel_spots import PEOPLE, WALK, ANIMALS
    species = dict(fox="狐狸",cat="猫咪",wolf="小狗",rabbit="兔子")
    pets = [[] for _ in CENTRES]
    for x,y,z,_,kind in ANIMALS:
        i = min(range(len(CENTRES)), key=lambda i: (CENTRES[i][0]-x)**2+(CENTRES[i][1]-z)**2)
        pets[i].append([species[kind],x,y,z])
    return dict(portraits=portraits, people=[p[:3] for p in PEOPLE], walks=WALK, pets=pets)


def material_icon(key, terrain):
    """Project Life's actual inventory textures onto the block or wall model."""
    visual = bp(key)['components']['minecraft:item_visual']
    materials = visual['material_instances']

    def texture(face):
        path = terrain[materials.get(face, materials['*'])['texture']]['textures']
        if isinstance(path, list):
            path, = path
        return base64.b64encode((RP/(path+'.png')).read_bytes()).decode('ascii')

    side, top = texture('*'), texture('pane_up')
    if key.endswith('_wall'):
        model = read(RP/'models/blocks/mzc/je_masonry_wall_inventory.geo.json')['minecraft:geometry'][0]
        assert visual['geometry'] == model['description']['identifier']
        cubes = sorted(model['bones'][0]['cubes'], key=lambda c: c['origin'][2])
    else:
        cubes = [dict(origin=[-8, 0, -8], size=[16, 15 if key == 'ctm_grass_path' else 16, 16])]

    # The two ground axes project to (3.5, 2.25) and (-5, 1.625).
    # Clip each face at its own UVs so wall pillars and arms keep the brick scale.
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="180" height="180" viewBox="0 0 180 180">']
    for cube in cubes:
        x, y, z = cube['origin']
        w, h, depth = cube['size']
        px = 102 + 3.5*(x+8) - 5*(z+8)
        py = 15 + 2.25*(x+8) + 1.625*(z+8) + 5.5*(16-y-h)
        for face, art, matrix, u, v, shade in [
            ('south', side, (3.5, 2.25, 0, 5.5, px-5*depth, py+1.625*depth), w, h, .28),
            ('east', side, (5, -1.625, 0, 5.5, px-5*depth+3.5*w, py+1.625*depth+2.25*w), depth, h, .12),
            ('up', top, (3.5, 2.25, -5, 1.625, px, py), w, depth, 0),
        ]:
            uv = cube.get('uv', {}).get(face)
            a, b = uv['uv'] if uv else (0, 0)
            if uv and face == 'up':
                a, b = a-u, b-v
            transform = ' '.join(map(str, matrix))
            parts.append(f'<g transform="matrix({transform})"><svg width="{u}" height="{v}" overflow="hidden">'
                         f'<image x="{-a}" y="{-b}" width="16" height="16" image-rendering="pixelated" '
                         f'href="data:image/png;base64,{art}"/><rect width="{u}" height="{v}" opacity="{shade}"/>'
                         '</svg></g>')
    parts.append('</svg>')
    return 'data:image/svg+xml;base64,' + base64.b64encode(''.join(parts).encode()).decode('ascii')


def catalog(original, redraw=False):
    data = read(DIR/'handbook.json')
    nav = read(DIR/'nav.json')
    assert list(BOUNDS) == original['bounds']
    assert len(original['items']) == 1059 and len(nav) == len(data['CATALOG']) == 1065
    terrain = read(RP/'textures/terrain_texture.json')['texture_data']
    left, top, width, height = BOUNDS
    rows = []
    for i, (entry, slot) in enumerate(zip(data['CATALOG'], nav, strict=True), 1):
        k, zh, en, category, _, zone, room, x, y, z = entry[:10]
        old = 'mzc:'+slot['k']
        current = k if ':' in k else 'mzc:'+k
        assert slot['i'] == i and current == TARGETS.get(old, old)
        assert [x, y, z] == slot['loc'] and zone == slot['zone'] and data['ROOMS'][room] == slot['room']
        assert left <= x < left+width and top <= z < top+height
        if i <= len(original['items']):
            prior = original['items'][i-1]
            assert (prior[0], prior[2], prior[7:10]) == (i, old, slot['loc'])
        if old != current and current.startswith('mzc:'):
            icon = material_icon(k, terrain)
        else:
            assert i <= len(original['items'])
            icon = 'data:image/png;base64,'+prior[12]
        # Save the source material separately from the former occupant of a slot.
        rows.append([i, zh, current, en, category, zone, data['ROOMS'][room], x, y, z,
                     entry[16], entry[17], icon, entry[15], data['SOURCES'].get(k, ''), old if old != current else ''])
    assert len({r[2] for r in rows if r[2].startswith('mzc:')}) == 1044
    assert sum(r[2].startswith('minecraft:') for r in rows) == 21
    assert {r[15]: r[2] for r in rows if r[15]} == TARGETS

    halls = data['HALLS']
    locations = {name: dest for h in halls for name, dest, _ in h[5]}
    assert data['TRACKS'] == playlist()
    # A new arrangement keeps the district's event ID. Only reuse excerpts
    # whose playlist entry still matches the archived one.
    previews = []
    for track, old, clip in zip(data['TRACKS'], original['tracks'], original['previews'], strict=True):
        slug, title, _ = track
        assert slug == old[0]
        previews.append(preview(slug, title) if redraw or track != old else clip)
    places = []
    for i, (x, z) in enumerate(CENTRES):
        h = halls[i]
        places.append([h[0], x, z, i, h[2], h[4][1]])
    places.extend([
        ['圣诞水晶球', -158, 0, 8, '玻璃穹顶 · 雪村礼拜堂 · 水晶球观景台', locations['圣诞水晶球']],
        ['南门车站', 0, 150, 6, '南门钟楼 · 雪夜邮车 · 月光冰场', locations['南门钟楼']],
        ['雪幕剧场', 0, -158, 2, '银湾渔港以北 · 圣诞舞会 · 手动开演', locations['雪幕剧场']],
    ])
    # The two eastern plots lie well outside the town plan. Each inset is a
    # north-up orthographic view, with its entrance read from the travel menu.
    plots = []
    for name, z, ground, depth, feature, gate in [
        ('东岭雪原', -160, '雪地', 96, '西侧木工棚，场边每隔 16 格设一盏定位灯', locations['东岭雪原']),
        ('筑梦庭院', 0, '草坪', 128, '南侧木亭有补给箱、试装墙和吊梁', halls[9][4][1]),
    ]:
        # Centre each inset at (384, z). Keep the landing marker south of the plot.
        assert gate[0] == 384.5 and gate[1] == 64 and z+depth/2 <= gate[2] < z+80
        plots.append(dict(name=name, z=z, ground=ground, depth=depth, feature=feature, gate=gate))
    if not redraw:
        for plot, old in zip(plots, original['plots'], strict=True):
            assert all(plot[k] == old[k] for k in ('name', 'gate', 'z', 'depth'))
            plot.update({k: old[k] for k in ('w', 'h', 'picture')})
    return dict(bounds=BOUNDS, townfolk=townfolk(None if redraw else original['townfolk']),
                plots=plots, halls=[a[0] for a in halls[:9]], places=places,
                tracks=data['TRACKS'], categories=data['CATEGORIES'], items=rows, notes=data['NOTES'],
                previews=previews)


def document(data, jpeg, movie):
    from canvasart import HINTS as paintings
    # Match the interactive paintings by ID, independently of the translated titles.
    animated = {'mzc:'+key: hint for key, hint in paintings.items()}
    cards = [r for r in data['items'] if r[2] in animated]
    assert {r[2]: r[10] for r in cards} == animated, 'Refresh the snow town handbook first'
    data = dict(data, paintings=[r[0] for r in cards])
    page = Path(__file__).with_suffix('.html').read_text('utf8')
    assert page.count('/*CATALOG*/null') == page.count('@@MAP@@') == page.count('@@SHOW@@') == 1
    return (page.replace('/*CATALOG*/null', js(data).replace('<', r'\u003c'))
            .replace('@@SHOW@@', movie).replace('@@MAP@@', jpeg))


def render(data):
    import noel_views as nv
    for_render = dict(aa=2, quality=1, daylight=.90, exp=.91, fog=0)
    left, north, width, height = BOUNDS
    cx, cz = left+width/2, north+height/2
    background = nv.frame((cx, 74, cz), (cx, 0, cz-.001), width=width*6, height=height*6,
                          ortho=height, **for_render)
    for plot in data['plots']:
        # Crop the snow view vertically to keep the neighbouring plot and
        # unbuilt terrain outside the frame. Use its exact extent for pins.
        height = plot['depth'] + 30
        width = round(height * 12/11)
        if width < 164:
            width = 164
        plot.update(w=width, h=height)
        z = plot['z']
        plan = nv.frame((384, 74, z), (384, 0, z-.001), width=width*6, height=height*6,
                        ortho=height, **for_render)
        jpeg = io.BytesIO()
        plan.save(jpeg, 'JPEG', quality=87)
        plot['picture'] = base64.b64encode(jpeg.getvalue()).decode('ascii')
    picture = io.BytesIO()
    background.save(picture, 'JPEG', quality=90)
    return base64.b64encode(picture.getvalue()).decode('ascii')


def atlas(redraw=False):
    """Refresh the guide without rebuilding the town, its music or the theatre."""
    show = DIR/'theatre.mp4'
    reader = imageio_ffmpeg.read_frames(str(show))
    try:
        meta = next(reader)
    finally:
        reader.close()
    # 144 s of music (including the bow at 137.6 s), then a 4 s curtain close.
    if abs(meta['duration']-148) > .05 or not meta['audio_codec']:
        raise ValueError('Rebuild the 2:28 ballroom highlights with noel_preview.py first')
    raw = BASE_ATLAS.read_text('utf8')
    original = json.JSONDecoder().raw_decode(raw, raw.index('const data=')+len('const data='))[0]
    data = catalog(original, redraw)

    def media(tag):
        start = raw.index(tag)+len(tag)
        return raw[start:raw.index('"', start)]

    background = render(data) if redraw else media('id="ground" src="data:image/jpeg;base64,')
    # The archival show had a separate curtain lead-in and only four dancers.
    # Always take the new first-beat preview from noel_preview.py.
    movie = base64.b64encode(show.read_bytes()).decode('ascii')
    save(FILE, document(data, background, movie))
    print(FILE, len(data['items']), 'exhibits')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--redraw', action='store_true', help='Re-render media from the local scene and score')
    atlas(parser.parse_args().redraw)
