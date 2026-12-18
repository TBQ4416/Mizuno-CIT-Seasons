"""Check all animated prints using a disposable copy of the packaged small gallery."""
import io
import json
import struct
import time

from baker import BP, D, OUT, WORK, Session, manifest, nbt, newdir, read, save, unzip


def test():
    version = ".".join(map(str, read(BP/"manifest.json")["header"]["version"]))
    w = newdir("prints")
    unzip(OUT/f"Mizuno_Gallery_{version}.mcworld", w)
    (w/"db").mkdir(exist_ok=True)
    dat = w/"level.dat"
    level = nbt(dat)
    assert int(level["RandomSeed"]) == 23072016 and not any(level.get("experiments", {}).values())
    level["experiments"] = nbt(D.parent/"bed121/lab.dat")["experiments"]
    raw = io.BytesIO()
    level.write(raw, byteorder="little")
    save(dat, struct.pack("<II", 10, len(raw.getvalue()))+raw.getvalue())

    packs = w/"behavior_packs"
    temp = packs/"test"
    m = manifest("Gallery print test", "temporary/prints")
    deps = read(packs/"mzc/manifest.json")["dependencies"]
    m["dependencies"][0] = next(d for d in deps if d.get("module_name") == "@minecraft/server")
    m["dependencies"].append({"module_name": "@minecraft/server-gametest", "version": "1.0.0-beta"})
    save(temp/"manifest.json", m)
    save(temp/"scripts/main.js", (D/"printtest.js").read_bytes())
    save(temp/"scripts/catalog.js", (packs/"guide/scripts/catalog.js").read_bytes())
    save(temp/"scripts/canvas_data.js", (packs/"mzc/scripts/canvas_data.js").read_bytes())
    stack = read(w/"world_behavior_packs.json")
    stack.append(dict(pack_id=m["header"]["uuid"], version=m["header"]["version"]))
    save(w/"world_behavior_packs.json", stack)

    def run(s):
        s.command("tickingarea add -15 -60 -31 15 -54 10 prints true")
        time.sleep(2)
        s.command("scriptevent seasons:prints start")
        line = s.until("SEASONS SUCCESS ", 130)
        result = json.loads(line.split("SEASONS SUCCESS ",1)[1])
        assert result == dict(paintings=42, parts=59, wide=7, duplicates=15, pages=3), result
        save(WORK/"printtest.json", result)
        s.command("tickingarea remove_all")
        time.sleep(.5)

    issues = Session(w, "prints").run(run)
    assert not issues, issues[:3]


if __name__ == "__main__":
    test()
