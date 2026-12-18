"""Verify all studio interactions in a disposable copy of the packaged room."""
import json
from momenttest import recorded, test
from chalkart import HINTS as chalk
from topiaryart import HINTS as topiary
from beatart import HINTS as beat
from storyart import HINTS as story


def verify(lines, keys, extras):
    events = recorded(lines)
    assert set(keys + extras) == set(chalk) | set(topiary) | set(beat) | set(story)
    for k in keys + extras:
        sound = [value for method, value in events[k] if method == "playSound"]
        text = [value for method, value in events[k] if method == "setActionBar"]
        assert sound and len(text) >= 2, (k, events[k])
        # Dynamic properties are private to the owning BP. Check writes in the trace.
        writes = [v for method, v in events[k] if method == "setDynamicProperty"]
        if k == "painting_0a":
            assert any(any(result in t for result in ("你赢了", "猫咪赢了", "平局")) for t in text), text
            assert "新一局" in text[-1], text
        elif k in beat:
            (score,) = [json.loads(v.split("=",1)[1]) for v in writes if v.startswith("mzc:beat_"+k+"=")]
            assert len(score)==3 and score[0][1]==0 and score[2][1]>score[1][1]>0, (k,score)
            assert len(sound) == 9 and sound[:3] == sound[3:6] == sound[6:], (k, sound)
            assert all(any(word in t for t in text) for word in ("录音", "已保存", "播完")), (k, text)
        elif k in story:
            step, stamp = [int(v.split("=",1)[1]) for v in writes if v.startswith("mzc:story_"+k+"=")]
            assert step in (1,2) and stamp in (4,8,16,32), (k,step,stamp)
            assert all(any(word in t for t in text) for word in ("点左", "新结局", "重读")), (k, text)
        elif k in topiary:
            assert sound.count("item.bone_meal.use") == 3 and "mob.sheep.shear" in sound, (k, sound)
    assert any("已恢复" in msg for method, msg in events["restore"] if method == "setActionBar")
    return {k: len(events[k]) for k in keys + extras}


if __name__ == "__main__":
    test("studio", "studiotest.js", ("chalk", "topiary", "beat", "story"), 26, verify)
