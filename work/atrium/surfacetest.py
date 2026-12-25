"""Check native floor, wall and ceiling placements in an isolated survival world."""
import argparse

from common import ROOT, read
from railtest import run_test


def test(kind):
    pair = ROOT / "dist/packs" / kind
    if kind == "CIT":
        deps = read(pair / "BP/manifest.json")["dependencies"]
        assert [d["version"] for d in deps if d.get("module_name") == "@minecraft/server"] == ["2.12.0"]
    run_test("surfacetest", dict(floor=6, ceiling=6, wall=24, drops=36, turns=96, lights=12),
             bp=pair / "BP", rp=pair / "RP")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--life", action="store_true", help="Use the full Life pair instead of standalone CIT")
    test("Life" if parser.parse_args().life else "CIT")
