"""Enable in-place replacement only for CIT plants in the leaves group."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = "minecraft:replaceable"

# The leaves creative group is the exclusive scope, including its multiblocks.
PLANTS = (
    "birch_leaves_0", "birch_leaves_1", "oak_leaves_0", "oak_leaves_1",
    "jungle_leaves_0", "jungle_leaves_1",
    "birch_leaves_2", "birch_leaves_2a", "oak_leaves_2", "oak_leaves_2a",
    "grass_1", "grass_2", "grass_3", "grass_4", "grass_5",
    "fern_1", "fern_2", "fern_3", "fern_4",
    "vine_0", "vine_1", "vine_2", "vine_3", "vine_4", "vine_5",
)


def main():
    from addons import owner
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify without modifying files")
    parser.add_argument("--pack", type=Path, help="Check a built CIT or Life pair containing BP and RP")
    args = parser.parse_args()
    if args.pack and not args.check:
        parser.error("--pack requires --check")
    root = args.pack or ROOT / "packs"
    pending = {"mzc:" + name for name in PLANTS}
    updates = {}
    for path in (root / "BP/blocks").glob("*.json"):
        doc = json.loads(path.read_bytes())
        block = doc["minecraft:block"]
        if owner(block) != "CIT":
            continue
        name = block["description"]["identifier"]
        group = block["description"].get("menu_category", {}).get("group")
        if (name in pending) != (group == "mzc:itemGroup.name.leaves"):
            raise ValueError(f"{name}: verify the leaves category against PLANTS")
        components = block["components"]
        if any(COMPONENT in p["components"] for p in block.get("permutations", [])):
            raise ValueError(f"{name}: replaceability should be independent of pose")
        if name not in pending:
            if COMPONENT in components:
                raise ValueError(f"{name}: unexpected replaceable CIT, review the model and PLANTS")
            continue
        pending.remove(name)
        if components.get(COMPONENT) != {}:
            components[COMPONENT] = {}
            updates[path] = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf8")
    if pending:
        raise ValueError(f"Missing CIT plants: {sorted(pending)}")
    if args.check and updates:
        raise ValueError(f"Missing {COMPONENT}: {[p.stem for p in updates]}")
    for path, data in updates.items():
        # A disposable server copy may share hard links with the source tree.
        tmp = path.with_suffix(".writing")
        tmp.write_bytes(data)
        tmp.replace(path)
    print(f"Replaceable CIT plants: {len(PLANTS)}, changed: {len(updates)}")


if __name__ == "__main__":
    main()
