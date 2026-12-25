"""Place decorations in the packaged warm gallery or with only standalone CIT loaded."""
import argparse
import json
import os
import time
from pathlib import Path

from baker import ROOT, Session, gallery_copy, read, save

EXPECTED = dict(angles=16, sheep=17, edges=6, vertical=2, turns=2, hanging=3, walls=8, lantern=2, bed=2,
                cardinal=41, pinned=10, draping=10, adjusted=5)


def check_development_pair(pair):
    """Identify independent CIT by UUID. Similar names and the Life dev pack are ambiguous."""
    root = Path(os.environ["APPDATA"]) / "Minecraft Bedrock/Users/Shared/games/com.mojang"
    for side, kind in (("BP", "behavior"), ("RP", "resource")):
        built = pair / side
        header = read(built / "manifest.json")["header"]
        matches = []
        for path in (root / f"development_{kind}_packs").glob("*/manifest.json"):
            try:
                candidate = read(path).get("header", {})
            except (UnicodeError, json.JSONDecodeError):
                continue
            if candidate.get("uuid") == header["uuid"]:
                matches.append((path.parent, candidate.get("version")))
        if len(matches) != 1:
            raise ValueError(f"Expected one independent CIT {side} with UUID {header['uuid']}, found {len(matches)}")
        installed, version = matches[0]
        if version != header["version"]:
            raise ValueError(f"{side} {installed.name} is {version}, expected {header['version']}")
        # Compare before using the build in GameTest. Do not hard-link the live client to a test server.
        for path in built.rglob("*"):
            if path.is_file():
                rel = path.relative_to(built)
                if not (installed / rel).is_file() or (installed / rel).read_bytes() != path.read_bytes():
                    raise ValueError(f"{side} {installed.name} differs at {rel}")
        print(f"Verified {side} {installed.name} {version} against the CIT build")


def standalone(check_dev=False):
    from railtest import run_test
    pair = ROOT / "dist/packs/CIT"
    deps = read(pair / "BP/manifest.json")["dependencies"]
    assert [d["version"] for d in deps if d.get("module_name") == "@minecraft/server"] == ["2.12.0"]
    if check_dev:
        check_development_pair(pair)
    run_test("facingtest", EXPECTED, bp=pair / "BP", rp=pair / "RP")


def test():
    world = gallery_copy("facing", "CIT placement angles", "facingtest.js")

    def run(s):
        s.command("tickingarea add -15 -60 -28 15 -54 10 facing true")
        time.sleep(2)
        s.command("scriptevent seasons:facing start")
        line = s.until("SEASONS SUCCESS ", 140)
        data = json.loads(line.split("SEASONS SUCCESS ", 1)[1])
        assert data == EXPECTED, data
        save(s.records/"result.json", data)
        s.command("tickingarea remove_all")
        time.sleep(.5)

    issues = Session(world, "facing").run(run)
    assert not issues, issues[:3]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--cit", action="store_true", help="Use dist/packs/CIT in a flat test world")
    target.add_argument("--cit-dev", action="store_true", help="Verify local CIT development files before --cit")
    args = parser.parse_args()
    if args.cit or args.cit_dev:
        standalone(args.cit_dev)
    else:
        test()
