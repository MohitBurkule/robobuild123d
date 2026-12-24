"""Writes spec.json from the masters in pyro.py: `python3 robots/pyro/make_spec.py`."""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import flames as F  # noqa: E402
import pyro as K  # noqa: E402
sys.path.append(str(HERE.parents[1]))
from robot.specgen import buyer, connector, maker, shifted, tidy, write_spec  # noqa: E402

BLACK, DARK, SILVER, CLEAR, BLUE, CREAM = "#24262a", "#1b1d20", "#b9bcc0", "#9fc4bb", "#1f45b5", "#d9cfae"
PAINT = {"card": "#30383c", "crimson": "#b2344a", "orange": "#ea5a40", "yellow": "#dcc43a"}     # the flame cards, as in the photo
SOURCE = {"robot": "Pyro", "source": "https://aws.fandom.com/wiki/Pyro (AWS 71 event photo in reference/, sizes solved in reference/MEASURED.md)"}
SHOWS = "extrusion strokes and layer steps run across the whole {} guard's rail out to its tip"
PRINTED = {f"guard_{k}": {"photo": "pyro.aws71.webp", "shows": SHOWS.format(side)} for k, side in (("r", "right"), ("l", "left"))}
MOTOR_URL = "https://palmbeachbots.com/products/repeat-2004-brushless-150g-fairyweight-motor"


at = shifted((0, 0, -K.WHEEL_R))      # robot coordinates to spec coordinates (wheel centres at z = 0)
made = maker("pyro.py", "part", "material", "process", "color", order="id kind material process color at rot shape *", at_as=at,
             rot_as=tidy)
drawn = maker("flames.py", "part", "material", "process", "color", order="id kind material process color at rot shape *", at_as=at, rot_as=tidy)
cots = buyer("at", "rot", at_as=at, rot_as=tidy)


def parts():
    nylon = {"material": "nylon", "process": "fdm", "color": BLACK, "solid_fraction": 1.0}
    axis = (K.AXIS_Y, K.AXIS_Z)
    turning = {"parent": "disc", "rotates_with": "disc"}
    open_air = "as on the real robot: the outrunner stands in the open between the uprights"
    turn = K.BOLT_AT - 45.0                             # the catalogue draws the first tap at 45 degrees
    out = [
        made("tub", "structure", "tub", print_orientation="+z", label="one-piece tub: body, two wedge pods, drive cradles", **nylon),
        made("lid", "structure", "lid", print_orientation="-z", serviceable=True, label="screwed deck, carries the switch and the name block", **nylon),
        made("arm", "structure", "arm", print_orientation="-x", label="left upright, the weapon motor bolts to it", **{**nylon, "color": CLEAR}),
        made("carrier", "structure", "carrier", print_orientation="+x", label="right upright with the outboard bearing", **nylon),
        made("block", "other", "block", print_orientation="+x", label="blue name block, props the robot when it lands upside down", **{**nylon, "color": BLUE}),
        made("disc", "weapon", "disc", "steel", "laser", SILVER, secondary_ops=["countersink"], origin=(K.DISC_X, *axis), rotates_with="disc",
             weapon={"kind": "disc", "motor": "weapon_motor_stator", "cells": 2, "reduction": 1.0, "spin_axis": [1, 0, 0], "teeth": 2, "supported_both_ends": True},
             joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": at(K.DISC_X, *axis), "min": 0, "max": 360, "default": 0}, label="2 mm disc, two teeth, two windows"),
        cots("weapon_motor_stator", "weapon_motor", "repeat_2004_stator", (K.WM_X, *axis), (turn + 120.0, 0, 0), ports={"phases": [-6.4, -7.99, 13.16]}, rotates_with="fixed", scale_mass_g=8.1, mass_source=MOTOR_URL,
             exposed=True, exposed_reason=open_air),
        cots("weapon_motor_can", "other", "repeat_2004_can", (0, 0, 0), (turn, 0, 0), role="rotor", drive="motor_is_hub", scale_mass_g=8.1, mass_source=MOTOR_URL,
             exposed=True, exposed_reason=open_air, **turning) | {"at": [round(K.WM_X - K.DISC_X, 4), 0, 0]},
        made("hub", "other", "hub", "aluminium", "turned", SILVER, secondary_ops=["drilled"], label="collar between disc and bearing", **turning) | {"at": [0, 0, 0]},
        made("bearing", "bearing", "bearing", "steel", "cots", "#8d9096", stock="F683ZZ", designation="F683ZZ", origin=(K.BRG["x0"], *axis), rotates_with="fixed"),
        cots("battery", "battery", "lipo_2s_180_turnabot", K.PACK_AT, (0, 0, 180), retained="pocket", retained_reason="tub walls and a rib round it, a blade of the bolted lid on top"),
        cots("rx", "esc", "bbb_malenki_nano", K.RX_AT, (0, 0, 90), retained="pocket", retained_reason="lies on the floor between wall, ribs and pod, the weapon ESC on a foam pad above it"),
        cots("wesc", "esc", "bbb_brushless_esc_20a", K.ESC_AT, (0, 0, 90), retained="pocket", retained_reason="cage of ribs under the bolted lid, foam pad and receiver below"),
        cots("switch", "switch", "switch_bbb_ant_rvrn2", (*K.SWITCH_AT, K.DECK_Z - 1.75), tool_free=True, marked=True, label="OFF/ON slide switch", off_dir=[1, 0, 0], retained="screws"),
    ]
    def insert(pid, x, y, z):
        return cots(pid, "insert", "heatset_m2", (x, y, z), retained="press_fit")
    out += [insert(f"ins_{n}_{i}", x, y, K.SEAT + K.INSERT_L / 2) for n, foot in (("arm", K.FOOT_L), ("carrier", K.FOOT_R)) for i, (x, y) in enumerate(foot["screws"])]
    for s, k in ((1, "r"), (-1, "l")):
        out += [insert(f"ins_fork_{k}{i}", s * K.FORK_X, y, K.FORK_SEAT + K.INSERT_L / 2) for i, y in enumerate(K.FORK_SCREWS)]
        out.append(insert(f"ins_rail_{k}", s * K.RAIL_SCREW[0], K.RAIL_SCREW[1], K.LUG_Z - K.INSERT_L / 2))
        rot = [0, 0, 0 if s > 0 else 180]
        out += [cots(f"drive_{k}", "motor", "bbb_n10_1000rpm", (s * K.MOTOR_X, K.WHEEL_Y, K.WHEEL_R), rot, retained="pocket",
                     retained_reason="printed cradle round it, a blade of the bolted lid on top"),
                made(f"wheel_{k}", "wheel", "wheel", "pla", "fdm", CREAM, origin=(s * K.WHEEL_X, K.WHEEL_Y, K.WHEEL_R), rot=rot, print_orientation="+x",
                     label="22 mm wheel, printed D-bore hub, cream dimpled silicone tyre"),
                made(f"guard_{k}", "armor", f"guard_{k}", print_orientation="-x" if s > 0 else "+x", label="side guard with rail and wheel fender", **nylon),
                made(f"fork_{k}", "fork", f"fork_{k}", print_orientation="+x", label="ground fork, replaceable", **nylon)]
    for pid in F.PARTS:
        pieces = len(F.build(pid).solids())
        out.append(drawn(pid, "other", pid, "tape", "laser", PAINT[pid.split("_")[1]], retained="adhesive", label="painted flame card on the wedge",
                         **({"solids": pieces, "solids_reason": "separate painted areas of one card, cut through by the fork"} if pieces > 1 else {})))
    return out


def hole(key, deep):
    """Hole record: the grip counts from the outer surface, so a sunk head adds its depth."""
    rec = {**K.record(key)}
    if deep:
        rec["cbore_depth"], rec["grip"] = round(deep, 3), round(rec["grip"] + deep, 3)
    if rec.get("into") == "insert":
        rec["insert_len"], rec["insert_depth"] = K.INSERT_L, K.INSERT_L + K.GAP
    return rec


def screw(fid, key, pos, d, through, into, reason, **kw):
    head = "countersunk" if K.SCREWS[key]["head"] == "csk" else "button"
    return {"id": fid, "designation": K.SCREWS[key]["fastener"], "at": at(*pos), "dir": d, "through": through, "threads_into": into, "head": head,
            "tool": {"M3": "hex2", "M2.5": "hex1.5"}.get(K.SCREWS[key]["fastener"].split("x")[0], "hex1.3"), "removable": True, "hole": hole(key, kw.pop("deep", 0)), "reason": reason, "material": "steel", **kw}


def fasteners():
    f = []
    up, down = [0, 0, 1], [0, 0, -1]
    for s, k in ((1, "r"), (-1, "l")):
        for i, ((x, y), lean) in enumerate(zip(K.LID_SCREWS, K.LID_LEAN)):
            a = math.radians(lean)
            f.append(screw(f"fs_lid_{k}{i}", "lid", (s * x, y, K.top_at(y)), [0, round(-math.sin(a), 6), round(-math.cos(a), 6)], ["lid"], "tub", "the lid drops on along z"))
        for i, (y, z) in enumerate(K.SIDE_SCREWS):
            f.append(screw(f"fs_side_{k}{i}", "side", (s * K.panel_x(y), y, z), [-s, 0, 0], [f"guard_{k}"], "tub", "side screw of the guard, where the photo shows it"))
        x, y = K.RAIL_SCREW
        f.append(screw(f"fs_rail_{k}", "rail", (s * x, y, K.LUG_Z + K.RAIL_GRIP), down, [f"guard_{k}"], f"ins_rail_{k}", "top screw of the rail, where the photo shows it"))
        for i, y in enumerate(K.FORK_SCREWS):
            f.append(screw(f"fs_fork_{k}{i}", "fork", (s * K.FORK_X, y, K.BELLY + K.HEAD_K), up, ["tub"], f"ins_fork_{k}{i}", "from below, hidden as on the real robot", deep=K.HEAD_K))
    for name, foot in (("arm", K.FOOT_L), ("carrier", K.FOOT_R)):
        for i, (x, y) in enumerate(foot["screws"]):
            f.append(screw(f"fs_{name}_{i}", "foot", (x, y, K.BELLY + K.HEAD_K), up, ["tub"], f"ins_{name}_{i}", "the upright stands on its foot; screws pull it down from below", deep=K.HEAD_K))
    for i, (y, z) in enumerate(K.bolt_circle()):
        f.append(screw(f"fs_stator_{i}", "stator", (K.BASE_X - K.ARM_T, K.AXIS_Y + y, K.AXIS_Z + z), [1, 0, 0], ["arm"], "weapon_motor_stator", "the motor's own three taps on a 15 mm circle"))
        f.append(screw(f"fs_disc_{i}", "disc", (K.DISC_X, K.AXIS_Y + y, K.AXIS_Z + z), [-1, 0, 0], ["disc"], "weapon_motor_can", "the bell's own three taps on a 15 mm circle", access_before=["hub", "bearing", "carrier"]))
    for i, s in enumerate((-1, 1)):
        f.append(screw(f"fs_switch_{i}", "switch", (K.SWITCH_AT[0] + s * K.SWITCH_PITCH / 2, K.SWITCH_AT[1], K.DECK_Z + K.SWITCH_EAR), down, ["switch"], "lid", "switch ears bolted on the lid"))
    return f


con = connector()


def connections():
    key = {"mechanical_key": True}
    c = [con("lid", "tub", "screw", "six M2 screws into posts of the tub, spread round the body and both pods"),
         con("arm", "tub", "interlock", "foot of the upright in a fitted pocket of the pod, four M2 screws from below into its inserts", **key),
         con("carrier", "tub", "interlock", "foot of the upright in a fitted pocket of the pod, three M2 screws from below into its inserts", **key),
         con("block", "lid", "glue", "epoxy on the whole foot of the block, two pegs through the lid take the side load", **key),
         con("weapon_motor_stator", "arm", "screw", "three M2.5 screws clamp the motor base on the upright"),
         con("disc", "weapon_motor_can", "screw", "three countersunk M3 screws clamp the disc on the bell face"),
         con("hub", "weapon_motor_can", "press_fit", "collar pushed on the 3 mm motor shaft, grub screw locked with threadlock", interference_mm=0.05, **key),
         con("bearing", "carrier", "press_fit", "F683 pressed in from the disc side, its flange on the shoulder", interference_mm=0.05, **key),
         con("bearing", "weapon_motor_can", "shaft", "inner ring on the 3 mm motor shaft: the rotor's support beside the disc"),
         con("battery", "tub", "interlock", "pack lies between the body walls, a printed rib and the motor cradles", **key),
         con("battery", "lid", "interlock", "a blade under the bolted lid ends 0.1 mm above the pack", **key),
         con("rx", "tub", "interlock", "board lies on the floor between the body walls", **key),
         con("rx", "wesc", "tape", "0.2 mm double sided foam pad between the boards; the lid's cage presses the pair on the floor", **key),
         con("wesc", "lid", "interlock", "cage of ribs under the bolted lid holds the board on four sides and from above", **key),
         con("switch", "lid", "screw", "two M2 screws through the switch's ears into bosses under the lid")]
    c += [con(f"ins_{n}_{i}", n, "press_fit", "heat-set insert melted into the foot from below", interference_mm=0.1, **key) for n, foot in (("arm", K.FOOT_L), ("carrier", K.FOOT_R)) for i in range(len(foot["screws"]))]
    c += [con(pid, "tub", "glue", "painted paper glued flat on the slope of the pod; decoration, carries no load") for pid in F.PARTS]
    for k in "rl":
        c += [con(f"ins_fork_{k}{i}", f"fork_{k}", "press_fit", "heat-set insert melted into the heel from below", interference_mm=0.1, **key) for i in range(len(K.FORK_SCREWS))]
        c += [con(f"ins_rail_{k}", "tub", "press_fit", "heat-set insert melted into the lug from above", interference_mm=0.1, **key),
              con(f"guard_{k}", "tub", "screw", "two side screws and one rail screw"),
              con(f"fork_{k}", "tub", "interlock", "heel seated in a fitted slot of the pod, two M2 screws from below into its inserts", **key),
              con(f"drive_{k}", "tub", "interlock", "gearmotor sits in a printed cradle, open only at the top", **key),
              con(f"drive_{k}", "lid", "interlock", "a blade under the bolted lid closes the cradle", **key),
              con(f"wheel_{k}", f"drive_{k}", "press_fit", "D bore pushed on the 3 mm D shaft: the flat carries the torque", interference_mm=0.1, **key)]
    return c


def wires():
    def w(wid, a, b, kind, awg, via=(), **kw):
        return {"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 6.0, "via": [at(*v) for v in via], **kw}
    lane, low = -17.5, 8.0                             # between the pack and the weapon slot
    return [w("w_bat_sw", "battery.jst_rcy", "switch.in", "power", 22, connector="2 mm bullet"),
            w("w_sw_wesc", "switch.out", "wesc.bat", "power", 22),
            w("w_sw_rx", "switch.out", "rx.bat", "power", 26),
            w("w_rx_l", "rx.m2", "drive_l.terminals", "motor", 26, connector="2 mm bullet"),
            w("w_rx_r", "rx.m1", "drive_r.terminals", "motor", 26, [(11.4, -20, 12), (3, -36, 14.4)], connector="2 mm bullet"),
            w("w_rx_wesc", "rx.wpn", "wesc.rx", "signal", 30, [(27.4, -10, 7), (27.4, -27, 7)]),
            w("w_wesc_wm", "wesc.motor", "weapon_motor_stator.phases", "motor", 22, [(10.6, lane, low), (-9, lane, low), (-22, -15.8, low), (-15.6, -13.5, low), (-15.2, -4, 7.5), (-15.2, -1.5, 9.5)], connector="2 mm bullet")]


def way_out(ids, reason, *moves):
    return {"parts": ids, "path": [list(v) for v in moves], "reason": reason}


def spec():
    return {
        "name": "pyro", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller", "generator": "make_spec.py", "can_run_inverted": False,
        "proven_design": SOURCE, "reference_copy": {**SOURCE, "printed_front": PRINTED},
        "parts": parts(), "fasteners": fasteners(), "wires": wires(), "connections": connections(),
        "allow_overlap": [{"a": "bearing", "b": "weapon_motor_can", "max_depth_mm": 0.15, "reason": "running fit: the catalogue draws the 3 mm shaft slightly thick"},
                          {"a": "hub", "b": "weapon_motor_can", "max_depth_mm": 0.15, "reason": "press fit on the 3 mm shaft"},
                          *({"a": f"drive_{k}", "b": f"wheel_{k}", "max_depth_mm": 0.6, "reason": "round catalogue shaft in the hub's D bore"} for k in "rl")],
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "AFHDS 2A (Malenki-Nano)", "cells": 2, "indicator": "rx"},
        "weapon_lock": {"type": "external_pin", "note": "pin through a window of the disc against the right upright; a pit tool, removed before the fight"},
        "modules": [{"id": "weapon_unit", "root": "arm", "parts": ["weapon_motor_stator", "weapon_motor_can", "disc", "hub", "bearing", "carrier"], "note": "both uprights with motor and disc lift out as one"},
                    *({"id": f"drive_unit_{k}", "root": f"drive_{k}", "parts": [f"wheel_{k}"], "note": "gearmotor with its wheel pushed on"} for k in "rl")],
        "teardown": [*(way_out([*first, "disc", "hub", "bearing", "carrier", *(p["id"] for p in parts() if p["id"].startswith("ins_carrier"))], reason, (0, 0, 1))
                       for first, reason in ((["weapon_motor_stator", "weapon_motor_can"], "motor, disc and right upright lift out as one once the foot screws are out"),
                                             ([], "the same after the motor has gone with the left upright: disc and collar hang on the right upright's bearing"))),
                     *(way_out([f"drive_{k}", f"wheel_{k}"], "the wheel is pushed on the shaft; both lift out of the open cradle together", (0, 0, 1)) for k in "rl")],
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
                   {"id": "c_footprint", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
        "reference": [{"image": "reference/pyro.aws71.webp", "mask": "reference/pyro.aws71_mask.png", "view": "iso", "approximate": True}],
    }


if __name__ == "__main__":
    write_spec(HERE, spec(), end="\n")
