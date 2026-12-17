"""Build the independent snow town score with its own sound events and UUID."""
from baker import D, WORK, uid, read, save, shutil
from noel_musicbook import BOOK

DIR = WORK / 'noel'
SCORE = DIR / 'score'
TITLE = '水野圣诞馆 · 星灯雪镇'
WORLD_ENGINE = [1, 26, 70]
SCORE_VERSION = [1, 0, 1]
INTRO = ('bloom', '第一盏星灯', 6, 71, 62, 'snow', 'celesta felt clarinet cello harp',
         '雪橇铃轻响，钢片琴和单簧管在树下应答。')
SHEET = ('14625151 46253125 61452541 14625151',
         '3-..53 6-5-4- 3---13 2--46- 5-2-7- 8---.5 4-3-2- 1---..',
         '6-8-9- A---.8 9-6-4- 5--2.. 3-5-7- 8---56 4-6-9- 7-5-..')


def playlist():
    return [[INTRO[0], INTRO[1], INTRO[-1]], *[[s.slug, s.title, s.description] for s in BOOK]]


def score_manifest():
    # Do not inherit the archived hall's graphics settings or pack revision.
    manifest = read(D/'score/manifest.json')
    for block, key in [(manifest['header'], 'noel/score'), (manifest['modules'][0], 'noel/score/module')]:
        block.update(uuid=uid(key), version=SCORE_VERSION)
    manifest['header'].update(name='星灯雪镇 · 冬夜配乐', description=TITLE,
                              min_engine_version=WORLD_ENGINE)
    manifest['capabilities'] = ['pbr']
    return manifest


def score():
    import music
    from noel_music import render
    assert all(len(bar) == 6 for line in SHEET[1:] for bar in line.split())
    # The six piano octaves and hidden recital survive verbatim. No public
    # music file from the original hall is copied into the holiday edition.
    shutil.copytree(D/'score', SCORE, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns(*(slug+'.ogg' for slug, _, _ in playlist())))
    save(SCORE/'manifest.json', score_manifest())
    track = SCORE/'sounds/music/seasons'
    # The opening was scored separately. Restore the shared renderer immediately.
    saved = music.TRACK, music.AUDIO, music.BOOK, music.SHEETS
    try:
        music.TRACK, music.AUDIO = track, DIR
        music.BOOK, music.SHEETS = [INTRO], [SHEET]
        music.build(0, album=TITLE)
    finally:
        music.TRACK, music.AUDIO, music.BOOK, music.SHEETS = saved
    for i, song in enumerate(BOOK, 1):
        render(song, i, track, DIR, TITLE)


if __name__ == '__main__':
    score()
