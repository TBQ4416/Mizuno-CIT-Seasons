"""Upgrade actual 1.1.0 terrain and a chest, then reload the new CIT once more."""
import io
import json
import shutil
import struct
import subprocess
import time
from zipfile import ZipFile

from baker import D, ROOT, OUT, Session, nbt, read, save, stack, startworld, unzip


def test():
    old_file = OUT / "Mizuno_CIT_1.1.0.mcaddon"
    source = old_file if old_file.exists() else io.BytesIO(subprocess.check_output(
        ["git", "show", "HEAD:" + old_file.relative_to(ROOT).as_posix()], cwd=ROOT))
    probe = (D / "fullreload.js").read_text("utf8")
    old = startworld("fullbefore", probe)
    with ZipFile(source) as archive:
        for kind, key in (("behavior", "bp"), ("resource", "rp")):
            unzip(io.BytesIO(archive.read(f"mizuno_cit_{key}.mcpack")), old / f"{kind}_packs/mzc")
    stack(old, {"mzc":None, "builder":None}, {"mzc":None})
    current = ROOT / "dist/packs/CIT"
    world = old
    for phase in ("original", "upgrade", "reload"):
        if phase=="upgrade":
            # Only this disposable copy needs a simulated visitor to trigger
            # the old-save scan. Neither delivered pack requires GameTest.
            world = startworld("fullafter", 'import {spawnSimulatedPlayer} from "@minecraft/server-gametest";\n'+probe)
            stack(world, {"mzc":current/"BP", "builder":None}, {"mzc":current/"RP"})
            shutil.copytree(old/"db", world/"db", dirs_exist_ok=True)
            level = nbt(old/"level.dat")
            level["experiments"] = nbt(D.parent/"bed121/lab.dat")["experiments"]
            raw = io.BytesIO()
            level.write(raw, byteorder="little")
            save(world/"level.dat",struct.pack("<II",10,len(raw.getvalue()))+raw.getvalue())
            path = world/"behavior_packs/builder/manifest.json"
            driver = read(path)
            driver["dependencies"] = [{"module_name":"@minecraft/server","version":"2.12.0"},
                                      {"module_name":"@minecraft/server-gametest","version":"1.0.0-beta"}]
            save(path,driver)
        assert bool(nbt(world/"level.dat")["experiments"].get("gametest")) == (phase!="original")
        assert read(world/"behavior_packs/mzc/manifest.json")["dependencies"][1]["version"]=="2.12.0"

        def run(s):
            s.command("tickingarea add 0 0 0 15 100 15 fullreload true")
            time.sleep(2)
            s.command("scriptevent seasons:fullreload "+phase)
            line = s.until("SEASONS SUCCESS ", 40)
            result = json.loads(line.split("SEASONS SUCCESS ",1)[1])
            assert result==dict(phase=phase,stacks=3,displays=0 if phase=="original" else 3), result
            save(s.records/"result.json",result)
            s.command("tickingarea remove_all")
            time.sleep(.6)

        issues = Session(world,phase).run(run)
        assert not issues, issues[:3]


if __name__=="__main__":
    test()
