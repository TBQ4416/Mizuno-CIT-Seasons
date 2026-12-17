"""Exercise each of the 37 new decorations in a disposable gallery copy."""
from momenttest import test, recorded
from gardenart import FLOWERS, HINTS as garden
from pondart import HINTS as pond
from postart import COUNTS as desk


def check_creek(lines, keys, extras):
    events = recorded(lines)
    assert set(keys+extras) == garden.keys() | pond.keys() | desk.keys()
    for key in keys+extras:
        assert any(method == "playSound" for method, _ in events[key]), (key, events[key])
        if key in FLOWERS:
            assert ["spawnParticle", "mzc:garden_petal"] in events[key], key
            assert events[key].count(["spawnParticle", "mzc:garden_wing"]) == 4, key
        if key.startswith("bucket_of_"):
            assert events[key].count(["spawnParticle", "mzc:pond_splash"]) == 2, key
            assert ["playSound", "mob.fishing_bobber.splash"] in events[key], key
    assert ["spawnParticle", "mzc:garden_rain"] in events["water_bucket_3"]
    assert ["playSound", "note.bell"] in events["fishing_rod_1"]
    assert events["book_and_quill_1"].count(["spawnParticle", "mzc:post_letter"]) == 1
    letters = events["book_and_quill_2"]
    assert len({v for k,v in letters if k == "sendMessage" and "来信" in v}) == 4
    verses = events["book_1"]
    assert len({v for k,v in verses if k == "setActionBar"}) == 4
    hints = recorded(lines, "MOMENT_HINT ")
    poems = recorded(lines, "MOMENT_BAR ")["book_1"]
    assert len(poems) == 4 and all(season in text for season, (_, text) in zip("春夏秋冬", poems)), poems
    for phase in ("beforeBook", "backToBook"):
        assert any("mzc:book_1 " in text for _, text in hints[phase]), (phase, hints[phase])
    assert hints["backToBook"][0][0] - poems[-1][0] > 100
    # check_priority covers same-tick ordering. The book stays quiet even
    # after the 80-tick grace period, as long as the player keeps looking.
    assert not any(t > poems[0][0] for t, _ in hints["book_1"]), (poems, hints["book_1"])
    scroll = events["book_10"]
    assert scroll.count(["spawnParticle", "mzc:post_spark"]) == 48
    assert sum(v in {"note.harp", "note.flute"} for k,v in scroll if k == "playSound") == 16
    assert not any(k == "setDynamicProperty" for actions in events.values() for k,_ in actions)
    assert not events["quiet"], events["quiet"][:3]
    return {key: len(events[key]) for key in keys+extras}


if __name__ == "__main__":
    test("creek", "creektest.js", ("garden","pond","post"), 37, check_creek)
