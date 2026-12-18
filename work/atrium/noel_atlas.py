"""Portable Christmas atlas. All gallery metadata and assets are embedded at build time."""
import base64
import io
import json
import subprocess

import imageio_ffmpeg
from pathlib import Path

from common import OUT, RELEASE, read, js, save
from noel_score import DIR, SCORE, playlist

# Orthographic bounds in world blocks. North is up. Unit grid lines project
# to pixels at multiples of six, with each block centre three pixels inside.
BOUNDS = (-201, -199, 408, 374)
CENTRES = [(0, 0), (-96, -96), (0, -96), (96, -96), (96, 0),
           (96, 96), (0, 96), (-96, 96), (-96, 0)]


# Start at the pickup, the port refrain, or the first full round of the canon.
PREVIEW_START = dict(bloom=1.45, moss=1.8, tide=28.45, crumb=.75, amber=.75,
                     orbit=.65, linen=1.95, wool=6.9, azure=1.3, draft=23.95)


def preview(slug):
    """An embedded 20-second excerpt. Keep the world audio untouched."""
    track = SCORE/'sounds/music/seasons'/f'{slug}.ogg'
    clip = subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), '-loglevel', 'error', '-ss', str(PREVIEW_START[slug]),
        '-i', str(track), '-t', '20', '-map_metadata', '-1',
        '-af', 'afade=t=in:st=0:d=0.35,afade=t=out:st=18:d=2',
        '-codec:a', 'libmp3lame', '-b:a', '96k', '-f', 'mp3', 'pipe:1'
    ], stdout=subprocess.PIPE, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    assert 238000 <= len(clip.stdout) <= 244000, (slug, len(clip.stdout))
    return base64.b64encode(clip.stdout).decode('ascii')


def townfolk():
    from noel_cast import CAST, portrait, preview as cast_sheet
    from noel_spots import PEOPLE, WALK, ANIMALS
    from PIL import Image
    portraits = []
    assert len(CAST) == 58
    for i, entry in enumerate(CAST):
        data = io.BytesIO()
        portrait(i, scale=5).save(data, "PNG", optimize=True)
        portraits.append([entry[0], base64.b64encode(data.getvalue()).decode('ascii')])
    sheet = DIR/'Winter_Cast.png'
    cast_sheet(sheet)
    with Image.open(sheet) as grid:
        grid.save(OUT/'Christmas_cast.jpg', quality=93, subsampling=0)
    species = dict(fox="狐狸",cat="猫咪",wolf="小狗",rabbit="兔子")
    pets = [[] for _ in CENTRES]
    for x,y,z,_,kind in ANIMALS:
        i = min(range(len(CENTRES)), key=lambda i: (CENTRES[i][0]-x)**2+(CENTRES[i][1]-z)**2)
        pets[i].append([species[kind],x,y,z])
    return dict(portraits=portraits, people=[p[:3] for p in PEOPLE], walks=WALK, pets=pets)


def catalog():
    data = read(DIR/'handbook.json')
    nav = read(DIR/'nav.json')
    # Preserve the original catalogue thumbnails as item identifiers.
    raw = (RELEASE/'Mizuno_Catalog.html').read_text('utf8').split('={"items":', 1)[1]
    orig = json.JSONDecoder().raw_decode('{"items":'+raw)[0]['items']
    thumbs = {e['k']: e['img'] for e in orig}
    assert len(thumbs) == len(data['CATALOG']) == 1059
    left, top, width, height = BOUNDS
    rows = []
    for i, entry in enumerate(data['CATALOG'], 1):
        k, zh, en, category, _, zone, room, x, y, z = entry[:10]
        assert k == nav[i-1]['k'] and [x, y, z] == nav[i-1]['loc']
        assert left <= x < left+width and top <= z < top+height
        rows.append([i, zh, 'mzc:'+k, en, category, zone, data['ROOMS'][room], x, y, z,
                     entry[16], entry[17], thumbs[k], entry[15]])

    halls = data['HALLS']
    locations = {name: dest for h in halls for name, dest, _ in h[5]}
    assert data['TRACKS'] == playlist()
    places = []
    for i, (x, z) in enumerate(CENTRES):
        h = halls[i]
        places.append([h[0], x, z, i, h[2], h[4][1]])
    places.extend([
        ['圣诞水晶球', -158, 0, 8, '玻璃穹顶 · 雪村礼拜堂 · 水晶球观景台', locations['圣诞水晶球']],
        ['南门车站', 0, 150, 6, '南门钟楼 · 雪夜邮车 · 月光冰场', locations['南门钟楼']],
        ['雪幕剧场', 0, -158, 2, '银湾渔港以北 · 手动开幕', locations['雪幕剧场']],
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
    return dict(bounds=BOUNDS, townfolk=townfolk(), plots=plots, halls=[a[0] for a in halls[:9]], places=places,
                tracks=data['TRACKS'], categories=data['CATEGORIES'], items=rows, notes=data['NOTES'],
                previews=[preview(track[0]) for track in data['TRACKS']])


def document(data, jpeg):
    from canvasart import HINTS as paintings
    # Match the interactive paintings by ID, independently of the translated titles.
    animated = {'mzc:'+key: hint for key, hint in paintings.items()}
    cards = [r for r in data['items'] if r[2] in animated]
    assert {r[2]: r[10] for r in cards} == animated, 'Refresh the snow town handbook first'
    data = dict(data, paintings=[r[0] for r in cards])
    page = Path(__file__).with_suffix('.html').read_text('utf8')
    assert page.count('/*CATALOG*/null') == page.count('@@MAP@@') == page.count('@@SHOW@@') == 1
    return (page.replace('/*CATALOG*/null', js(data).replace('<', r'\u003c'))
            .replace('@@SHOW@@', base64.b64encode((DIR/'theatre.mp4').read_bytes()).decode('ascii'))
            .replace('@@MAP@@', base64.b64encode(jpeg).decode('ascii')))


def atlas():
    import noel_views as nv
    for_render = dict(aa=2, quality=1, daylight=.90, exp=.91, fog=0)
    data = catalog()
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
    save(OUT/'Mizuno_Christmas_Atlas.html', document(data, picture.getvalue()))


if __name__ == '__main__':
    atlas()
