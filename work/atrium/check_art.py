"""Check each connected-glass texture against the original Java pack, without resampling."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import zipfile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
JAVA = PROJECT / "sources/java/Mizunos 16 Craft JE_1.20.1-1.0_230720.zip"
SOURCE_HASH = "e4387bbb996a7e582680a99ce4a13633c100d6a88acc6210b868a6c43621cea1"
CTM = "textures/blocks/mzc/ctm/"


def verify(root):
    if hashlib.sha256(JAVA.read_bytes()).hexdigest() != SOURCE_HASH:
        raise ValueError(f"Java source archive differs from the original: {JAVA}")
    rp = root / "RP"
    atlas = json.loads((rp / "textures/terrain_texture.json").read_bytes())["texture_data"]
    with zipfile.ZipFile(JAVA) as z:
        originals = {}
        colors = set()
        for path in z.namelist():
            match = re.fullmatch(r"assets/minecraft/optifine/ctm/glass_([a-z_]+)/(\d+)\.png", path)
            if not match:
                continue
            color, number = match.groups()
            name = f"{color}_{number}"
            if name in originals:
                raise ValueError(f"Repeated original glass texture: {path}")
            originals[name] = path
            colors.add(color)
        expected = {f"{color}_{i}" for color in colors for i in range(47 if color == "cyan" else 4)}
        if len(colors) != 13 or len(expected) != 95 or originals.keys() != expected:
            raise ValueError("Expected one 47-tile cyan set and twelve 4-tile vertical sets")
        for color in colors:
            path = f"assets/minecraft/optifine/ctm/glass_{color}/{color}_stained_glass.properties"
            rules = dict(line.strip().split("=", 1) for line in z.read(path).decode("utf-8-sig").splitlines()
                         if "=" in line and not line.startswith("#"))
            expected_rules = ({"method": "ctm", "tiles": "0-46"} if color == "cyan" else
                              {"faces": "sides", "method": "vertical", "tiles": "0 1 2 3"})
            if rules != {"matchTiles": f"{color}_stained_glass", **expected_rules}:
                raise ValueError(f"Unexpected original connection rules: {path}")
        local = {p.relative_to(rp / CTM).as_posix() for p in (rp / CTM).rglob("*.png")}
        wanted = {f"{name}.png" for name in expected}
        if local != wanted:
            raise ValueError(f"Missing or additional glass files: {sorted(local ^ wanted)[:8]}")
        keys = {key for key, row in atlas.items() if key.startswith(("mzc_ctm_", "mzc_cap_"))
                or CTM in str(row["textures"])}
        aliases = {"mzc_ctm_" + key for key in expected}
        if keys != aliases:
            raise ValueError(f"Unexpected glass atlas entries: {sorted(keys ^ aliases)[:8]}")
        for name, source in originals.items():
            if atlas["mzc_ctm_" + name]["textures"] != [CTM + name]:
                raise ValueError(f"Incorrect terrain atlas path for {name}")
            if (rp / CTM / f"{name}.png").read_bytes() != z.read(source):
                raise ValueError(f"Texture must match the original bytes: {source}")
    return {"originals": len(originals), "colors": sorted(colors)}


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / os.getenv("MZC_PACK_ROOT", "../../packs")
    print(json.dumps(verify(folder.resolve())))
