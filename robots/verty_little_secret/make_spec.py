"""Writes spec.json from the masters in vls.py: `python3 robots/verty_little_secret/make_spec.py`."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vls as V  # noqa: E402

BLACK, GREY, STEEL, RED = "#17191b", "#2b2e31", "#a9adb2", "#b3202a"


def Z(z):
    return round(z - V.AXLE_Z, 4)


def at(x, y, z):
    return [round(x, 4), round(y, 4), Z(z)]


def made(pid, kind, part, material, process, color, pos=(0.0, 0.0, 0.0), rot=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "material": material, "process": process, "color": color,
            "shape": {"type": "model", "file": "vls.py", "params": {"part": part}}, "at": at(*pos), "rot": list(rot), **kw}


def child(pid, kind, part, material, process, color, x, **kw):
    """A part turning with the weapon: placed along the axle, x in robot coordinates."""
    p = made(pid, kind, part, material, process, color, parent="weapon", rotates_with="weapon", **kw)
    p["at"] = [round(x - V.DISC_X, 4), 0, 0]
    return p


def parts():
    nylon = dict(material="nylon", process="fdm", color=BLACK)
    axle_yz = (V.WPN_Y, V.WPN_Z)
    out = [
        made("tub", "structure", "tub", print_orientation="+z", **nylon,
             label="One-piece tub: two pods, centre battery bay, corner blocks and wheel guards"),
        made("lid_r", "structure", "lid_r", print_orientation="+x", **nylon,
             label="Right lid with the motor upright and horn"),
        made("lid_l", "structure", "lid_l", print_orientation="-x", **nylon,
             label="Left lid with the bearing upright and horn"),
        made("fork_r", "fork", "fork", print_orientation="+x", pos=(V.FORK_X, 0, 0), **nylon),
        made("fork_l", "fork", "fork", print_orientation="+x", pos=(-V.FORK_X, 0, 0), **nylon),
        made("battery_clamp", "plate", "clamp", print_orientation="-z", **nylon,
             label="Battery clamp plate, trapped under both lids"),
        made("weapon", "weapon", "disc", "steel", "waterjet", STEEL, pos=(V.DISC_X, *axle_yz),
             secondary_ops=["drilled"], min_web_mm=1.8,
             min_web_reason="BE1806 bell pattern: four M2 on 9 mm around the 2 mm shaft",
             weapon={"kind": "disc", "spin_axis": [1, 0, 0], "teeth": 2, "cells": 2, "reduction": 1.0, "motor": "weapon_motor",
                     "locking_bar": "lock_pin"},
             joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": at(V.DISC_X, *axle_yz), "min": 0, "max": 360, "default": 0},
             rotates_with="weapon"),
        {"id": "weapon_motor", "kind": "weapon_motor", "catalog": "bbb_be1806_2300kv__fixed", "at": at(V.WM_X, *axle_yz),
         "rot": [180, 0, 180], "stator_face": "+x", "exposed": True,
         "exposed_reason": "as on the real robot: the BE1806 sits in the open slot between the two uprights"},
        {"id": "weapon_bell", "kind": "other", "catalog": "bbb_be1806_2300kv__bell", "parent": "weapon", "rotates_with": "weapon",
         "at": [round(V.WM_X - V.DISC_X, 4), 0, 0], "rot": [180, 0, 180], "role": "rotor", "exposed": True,
         "exposed_reason": "outrunner bell carrying the hook plate"},
        {"id": "motor_shaft", "kind": "shaft", "material": "steel", "process": "cots", "stock": "BE1806 2 mm rotor shaft",
         "color": GREY, "shape": {"type": "cylinder", "radius": 1.0, "height": MSH[1] - MSH[0]}, "parent": "weapon",
         "rotates_with": "weapon", "shaft_of": "weapon_bell", "at": [round(sum(MSH) / 2 - V.DISC_X, 4), 0, 0], "rot": [0, 90, 0]},
        child("weapon_axle", "shaft", "axle", "steel", "turned", GREY, V.AXLE_FL_X, secondary_ops=["drilled"],
              label="Turned flange + 5 mm journal, M5 end thread"),
        child("spacer", "other", "spacer", "aluminium", "turned", GREY, (V.AXLE_FL_X - V.AXLE_FL_T + V.BEAR_X0 + V.BEAR["w"]) / 2),
        child("axle_nut", "nut", "nut", "steel", "cots", STEEL, V.BEAR_X0 - V.NUT_T / 2, designation="M5",
              stock="M5 nyloc nut DIN 985, 8 AF", label="M5 nyloc nut"),
        made("weapon_bearing", "bearing", "bearing", "steel", "cots", GREY, pos=(V.BEAR_X0 + V.BEAR["w"] / 2, *axle_yz),
             designation=V.BEAR["code"], stock="MR85ZZ 5 x 8 x 2.5", rotates_with="fixed"),
        {"id": "lock_pin", "kind": "locking_bar", "material": "steel", "process": "cots", "color": RED, "tethered": True,
         "stock": "3 mm steel dowel", "shape": {"type": "cylinder", "radius": 1.5, "height": 14.0}, "rot": [0, 90, 0],
         "at": at(-13.4, *LOCK)},
    ]
    for side, s in (("r", 1), ("l", -1)):
        out += [
            {"id": f"drive_{side}", "kind": "motor", "catalog": "bbb_n10_1000rpm", "at": at(s * V.MOTOR_X, V.AXLE_Y, V.AXLE_Z),
             "rot": [0, 0, 0 if s > 0 else 180]},
            made(f"wheel_{side}", "wheel", "wheel", "tpu", "fdm", GREY, pos=(s * V.WHEEL_X, V.AXLE_Y, V.AXLE_Z),
                 rot=(0, 0, 0 if s > 0 else 180), print_orientation="+x", retained="press_fit",
                 retained_reason="2.9 mm bore pressed on the 3 mm gearbox shaft"),
        ]
    out += [
        {"id": "battery", "kind": "battery", "catalog": "lipo_2s_180_turnabot", "at": at(*V.BATTERY_AT), "retained": "pocket"},
        {"id": "rx", "kind": "esc", "catalog": "bbb_malenki_nano", "at": at(*RX), "rot": [0, 0, 90], "retained": "tape"},
        {"id": "wesc", "kind": "esc", "catalog": "bbb_ant_esc", "at": at(*WESC), "rot": [0, 0, 90], "retained": "tape"},
        {"id": "switch", "kind": "switch", "catalog": "switch_bbb_ant_rvrn2", "at": at(-V.SWITCH_AT[0], V.SWITCH_AT[1], V.ZT + V.LID_T - 1.75),
         "rot": [0, 0, 90], "tool_free": True, "marked": True, "label": "ON/OFF slide switch", "off_dir": [0, 1, 0]},
    ]
    return out


MSH = (V.AXLE_FL_X - 1.9, V.STATOR_X - 1.0)
LOCK = (V.WPN_Y + 11.9 * math.cos(math.radians(134)), V.WPN_Z + 11.9 * math.sin(math.radians(134)))
RX = (-30.0, 36.6, V.FLOOR_T + 1.45)
WESC = (30.0, 36.0, V.FLOOR_T + 2.1)


def screw(fid, des, pos, d, through, into, head, tool, reason, **kw):
    return {"id": fid, "designation": des, "at": at(*pos), "dir": d, "through": through, "threads_into": into, "head": head,
            "tool": tool, "removable": True, "reason": reason, **kw}


def fasteners():
    f = []
    top = V.ZT + V.LID_T
    for side, s in (("r", 1), ("l", -1)):
        for i, (x, y) in enumerate(V.LID_SCREWS):
            f.append(screw(f"fs_lid_{side}{i}", "M2x8", (s * x, y, top), [0, 0, -1], [f"lid_{side}"], "tub", "button", "hex1.3",
                           "lid screw with a wide washer, as on the real robot; the lid drops on along z", washer=True))
        for i, (y, z) in enumerate(V.SKIRT_SCREWS):
            f.append(screw(f"fs_skirt_{side}{i}", "M2x8", (s * V.SLOT_X, y, z), [s, 0, 0], [f"lid_{side}"], "tub", "countersunk",
                           "hex1.3", "ties the upright's skirt to the tub's slot wall, square to the face it sits on"))
        for i, x in enumerate(V.FORK_BOLTS):
            f.append(screw(f"fs_fork_{side}{i}", "M3x10", (s * x, V.Y_NOSE - V.FORK_TAB_T - V.WALL, V.FORK_BOLT_Z), [0, 1, 0],
                           ["tub", f"fork_{side}"], f"nut_fork_{side}{i}", "button", "hex2",
                           "fork bolt from inside the pod with the nut on the nose, as in the photos"))
        for i, k in enumerate((-1, 1)):
            f.append(screw(f"fs_drive_{side}{i}", "M1.6x3", (s * V.WELL_X, V.AXLE_Y + k * V.MOTOR_SCREW_Y, V.AXLE_Z), [-s, 0, 0], ["tub"],
                           f"drive_{side}", "button", "hex0.9", "gearbox face screws, reached with the wheel off"))
    for i, (dy, dz) in enumerate(V.STATOR_HOLES):
        f.append(screw(f"fs_stator_{i}", "M2x5", (V.SLOT_X + V.UP_T - 0.8, V.WPN_Y + dy, V.WPN_Z + dz), [-1, 0, 0], ["lid_r"], "weapon_motor",
                       "socket", "hex1.5", "BE1806 base screws on its 12/16 mm pattern"))
    for i in range(4):
        y, z = V.polar(V.BELL_PCD_R, 45 + 90 * i)
        f.append(screw(f"fs_hub_{i}", "M2x6", (V.AXLE_FL_X - V.AXLE_FL_T, V.WPN_Y + y, V.WPN_Z + z), [1, 0, 0], ["weapon_axle", "weapon"],
                       "weapon_bell", "countersunk", "hex1.3", "clamps axle flange and hook plate on the bell's M2 taps"))
    return f


def nuts():
    return [{"id": f"nut_fork_{side}{i}", "kind": "nut", "catalog": "nut_m3_alu", "rot": [90, 0, 0],
             "at": at(s * x, V.Y_NOSE + NUT_M3_T / 2, V.FORK_BOLT_Z)}
            for side, s in (("r", 1), ("l", -1)) for i, x in enumerate(V.FORK_BOLTS)]


NUT_M3_T = 2.4


def con(a, b, method, reason, **kw):
    return {"a": a, "b": b, "method": method, "reason": reason, **kw}


def connections():
    c = [
        con("weapon_motor", "lid_r", "screw", "four M2 screws clamp the BE1806 base on the right upright"),
        con("weapon", "weapon_bell", "screw", "four M2 screws through axle flange and plate into the bell"),
        con("weapon_axle", "weapon", "screw", "axle flange bolted flat on the plate, carries the bearing-side load"),
        con("motor_shaft", "weapon_bell", "press_fit", "the motor's own rotor shaft, pressed in the bell at the factory",
            interference_mm=0.05, mechanical_key=True),
        con("motor_shaft", "weapon_axle", "press_fit", "shaft end pilots the axle flange so the plate runs true", interference_mm=0.05,
            mechanical_key=True),
        con("weapon_axle", "weapon_bearing", "shaft", "5 mm journal runs in the MR85ZZ inner race: second support of the weapon"),
        con("weapon_bearing", "lid_l", "press_fit", "MR85ZZ pressed in the left upright from outside against a shoulder",
            interference_mm=0.05, mechanical_key=True),
        con("axle_nut", "weapon_axle", "screw", "M5 nyloc on the axle's end thread clamps inner race and spacer"),
        con("spacer", "weapon_axle", "shaft", "spacer sleeve on the journal, clamped between flange and inner race by the nut"),
        con("lock_pin", "lid_l", "pin", "3 mm pin through the left upright into a window of the plate, tethered, removed to fight"),
        con("battery", "tub", "interlock", "pack sits in the centre bay between front, rear and end walls, clamp plate on top"),
        con("battery_clamp", "lid_r", "interlock", "clamp plate is trapped between the pack and the two bolted lids"),
        con("rx", "tub", "tape", "foam tape on the pod floor, boxed in by the slot wall bosses and the side wall"),
        con("wesc", "tub", "tape", "foam tape on the pod floor beside the phase lead port"),
        con("switch", "lid_l", "screw", "two M2 screws through the switch's steel ears into the lid"),
    ]
    for side in "rl":
        c += [con(f"lid_{side}", "tub", "screw", "two washer screws on top, two countersunk screws through the skirt"),
              con(f"fork_{side}", "tub", "screw", "two M3 bolts through the tab, the tab let into the nose"),
              con(f"drive_{side}", "tub", "screw", "two M1.6 face screws, gearbox held in the cradle ribs"),
              con(f"wheel_{side}", f"drive_{side}", "press_fit", "2.9 mm bore pressed on the 3 mm D-shaft", interference_mm=0.05,
                  mechanical_key=True)]
    return c


def wires():
    return []


def build():
    photos = [f"verty_little_secret.aws{n}" for n in (72, 74, 76)]
    sw = [screw(f"fs_switch_{i}", "M2x4", (-V.SWITCH_AT[0], V.SWITCH_AT[1] + d, V.ZT + V.LID_T + 0.5), [0, 0, -1], ["switch"], "lid_l",
                "button", "hex1.3", "switch ear screw") for i, d in enumerate((-7.5, 7.5))]
    return {
        "name": "verty little secret", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller",
        "generator": "make_spec.py",
        "proven_design": {"robot": "Verty Little Secret", "source": "AWS 72, 74 and 76 event photos in reference/"},
        "parts": parts() + nuts(), "fasteners": fasteners() + sw, "wires": wires(), "connections": connections(),
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "AFHDS 2A (Malenki-Nano)", "cells": 2, "indicator": "rx"},
        "allow_overlap": OVERLAP,
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
                   {"id": "c_footprint", "text": "Fits 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
        "reference": [{"image": f"reference/{p}.webp", "mask": f"reference/{p}_mask.png", "view": "iso", "approximate": True} for p in photos],
    }


OVERLAP = []

if __name__ == "__main__":
    out = HERE / "spec.json"
    out.write_text(json.dumps(build(), indent=1) + "\n")
    print("wrote", out)
