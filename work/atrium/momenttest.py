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
function recordMoment(receiver, method, ...args) {
    const result=receiver[method](...args);
    console.log("MOMENT_EFFECT "+JSON.stringify([method,method==="setDynamicProperty"?args[0]+"="+args[1]:args[0]]));
    return result;
}
"""
    for name in modules:
        path = scripts / (name + ".js")
        body, count = call.subn(r'recordMoment(\1,"\2",', path.read_text("utf8"))
        assert count, f"No effect calls found in {path}"
        save(path, body + trace)


def recorded(lines):
    events = defaultdict(list)
    label = None
    for line in lines:
        if "MOMENT_AT " in line:
            label = line.split("MOMENT_AT ", 1)[1]
        if label and "MOMENT_EFFECT " in line:
            events[label].append(json.loads(line.split("MOMENT_EFFECT ", 1)[1]))
    return events


def check_effects(lines, keys, extras):
    events = recorded(lines)
    for i, key in enumerate(keys+extras):
        methods = {kind for kind, _ in events[key]}
        assert "playSound" in methods, (key, events[key])
        if i < 10 or key in extras:
            assert "spawnParticle" in methods, (key, events[key])
    assert ["spawnParticle", "minecraft:heart_particle"] in events["milk_bucket_3"], events["milk_bucket_3"]
    assert any("极光" in msg for method, msg in events["cauldron_0a"] if method == "setActionBar"), events["cauldron_0a"]
    for i, name in enumerate(["月潮", "烟花", "双星", "萤火虫", "水莲", "金麦穗"], 1):
        sequence = events["spell"+str(i)]
        assert any(name in msg for method, msg in sequence if method == "setActionBar"), (i, sequence[:3])
        assert ["spawnParticle", "mzc:alchemy_star"] in sequence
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
        result["effectCalls"] = verify(s.lines, result["keys"], result["extras"])
        save(s.records/"result.json", result)
        s.command("tickingarea remove_all")
        time.sleep(.5)

    issues = Session(w, name).run(run)
    assert not issues, issues[:3]


if __name__ == "__main__":
    test()
