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
        if key.startswith("bucket_of_"):
            assert ["spawnParticle", "mzc:pond_splash"] in events[key], key
    assert ["spawnParticle", "mzc:garden_rain"] in events["water_bucket_3"]
    assert events["sunflower_0"].count(["spawnParticle", "mzc:garden_wing"]) == 4
    assert ["setDynamicProperty", "mzc:post_stamps=1"] in events["sunflower_0"]
    assert ["setDynamicProperty", "mzc:post_stamps=3"] in events["catch"], events["catch"]
    assert ["playSound", "note.bell"] in events["catch"]
    assert events["book_and_quill_1"].count(["spawnParticle", "mzc:post_letter"]) == 4
    replies = events["book_and_quill_2"]
    assert ["setDynamicProperty", "mzc:post_read=15"] in replies
    assert len({v for k,v in replies if k == "sendMessage" and "回信" in v}) == 4
    scroll = events["book_10"]
    assert scroll.count(["spawnParticle", "mzc:post_spark"]) == 48
    assert sum(v in {"note.harp", "note.flute"} for k,v in scroll if k == "playSound") == 16
    assert any(k == "sendMessage" and "面包房" in v and "观星台" in v for k,v in scroll)
    assert not events["quiet"], events["quiet"][:3]
    return {key: len(events[key]) for key in keys+extras}


if __name__ == "__main__":
    test("creek", "creektest.js", ("garden","pond","post"), 37, check_creek)
