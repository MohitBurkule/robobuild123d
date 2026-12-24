"""Writes spec.json from the masters in buzzkill.py: `python3 robots/buzzkill/make_spec.py`."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import buzzkill as K  # noqa: E402

BLACK, DARK, SILVER, STEEL, CLEAR = "#17191b", "#26292c", "#b9bcc0", "#a9adb2", "#bfe3cf"
SOURCE = {"robot": "Buzz Kill v2", "source": "AWS 77 event photo in reference/, shell sizes solved from six photos (reference/MEASURED.md)"}


def at(x, y, z):
    """Robot coordinates to spec coordinates (wheel centres at z = 0)."""
    return [round(x, 4), round(y, 4), round(z - K.AXLE_Z, 4)]


def made(pid, kind, part, material, process, color, **kw):
    return {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "at": at(*kw.pop("origin", (0, 0, 0))), "rot": kw.pop("rot", [0, 0, 0]),
            "shape": {"type": "model", "file": "buzzkill.py", "params": {"part": part}}, **kw}


def cots(pid, kind, cid, pos, rot=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": at(*pos), "rot": list(rot), **kw}


def parts():
    sharp = "tough nylon print; the corners left square are locating ribs and screw posts off the weapon load path, the shell's own corners are rounded"
    nylon = {"material": "nylon", "process": "fdm", "color": BLACK, "solid_fraction": 1.0, "sharp_corners_ok": sharp}
    axis = (K.WPN_Y, K.WPN_Z)
    turning = {"parent": "disc", "rotates_with": "disc"}

    def rel(x):
        return [round(x, 4), 0.0, 0.0]
    out = [
        made("tub", "structure", "tub", print_orientation="+x", label="one-piece faceted shell with motor boss and toe blocks", **nylon),
        made("lid", "structure", "lid", print_orientation="-z", label="top plate with grooves; blades under it hold motors, pack and boards", **nylon),
        made("disc", "weapon", "disc", "aluminium", "cnc", SILVER, alloy="7075-T6", origin=(0, *axis),
             weapon={"kind": "disc", "spin_axis": [1, 0, 0], "teeth": 4, "cells": 2, "reduction": 1.0, "motor": "weapon_motor_stator", "supported_both_ends": False},
             joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": at(K.WM_X, *axis), "min": 0, "max": 360, "default": 0}, rotates_with="disc",
             label="8 mm claw disc, a cup over the motor bell"),
        cots("weapon_motor_stator", "weapon_motor", "bbb_be1806_2300kv__fixed", (K.WM_X, *axis), (270 - K.SCREW_ANGLE, 0, 180), rotates_with="fixed", exposed=True,
             exposed_reason="as on the real robot: the BE1806 stands in the open weapon slot, bolted to the boss on the right toe"),
        cots("weapon_motor_can", "other", "bbb_be1806_2300kv__bell", (0, 0, 0), (180, 0, 180), role="rotor", exposed=True,
             exposed_reason="outrunner bell with the claw disc round it, as in every photo", **turning) | {"at": rel(K.WM_X)},
        {"id": "motor_shaft", "kind": "shaft", "material": "steel", "process": "cots", "stock": "BE1806 2 mm rotor shaft", "color": STEEL,
         "shape": {"type": "cylinder", "radius": 1.0, "height": SHAFT[1] - SHAFT[0]}, "shaft_of": "weapon_motor_can", "at": rel(sum(SHAFT) / 2), "rot": [0, 90, 0], **turning},
        made("hoop", "other", "hoop", "nylon", "molded", CLEAR, origin=(0, K.HOOP_Y, K.HOOP_Z1), rot=[90 + K.HOOP_LEAN, 0, 0],
             label="self-righting hoop: 2 mm extruded nylon line, warmed and bent"),
        cots("battery", "battery", "lipo_2s_180_turnabot", K.PACK_AT, (0, 0, 180), retained="pocket", retained_reason="rear wall of the slot, motor cradles and end posts round it, a blade of the bolted lid on top"),
        cots("rx", "esc", "bbb_malenki_nano", K.RX_AT, (0, 0, 90), retained="pocket", retained_reason="ribs on all four sides, a blade of the bolted lid on top"),
        cots("wesc", "esc", "bbb_brushless_esc_20a", K.ESC_AT, (0, 0, 90), retained="pocket", retained_reason="ribs on all four sides, a blade of the bolted lid on top"),
        cots("switch", "switch", "switch_bbb_ant_rvrn2", (0, K.SWITCH_Y, K.SWITCH_Z), tool_free=True, marked=True, label="OFF/ON slide switch", off_dir=[-1, 0, 0], retained="screws"),
    ]
    for s, k in ((1, "r"), (-1, "l")):
        turn = [0, 0, 0 if s > 0 else 180]
        out += [cots(f"drive_{k}", "motor", "bbb_n10_1000rpm", (s * K.MOTOR_X, K.AXLE_Y, K.AXLE_Z), turn, retained="pocket",
                     retained_reason="printed cradle on five sides, a blade of the bolted lid on top"),
                cots(f"wheel_{k}", "wheel", "durahubs_25", (s * K.WHEEL_X, K.AXLE_Y, K.AXLE_Z), [90, 0, turn[2]]),
                made(f"fork_{k}", "fork", f"fork_{k}", print_orientation="-x" if s > 0 else "+x", label="ground fork", **nylon),
                *(cots(f"nut_fork_{k}{i}", "nut", "nut_m2", (s * (K.FORK_X1 - K.FORK_T - NUT_H / 2), *p), (0, 90, 0)) for i, p in enumerate(K.FORK_BOLTS))]
    return out


SHAFT = (K.BELL_X - 1.0, K.WM_X + K.BE["half"])
NUT_H = 1.6
TOOL = "hex1.3"


def screw(fid, key, pos, d, through, into, reason, **kw):
    return {"id": fid, "designation": K.SCREWS[key]["fastener"], "at": at(*pos), "dir": d, "through": through, "threads_into": into, "head": "button",
            "tool": TOOL, "removable": True, "hole": {**K.record(key), **kw.pop("hole", {})}, "reason": reason, "material": "steel", **kw}


def fasteners():
    f = []
    for s, k in ((1, "r"), (-1, "l")):
        for i, (x, y) in enumerate(K.LID_SCREWS):
            f.append(screw(f"fs_lid_{k}{i}", "lid", (s * x, y, K.Z_TOP), [0, 0, -1], ["lid"], "tub", "lid screws where the photo shows them; the lid drops on along z"))
        for i, (y, z) in enumerate(K.FORK_BOLTS):
            f.append(screw(f"fs_fork_{k}{i}", "fork", (s * (K.SLOT_X + K.FORK_SEAT), y, z), [-s, 0, 0], ["tub", f"fork_{k}"], f"nut_fork_{k}{i}",
                           "bolt from outside through the toe, as the hole in the left toe of the AWS 76 photos shows", hole={"nut_fit": "surface"}))
            f[-1]["hole"].pop("cbore_depth")           # the access well starts on a slanted face: it has no one depth
    for i, (y, z) in enumerate(K.stator_holes()):
        f.append(screw(f"fs_stator_{i}", "stator", (K.BOSS_FACE, y, z), [-1, 0, 0], ["tub"], "weapon_motor_stator", "the BE1806's own 12/16 mm base pattern, turned as in the photo"))
    for k, (y, z) in enumerate(K.bell_holes()):
        f.append(screw(f"fs_disc_{k}", "disc", (K.BELL_X - K.DISC_WEB, K.WPN_Y + y, K.WPN_Z + z), [1, 0, 0], ["disc"], "weapon_motor_can", "bell's four M2 taps on 9 mm"))
    for i, s in enumerate((-1, 1)):
        f.append(screw(f"fs_switch_{i}", "switch", (s * K.SWITCH_PITCH / 2, K.SWITCH_Y, K.Z_TOP + 0.5), [0, 0, -1], ["switch"], "lid", "switch ears bolted on the lid, as in the photo"))
    return f


def con(a, b, method, reason, **kw):
    return {"a": a, "b": b, "method": method, "reason": reason, **kw}


def connections():
    c = [con("lid", "tub", "screw", "four M2 screws into posts of the tub, one near each corner of the plate"),
         con("weapon_motor_stator", "tub", "screw", "four M2 screws clamp the motor base on the boss, which grows out of the solid right toe"),
         con("disc", "weapon_motor_can", "screw", "four M2 screws through the disc's web into the bell; the cup is centred on the 23 mm bell"),
         con("motor_shaft", "weapon_motor_can", "press_fit", "the motor's own shaft, pressed in the bell at the factory", interference_mm=0.05, mechanical_key=True),
         con("motor_shaft", "weapon_motor_stator", "shaft", "runs in the motor's own two bearings inside the stator"),
         con("hoop", "tub", "press_fit", "both ends of the line plugged 7 mm deep into pods on the side walls and held with hot glue as on the real robot; pulls out by hand to open the lid",
             interference_mm=0.05, mechanical_key=True),
         con("battery", "tub", "interlock", "pack lies on the floor between slot wall, motor cradles and end posts", mechanical_key=True),
         con("battery", "lid", "interlock", "a blade under the bolted lid ends 0.15 mm above the pack", mechanical_key=True),
         con("rx", "tub", "interlock", "board lies on the floor between four ribs", mechanical_key=True),
         con("rx", "lid", "interlock", "a blade under the bolted lid ends 0.15 mm above the board", mechanical_key=True),
         con("wesc", "tub", "interlock", "board lies on the floor between four ribs", mechanical_key=True),
         con("wesc", "lid", "interlock", "a blade under the bolted lid ends 0.15 mm above the board", mechanical_key=True),
         con("switch", "lid", "screw", "two M2 screws through the switch's ears into bosses under the lid")]
    for k in "rl":
        c += [con(f"fork_{k}", "tub", "screw", "two M2 bolts with nuts through the toe block"),
              *(con(f"nut_fork_{k}{i}", f"fork_{k}", "screw", "M2 nut on the bolt, thread locker on the thread") for i in range(len(K.FORK_BOLTS))),
              con(f"drive_{k}", "tub", "interlock", "gearmotor sits in a printed cradle, open only at the top", mechanical_key=True),
              con(f"drive_{k}", "lid", "interlock", "a blade under the bolted lid closes the cradle", mechanical_key=True),
              con(f"wheel_{k}", f"drive_{k}", "press_fit", "D bore pushed on the 3 mm D shaft", interference_mm=0.05, mechanical_key=True)]
    return c


def wires():
    def w(wid, a, b, kind, awg, via=(), **kw):
        return {"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, "via": [at(*v) for v in via], **kw}
    over = K.PACK_AT[2] + K.PACK[2] / 2 + 3.0          # lane above pack and motors, under the lid
    aft = K.AXLE_Y + 9.5                               # between pack and motors
    return [w("w_bat_sw", "battery.jst_rcy", "switch.in", "power", 20, [(-1.0, -29, 9), (-3, -35, 14)], connector="2 mm bullet"),
            w("w_sw_wesc", "switch.out", "wesc.bat", "power", 20, [(2, -34, over + 1), (12, aft, over), (30, -14, over - 3)]),
            w("w_sw_rx", "switch.out", "rx.bat", "power", 24, [(-1, -34, over + 1), (-10, aft, over), (-23, -15, 8)]),
            w("w_rx_r", "rx.m1", "drive_r.terminals", "motor", 26, [(-34, 17, 8), (-30, -12, 11), (-12, aft, over), (3, -24, 11)], connector="2 mm bullet"),
            w("w_rx_l", "rx.m2", "drive_l.terminals", "motor", 26, [(-33, -14.5, 9), (-14, aft, over - 1.5), (-3.5, -26, 11)], connector="2 mm bullet"),
            w("w_rx_wesc", "rx.wpn", "wesc.rx", "signal", 28, [(-24, 17, 7), (-24, -8, 10), (-12, aft + 1.5, over), (12, aft + 1.5, over), (27, -12, over - 4)]),
            w("w_wesc_wm", "wesc.motor", "weapon_motor_stator.phases", "motor", 20, [(33, 16, 9), (28.5, 9, 13), (22, 8.8, 17), (19.6, 14, 18.3)])]


def way_out(parts, reason, *moves):
    return {"parts": parts, "path": [list(v) for v in moves], "reason": reason}


def spec():
    unit = "gearmotor with its wheel pushed on"
    return {
        "name": "buzzkill", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller", "generator": "make_spec.py",
        "proven_design": SOURCE, "reference_copy": SOURCE,
        "parts": parts(), "fasteners": fasteners(), "wires": wires(), "connections": connections(), "allow_overlap": [{"a": f"fs_disc_{i}", "b": "weapon_motor_stator", "max_depth_mm": 1.0,
                           "reason": "the screw tip ends inside the bell cap, clear of the stator, as on the real motor with its specified screw length"} for i in range(4)],
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "AFHDS 2A (Malenki-Nano)", "cells": 2, "indicator": "rx"},
        "weapon_lock": {"type": "external_pin", "note": "pin through one of the disc's holes against the boss; a pit tool, removed before the fight"},
        "modules": [{"id": f"drive_unit_{k}", "root": f"drive_{k}", "parts": [f"wheel_{k}"], "note": unit} for k in "rl"],
        "teardown": [way_out([f"drive_{k}", f"wheel_{k}"], "lifts out of its open cradle as one unit, clear of the sloped rear wall", (0, 0, 12), (0, 3, 0), (0, 0, 1)) for k in "rl"]
        + [way_out(["battery"], "up, back from under the lid posts, out of the top", (0, 0, 6.2), (0, -5, 0), (0, 0, 1)),
           way_out(["rx"], "lifts off its ribs, slides back clear of the closed nose, then out of the top", (0, 0, 2.35), (0, -10, 4.5), (0, -10, 0), (0, 0, 1)),
           way_out(["wesc"], "lifts off its ribs, slides back clear of the closed nose, then out of the top", (0, 0, 3.3), (0, -12, 4), (0, -12, 0), (0, 0, 1))]
        + [way_out([f"fork_{k}"], "slides off the toe into the slot, then out of the front", (-s * 4.0, 0, 0), (0, 1, 0)) for s, k in ((1, "r"), (-1, "l"))],
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
                   {"id": "c_footprint", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
        "reference": [{"image": "reference/buzz_kill_v2.aws77.webp", "mask": "reference/buzz_kill_v2.aws77_mask.png", "view": "iso", "approximate": True}],
    }


if __name__ == "__main__":
    (HERE / "spec.json").write_text(json.dumps(spec(), indent=1) + "\n")
    print("wrote", HERE / "spec.json")
