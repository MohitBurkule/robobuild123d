"""Writes spec.json from the masters in vector.py: `python3 robots/vector/make_spec.py`."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vector as V  # noqa: E402

AMBER, WHITE, BLACK, STEEL, ALU, RED = "#e39a1f", "#eceff0", "#1d2022", "#b4b8bb", "#c3c8cb", "#b3202a"
SOURCE = {"robot": "Vector", "source": "AWS 71 event photo in reference/"}
PHOTO = "vector.aws71.webp"
PRINTED_FRONT = {     # the real forks are the printed skins' own noses, in this shape
    "skin_r": {"photo": PHOTO, "shows": "the right fork is one solid piece with the amber skin, print texture on its sloped top and outer side"},
    "skin_l": {"photo": PHOTO, "shows": "the left fork is the same amber print, texture on its sloped top and inner side"},
}
MOTOR = "brotherhobby_tc1404_3800kv"


def Z(z):
    return round(z - V.WHEEL_R, 4)


def at(x, y, z):
    return [round(x, 4), round(y, 4), Z(z)]


def made(pid, kind, part, material, process, color, pos=(0.0, 0.0, 0.0), rot=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "material": material, "process": process, "color": color,
            "shape": {"type": "model", "file": "vector.py", "params": {"part": part}}, "at": at(*pos), "rot": list(rot), **kw}


def child(parent, pid, kind, part, material, process, color, pos=(0, 0, 0), rot=(0, 0, 0), **kw):
    p = made(pid, kind, part, material, process, color, rot=rot, parent=parent, **({} if parent == "lid" else {"rotates_with": parent}), **kw)
    p["at"] = [round(c, 4) for c in pos]
    return p


def spin(pivot):
    return {"kind": "revolute", "axis": [1, 0, 0], "pivot": at(*pivot), "min": 0, "max": 360, "default": 0}


def parts():
    axle, wm = (0.0, V.AY, V.AZ), (V.MOTOR_X, V.MY, V.MZ)
    out = [
        made("tub", "structure", "tub", "abs", "fdm", WHITE, print_orientation="+z",
             label="White tub: drive and electronics bay, open weapon motor bay"),
        made("lid", "cover", "lid", "petg", "fdm", AMBER, print_orientation="-z", label="Amber lid on four M2 screws"),
        child("lid", "lid_panel", "other", "panel", "petg", "fdm", BLACK, print_orientation="-z", fused_with="lid", label="Black panel, two-colour print"),
        *[child("lid", f"name_{i}", "other", f"letter_{i}", "petg", "fdm", BLACK, print_orientation="-z", fused_with="lid",
                label=f"Letter {c} of the name, two-colour print") for i, c in enumerate(V.NAME)],
        made("weapon", "weapon", "drum", "nylon", "fdm", BLACK, pos=axle, print_orientation="+x", solid_fraction=0.5, joint=spin(axle), rotates_with="weapon",
             label="Hollow drum with two tooth rows, printed at 3 walls and 10 % infill",
             weapon={"kind": "drum", "spin_axis": [1, 0, 0], "teeth": 2, "cells": 2, "reduction": round(V.R_BIG / V.R_SMALL, 3),
                     "motor": "weapon_motor_stator", "locking_bar": "lock_pin"}),
        child("weapon", "drum_pulley", "pulley", "pulley", "nylon", "fdm", BLACK, print_orientation="+x", label="Drum pulley, screwed to the drum"),
        {"id": "weapon_motor_stator", "kind": "weapon_motor", "catalog": MOTOR + "__fixed", "at": at(*wm), "rot": [0, 0, 0], "stator_face": "-x", "exposed": True,
         "exposed_reason": "as on the real robot: the outrunner shows in the open front bay"},
        made("motor_pulley", "pulley", "motor_pulley", "nylon", "fdm", BLACK, pos=(V.BELL_X, V.MY, V.MZ), print_orientation="+x",
             joint=spin((V.BELL_X, V.MY, V.MZ)), rotates_with="motor_pulley", label="Motor pulley, screwed on the bell"),
        {"id": "weapon_motor_can", "kind": "other", "catalog": MOTOR + "__bell", "parent": "motor_pulley", "rotates_with": "motor_pulley",
         "at": [round(V.MOTOR_X - V.BELL_X, 4), 0, 0], "rot": [0, 0, 0], "role": "rotor", "exposed": True, "exposed_reason": "outrunner bell in the open front bay"},
        made("belt", "belt", "belt", "rubber", "cots", BLACK, label="2 x 45 O-ring",
             belt={"pulleys": ["motor_pulley", "drum_pulley"], "kind": "o_ring", "stock": {"id_mm": V.BELT_ID, "cs_mm": V.BELT_CS},
                   "length_mm": round(math.pi * V.BELT_ID, 1), "width_mm": V.BELT_CS}),
        made("axle", "shaft", "shaft", "aluminium", "turned", STEEL, pos=axle, secondary_ops=["drilled"], label="5 mm fixed axle, M3 thread in both ends"),
        {"id": "lock_pin", "kind": "locking_bar", "material": "steel", "process": "cots", "color": RED, "tethered": True, "stock": "3 mm steel dowel",
         "shape": {"type": "cylinder", "radius": V.PIN_R, "height": PIN_X[1] - PIN_X[0]}, "rot": [0, 90, 0],
         "at": at(sum(PIN_X) / 2, V.AY + V.PIN_AT[0], V.AZ + V.PIN_AT[1])},
        {"id": "battery", "kind": "battery", "catalog": "lipo_2s_180_turnabot", "at": at(*V.BATTERY_AT), "rot": [0, 0, 180], "retained": "pocket"},
        {"id": "rx", "kind": "esc", "catalog": "bbb_malenki_nano", "at": at(*RX), "rot": [0, 0, 180], "retained": "tape"},
        {"id": "wesc", "kind": "esc", "catalog": "bbb_ant_esc", "at": at(*WESC), "rot": [0, 0, 90], "retained": "tape"},
        {"id": "switch", "kind": "switch", "catalog": "switch_bbb_ant_rvrn2", "at": at(0, V.Y_REAR + 1.75, V.SW_Z), "rot": [90, 0, 0],
         "tool_free": True, "marked": True, "label": "ON/OFF slide switch in the rear wall", "off_dir": [1, 0, 0]},
    ]
    a = math.radians(V.PHI)
    for i in range(6):
        g = 1 if i < 3 else -1
        out.append(child("weapon", f"tooth_{i}", "other", "tooth", "steel", "laser", STEEL,
                         pos=(V.tooth_x(i % 3), g * V.SEAT_R * math.cos(a), g * V.SEAT_R * math.sin(a)), rot=(round(V.PHI - 90 * g, 4), 0, 0),
                         secondary_ops=["countersink"], role="tooth", label="13.5 mm square tooth, 2 mm hardened steel"))
    for k, s in (("r", 1), ("l", -1)):
        turn = [0, 0, 0 if s > 0 else 180]
        out += [
            made(f"skin_{k}", "armor", f"skin_{k}", "petg", "fdm", AMBER, print_orientation="+z", label="Amber side skin with floor fork and wheel guard"),
            made(f"upright_{k}", "structure", f"upright_{k}", "nylon", "fdm", WHITE, print_orientation="+x", label="White upright, printed flat"),
            made(f"washer_{k}", "other", "washer", "steel", "laser", STEEL, pos=(V.W_OUT + V.HORN_T if s > 0 else -V.W_OUT - V.HORN_T - V.WASHER_T, V.AY, V.AZ),
                 label="M3 washer, 1 mm"),
            made(f"horn_{k}", "plate", "horn", "aluminium", "laser", ALU, pos=(s * V.W_OUT if s > 0 else -V.W_OUT - V.HORN_T, 0, 0), label="Horn, holds the axle end"),
            made(f"bearing_{k}", "bearing", "bearing", "steel", "cots", STEEL, pos=(s * (V.ROT_END + V.BEAR["flange_t"]), V.AY, V.AZ), rot=turn,
                 designation=V.BEAR["code"], stock="MF85ZZ 5 x 8 x 2.5, 9.2 flange"),
            made(f"shim_{k}", "other", "shim", "steel", "laser", STEEL, pos=(V.UP_IN - V.SHIM_T if s > 0 else -V.UP_IN, V.AY, V.AZ), label="5 x 6 x 0.5 shim washer"),
            {"id": f"drive_{k}", "kind": "motor", "catalog": "bbb_n10_1000rpm", "at": at(s * V.DRIVE_X, 0, V.WHEEL_R), "rot": [90, 0, turn[2]]},
            made(f"hub_{k}", "pulley", "hub", "petg", "fdm", AMBER, pos=(s * V.WHEEL_X, 0, V.WHEEL_R), rot=turn, print_orientation="+x",
                 joint=spin((s * V.WHEEL_X, 0, V.WHEEL_R)), rotates_with=f"hub_{k}", label="Printed hub, D bore on the gearbox shaft"),
        ]
        out.append(child(f"hub_{k}", f"wheel_{k}", "wheel", "tyre", "silicone", "molded", BLACK, tyre_of=f"hub_{k}", label="Ribbed silicone tyre"))
        out += [{"id": f"ins_horn_{k}{i}", "kind": "insert", "catalog": "heatset_m2", "rot": [0, 90, 0], "at": at(s * (V.W_OUT - V.INS_L / 2), y, z)}
                for i, (y, z) in enumerate(V.HORN_SCREWS)]
    return out


PIN_X = (-35.5, V.PIN_IN - 0.3)
RX = (0.0, 17.6, V.ZL - 1.3)          # taped under the lid, over the pack
PHASE_VIA = (V.BAY_X0 - V.BAY_WALL - 2.0, V.UP_Y0 + 2.2, V.MZ)     # just left of the lead hole in the bay wall
WESC = (-9.0, 42.2, V.ZF + 2.05)      # lengthwise, battery leads to the rear
TOOL = {("button", "M2"): "hex1.3", ("csk", "M2"): "hex1.3", ("button", "M3"): "hex2", ("csk", "M3"): "hex2"}


def screw(fid, key, pos, d, through, into, reason, **kw):
    """`pos` is the bearing point of the head (top of a countersunk one)."""
    c = V.SCREWS[key]
    des = c["fastener"]
    return {"id": fid, "designation": des, "at": at(*pos), "dir": [round(q, 6) for q in d], "through": through, "threads_into": into,
            "head": V.FC.SPEC_HEAD[c["head"]], "tool": TOOL[c["head"], des.split("x")[0]], "removable": True,
            "hole": V.record(key), "reason": reason, **kw}


def fasteners():
    f = []
    ears = [("rr", V.LID_REAR), ("rl", (-V.LID_REAR[0], V.LID_REAR[1])), ("fr", V.LID_RF), ("fl", V.LID_LF)]
    for k, (x, y) in ears:
        f.append(screw(f"fs_lid_{k}", "lid", (x, y, V.ZT), (0, 0, -1), ["lid"], "tub", "lid screw where the photo shows it; the lid drops on along z"))
    for k, s in (("r", 1), ("l", -1)):
        for i, y in enumerate(V.SKIN_SCREWS):
            f.append(screw(f"fs_skin_{k}{i}", "skin", (s * V.SKIN_SCREW_X, y, V.ZA), (0, 0, 1), [f"skin_{k}"], "tub" if i == 0 else f"upright_{k}",
                           "the skin's tongue lies under tub and upright, screwed up from below, square to the face they share"))
        for i, (y, z) in enumerate(V.HORN_SCREWS):
            f.append(screw(f"fs_horn_{k}{i}", "horn", (s * (V.W_OUT + V.HORN_T), y, z), (-s, 0, 0), [f"horn_{k}", f"upright_{k}"], f"ins_horn_{k}{i}",
                           "horn screw through the upright into an insert set from the inside, heads as in the photo"))
        for i, (y, z) in enumerate(V.UP_SCREWS):
            f.append(screw(f"fs_up_{k}{i}", "plate", (s * V.W_OUT, y, z), (-s, 0, 0), [f"upright_{k}"], "tub",
                           "upright plate on the tub's corner blocks, flush head under the skin", access_before=[f"skin_{k}"]))
        f.append(screw(f"fs_axle_{k}", "axle", (s * (V.W_OUT + V.HORN_T + V.WASHER_T), V.AY, V.AZ), (-s, 0, 0), [f"washer_{k}", f"horn_{k}"], "axle",
                       "clamps the horn on the end of the fixed axle, seen in the photo as a socket head in a ring"))
    for i, a in enumerate(V.BASE_ANG):
        y, z = V.polar(V.BASE_PCD / 2, a)
        f.append(screw(f"fs_base_{i}", "base", (V.BAY_X0 - V.BAY_WALL, V.MY + y, V.MZ + z), (1, 0, 0), ["tub"], "weapon_motor_stator",
                       "motor base screws, driven from the left before that upright goes on", access_before=["skin_l", "upright_l", "wesc"]))
    for i in range(4):
        y, z = V.polar(V.BELL_PCD / 2, 45 + 90 * i)
        f.append(screw(f"fs_bell_{i}", "bell", (V.BELL_X + V.SPUL_WEB, V.MY + y, V.MZ + z), (-1, 0, 0), ["motor_pulley"], "weapon_motor_can",
                       "pulley on the bell's own four M2 taps, fitted on the bench", access_before=["tub", "upright_r", "skin_r"]))
    for i, a in enumerate(V.JOIN_ANG):
        y, z = V.polar(V.JOIN_R, a)
        f.append(screw(f"fs_join_{i}", "join", (V.JOINT_X + V.BPUL_WEB, V.AY + y, V.AZ + z), (-1, 0, 0), ["drum_pulley"], "weapon",
                       "pulley to drum, three screws round a spigot, fitted on the bench", access_before=["tub", "upright_r", "skin_r", "horn_r", "ins_horn_r0", "ins_horn_r1"]))
    c, s = V.polar(1, V.PHI)
    for i in range(6):
        g = 1 if i < 3 else -1
        f.append(screw(f"fs_tooth_{i}", "tooth", (V.tooth_x(i % 3), V.AY + g * V.TOOTH_FACE_R * c, V.AZ + g * V.TOOTH_FACE_R * s), (0, -g * c, -g * s), [f"tooth_{i}"], "weapon",
                       "one countersunk screw per tooth as in the photo; the ledge behind the teeth takes the hit", access_before=["tub"]))
    for i, k in enumerate((-1, 1)):
        f.append(screw(f"fs_switch_{i}", "switch", (k * V.SW_PITCH / 2, V.Y_REAR - 0.5, V.SW_Z), (0, 1, 0), ["switch"], "tub", "switch ear screw into the rear wall boss"))
    return f


def con(a, b, method, reason, **kw):
    return {"a": a, "b": b, "method": method, "reason": reason, **kw}


PRESS = dict(interference_mm=0.05, mechanical_key=True)


def connections():
    c = [
        con("lid", "tub", "screw", "four M2 screws; the plate is let into the rim, which takes side loads"),
        con("weapon_motor_stator", "tub", "screw", "four M2 screws clamp the base on the bay wall"),
        con("weapon_motor_can", "motor_pulley", "screw", "four M2 screws into the bell's taps"),
        con("weapon_motor_can", "weapon_motor_stator", "shaft", "the motor's own shaft and bearings carry the bell"),
        con("drum_pulley", "weapon", "screw", "three M2 screws round a spigot"),
        con("belt", "motor_pulley", "interlock", "stretched O-ring sits in the groove"),
        con("belt", "drum_pulley", "interlock", "stretched O-ring sits in the groove"),
        con("axle", "upright_r", "shaft", "5 mm fixed axle passes through both uprights", clearance_mm=0.05),
        con("axle", "upright_l", "shaft", "5 mm fixed axle passes through both uprights", clearance_mm=0.05),
        con("lock_pin", "upright_l", "pin", "3 mm pin through the left upright into the drum end, tethered, removed to fight", clearance_mm=0.15),
        con("bearing_r", "drum_pulley", "press_fit", "MF85ZZ pressed in the pulley end, flange on the end face", **PRESS),
        con("bearing_l", "weapon", "press_fit", "MF85ZZ pressed in the drum end, flange on the end face", **PRESS),
        con("battery", "tub", "interlock", "pack stands between ribs on the floor, lid ribs hold it down"),
        con("rx", "lid", "tape", "foam tape on the underside of the lid, above the pack"),
        con("wesc", "tub", "tape", "foam tape on the floor of the front left compartment"),
        con("switch", "tub", "screw", "two M2 screws through the switch's steel ears into the rear wall"),
    ]
    c += [con(f"tooth_{i}", "weapon", "screw", "M3 countersunk screw, tooth seated against the ledge") for i in range(6)]
    for k in "rl":
        c += [con(f"skin_{k}", "tub", "screw", "three M2 screws through the tongue under the tub"),
              con(f"upright_{k}", "tub", "screw", "three M2 screws into the tub's corner blocks, two from the skin's tongue below"),
              con(f"horn_{k}", f"upright_{k}", "screw", "two M2 screws into inserts, M3 into the axle end"),
              con(f"bearing_{k}", "axle", "shaft", "inner race slides on the 5 mm axle", clearance_mm=0.02),
              con(f"shim_{k}", "axle", "shaft", "shim between inner race and upright", clearance_mm=0.05),
              con(f"drive_{k}", "tub", "interlock", "gearbox lies in a cradle against the rear wall, lid rib on top"),
              con(f"hub_{k}", f"drive_{k}", "press_fit", "D bore pressed on the 3 mm D shaft", **PRESS),
              con(f"wheel_{k}", f"hub_{k}", "press_fit", "silicone tyre cast on the hub rim", interference_mm=0.2, mechanical_key=True)]
        c += [con(f"ins_horn_{k}{i}", f"upright_{k}", "press_fit", "heat-set from the inside, so the screw pulls it against the plate", **PRESS) for i in range(2)]
    return c


def wires():
    def w(wid, a, b, awg, kind, via=(), **kw):
        return {"id": wid, "from": a, "to": b, "awg": awg, "kind": kind, "slack_mm": 8, "via": [at(*v) for v in via], **kw}
    return [
        w("w_bat_sw", "battery.jst_rcy", "switch.in", 20, "power", connector="JST-RCY"),
        w("w_sw_rx", "switch.out", "rx.bat", 24, "power", connector="2 mm bullet"),
        w("w_sw_wesc", "switch.out", "wesc.bat", 20, "power", connector="2 mm bullet"),
        w("w_rx_l", "rx.m2", "drive_l.terminals", 26, "motor", connector="2 mm bullet"),
        w("w_rx_r", "rx.m1", "drive_r.terminals", 26, "motor", connector="2 mm bullet"),
        w("w_rx_wesc", "rx.wpn", "wesc.rx", 30, "signal"),
        w("w_wesc_wm", "wesc.motor", "weapon_motor_stator.phases", 22, "motor", via=[PHASE_VIA], connector="2 mm bullet",
          rotor_ok="the motor's own three leads leave its fixed base 1 mm behind the bell, a gap the motor maker sets; they go straight away from it"),
    ]


def build():
    return {
        "name": "vector", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller", "generator": "make_spec.py",
        "proven_design": SOURCE, "reference_copy": {**SOURCE, "printed_front": PRINTED_FRONT},
        "parts": parts(), "fasteners": fasteners(), "wires": wires(), "connections": connections(),
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "AFHDS 2A (Malenki-Nano)", "cells": 2, "indicator": "rx"},
        "allow_overlap": [{"a": f"fs_bell_{i}", "b": f"fs_bell_{(i + 1) % 4}", "max_depth_mm": 0.15, "reason": "ISO 7380 M2 button heads are 3.5 mm wide "
                           "and clear each other at 3.54 mm pitch; the checker draws 3.8 mm heads"} for i in range(4)] + [{"a": f"hub_{k}", "b": f"drive_{k}", "max_depth_mm": 0.5, "reason": "D bore on the D shaft: they turn together, only the "
                           "one-part sweep drags the hub's flat over the round side"} for k in "rl"],
        "teardown": [{"parts": [f"drive_{k}", f"wheel_{k}"], "dir": [0, 0, 1], "reason": "gearmotor lifts out with its wheel on; the wall is slotted to the top"} for k in "rl"],
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
                   {"id": "c_footprint", "text": "Fits 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
        "reference": [{"image": "reference/vector.aws71.webp", "mask": "reference/vector.aws71_mask.png", "view": "iso", "approximate": True}],
    }


if __name__ == "__main__":
    (HERE / "spec.json").write_text(json.dumps(build(), indent=1) + "\n")
    print("wrote", HERE / "spec.json")
