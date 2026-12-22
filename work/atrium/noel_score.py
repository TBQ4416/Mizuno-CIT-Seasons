"""Build the independent snow town score with its own sound events and UUID."""
from baker import D, WORK, uid, read, save, shutil
from noel_musicbook import BOOK

DIR = WORK / 'noel'
SCORE = DIR / 'score'
TITLE = '水野圣诞馆 · 星灯雪镇'
WORLD_ENGINE = [1, 26, 70]
SCORE_VERSION = [1, 2, 0]


def playlist():
    return [[s.slug, s.title, s.description] for s in BOOK]


def score_manifest():
    # Do not inherit the archived hall's graphics settings or pack revision.
    manifest = read(D/'score/manifest.json')
    for block, key in [(manifest['header'], 'noel/score'), (manifest['modules'][0], 'noel/score/module')]:
        block.update(uuid=uid(key), version=SCORE_VERSION)
    manifest['header'].update(name='星灯雪镇 · 冬夜配乐与导览图', description=TITLE,
                              min_engine_version=WORLD_ENGINE)
    manifest['capabilities'] = ['pbr']
    return manifest


def score():
    from noel_music import render
    # Keep the six piano notes and the hidden listening room intact.
    shutil.copytree(D/'score', SCORE, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns(*(s.slug+'.ogg' for s in BOOK)))
    save(SCORE/'manifest.json', score_manifest())
    for i, song in enumerate(BOOK):
        render(song, i, SCORE/'sounds/music/seasons', DIR, TITLE)


if __name__ == '__main__':
    score()
