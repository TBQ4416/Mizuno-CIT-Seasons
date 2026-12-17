"""Exercise the interactive shelves in a disposable copy of the packaged gallery."""
import io
import json
import re
import struct
import time
from collections import defaultdict
from baker import D, BP, OUT, Session, manifest, nbt, newdir, read, save, unzip


def trace_effects(scripts, modules):
    # GameTest has no client. Record successful API calls in this copy only,
    # forwarding the original receiver, arguments and return value unchanged.
    call = re.compile(r"(?<![\w$.])([\w$]+(?:\.[\w$]+)*)\.(playSound|spawnParticle|setActionBar|sendMessage|setDynamicProperty)\(")
    trace = """
import {system as momentClock} from "@minecraft/server";
function recordMoment(receiver, method, ...args) {
    const result=receiver[method](...args);
    if(method==="setActionBar")console.log("MOMENT_BAR "+JSON.stringify([momentClock.currentTick,args[0]]));
    console.log("MOMENT_EFFECT "+JSON.stringify([method,method==="setDynamicProperty"?args[0]+"="+args[1]:args[0]]));
    return result;
}
"""
    if (scripts / "feedback.js").is_file():
        modules = (*modules, "feedback")
    for name in modules:
        path = scripts / (name + ".js")
        body, count = call.subn(r'recordMoment(\1,"\2",', path.read_text("utf8"))
        assert count, f"No effect calls found in {path}"
        save(path, body + trace)

    # Keep automatic guide hints separate from decoration effects, including
    # when the test expects a cancelled animation to remain silent.
    guide = scripts.parents[1] / "guide/scripts/main.js"
    body = guide.read_text("utf8").replace("player.onScreenDisplay.setActionBar(", "recordHint(player,")
    save(guide, body + """
function recordHint(player, text) {
    player.onScreenDisplay.setActionBar(text);
    console.log("MOMENT_HINT "+JSON.stringify([system.currentTick,text]));
}
""")


def recorded(lines, marker="MOMENT_EFFECT "):
    events = defaultdict(list)
    label = None
    for line in lines:
        if "MOMENT_AT " in line:
            label = line.split("MOMENT_AT ", 1)[1]
        if label and marker in line:
            events[label].append(json.loads(line.split(marker, 1)[1]))
    return events


def check_priority(lines):
    # These drivers have a single visitor. Preserve log order for messages
    # in the same tick: a hint before the feedback is fine, one after is not.
    last = None
    for line in lines:
        if "MOMENT_BAR " in line:
            last = json.loads(line.split("MOMENT_BAR ", 1)[1])
        elif last and "MOMENT_HINT " in line:
            hint = json.loads(line.split("MOMENT_HINT ", 1)[1])
            assert hint[0] - last[0] >= 80, (last, hint)
    assert last, "No interaction messages were captured"


def check_effects(lines, keys, extras):
    events = recorded(lines)
    for i, key in enumerate(keys+extras):
        methods = {kind for kind, _ in events[key]}
        assert "playSound" in methods, (key, events[key])
        if i < 10 or key in extras:
            assert "spawnParticle" in methods, (key, events[key])
    for key in ("milk_bucket_3", "milk_bucket_5"):
        assert events[key].count(["spawnParticle", "minecraft:heart_particle"]) == 1, key
    piano = events["book_and_quill_4"]
    assert piano.count(["playSound", "note.harp"]) == 3, piano
    assert any("轮到你了" in msg for method, msg in piano if method == "setActionBar"), piano
    assert any("已退出回声琴" in msg for method, msg in piano if method == "setActionBar"), piano
    spells = {"cauldron_0a": "极光", "potion_0": "月潮", "splash_potion_0": "烟花", "lingering_potion_0": "萤火虫"}
    for i, name in enumerate(["月潮", "烟花", "双星", "萤火虫", "水莲", "金麦穗", "极光"], 1):
        spells["spell"+str(i)] = name
    for key, name in spells.items():
        sequence = events[key]
        assert any(name in msg for method, msg in sequence if method == "setActionBar"), (key, sequence[:3])
        assert ["spawnParticle", "mzc:alchemy_star"] in sequence
        assert sequence.count(["playSound", "note.chime"]) == 5, key
    assert events["enchanted_book_1"].count(["spawnParticle", "mzc:alchemy_star"]) == 26
    assert not events["quiet"], events["quiet"][:3]
    return {key: len(events[key]) for key in keys+extras}


def test(name="moments", script="momenttest.js", modules=("teatime", "alchemy", "workshop"),
         expected=19, verify=check_effects):
    version = ".".join(map(str, read(BP/"manifest.json")["header"]["version"]))
    w = newdir(name)
    unzip(OUT/f"Mizuno_Gallery_{version}.mcworld", w)
    (w/"db").mkdir(exist_ok=True)
    level = nbt(w/"level.dat")
    assert int(level["RandomSeed"]) == 23072016 and not any(level.get("experiments", {}).values())
    level["experiments"] = nbt(D.parent/"bed121/lab.dat")["experiments"]
    raw = io.BytesIO()
    level.write(raw, byteorder="little")
    save(w/"level.dat", struct.pack("<II", 10, len(raw.getvalue())) + raw.getvalue())
    trace_effects(w/"behavior_packs/mzc/scripts", modules)
    temp = w/"behavior_packs/test"
    m = manifest("Interactive shelves test", "temporary/"+name)
    m["dependencies"].append({"module_name": "@minecraft/server-gametest", "version": "1.0.0-beta"})
    save(temp/"manifest.json", m)
    save(temp/"scripts/main.js", (D/script).read_bytes())
    stack = read(w/"world_behavior_packs.json")
    stack.append(dict(pack_id=m["header"]["uuid"], version=m["header"]["version"]))
    save(w/"world_behavior_packs.json", stack)

    def run(s):
        s.command("tickingarea add -15 -60 -28 15 -54 10 "+name+" true")
        time.sleep(2)
        s.command("scriptevent seasons:"+name+" start")
        line = s.until("SEASONS SUCCESS ", 120)
        result = json.loads(line.split("SEASONS SUCCESS ", 1)[1])
        assert len(set(result["keys"])) == 15
        assert len(set(result["keys"]+result["extras"])) == expected
        check_priority(s.lines)
        result["effectCalls"] = verify(s.lines, result["keys"], result["extras"])
        save(s.records/"result.json", result)
        s.command("tickingarea remove_all")
        time.sleep(.5)

    issues = Session(w, name).run(run)
    assert not issues, issues[:3]


if __name__ == "__main__":
    test()
