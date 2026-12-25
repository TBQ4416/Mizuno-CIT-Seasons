"""Check the single held bone and the separately authored player arm action."""
import json
import math
import re

from build_hoe_motion import ACTION, CONTROLLER, HELD, NATIVE, RP, TILL, read_stroke, retarget

GEOMETRY = "models/entity/mzc/ctm/hoe.geo.json"
REMOVED_CONTROLLER = "animation_controllers/mzc_ctm_hoe.animation_controllers.json"
POSES = {
    "first_person": "c.is_first_person && !v.mzc_as",
    "third_person": "!c.is_first_person && !v.mzc_as",
    "actions_and_stuff": "v.mzc_as",
}


def check_hoe_expressions(node, path="hoe"):
    """Guard the two compile errors reported by the Bedrock 26.71 client."""
    if isinstance(node, dict):
        if node.get("lerp_mode") == "catmullrom":
            for field in ("pre", "post"):
                if field not in node:
                    continue
                values = node[field]
                assert isinstance(values, list) and len(values) == 3 and all(
                    type(x) in (int, float) and math.isfinite(x) for x in values
                ), f"{path}.{field}: cubic keyframes require numeric constants"
        for name, value in node.items():
            check_hoe_expressions(value, f"{path}.{name}")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            check_hoe_expressions(value, f"{path}[{i}]")
    elif isinstance(node, str):
        # The only optional variables in these clips are local player variables.
        # A cross-entity arrow or a parenthesized result is not a legal lhs.
        for occurrence in re.finditer(r"\?\?", node):
            lhs = node[:occurrence.start()].rstrip()
            match = re.search(r"\b(?:v|variable)\.[a-zA-Z_]\w*$", lhs)
            assert match and not lhs[:match.start()].rstrip().endswith("->"), (
                f"{path}: ?? requires a direct variable reference"
            )


def check_player_controller(load):
    # These are short names on the Bedrock 26.71 player, not attachable bones.
    controllers = load(CONTROLLER)["animation_controllers"]
    assert set(controllers) == {"controller.animation.player.first_person_attack"}
    player = controllers["controller.animation.player.first_person_attack"]
    assert player["initial_state"] == "default"
    states = player["states"]
    assert set(states) == {"default", "vr_attack"}
    assert states["vr_attack"] == {
        "animations": ["first_person_vr_attack_rotation"],
        "transitions": [{"default": "!variable.is_using_vr"}],
    }
    assert states["default"]["transitions"] == [{"vr_attack": "variable.is_using_vr"}]
    base, hoe = states["default"]["animations"]
    match = hoe["first_person_attack_rotation_item"]
    assert base == {"first_person_attack_rotation": "!" + match}
    assert len(hoe) == 1
    materials = ("wooden", "stone", "copper", "iron", "golden", "diamond", "netherite")
    names = ", ".join(f"'minecraft:{m}_hoe'" for m in materials)
    assert match == f"q.is_item_name_any('slot.weapon.mainhand', 0, {names})"
    assert NATIVE == "animation.player.first_person.attack_rotation_item"
    check_hoe_expressions(controllers, CONTROLLER)


def check_motion(load):
    check_player_controller(load)
    model, = load(GEOMETRY)["minecraft:geometry"]
    bone, = model["bones"]
    assert "parent" not in bone and bone["pivot"] == [0, 0, 0]
    assert bone["binding"] == "q.item_slot_to_bone_name(c.item_slot)"
    mesh, = bone["texture_meshes"]
    assert mesh["local_pivot"] == [8, .5, 8] and mesh["texture"] == "default"
    assert mesh["rotation"] == [0, 45, -90] and mesh["use_pixel_depth"] is False

    clips = load(HELD)["animations"]
    check_hoe_expressions(clips, HELD)
    assert set(clips) == {"animation.mzc.ctm.hoe." + key for key in POSES}
    for clip in clips.values():
        assert clip["loop"] and "anim_time_update" not in clip
        assert set(clip["bones"]) == {bone["name"]}
        pose = clip["bones"][bone["name"]]
        assert pose["scale"] > 0
        assert all(len(pose[k]) == 3 and all(math.isfinite(v) for v in pose[k])
                   for k in ("position", "rotation"))

    actions = load(TILL)["animations"]
    assert set(actions) == {ACTION, NATIVE}
    check_hoe_expressions(actions, TILL)
    script, native = actions[ACTION], actions[NATIVE]
    stroke = read_stroke()
    assert script["bones"]["rightarm"] == retarget(stroke)
    assert not script["loop"] and script["animation_length"] == stroke["animation_length"]
    assert "rightitem" not in script["bones"] and "variable.attack_time" in script["blend_weight"]
    assert native["loop"] and native["animation_length"] == script["animation_length"]
    assert native["anim_time_update"] == "0.3 * math.clamp(v.attack_time, 0.0, 1.0)"
    assert set(native["bones"]) == {"rightarm"} and "blend_weight" not in native
    # Check the default FP branch actually shipped in both tracks, independently
    # of the importer. No sampling, rescaling or generated intermediate poses.
    for channel, source in stroke["bones"]["mzc_arm"].items():
        vanilla = native["bones"]["rightarm"][channel]
        path = script["bones"]["rightarm"][channel]
        assert list(vanilla) == list(path) == list(source)
        for stamp, values in vanilla.items():
            fp = [float(v.split(" : ")[1].rstrip(")")) if isinstance(v, str) else v
                  for v in path[stamp]]
            assert values == fp == source[stamp]["post"], (channel, stamp)


def check_attachment(desc):
    check_hoe_expressions(desc, desc["identifier"])
    assert desc["animations"] == {k: "animation.mzc.ctm.hoe." + k for k in POSES}
    assert desc["scripts"]["animate"] == [{k: v} for k, v in POSES.items()]
    setup = " ".join(desc["scripts"]["pre_animation"])
    assert "c.owning_entity -> v.actions_and_stuff" in setup and "attack_time" not in setup


if __name__ == "__main__":
    assert not (RP / REMOVED_CONTROLLER).exists()
    check_motion(lambda name: json.loads((RP / name).read_bytes()))
    attachments = list((RP / "attachables/mzc/ctm").glob("*_hoe.json"))
    assert len(attachments) == 7
    for file in attachments:
        check_attachment(json.loads(file.read_bytes())["minecraft:attachable"]["description"])
    print("Seven hoes, a single hand-bound mesh and nine matching first-person keys on both routes.")
