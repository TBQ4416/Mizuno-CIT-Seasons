"""Draw and grow in a disposable copy of the shipped gallery, then restart BDS."""
import json
import time

from baker import Session, gallery_copy, save


def test():
    world = gallery_copy("studioreload", "Studio restart test", "studioreload.js")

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
