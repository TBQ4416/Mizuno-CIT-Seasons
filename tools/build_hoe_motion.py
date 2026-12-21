"""Import the same nine authored player arm poses for both hoe triggers.

Use the tracked .bbmodel by default or supply an exported Bedrock animation.
Add --write to update both clocks. The held mesh only follows the hand.
"""
import argparse
import json
from pathlib import Path

RP = Path(__file__).resolve().parents[1] / "packs/RP"
MODEL = RP.parents[1] / "sources/blockbench/hoe.bbmodel"
HELD = "animations/mzc_ctm_hoe.animation.json"
TILL = "animations/mzc_ctm_till.animation.json"
STROKE = "animation.mzc.ctm.hoe.stroke"
ACTION = "animation.mzc.ctm.till"
# The vanilla player already registers this clip as first_person_attack_rotation_item.
# Its normal attack controller uses first_person_attack_rotation instead.
NATIVE = "animation.player.first_person.attack_rotation_item"
CONTROLLER = "animation_controllers/mzc_ctm_player_hoe.animation_controllers.json"
# Legacy third-person and Actions & Stuff channels. The two extra keys leave
# room for anticipation and settling on the default first-person rig.
THIRD = [(0,0,0), (-22.5,-9.5,-3), (-45,-19,-6), (-48,-13,-11), (-33,6,-12),
         (-27,8,-10), (-14,4,-5), (-7,2,-2.5), (0,0,0)]
AS_ROT = [(0,0,0), (-27.5,16,8), (-55,32,16), (-54,36,18), (-37,24,12),
          (-19,12,6), (-5,3,1), (-2.5,1.5,.5), (0,0,0)]
AS_POS = [(0,0,0), (-.225,2.3,.15), (-.45,4.6,.3), (-3.4,2.8,.9), (-5.6,-1.8,1.4),
          (-6.2,-6.1,1.6), (-4.6,-5.2,1.2), (-2.3,-2.6,.6), (0,0,0)]
TIMES = [0, .025, .05, .1, .15, .2, .25, .275, .30]


def retarget(clip, *, native=False):
    """Retarget only the authored keys. The native route is already first person."""
    assert clip["animation_length"] == .3 and not clip.get("loop")
    arm = clip["bones"]["mzc_arm"]
    scripted = {}
    for channel in ("position", "rotation"):
        keys = arm[channel]
        assert list(map(float, keys)) == TIMES
        scripted[channel] = {}
        for i, (time, key) in enumerate(keys.items()):
            assert key["lerp_mode"] == "catmullrom" and "pre" not in key
            current = [float(x) for x in key["post"]]
            assert len(current) == 3
            if i == 0 or i == len(TIMES) - 1:
                assert current == [0, 0, 0]
                values = [0, 0, 0]
            elif native:
                values = current
            else:
                stuff = AS_ROT[i] if channel == "rotation" else AS_POS[i]
                third = THIRD[i] if channel == "rotation" else (0, 0, 0)
                values = [f"v.is_first_person ? ((v.actions_and_stuff ?? 0.0) ? {a} : {fp:g}) : {tp}"
                          for a, fp, tp in zip(stuff, current, third)]
            # Bedrock precomputes Catmull-Rom and rejects non-constant values.
            # The player's view/A&S branches require linear keyframe arrays.
            scripted[channel][time] = values
    return scripted


def update_motion(content, stroke):
    # The custom path has no UseItem swing. Its successful transaction starts
    # a timed one-shot. Native attacks follow the client's existing progress.
    clips = content["animations"]
    clips[ACTION]["bones"]["rightarm"] = retarget(stroke)
    length = clips[ACTION]["animation_length"] = stroke["animation_length"]
    clips[NATIVE] = {
        "loop": True,
        "animation_length": length,
        "anim_time_update": f"{length:g} * math.clamp(v.attack_time, 0.0, 1.0)",
        "bones": {"rightarm": retarget(stroke, native=True)},
    }


def encode(obj, depth=0):
    if not isinstance(obj, dict):
        return json.dumps(obj, ensure_ascii=False, allow_nan=False)
    prefix = "  " * depth
    entries = [prefix + "  " + json.dumps(k) + ": " + encode(v, depth+1) for k, v in obj.items()]
    return "{\n" + ",\n".join(entries) + "\n" + prefix + "}"


def read_stroke(path=MODEL):
    doc = json.loads(path.read_bytes())
    if path.suffix != ".bbmodel":
        return doc["animations"][STROKE]
    clip, = (a for a in doc["animations"] if a["name"] == STROKE)
    arm, = (a for a in clip["animators"].values() if a["name"] == "mzc_arm")
    assert clip["loop"] == "once" and arm["type"] == "bone"
    channels = {"position": {}, "rotation": {}}
    for key in sorted(arm["keyframes"], key=lambda k: k["time"]):
        channel = key["channel"]
        point, = key["data_points"]
        # Blockbench 5 Bedrock export mirrors position X and rotation X/Y.
        mirror = "x" if channel == "position" else "xy"
        axes = [(float(point[axis]) * (-1 if axis in mirror else 1)) or 0 for axis in "xyz"]
        stamp = str(float(key["time"]))
        assert stamp not in channels[channel]
        channels[channel][stamp] = {"post": axes, "lerp_mode": key["interpolation"]}
    return {"animation_length": clip["length"], "bones": {"mzc_arm": channels}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", nargs="?", type=Path, default=MODEL)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    path = RP / TILL
    content = json.loads(path.read_bytes())
    update_motion(content, read_stroke(args.export))
    if args.write:
        path.write_bytes((encode(content) + "\n").encode())
    elif json.loads(path.read_bytes()) != content:
        raise SystemExit(f"{TILL} differs from the Blockbench keys")
    print(TILL)
