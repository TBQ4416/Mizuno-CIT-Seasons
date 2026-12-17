"""Draw and grow in a disposable copy of the shipped gallery, then restart BDS."""
import io
import json
import struct
import time

from baker import BP, D, OUT, Session, manifest, nbt, newdir, read, save, unzip


def test():
    version = ".".join(map(str, read(BP/"manifest.json")["header"]["version"]))
    world = newdir("studioreload")
    unzip(OUT/f"Mizuno_Gallery_{version}.mcworld", world)
    (world/"db").mkdir(exist_ok=True)
    # Only the temporary copy needs GameTest. Leave the shipped scripts intact.
    level = nbt(world/"level.dat")
    assert int(level["RandomSeed"]) == 23072016 and not any(level.get("experiments", {}).values())
    level["experiments"] = nbt(D.parent/"bed121/lab.dat")["experiments"]
    raw = io.BytesIO()
    level.write(raw, byteorder="little")
    save(world/"level.dat", struct.pack("<II", 10, len(raw.getvalue())) + raw.getvalue())
    temp = world/"behavior_packs/test"
    m = manifest("Studio restart test", "temporary/studioreload")
    m["dependencies"].append({"module_name": "@minecraft/server-gametest", "version": "1.0.0-beta"})
    save(temp/"manifest.json", m)
    save(temp/"scripts/main.js", (D/"studioreload.js").read_bytes())
    stack = read(world/"world_behavior_packs.json")
    stack.append(dict(pack_id=m["header"]["uuid"], version=m["header"]["version"]))
    save(world/"world_behavior_packs.json", stack)

    reports = []
    for phase in ("write", "reload"):
        def run(s):
            s.command("tickingarea add -15 -60 -28 15 -54 10 studio_load true")
            time.sleep(2)
            s.command("scriptevent seasons:studioreload " + phase)
            line = s.until("SEASONS SUCCESS ", 120)
            result = json.loads(line.split("SEASONS SUCCESS ", 1)[1])
            save(s.records/"result.json", result)
            assert result["phase"] == phase, result
            reports.append(result)
            s.command("tickingarea remove_all")
            time.sleep(.7)

        issues = Session(world, "studio_" + phase).run(run)
        assert not issues, issues[:3]

    before, after = reports
    assert before["snapshot"] == after["snapshot"], reports
    assert after["remaining"] == [0, 0], after
    print("Studio restart and cleanup OK", after)


if __name__ == "__main__":
    test()
