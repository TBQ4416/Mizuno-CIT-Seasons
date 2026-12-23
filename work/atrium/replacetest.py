"""Place ordinary blocks directly on every section of the replaceable CIT plants."""
import argparse
import sys
from common import ROOT, js, read
from railtest import run_test

sys.path.insert(0, str(ROOT / "tools"))
from cit_replaceable import PLANTS


def test(kind):
    pair = ROOT / "dist/packs" / kind
    cases = {}
    for key in PLANTS:
        block = read(pair / f"BP/blocks/{key}.json")["minecraft:block"]
        parts = block["description"]["traits"].get("minecraft:multi_block", {})
        assert parts.get("direction", "down") == "down", key
        cases[key] = parts.get("parts", 1)
    assert len(cases) == 25 and sum(cases.values()) == 39
    run_test("replacetest", dict(plants=len(cases), replaced=sum(cases.values()), tilted=2, protected=11),
             {"scripts/plants.js":"export const cases="+js(cases)+";\n"}, bp=pair/"BP", rp=pair/"RP")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--life", action="store_true")
    test("Life" if parser.parse_args().life else "CIT")
