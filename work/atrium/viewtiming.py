"""Measure real placement and replacement ticks without changing production scripts."""
import argparse

from common import ROOT
from railtest import run_test


def test(kind):
    pair = ROOT / "dist/packs" / kind
    run_test("viewtiming", dict(placed=8, covered=6, denied=1, late=0),
             bp=pair/"BP", rp=pair/"RP")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--life", action="store_true")
    test("Life" if parser.parse_args().life else "CIT")
