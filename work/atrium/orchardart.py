"""Bind the produce displays and build the small, client-side fruit sprites."""
import argparse
from copy import deepcopy
import json
from zipfile import ZipFile

from common import BP, RP, SOURCE, read, save

ACTION = "mzc:orchard"
ROOTS = {"carrot": "小兔跳，萝卜翻跟头", "potato": "土豆三连弹", "beetroot": "听甜菜的心跳"}
HINTS = {
    "apple_1": "空手轻点 · 双苹果杂耍",
    "golden_apple_1": "空手轻点 · 金苹果绕星环",
    "sweet_berries_1": "空手轻点 · 浆果画爱心",
    "glow_berries_1": "空手轻点 · 唤醒萤火虫",
    "egg_0": "空手轻点 · 蛋里传来小鸡叫",
    **{f"{k}_{n}": "空手轻点 · " + hint for n in (1, 2) for k, hint in ROOTS.items()},
}


def effect(name, texture, size, life, velocity, gravity, *, uv=(0, 0, 16, 16),
           count=1, spin=(0, 0), tint=None, drag=0):
    # Keep the original basket berries and use a private copy of the Mizuno
    # item art. No loose items, entities or global texture overrides.
    u, v, w, h = uv
    components = {
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_rate_instant": {"num_particles": count},
        "minecraft:emitter_shape_point": {"direction": [0, 1, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": life},
        "minecraft:particle_initial_speed": velocity,
        "minecraft:particle_initial_spin": {"rotation": spin[0], "rotation_rate": spin[1]},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": gravity, "linear_drag_coefficient": drag},
        "minecraft:particle_appearance_billboard": {
            "facing_camera_mode": "lookat_xyz", "size": [size, size],
            "uv": {"texture_width": 16, "texture_height": 16, "uv": [u, v], "uv_size": [w, h]},
        },
    }
    if tint:
        components["minecraft:particle_appearance_tinting"] = {"color": tint}
    desc = {"identifier": "mzc:orchard_" + name, "basic_render_parameters": {
        "material": "particles_blend" if tint else "particles_alpha", "texture": "textures/" + texture}}
    return {"format_version": "1.10.0", "particle_effect": {"description": desc, "components": components}}


def sprites():
    # One trajectory, with different heights, times, directions and spin
    # from the thrower. Taper at the ends as the fruit enters the basket.
    edge = "math.min(1, 6*math.min(variable.particle_age,variable.particle_lifetime-variable.particle_age)/variable.particle_lifetime)"
    for name in ("apple", "apple_golden", "egg", *ROOTS):
        yield name, effect(name, "particle/mzc_orchard_" + name, f"variable.radius*{edge}", "variable.duration",
                           ["variable.vx", "variable.vy", "variable.vz"], [0, "variable.gravity", 0],
                           spin=("variable.tilt", "variable.spin"))

    yield "berry", effect("berry", "blocks/mzc/cit_sweet_brrries_0",
                          f"0.041*{edge}", 1.28, [0, 0.06, 0], [0, 0, 0],
                          uv=(0, 0, 3, 3), spin=(45, 0))
    # A family of drifting lights. Each light pulses at its own phase.
    angle = "360*variable.particle_random_1"
    pulse = "math.sin(620*variable.particle_age+360*variable.particle_random_3)"
    yield "firefly", effect("firefly", "blocks/mzc/cit_glow_brries_0",
                            f"0.033+0.012*{pulse}", 1.85,
                            [f"0.61*math.cos({angle})", "0.5+variable.particle_random_2*0.7", f"0.61*math.sin({angle})"],
                            [f"2*math.cos({angle}+320*variable.particle_age)", f"1.3*{pulse}", f"2*math.sin({angle}+320*variable.particle_age)"],
                            uv=(0, 0, 2, 2), spin=(45, 0), count=7, drag=1.46, tint=[1, 1, 0.66, f"{edge}*(0.72+0.28*{pulse})"])
    yield "feather", effect("feather", "particle/mzc_orchard_feather", 0.096, 1.15,
                            [f"0.56*math.cos({angle})", "0.52+variable.particle_random_2*0.44", f"0.56*math.sin({angle})"],
                            [0, -1.72, 0], count=5, drag=0.7, tint=[1, 1, 1, edge],
                            spin=(angle, "variable.particle_random_3*280-140"))


def strip(doc):
    doc["minecraft:block"]["components"].pop(ACTION, None)
    return doc


def generate(check=False):
    with ZipFile(SOURCE) as original_pack:
        for item in ("apple", "apple_golden", "egg", *ROOTS, "feather"):
            path = RP / "textures/particle" / ("mzc_orchard_" + item + ".png")
            sprite = original_pack.read("textures/items/" + item + ".png")
            if check:
                assert path.read_bytes()==sprite, path
            else:
                save(path, sprite)
    for key in HINTS:
        path = BP / "blocks" / (key + ".json")
        original = read(path)
        doc = strip(deepcopy(original))
        block = doc["minecraft:block"]
        assert block["description"]["states"] == {"mzc:turn": [0, 1, 2, 3]}, key
        block["components"][ACTION] = {}
        if check:
            assert doc == original, key
        else:
            save(path, doc)
    effects = dict(sprites())
    for name, data in effects.items():
        dest = RP / "particles" / ("orchard_" + name + ".json")
        if check:
            assert read(dest) == data, name
        else:
            save(dest, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(f"Orchard: {len(HINTS)} displays, {len(effects)} particle effects, no new block states")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
