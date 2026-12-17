"""Open the same temporary gallery in two BDS processes and compare real items."""
import io
import json
import struct
import time
from baker import BP, D, OUT, Session, manifest, nbt, newdir, read, reference, save, unzip


def test():
    version = ".".join(map(str, read(BP/"manifest.json")["header"]["version"]))
    world = newdir("drawerreload")
    unzip(OUT/f"Mizuno_Gallery_{version}.mcworld", world)
    (world/"db").mkdir(exist_ok=True)
    dat = world/"level.dat"
    level = nbt(dat)
    assert int(level["RandomSeed"]) == 23072016 and not any(level.get("experiments", {}).values())
    level["experiments"] = nbt(D.parent/"bed121/lab.dat")["experiments"]
    raw = io.BytesIO()
    level.write(raw, byteorder="little")
    save(dat, struct.pack("<II", 10, len(raw.getvalue())) + raw.getvalue())
    temp = world/"behavior_packs/test"
    m = manifest("Drawer reload test", "temporary/drawerreload")
    m["dependencies"].append({"module_name": "@minecraft/server-gametest", "version": "1.0.0-beta"})
    save(temp/"manifest.json", m)
    save(temp/"scripts/main.js", (D/"drawerreload.js").read_bytes())
    packs = world/"world_behavior_packs.json"
    save(packs, read(packs) + [reference(temp)])

    reports = {}
    for phase in ("store", "retrieve"):
        def run(s):
            s.command("tickingarea add -15 -60 -28 15 -54 10 drawers true")
            time.sleep(2)
            s.command("scriptevent seasons:drawerreload "+phase)
            line = s.until("SEASONS SUCCESS ", 60)
            data = json.loads(line.split("SEASONS SUCCESS ", 1)[1])
            assert data["phase"] == phase and data["holders"] == int(phase=="store"), data
            assert len(data["items"]) == 2
            reports[phase] = data["items"]
            save(s.records/"result.json", data)
            s.command("tickingarea remove_all")
            time.sleep(.7)

        issues = Session(world, phase).run(run)
        assert not issues, issues[:3]
    assert reports["store"] == reports["retrieve"], reports
    print("Both stacks survived a full BDS restart", reports["retrieve"])


if __name__=="__main__":
    test()
