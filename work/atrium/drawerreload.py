"""Open the same temporary gallery in two BDS processes and compare real items."""
import json
import time
from baker import Session, gallery_copy, save


def test():
    world = gallery_copy("drawerreload", "Drawer reload test", "drawerreload.js")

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
