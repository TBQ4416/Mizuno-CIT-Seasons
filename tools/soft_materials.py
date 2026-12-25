"""Build a self-contained Vibrant Visuals edition from a complete Mizuno RP."""
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image

if not __package__:  # Also used from the tools/ command-line entry points.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.project import require
from work.atrium import soft_vv as vv


def _materials(ordinary):
    yield vv.WATER, vv.js(vv.water()).encode()
    yield vv.LIGHT, vv.js(vv.lighting()).encode()
    yield from vv.layers(ordinary)


def enhance(ordinary: dict[str, bytes], manifest: dict) -> dict[str, bytes]:
    """Add surface maps without re-encoding a colour image or replacing an atlas."""
    result = dict(ordinary)
    result["manifest.json"] = vv.js(manifest).encode()
    names = {name.casefold() for name in result}
    require(len(names) == len(result), "Case collision in the base resource pack")
    for name, data in _materials(ordinary):
        require(name.casefold() not in names, f"Existing material path: {name}")
        names.add(name.casefold())
        result[name] = data
    return result


def _translations(raw):
    # Each edition can localize its own title and description.
    return [line for line in raw.decode("utf-8-sig").splitlines()
            if not line.startswith(("pack.name=", "pack.description="))]


def _image(data, name, mode, size):
    require(name in data, f"Missing surface map: {name}")
    with Image.open(BytesIO(data[name])) as im:
        require(im.mode == mode and im.size == size, f"Wrong format or dimensions: {name}")
        im.load()


def verify(ordinary: dict[str, bytes], soft: dict[str, bytes]) -> int:
    """Check a reopened pack against the original artwork and the material recipe."""
    manifest = json.loads(soft["manifest.json"])
    require("pbr" in manifest.get("capabilities", []), "Missing PBR capability")
    require(not manifest.get("dependencies"), "Soft VV must work on its own")
    for name, raw in ordinary.items():
        require(name in soft, f"Missing base resource: {name}")
        if name.startswith("texts/") and name.endswith(".lang"):
            require(_translations(soft[name]) == _translations(raw), f"Changed translation: {name}")
        elif name != "manifest.json":
            require(soft[name] == raw, f"Changed base resource: {name}")

    # Regeneration detects swapped same-size masks, omitted normals and edited
    # material channels even when the texture-set JSON still looks valid.
    added = soft.keys() - ordinary.keys()
    for name, expected in _materials(ordinary):
        require(name in added, f"Missing Soft VV asset: {name}")
        require(soft[name] == expected, f"Changed Soft VV asset: {name}")
        added.remove(name)
    require(not added, f"Unexpected Soft VV assets: {sorted(added)[:5]}")

    targets = vv.targets(ordinary)
    require(targets, "No colour textures found")
    for stem, color in targets.items():
        folder, leaf = stem.rsplit("/", 1)
        layer = json.loads(soft[stem + vv.SET])["minecraft:texture_set"]
        require(layer["color"] == leaf, f"Wrong local colour reference: {stem}")
        with Image.open(BytesIO(soft[color])) as image:
            size = image.size
        _image(soft, folder + "/" + layer[vv.MERS] + ".png", "RGBA", size)
        if "normal" in layer:
            extension = ".tga" if stem in vv.LAVA else ".png"
            _image(soft, folder + "/" + layer["normal"] + extension, "RGB", size)
    return len(targets)
