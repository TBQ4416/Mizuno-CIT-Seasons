"""Run the two-slot drawer checks on a temporary copy of the small gallery."""
import json
import re
from drawerart import HINTS
from momenttest import D, recorded, test


def verify(lines, keys, extras):
    layout = re.search(r"const STREET=(\[.*?\]);", (D/"room.js").read_text("utf8"), re.S)
    assert keys == json.loads(layout[1]), keys
    assert len(extras) == 3 and set(extras) == set(HINTS)-set(keys), extras
    events = recorded(lines)
    expected = {
        "top": "上层 · 已存入 17 件", "bottom": "下层 · 已存入 23 件",
        "takeTop": "上层 · 已取回 17 件", "takeBottom": "下层 · 已取回 23 件",
        "busy": "上层已有 17 件", "empty": "下层是空的",
        **{key: "上层是空的" for key in extras},
    }
    for key, message in expected.items():
        actions = [v for m,v in events[key] if m=="setActionBar"]
        assert len(actions)==1 and message in actions[0], (key,actions)
    for label, sound in (("top","chestclosed"),("takeBottom","chestopen"),("empty","click")):
        assert ["playSound","random."+sound] in events[label], (label,events[label])
    assert not events["busy"].count(["playSound","random.chestclosed"])
    assert not events["protect"] and not events["next"], events
    return {key:len(events[key]) for key in expected}


if __name__=="__main__":
    test("drawer","drawertest.js",("drawer",),18,verify)
