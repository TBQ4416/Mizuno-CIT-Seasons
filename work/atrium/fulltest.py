"""Full-size CIT regression in a freshly unpacked copy of the warm gallery."""
import argparse
import json
import time

from baker import ROOT, Session, gallery_copy, save

# 9 always-active forms, 6 diagonal-only forms and the wall fern.
EXPECTED = dict(ids=16, poses=256, cells=336, full=216, wall=12, native=28,
                wand=16, recovered=3, deduplicated=1, cleared=20)


def test():
    world = gallery_copy("fullsize", "CIT full-size models", "fulltest.js")

    def run(s):
        s.command("tickingarea add -15 -60 -28 15 -54 10 fullsize true")
        time.sleep(2)
        s.command("scriptevent seasons:fullsize start")
        line = s.until("SEASONS SUCCESS ", 180)
        result = json.loads(line.split("SEASONS SUCCESS ", 1)[1])
        save(s.records / "result.json", result)
        assert result == EXPECTED, result
        s.command("tickingarea remove_all")
        time.sleep(.5)

    issues = Session(world, "fullsize").run(run)
    assert not issues, issues[:3]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cit", action="store_true", help="Run with standalone CIT and Script API 2.12.0")
    if parser.parse_args().cit:
        from railtest import run_test
        pair = ROOT / "dist/packs/CIT"
        run_test("fulltest", EXPECTED, bp=pair/"BP", rp=pair/"RP")
    else:
        test()
