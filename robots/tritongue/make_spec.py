"""Tritongue (AWS 71 / 73): 150 g belt-driven drum with three cast tongues, rebuilt from its two photos.

`python3 robots/tritongue/make_spec.py` writes spec.json next to this file. Masters: src/tritongue/params.py,
geometry: src/tritongue/parts.py. X robot right (switch side), Y forward (drum axle at 0), Z up (floor at 0).
"""
from __future__ import annotations

import json
import subprocess
import sys
from math import atan2, cos, degrees, radians, sin
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE.parents[1]))
from tritongue import params as P  # noqa: E402

RED, DARK, CREAM, GREY, STEEL, GREEN = "#d8322a", "#b3241f", "#efe6d2", "#3a4446", "#c9ced2", "#2f8f4a"
SPIN = {"rotates_with": "rotor"}
WIKI = "https://aws.fandom.com/wiki/Tritongue"


def r3(v):
    return [round(float(x), 4) for x in v]


def part(pid, kind, model, material, process, color, at=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "at": r3(at), "rot": [0, 0, 0],
            "shape": {"type": "model", "file": "src/build_tritongue.py", "params": {"part": model}}, **kw}


def bought(pid, kind, catalog, at, rot=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "catalog": catalog, "at": r3(at), "rot": r3(rot), **kw}


def turn(pivot, **kw):
    return {"joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": r3(pivot), "min": 0, "max": 360, "default": 0}, **kw}


def screw(fid, size, at, d, through, into, **kw):
    return {"id": fid, "designation": size, "at": r3(at), "dir": list(d), "through": through, "threads_into": into,
            "tool": kw.pop("tool", "hex1.3"), "head": kw.pop("head", "button"), "removable": True, **kw}


AXLE = (0, 0, P.AXLE_Z)
TAPE_GAP = 0.05


def parts():
    out = [part("shell", "structure", "shell", "petg", "fdm", DARK, print_orientation="-x", solid_fraction=0.85,
                label="one-piece tube: roof, rear, belly, scoop, motor bulkhead and battery cradle"),
           part("plate_r", "structure", "plate_r", "petg", "fdm", RED, print_orientation="+x", solid_fraction=P_FILL),
           part("plate_l", "structure", "plate_l", "petg", "fdm", RED, print_orientation="-x", solid_fraction=P_FILL)]
    weapon = {"kind": "drum", "spin_axis": [1, 0, 0], "teeth": 3, "cells": 2, "reduction": round(P.REDUCTION, 3), "motor": "weapon_motor_stator"}
    on_drum = {"parent": "weapon", **SPIN}
    out += [part("weapon", "weapon", "weapon", "tpu", "cast", CREAM, AXLE, weapon=weapon, **turn(AXLE), **SPIN,
                 label="polyurethane (80 A) skin with three tongues, cast round the core"),
            part("drum_core", "pulley", "drum_core", "petg", "fdm", DARK, print_orientation="+x", **on_drum,
                 label="printed drum core with an O-ring groove at each end"),
            part("axle", "shaft", "axle", "titanium", "cots", STEEL, stock="M3 x 80 titanium button-head bolt cut to length", **on_drum)]
    for side, model in (("r", "bearing"), ("l", "bearing_l")):
        out.append(part(f"drum_bearing_{side}", "bearing", model, "steel", "cots", STEEL, AXLE, designation="683ZZ", stock="F683ZZ 3 x 7 x 3 flanged",
                        rotates_with="fixed", retained="press_fit"))
    out.append(bought("axle_nut", "nut", "nut_m3_alu", (-(P.BRG_X1 + P.NUT_T / 2), 0, 0), (0, 90, 0), **on_drum))
    motor = (P.WM_X, P.MOTOR_Y, P.MOTOR_Z)
    out += [bought("weapon_motor_stator", "weapon_motor", "gr1507", motor, WM_ROT),
            bought("weapon_motor_can", "other", "gr1507_can", motor, WM_ROT, role="rotor", rotates_with="motor_rotor", **turn(motor)),
            part("motor_pulley", "pulley", "pulley", "petg", "fdm", DARK, (0, P.MOTOR_Y, P.MOTOR_Z), print_orientation="+x", **turn(motor, rotates_with="motor_rotor")),
            part("motor_bearing", "bearing", "motor_bearing", "steel", "cots", STEEL, (0, P.MOTOR_Y, P.MOTOR_Z), designation="MR85ZZ",
                 stock="MR85ZZ 5 x 8 x 2.5", rotates_with="fixed", retained="press_fit"),
            part("belt", "belt", "belt", "rubber", "cots", GREEN, label=f"stock {P.BELT_ID:g} x {P.BELT_CS:g} O-ring",
                 belt={"pulleys": ["motor_pulley", "drum_core"], "kind": "o_ring", "length_mm": round(P.BELT_LEN, 1), "width_mm": P.BELT_CS,
                       "stock": {"id_mm": P.BELT_ID, "cs_mm": P.BELT_CS}})]
    for s, side in ((1, "r"), (-1, "l")):
        at, tail = (0, P.WHEEL_Y, P.WHEEL_Z), "" if s > 0 else "_l"
        facing = "+x" if s > 0 else "-x"
        out += [bought(f"drive_{side}", "motor", "bbb_n10_1000rpm", (s * P.DRIVE_X, *at[1:]), (0, 0, 0 if s > 0 else 180)),
                part(f"hub_{side}", "pulley", "hub" + tail, "petg", "fdm", GREY, (-P.DRIVE_X, 0, 0), print_orientation=facing, parent=f"drive_{side}",
                     **turn((P.GB_FACE + P.PLATE_T, 0, 0), rotates_with=f"wheel_{side}")),
                part(f"wheel_{side}", "wheel", "tyre" + tail, "tpu", "fdm", GREY, print_orientation=facing, parent=f"hub_{side}",
                     tyre_of=f"hub_{side}", rotates_with=f"wheel_{side}")]
    out[-2]["rot"] = [0, 0, 180]                             # the left hub turns in its motor's own, turned frame
    slope = degrees(atan2(P.KINK[1] - P.REAR_Z, P.KINK[0] - P.REAR_Y))
    esc_z = P.belly_z(ESC_AT[1]) + P.SHELL_INSET + P.WALL + 2 + TAPE_GAP
    out += [bought("battery", "battery", "lipo_2s_350", (P.BAT_X, (P.BAT_Y0 + P.BAT_Y1) / 2, (P.BAT_Z0 + P.BAT_Z1) / 2), (90, 0, 0), retained="pocket",
                   retained_reason="printed cradle on four sides, bulkhead and right plate close the ends"),
            bought("rx_esc", "esc", "malenki_nano", (RX_X, P.BAT_Y0 - P.FIT / 2 - P.RIB - TAPE_GAP - 2.5, RX_Z), (90, 0, 180), retained="tape"),
            bought("weapon_esc", "esc", "bbb_ant_esc", (*ESC_AT, esc_z), (slope, 0, 0), retained="tape"),
            bought("switch", "switch", "switch_bbb_ant_rvrn2", (P.PLATE_X0 - 2.25 - TAPE_GAP / 5, P.SW_Y, P.SW_Z), (90, 0, 90), tool_free=True, marked=True,
                   label="POWER ON/OFF", off_dir=[0, 1, 0], retained="screws")]
    for i, s in enumerate((1, -1)):
        out.append(bought(f"nut_sw_{i}", "nut", "nut_m2", (P.PLATE_X0 - 0.5 - 0.8 - TAPE_GAP / 2, P.SW_Y + s * P.SW_PITCH, P.SW_Z), (0, 90, 0)))
    return out


P_FILL = 0.7                 # plates: 3 walls, 35 % infill
WM_ROT = (90, 0, 180)
RX_X, RX_Z = 14.5, 18.6
ESC_AT = (9.0, -51.6)


def fasteners():
    out = []
    for s, side in ((1, "r"), (-1, "l")):
        for i, at in enumerate(P.PLATE_SCREWS):
            f = screw(f"f_plate_{side}{i}", "M2x10", (s * (P.PLATE_X1 - P.M2_SINK), *at), (-s, 0, 0), [f"plate_{side}"], "shell",
                      reason="side plate on the end of the shell tube")
            if i == 2:
                f["access_before"] = [f"hub_{side}", f"wheel_{side}"]
            out.append(f)
        for i, d in enumerate((P.FACE_SCREW, -P.FACE_SCREW)):
            out.append(screw(f"f_drive_{side}{i}", "M1.6x5", (s * (P.PLATE_X1 - P.M16_SINK), P.WHEEL_Y + d, P.WHEEL_Z), (-s, 0, 0), [f"plate_{side}"],
                             f"drive_{side}", tool="hex1.5", head="socket", access_before=[f"hub_{side}", f"wheel_{side}"],
                             reason="gearbox face screwed to the side plate"))
    for i, a in enumerate(P.WM_SCREW_DEG):
        y, z = P.MOTOR_Y + P.WM_SCREW_R * cos(radians(a)), P.MOTOR_Z + P.WM_SCREW_R * sin(radians(a))
        out.append(screw(f"f_wm{i}", "M2x5", (P.BULK_X[1], y, z), (-1, 0, 0), ["shell"], "weapon_motor_stator", head="countersunk",
                         access_before=["plate_r", "battery", "rx_esc", "weapon_esc", "switch", "drive_r", "wheel_r", "hub_r"],
                         reason="motor base on the bulkhead"))
    for i, s in enumerate((1, -1)):
        out.append(screw(f"f_sw{i}", "M2x6", (P.PLATE_X1 - P.M2_SINK, P.SW_Y + s * P.SW_PITCH, P.SW_Z), (-1, 0, 0), ["plate_r", "switch"], f"nut_sw_{i}",
                         reason="switch flange pulled flat on the inside of the plate"))
    return out


def connections():
    c = []

    def add(a, b, method, reason, **kw):
        c.append({"a": a, "b": b, "method": method, "reason": reason, **kw})
    for s in "rl":
        add(f"plate_{s}", "shell", "screw", "three M2 screws into posts printed in the end of the shell tube")
        add(f"drum_bearing_{s}", f"plate_{s}", "press_fit", "F683ZZ pressed in from outside until its flange sits on the plate", interference_mm=0.05)
        add("axle", f"drum_bearing_{s}", "shaft", "M3 bolt through the inner ring, which it clamps against the drum core")
        add(f"drive_{s}", f"plate_{s}", "screw", "two M1.6 screws into the gearbox face, its bush sits in the plate's hole")
        add(f"hub_{s}", f"drive_{s}", "press_fit", "D-bore pressed on the 3 mm D-shaft, the flat carries the torque", interference_mm=0.05, mechanical_key=True)
        add(f"wheel_{s}", f"hub_{s}", "press_fit", "TPU tyre stretched over the hub rim and glued with TPU cement", interference_mm=0.1, mechanical_key=True)
    add("weapon", "drum_core", "interlock", "urethane cast round the core between its two flanges and over three key ribs that carry the torque")
    add("drum_core", "axle", "press_fit", "core clamped between the bearings' inner rings by the bolt and its nut, bore pressed on the bolt", interference_mm=0.05)
    add("axle_nut", "axle", "screw", "M3 nyloc-height nut on the bolt end clamps ring, core and ring together")
    add("weapon_motor_stator", "shell", "screw", "three M2 screws through the bulkhead into the stator cross")
    add("weapon_motor_can", "weapon_motor_stator", "shaft", "the motor's own shaft runs in its own two ball bearings")
    add("motor_pulley", "weapon_motor_can", "press_fit", "pulley pressed on the 5 mm motor shaft with retaining compound", interference_mm=0.05)
    add("motor_bearing", "plate_l", "press_fit", "MR85ZZ pressed into the left plate from inside", interference_mm=0.05)
    add("weapon_motor_can", "motor_bearing", "shaft", "outer end of the 5 mm motor shaft runs in the plate's bearing, so belt pull does not bend it")
    add("belt", "motor_pulley", "interlock", "stretched O-ring sits in the pulley groove and drives the drum by friction")
    add("belt", "drum_core", "interlock", "stretched O-ring sits in the drum's left end groove and slips before the motor is hurt")
    add("battery", "shell", "interlock", "pack slides along x into the printed cradle; lips hold its top, bulkhead and right plate its ends")
    add("rx_esc", "shell", "tape", "foam tape on the full back face, 23 x 16 mm, to the rear wall of the battery cradle")
    add("weapon_esc", "shell", "tape", "foam tape on the full underside, 22 x 11 mm, to the belly of the shell")
    add("switch", "plate_r", "screw", "flange drawn on the inside of the plate by two M2 screws and nuts, lever in the window")
    for i in (0, 1):
        add(f"nut_sw_{i}", "switch", "screw", "M2 nut behind the switch flange, threadlocked on its screw")
    return c


def wires():
    w = lambda i, a, b, awg, kind, **kw: {"id": i, "from": a, "to": b, "awg": awg, "kind": kind, "slack_mm": 8, **kw}  # noqa: E731
    return [w("w_bat_sw", "battery.xt30", "switch.in", 22, "power"), w("w_sw_wesc", "switch.out", "weapon_esc.bat", 22, "power"),
            w("w_sw_rx", "switch.out", "rx_esc.bat", 24, "power"), w("w_rx_wesc", "rx_esc.wpn", "weapon_esc.rx", 30, "signal"),
            w("w_rx_r", "rx_esc.m1", "drive_r.terminals", 28, "motor"), w("w_rx_l", "rx_esc.m2", "drive_l.terminals", 28, "motor"),
            w("w_wesc_m", "weapon_esc.motor", "weapon_motor_stator.phases", 24, "motor", count=3)]


def build():
    right = ["plate_r", "drum_bearing_r", "drive_r", "hub_r", "wheel_r", "switch", "nut_sw_0", "nut_sw_1"]
    lft = ["plate_l", "drum_bearing_l", "motor_bearing", "drive_l", "hub_l", "wheel_l"]
    return {"name": "Tritongue", "generator": "make_spec.py", "profile": "aws2025", "robot_type": "drum", "locomotion": "roller",
            "weapon_orientation": "vspin", "can_run_inverted": False, "ground_z": 0.0,
            "reference_copy": {"robot": "Tritongue", "source": f"AWS wiki photos aws71 and aws73, {WIKI}"},
            "proven_design": {"robot": "Tritongue (AWS 71 and 73)", "source": WIKI},
            "weapon_lock": {"type": "removable_pin", "holes": ["plate_r", "plate_l"],
                            "note": "2.4 mm steel pin through the holes round the axle, right beside the drum core: the tongues stop on it"},
            "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2, "indicator": "rx_esc"},
            "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150},
                       {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150}],
            "reference": [{"image": f"reference/tritongue.{n}.webp", "mask": f"reference/tritongue.{n}_mask.png", "view": "iso", "approximate": True}
                          for n in ("aws71",)],
            "parts": parts(), "fasteners": fasteners(), "connections": connections(), "wires": wires(),
            "teardown": [{"parts": right, "dir": [1, 0, 0], "why": "five screws and the axle bolt free the right plate with its wheel, motor and switch"},
                         {"parts": lft, "dir": [-1, 0, 0], "why": "three screws and the axle nut free the left plate with its wheel and motor"}]}


if __name__ == "__main__":
    out = HERE / "spec.json"
    out.write_text(json.dumps(build(), indent=1))
    subprocess.run([sys.executable, "-m", "robot", "fasteners", str(out), "--fill"], check=True, stdout=subprocess.DEVNULL, cwd=HERE.parents[1])
    print("wrote", out)
