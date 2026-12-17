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
BOUNDS = (-188, -138, 336, 308)
CENTRES = [(0, 0), (-96, -96), (0, -96), (96, -96), (96, 0),
           (96, 96), (0, 96), (-96, 96), (-96, 0)]


def preview(slug):
    """An embedded 20-second excerpt. Keep the world audio untouched."""
    track = SCORE/'sounds/music/seasons'/f'{slug}.ogg'
    clip = subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), '-loglevel', 'error', '-ss', '12',
        '-i', str(track), '-t', '20', '-map_metadata', '-1',
        '-af', 'afade=t=in:st=0:d=0.35,afade=t=out:st=18:d=2',
        '-codec:a', 'libmp3lame', '-b:a', '96k', '-f', 'mp3', 'pipe:1'
    ], stdout=subprocess.PIPE, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    assert 238000 <= len(clip.stdout) <= 244000, (slug, len(clip.stdout))
    return base64.b64encode(clip.stdout).decode('ascii')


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
    ])
    return dict(bounds=BOUNDS, halls=[a[0] for a in halls[:9]], places=places,
                tracks=data['TRACKS'], categories=data['CATEGORIES'], items=rows, notes=data['NOTES'],
                previews=[preview(track[0]) for track in data['TRACKS']])


def document(data, jpeg):
    page = Path(__file__).with_suffix('.html').read_text('utf8')
    assert page.count('/*CATALOG*/null') == page.count('@@MAP@@') == 1
    return (page.replace('/*CATALOG*/null', js(data).replace('<', r'\u003c'))
            .replace('@@MAP@@', base64.b64encode(jpeg).decode('ascii')))


def atlas():
    import noel_views as nv
    data = catalog()
    background = nv.frame((-20, 74, 16), (-20, 0, 15.999), width=2016, height=1848,
                          ortho=308, aa=2, quality=1, daylight=.90, exp=.91, fog=0)
    picture = io.BytesIO()
    background.save(picture, 'JPEG', quality=90)
    save(OUT/'Mizuno_Christmas_Atlas.html', document(data, picture.getvalue()))


if __name__ == '__main__':
    atlas()
