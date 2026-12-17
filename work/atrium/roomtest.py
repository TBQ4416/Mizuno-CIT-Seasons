"""Smoke test a new copy of the small gallery. Only the disposable copy gets GameTest."""
import io
import struct
import time
import json
from baker import D, BP, OUT, WORK, Session, manifest, nbt, newdir, read, save, unzip


def test():
    version = ".".join(map(str, read(BP/"manifest.json")["header"]["version"]))
    w = newdir("smallroom")
    unzip(OUT/f"Mizuno_Gallery_{version}.mcworld", w)
    (w/"db").mkdir(exist_ok=True)
    level = nbt(w/"level.dat")
    assert int(level["RandomSeed"]) == 23072016 and int(level["GameType"]) == 1
    assert str(level["LevelName"]) == (w/"levelname.txt").read_text("utf8")
    assert not any(level.get("experiments", {}).values())
    level["experiments"] = nbt(D.parent/"bed121/lab.dat")["experiments"]
    raw = io.BytesIO()
    level.write(raw, byteorder="little")
    save(w/"level.dat", struct.pack("<II", 10, len(raw.getvalue()))+raw.getvalue())
    temp = w/"behavior_packs/test"
    m = manifest("Small room test", "temporary/smallroom")
    m["dependencies"].append({"module_name": "@minecraft/server-gametest", "version": "1.0.0-beta"})
    save(temp/"manifest.json", m)
    save(temp/"scripts/main.js", (D/"roomtest.js").read_bytes())
    save(temp/"scripts/catalog.js", (w/"behavior_packs/guide/scripts/catalog.js").read_bytes())
    stack = read(w/"world_behavior_packs.json")
    stack.append(dict(pack_id=m["header"]["uuid"], version=m["header"]["version"]))
    save(w/"world_behavior_packs.json", stack)

    def run(s):
        s.command("tickingarea add -15 -60 -28 15 -54 10 roomcheck true")
        time.sleep(2)
        s.command("scriptevent seasons:smallroom start")
        line = s.until("SEASONS SUCCESS ", 120)
        result = json.loads(line.split("SEASONS SUCCESS ",1)[1])
        assert result["walls"] == 438 and result["pages"] == 30 and result["single"] == 9
        save(WORK/"roomtest.json", result)
        s.command("tickingarea remove_all")
        time.sleep(.5)

    issues = Session(w, "tour").run(run)
    assert not issues, issues[:3]


if __name__ == "__main__":
    test()
