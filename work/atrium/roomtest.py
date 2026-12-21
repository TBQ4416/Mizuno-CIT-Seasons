"""Smoke test a new copy of the small gallery. Only the disposable copy gets GameTest."""
import time
import json
from baker import WORK, Session, gallery_copy, save


def test():
    w = gallery_copy("smallroom", "Small room test", "roomtest.js")
    save(w/"behavior_packs/test/scripts/catalog.js", (w/"behavior_packs/guide/scripts/catalog.js").read_bytes())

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
