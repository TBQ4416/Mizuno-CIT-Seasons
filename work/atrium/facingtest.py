"""Place decorations in the packaged warm gallery or with only standalone CIT loaded."""
import argparse
import json
import time

from baker import ROOT, Session, gallery_copy, read, save

EXPECTED = dict(angles=16, edges=6, vertical=2, turns=2, hanging=3, walls=8, lantern=2, bed=2)


def standalone():
    from railtest import run_test
    pair = ROOT / "dist/packs/CIT"
    deps = read(pair / "BP/manifest.json")["dependencies"]
    assert [d["version"] for d in deps if d.get("module_name") == "@minecraft/server"] == ["2.12.0"]
    run_test("facingtest", EXPECTED, bp=pair / "BP", rp=pair / "RP")


def test():
    world = gallery_copy("facing", "CIT placement angles", "facingtest.js")

    def run(s):
        s.command("tickingarea add -15 -60 -28 15 -54 10 facing true")
        time.sleep(2)
        s.command("scriptevent seasons:facing start")
        line = s.until("SEASONS SUCCESS ", 90)
        data = json.loads(line.split("SEASONS SUCCESS ", 1)[1])
        assert data == EXPECTED, data
        save(s.records/"result.json", data)
        s.command("tickingarea remove_all")
        time.sleep(.5)

    issues = Session(world, "facing").run(run)
    assert not issues, issues[:3]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cit", action="store_true", help="Use dist/packs/CIT in a flat test world")
    if parser.parse_args().cit:
        standalone()
    else:
        test()
