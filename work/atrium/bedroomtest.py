"""Exercise the shipped warm gallery beds in a disposable server copy."""
import io
import json
import struct
import time
from baker import D, BP, OUT, Session, manifest, nbt, newdir, read, save, unzip


def test():
    version = ".".join(map(str, read(BP/"manifest.json")["header"]["version"]))
    w = newdir("bedroom")
    unzip(OUT/f"Mizuno_Gallery_{version}.mcworld", w)
    (w/"db").mkdir(exist_ok=True)
    dat = w/"level.dat"
    level = nbt(dat)
    assert int(level["RandomSeed"]) == 23072016 and not any(level.get("experiments", {}).values())
    level["experiments"] = nbt(D.parent/"bed121/lab.dat")["experiments"]
    raw = io.BytesIO()
    level.write(raw, byteorder="little")
    save(dat, struct.pack("<II", 10, len(raw.getvalue()))+raw.getvalue())
    temp = w/"behavior_packs/test"
    m = manifest("Small room bed test", "temporary/bedroom")
    m["dependencies"].append({"module_name": "@minecraft/server-gametest", "version": "1.0.0-beta"})
    save(temp/"manifest.json", m)
    save(temp/"scripts/main.js", (D/"bedroomtest.js").read_bytes())
    stack = read(w/"world_behavior_packs.json")
    stack.append(dict(pack_id=m["header"]["uuid"], version=m["header"]["version"]))
    save(w/"world_behavior_packs.json", stack)

    def run(s):
        s.command("tickingarea add -15 -60 -28 15 -54 10 bedroom true")
        time.sleep(2)
        s.command("scriptevent seasons:bedroom start")
        line = s.until("SEASONS SUCCESS ", 150)
        data = json.loads(line.split("SEASONS SUCCESS ", 1)[1])
        assert data == dict(displays=8, placed=24, locked=24, installed=24, restored=24, removed=24), data
        s.command("tickingarea remove_all")
        time.sleep(.5)
        save(s.records/"result.json", data)

    issues = Session(w, "beds").run(run)
    assert not issues, issues[:3]


if __name__ == "__main__":
    test()
