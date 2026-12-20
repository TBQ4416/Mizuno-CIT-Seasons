"""Check all animated prints using a disposable copy of the packaged small gallery."""
import json
import time

from baker import WORK, Session, gallery_copy, save


def test():
    w = gallery_copy("prints", "Gallery print test", "printtest.js")
    packs = w/"behavior_packs"
    temp = packs/"test"
    save(temp/"scripts/catalog.js", (packs/"guide/scripts/catalog.js").read_bytes())
    save(temp/"scripts/canvas_data.js", (packs/"mzc/scripts/canvas_data.js").read_bytes())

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
