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
        ends = set()
        for color in colors:
            path = f"assets/minecraft/optifine/ctm/glass_{color}/{color}_stained_glass.properties"
            rules = dict(line.strip().split("=", 1) for line in z.read(path).decode("utf-8-sig").splitlines()
                         if "=" in line and not line.startswith("#"))
            expected_rules = ({"method": "ctm", "tiles": "0-46"} if color == "cyan" else
                              {"faces": "sides", "method": "vertical", "tiles": "0 1 2 3"})
            if rules != {"matchTiles": f"{color}_stained_glass", **expected_rules}:
                raise ValueError(f"Unexpected original connection rules: {path}")
            # The five fixed ends are defined by the block models, outside OptiFine.
            model = f"assets/minecraft/models/block/{color}_stained_glass.json"
            if model in z.namelist():
                block = json.loads(z.read(model))
                side = f"block/{color}_stained_glass"
                if block["parent"] != "block/cube_column" or block["textures"] != {"side": side, "end": side + "_top"}:
                    raise ValueError(f"Unexpected original glass end: {model}")
                ends.add(color)
                originals[color + "_top"] = f"assets/minecraft/textures/{side}_top.png"
        if ends != {"brown", "light_gray", "lime", "magenta", "pink"}:
            raise ValueError(f"Unexpected glass column models: {sorted(ends)}")
        expected.update(color + "_top" for color in ends)
        # Other CTM families share this folder and atlas prefix.
        glass = rf"(?:{'|'.join(colors)})_(?:\d+|top)"
        local = {p.name for p in (rp / CTM).glob("*.png") if re.fullmatch(glass, p.stem)}
        wanted = {f"{name}.png" for name in expected}
        if local != wanted:
            raise ValueError(f"Missing or additional glass files: {sorted(local ^ wanted)[:8]}")
        keys = {key for key in atlas if re.fullmatch(r"mzc_(?:ctm|cap)_" + glass, key)}
        aliases = {"mzc_ctm_" + key for key in expected}
        if keys != aliases:
            raise ValueError(f"Unexpected glass atlas entries: {sorted(keys ^ aliases)[:8]}")
        for name, source in originals.items():
            if atlas["mzc_ctm_" + name]["textures"] != [CTM + name]:
                raise ValueError(f"Incorrect terrain atlas path for {name}")
            if (rp / CTM / f"{name}.png").read_bytes() != z.read(source):
                raise ValueError(f"Texture must match the original bytes: {source}")
    return {"originals": len(originals), "colors": sorted(colors), "ends": sorted(ends)}


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / os.getenv("MZC_PACK_ROOT", "../../packs")
    print(json.dumps(verify(folder.resolve())))
