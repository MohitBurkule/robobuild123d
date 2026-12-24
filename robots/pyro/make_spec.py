"""Writes spec.json from the masters in pyro.py: `python3 robots/pyro/make_spec.py`."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pyro as K  # noqa: E402

BLACK, DARK, SILVER, CLEAR, BLUE, CREAM = "#24262a", "#1b1d20", "#b9bcc0", "#9fc4bb", "#1f45b5", "#d9cfae"
SOURCE = {"robot": "Pyro", "source": "https://aws.fandom.com/wiki/Pyro (AWS 71 event photo in reference/, sizes solved in reference/MEASURED.md)"}
MOTOR_URL = "https://palmbeachbots.com/products/repeat-2004-brushless-150g-fairyweight-motor"


def at(x, y, z):
    """Robot coordinates to spec coordinates (wheel centres at z = 0)."""
    return [round(x, 4), round(y, 4), round(z - K.WHEEL_R, 4)]


def made(pid, kind, part, material, process, color, **kw):
    return {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "at": at(*kw.pop("origin", (0, 0, 0))), "rot": kw.pop("rot", [0, 0, 0]),
            "shape": {"type": "model", "file": "pyro.py", "params": {"part": part}}, **kw}


def cots(pid, kind, cid, pos, rot=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": at(*pos), "rot": list(rot), **kw}


def parts():
    nylon = {"material": "nylon", "process": "fdm", "color": BLACK, "solid_fraction": 1.0}
    axis = (K.AXIS_Y, K.AXIS_Z)
    turning = {"parent": "disc", "rotates_with": "disc"}
    open_air = "as on the real robot: the outrunner stands in the open between the uprights"
    turn = K.BOLT_AT - 90.0
    out = [
        made("tub", "structure", "tub", print_orientation="+z", label="one-piece tub: body, two wedge pods, drive cradles", **nylon),
        made("lid", "structure", "lid", print_orientation="-z", serviceable=True, label="screwed deck, carries the switch and the name block", **nylon),
        made("arm", "structure", "arm", print_orientation="-x", label="left upright, the weapon motor bolts to it", **{**nylon, "color": CLEAR}),
        made("carrier", "structure", "carrier", print_orientation="+x", label="right upright with the outboard bearing", **nylon),
        made("block", "other", "block", print_orientation="+x", label="blue name block, props the robot when it lands upside down", **{**nylon, "color": BLUE}),
        made("disc", "weapon", "disc", "steel", "laser", SILVER, secondary_ops=["countersink"], origin=(K.DISC_X, *axis), rotates_with="disc",
             weapon={"kind": "disc", "motor": "weapon_motor_stator", "cells": 2, "reduction": 1.0, "spin_axis": [1, 0, 0], "teeth": 2, "supported_both_ends": True},
             joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": at(K.DISC_X, *axis), "min": 0, "max": 360, "default": 0}, label="2 mm disc, two teeth, two windows"),
        cots("weapon_motor_stator", "weapon_motor", "repeat_2004_stator", (K.WM_X, *axis), (turn, 0, 0), rotates_with="fixed", scale_mass_g=8.1, mass_source=MOTOR_URL,
             exposed=True, exposed_reason=open_air),
        cots("weapon_motor_can", "other", "repeat_2004_can", (0, 0, 0), (turn, 0, 0), role="rotor", drive="motor_is_hub", scale_mass_g=8.1, mass_source=MOTOR_URL,
             exposed=True, exposed_reason=open_air, **turning) | {"at": [round(K.WM_X - K.DISC_X, 4), 0, 0]},
        made("hub", "other", "hub", "aluminium", "turned", SILVER, label="collar between disc and bearing", **turning) | {"at": [0, 0, 0]},
        made("bearing", "bearing", "bearing", "steel", "cots", "#8d9096", stock="F683ZZ", designation="F683ZZ", origin=(K.BRG["x0"], *axis), rotates_with="fixed"),
        cots("battery", "battery", "lipo_2s_180_turnabot", K.PACK_AT, retained="pocket", retained_reason="tub walls and a rib round it, a blade of the bolted lid on top"),
        cots("rx", "esc", "bbb_malenki_nano", K.RX_AT, retained="pocket", retained_reason="lies on the floor under the pack, which presses it down"),
        cots("wesc", "esc", "bbb_brushless_esc_20a", K.ESC_AT, retained="pocket", retained_reason="ribs on all four sides, a blade of the bolted lid on top"),
        cots("switch", "switch", "switch_bbb_ant_rvrn2", (*K.SWITCH_AT, K.DECK_Z - K.LID_T + .3 - 1.75), tool_free=True, marked=True, label="OFF/ON slide switch", off_dir=[-1, 0, 0], retained="screws"),
    ]
    for s, k in ((1, "r"), (-1, "l")):
        rot = [0, 0, 0 if s > 0 else 180]
        out += [cots(f"drive_{k}", "motor", "bbb_n10_1000rpm", (s * K.MOTOR_X, K.WHEEL_Y, K.WHEEL_R), rot, retained="pocket",
                     retained_reason="printed cradle round it, a blade of the bolted lid on top"),
                made(f"wheel_{k}", "wheel", "wheel", "pla", "fdm", CREAM, origin=(s * K.WHEEL_X, K.WHEEL_Y, K.WHEEL_R), rot=rot, print_orientation="+x",
                     label="22 mm wheel, printed D-bore hub, cream dimpled silicone tyre"),
                made(f"guard_{k}", "armor", f"guard_{k}", print_orientation="-x" if s > 0 else "+x", label="side guard with rail and wheel fender", **nylon),
                made(f"fork_{k}", "fork", f"fork_{k}", print_orientation="+x", label="ground fork, replaceable", **nylon)]
    return out


def screw(fid, key, pos, d, through, into, reason, **kw):
    big = K.SCREWS[key]["fastener"].startswith("M3")
    head = "countersunk" if K.SCREWS[key]["head"] == "csk" else "button"
    return {"id": fid, "designation": K.SCREWS[key]["fastener"], "at": at(*pos), "dir": d, "through": through, "threads_into": into, "head": head,
            "tool": "hex2" if big else "hex1.3", "removable": True, "hole": {**K.record(key), **kw.pop("hole", {})}, "reason": reason, "material": "steel", **kw}


def fasteners():
    f = []
    up, down = [0, 0, 1], [0, 0, -1]
    for s, k in ((1, "r"), (-1, "l")):
        for i, (x, y) in enumerate(K.LID_SCREWS):
            f.append(screw(f"fs_lid_{k}{i}", "lid", (s * x, y, K.top_at(y)), down, ["lid"], "tub", "the lid drops on along z"))
        for i, (y, z) in enumerate(K.SIDE_SCREWS):
            f.append(screw(f"fs_side_{k}{i}", "side", (s * K.panel_x(y), y, z), [-s, 0, 0], [f"guard_{k}"], "tub", "side screw of the guard, where the photo shows it"))
        x, y = K.RAIL_SCREW
        f.append(screw(f"fs_rail_{k}", "rail", (s * x, y, K.slope(y) + .05), down, [f"guard_{k}"], "tub", "top screw of the rail, where the photo shows it"))
        for i, y in enumerate(K.FORK_SCREWS):
            f.append(screw(f"fs_fork_{k}{i}", "fork", (s * K.FORK_X, y, K.BELLY + .9), up, ["tub"], f"fork_{k}", "from below, hidden as on the real robot"))
    for name, foot in (("arm", K.FOOT_L), ("carrier", K.FOOT_R)):
        for i, (x, y) in enumerate(foot["screws"]):
            f.append(screw(f"fs_{name}_{i}", "foot", (x, y, K.BELLY + K.HEAD_K), up, ["tub"], name, "the upright stands on its foot; screws pull it down from below"))
    for i, (y, z) in enumerate(K.bolt_circle()):
        f.append(screw(f"fs_stator_{i}", "stator", (K.BASE_X - K.ARM_T, K.AXIS_Y + y, K.AXIS_Z + z), [1, 0, 0], ["arm"], "weapon_motor_stator", "the motor's own three taps on a 15 mm circle"))
        f.append(screw(f"fs_disc_{i}", "disc", (K.DISC_X, K.AXIS_Y + y, K.AXIS_Z + z), [-1, 0, 0], ["disc"], "weapon_motor_can", "the bell's own three taps on a 15 mm circle", access_before=["carrier"]))
    for i, (x, y) in enumerate(K.BLOCK_SCREWS):
        f.append(screw(f"fs_block_{i}", "block", (x, y, K.DECK_Z - K.LID_T), up, ["lid"], "block", "from under the lid before it goes on"))
    for i, s in enumerate((-1, 1)):
        f.append(screw(f"fs_switch_{i}", "switch", (K.SWITCH_AT[0] + s * K.SWITCH_PITCH / 2, K.SWITCH_AT[1], K.DECK_Z - K.LID_T + .8), down, ["switch"], "lid", "switch ears bolted on the lid"))
    return f


def con(a, b, method, reason, **kw):
    return {"a": a, "b": b, "method": method, "reason": reason, **kw}


def connections():
    key = {"mechanical_key": True}
    c = [con("lid", "tub", "screw", "six M2 screws into posts of the tub, spread round the body and both pods"),
         con("arm", "tub", "screw", "foot of the upright in a fitted pocket of the pod, four M2 screws from below"),
         con("carrier", "tub", "screw", "foot of the upright in a fitted pocket of the pod, four M2 screws from below"),
         con("block", "lid", "screw", "two M2 screws from under the lid"),
         con("weapon_motor_stator", "arm", "screw", "three M3 screws clamp the motor base on the upright"),
         con("disc", "weapon_motor_can", "screw", "three countersunk M3 screws clamp the disc on the bell face"),
         con("hub", "disc", "screw", "collar on the motor shaft held against the disc by its grub screw and the bearing's inner ring"),
         con("hub", "weapon_motor_can", "press_fit", "collar pushed on the 3 mm motor shaft, grub screw locked with threadlock", interference_mm=0.05, **key),
         con("bearing", "carrier", "press_fit", "F683 pressed in from the disc side, its flange on the shoulder", interference_mm=0.05, **key),
         con("bearing", "weapon_motor_can", "shaft", "inner ring on the 3 mm motor shaft: the rotor's support beside the disc"),
         con("battery", "tub", "interlock", "pack lies between body walls and a printed rib", **key),
         con("battery", "lid", "interlock", "a blade under the bolted lid ends 0.1 mm above the pack", **key),
         con("rx", "tub", "interlock", "board lies on the floor between the body walls", **key),
         con("rx", "battery", "interlock", "the pack lies on the board and keeps it on the floor", **key),
         con("wesc", "tub", "interlock", "board lies on the floor between four ribs", **key),
         con("wesc", "lid", "interlock", "a blade under the bolted lid ends just above the board", **key),
         con("switch", "lid", "screw", "two M2 screws through the switch's ears into bosses under the lid")]
    for k in "rl":
        c += [con(f"guard_{k}", "tub", "screw", "two side screws and one rail screw"),
              con(f"fork_{k}", "tub", "screw", "heel in a fitted slot of the pod, two M2 screws from below"),
              con(f"drive_{k}", "tub", "interlock", "gearmotor sits in a printed cradle, open only at the top", **key),
              con(f"drive_{k}", "lid", "interlock", "a blade under the bolted lid closes the cradle", **key),
              con(f"wheel_{k}", f"drive_{k}", "press_fit", "D bore pushed on the 3 mm D shaft: the flat carries the torque", interference_mm=0.1, **key)]
    return c


def wires():
    return []


def way_out(ids, reason, *moves):
    return {"parts": ids, "path": [list(v) for v in moves], "reason": reason}


def spec():
    return {
        "name": "pyro", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller", "generator": "make_spec.py", "can_run_inverted": False,
        "proven_design": SOURCE, "reference_copy": SOURCE,
        "parts": parts(), "fasteners": fasteners(), "wires": wires(), "connections": connections(),
        "allow_overlap": [{"a": "bearing", "b": "weapon_motor_can", "max_depth_mm": 0.15, "reason": "running fit: the catalogue draws the 3 mm shaft slightly thick"},
                          {"a": "hub", "b": "weapon_motor_can", "max_depth_mm": 0.15, "reason": "press fit on the 3 mm shaft"},
                          *({"a": f"drive_{k}", "b": f"wheel_{k}", "max_depth_mm": 0.6, "reason": "round catalogue shaft in the hub's D bore"} for k in "rl")],
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "AFHDS 2A (Malenki-Nano)", "cells": 2, "indicator": "rx"},
        "weapon_lock": {"type": "external_pin", "note": "pin through a window of the disc against the right upright; a pit tool, removed before the fight"},
        "modules": [{"id": "weapon_unit", "root": "arm", "parts": ["weapon_motor_stator", "weapon_motor_can", "disc", "hub", "bearing", "carrier"], "note": "both uprights with motor and disc lift out as one"},
                    *({"id": f"drive_unit_{k}", "root": f"drive_{k}", "parts": [f"wheel_{k}"], "note": "gearmotor with its wheel pushed on"} for k in "rl")],
        "teardown": [],
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
                   {"id": "c_footprint", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
        "reference": [{"image": "reference/pyro.aws71.webp", "mask": "reference/pyro.aws71_mask.png", "view": "iso", "approximate": True}],
    }


if __name__ == "__main__":
    (HERE / "spec.json").write_text(json.dumps(spec(), indent=1) + "\n")
    print("wrote", HERE / "spec.json")
