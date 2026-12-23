"""Build full-size entity geometry from the unrotated CIT block meshes."""
import argparse
from copy import deepcopy
import sys

from common import BP, RP, ROOT, js, read
import wallart
from street import LARGE_PRINTS, PRINT_SCALE
sys.path.insert(0, str(ROOT / "tools"))
from cit_size_audit import audit

ID = "mzc:full_model"
STATE = "mzc:full"
VIEW = "mzc:full_view"
HIDE = "q.block_state('mzc:full') == true"
WALL_FERN = "mzc:fern_0_wall"
TICK = {"interval_range":[40,60],"looping":True}


def write(path, data, check):
    raw = (data if isinstance(data, str) else js(data)).encode("utf8")
    if path.exists() and path.read_bytes() == raw:
        return
    if check:
        raise ValueError(f"Out of date: {path}")
    temp = path.with_suffix(".writing")
    temp.write_bytes(raw)
    temp.replace(path)


def attach(block):
    comps = block["components"]
    assert comps.get("minecraft:tick", TICK) == TICK
    comps["minecraft:tick"] = TICK
    fern = block["description"]["identifier"] == WALL_FERN
    comps["mzc:wall_view" if fern else VIEW] = {}
    variants = block["permutations"]
    wall = [p for p in variants if p["condition"] == wallart.ACTIVE]
    variants[:] = [p for p in variants if p not in wall and p["condition"] != HIDE]
    if not fern:
        block["description"]["states"][STATE] = [False, True]
        # Only hide the terrain mesh. Keep every part's own selection box.
        variants.append({"condition":HIDE, "components":{"minecraft:geometry":{
            "identifier":"geometry.mzc.wall.anchor", "bone_visibility":{"hidden":False}}}})
    for p in wall:
        p["components"].pop("minecraft:tick", None)
        if not fern:
            p["components"][VIEW] = {}
        variants.append(p)


def scaled(source, factor, name):
    model = deepcopy(source)
    model["description"].update(identifier=name, visible_bounds_width=6, visible_bounds_height=6)
    for bone in model["bones"]:
        for cube in bone.get("cubes", []):
            for field in ("origin","size","pivot"):
                if field in cube:
                    cube[field] = [round(v*factor,6) for v in cube[field]]
    return model


def generate(check):
    report = audit(ROOT / "packs")
    affected = set(report["groups"]["any_downscaled"])
    assert len(affected) == 16 and WALL_FERN in affected
    wallart.models.clear()
    entries, shapes, controllers = {}, [], {}
    client = dict(identifier=ID, materials={"default":"mzc_wall_cutout"}, geometry={}, textures={},
                  animations={"orient":"animation.mzc.full"}, scripts={"animate":["orient"]},
                  render_controllers=[])
    # Freeze the property order. Append future forms without renumbering existing ones.
    order = ("birch_sapling_4","birch_sapling_6","fern_0","fern_0_top","fern_1","fern_2",
             "fern_3","fern_4","grass_5",*LARGE_PRINTS,"vine_4","vine_5")
    assert {"mzc:"+s for s in order} == affected - {WALL_FERN}
    for stem in (*order, "fern_0_wall"):
        path = BP / "blocks" / (stem+".json")
        doc = read(path)
        block = doc["minecraft:block"]
        attach(block)
        key = block["description"]["identifier"]
        write(path,doc,check)
        if key == WALL_FERN:
            continue
        record = report["blocks"][key]
        factor = 1/record["base_scale"]
        if stem in LARGE_PRINTS:
            assert abs(factor-PRINT_SCALE) < 1e-7
        # Assemble all sections at their original offsets before rotation.
        # wallart separates the UVs by material and preserves texture paths.
        reverse, blend, layers = wallart.split(stem, block, {})
        assert not reverse and not blend
        geometries = {v["description"]["identifier"]:v for v in wallart.models.values()}
        kind = len(entries)
        dy = -1 if record["mount"] == "吊挂" else 1
        entries[key] = dict(kind=kind,height=dy*record["parts"],always=factor>1)
        for index,(shape,texture) in enumerate(layers):
            assert texture not in wallart.STRIPS
            tag = f"full_{kind}_{index}"
            ref = "geometry.mzc."+tag
            shapes.append(scaled(geometries[shape],factor,ref))
            client["geometry"][tag] = ref
            client["textures"][tag] = texture
            controller = "controller.render.mzc."+tag
            client["render_controllers"].append({controller:f"q.property('mzc:kind') == {kind}"})
            controllers[controller] = dict(geometry="Geometry."+tag,materials=[{"*":"Material.default"}],
                                           textures=["Texture."+tag])
    body = read(BP / "entities/glass_shell.json")
    actor = body["minecraft:entity"]
    # Zero-size mobs still veto native block placement in their own cell.
    actor["description"].update(identifier=ID, runtime_identifier="minecraft:snowball", properties={
        "mzc:"+key:dict(type="int",range=[0,end],default=0,client_sync=True)
        for key,end in (("kind",len(entries)-1),("pose",15))})
    actor["components"]["minecraft:type_family"]["family"] = ["mzc_full_model"]
    write(BP / "entities/full_model.json",body,check)
    write(BP / "scripts/full_data.js","// Generated by work/atrium/fullart.py\nexport const forms="+js(entries)+";\n",check)
    write(RP / "models/entity/full_model.geo.json",{"format_version":"1.21.0","minecraft:geometry":shapes},check)
    write(RP / "entity/full_model.entity.json",{"format_version":"1.26.70",
          "minecraft:client_entity":{"description":client}},check)
    write(RP / "render_controllers/full_model.json",{"format_version":"1.10.0",
          "render_controllers":controllers},check)
    write(RP / "animations/full_model.animation.json",{"format_version":"1.8.0","animations":{
          "animation.mzc.full":{"loop":True,"bones":{"hang":{
          "rotation":[0,"180.0 - q.body_y_rotation + 22.5 * q.property('mzc:pose')",0]}}}}},check)
    print(f"Full size: {len(entries)} models, {len(shapes)} material layers, one existing wall projection")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
