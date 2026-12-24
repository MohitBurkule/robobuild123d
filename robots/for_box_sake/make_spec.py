"""Writes spec.json from src/for_box_sake/params.py.
Run from the repo root: python3 robots/for_box_sake/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from for_box_sake import params as P  # noqa: E402

PRINT = {"material": "petg", "process": "fdm", "solid_fraction": 1.0}
TPU = {"material": "tpu", "process": "fdm", "print_orientation": "+z", "solid_fraction": 0.4, "color": P.FOAM, "retained": "adhesive"}
EXPOSED = {"exposed": True, "exposed_reason": "only the output shaft and the wheel on it stand outside the box behind the side block, as on the real robot"}
O = [0.0, 0.0, 0.0]
DOWN = [0, 0, -1]
PHOTO = "for_box_sake.aws71.webp"

parts, fasteners, connections, wires, overlaps = [], [], [], [], []


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, rot=O, **kw):
    parts.append({"id": pid, "kind": kind, "at": r3(at), "rot": r3(rot), **kw,
                  "shape": {"type": "model", "file": "src/build_for_box_sake.py", "params": {"part": model or pid}}})


def cots(pid, kind, cid, at, rot=O, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": r3(rot), **kw})


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def screw(sid, d, length, at, through, into, grip, clear, dk, k, std, tool, sink=0.0, **kw):
    fasteners.append({"id": sid, "designation": f"M{d:g}x{length:g}", "material": "steel", "at": r3(at), "dir": DOWN, "through": through,
                      "threads_into": into, "tool": tool, "removable": True, "head": "countersunk" if sink else "button",
                      "hole": {"d": float(d), "clearance_d": clear, "into": "through", "side": "head", "length": float(length), "head": "csk" if sink else "button",
                               "head_std": std, "head_dk": dk, "head_k": k, "grip": round(grip, 3),
                               **({"csk_angle": 90.0, "csk_d": 2 * P.HOLE_R, "csk_depth": P.CSK_K, "sink": round(sink, 3)} if sink else {})}, **kw})


def m2(sid, length, at, through, into, grip, **kw):
    screw(sid, 2, length, at, through, into, grip, P.M2_CLEAR, P.M2_HEAD, P.M2_K, "ISO 7380-1", "hex1.3", **kw)


def insert(pid, host, at):
    cots(pid, "insert", P.INSERT_ID, at, retained="press_fit")
    join(pid, host, "press_fit", "M2 brass heat-set insert melted into a 2.9 mm bore; the knurl holds it against pull-out", interference_mm=0.15)
    overlaps.append({"a": pid, "b": host, "max_depth_mm": 0.2, "reason": "3.2 mm insert melted into its 2.9 mm bore"})


# ------------------------------------------------------------------------------------------------ body
made("base", "structure", **PRINT, print_orientation="+z", color=P.INNER, label="printed floor with motor cradles, pack ribs and screw bosses")
made("shell", "structure", **PRINT, print_orientation="-z", color=P.CLEAR, serviceable=True,
     label="translucent printed top, front slope, side blocks and nose in one piece")
join("shell", "base", "interlock", "six M2 screws into inserts in the floor clamp the floor inside the shell's walls, which locate it all round",
     mechanical_key=True)

for s, sx in (("l", 1), ("r", -1)):
    for end, (x, y) in zip("fb", P.DOMES):
        k = s + end
        insert(f"ins_dome_{k}", "base", [sx * x, y, P.DOME_BOSS_Z - P.INSERT_L / 2])
        made(f"washer_{k}", "other", "washer", [sx * x, y, P.TOP_Z], material="steel", process="laser", color=P.STEEL_C, label="M2 washer, 5 mm")
        join(f"washer_{k}", "shell", "screw", "clamped under the head of the dome screw, spreads its load on the printed top", mechanical_key=True)
        m2(f"scr_dome_{k}", P.DOME_L, [sx * x, y, P.TOP_Z + P.WASHER_T], [f"washer_{k}", "shell"], f"ins_dome_{k}",
           P.TOP_Z + P.WASHER_T - P.DOME_BOSS_Z, washer=True,
           reason="dome heads stand proud on the top as on the real robot: they are low, round and nothing can hook them")
    insert(f"ins_front_{s}", "base", [sx * P.HOLE_X, P.HOLE_Y, P.FRONT_BOSS_Z - P.INSERT_L / 2])
    screw(f"scr_front_{s}", 2, P.FRONT_L, [sx * P.HOLE_X, P.HOLE_Y, P.FRONT_HEAD_Z], ["shell"], f"ins_front_{s}", P.SEAT_T, P.M2_CLEAR,
          2 * P.CSK_R, P.CSK_K, "ISO 14581", "hex1.3", sink=P.TOP_Z - (P.HOLE_Y - P.CREASE_Y) * P.SLOPE - P.FRONT_HEAD_Z,
          reason="sunk deep in the hole of the slope, driven straight down like the four dome screws")

    # -------------------------------------------------------------------------------------------- drive
    for end, y in zip("fb", P.AXLES):
        k = s + end
        at = [sx * P.WHEEL_X, y, P.AXLE_Z]
        h, w, m = f"hub_{k}", f"wheel_{k}", f"motor_{k}"
        made(h, "pulley", f"hub_{s}", at, [90 * sx, 0, 0], **PRINT, print_orientation="+x" if sx > 0 else "-x", color=P.RIM, rotates_with=h,
             joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(at), "min": 0, "max": 360, "default": 0},
             label="printed ring hub, D bore")
        made(w, "wheel", "tyre", material="rubber", process="molded", color=P.FOAM, tyre_of=h, parent=h, rotates_with=h, retained="press_fit",
             retained_reason="tyre stretched on the hub rim, hub pressed on the shaft of the clamped gearbox",
             label="black foam rubber tyre")
        cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, y, P.AXLE_Z], [90, 0, 0 if sx > 0 else 180], retained="clamp",
             retained_reason="gearbox drops into a cradle on the floor; the screwed shell closes it from above", rotates_with="fixed",
             **(EXPOSED if end == "b" else {}))
        join(m, "base", "interlock", "gearbox sits in a close cradle of the floor, which takes the drive torque and side loads", mechanical_key=True)
        join(m, "shell", "interlock", "the thick top sits on the gearbox; the dome screws press it down into its cradle", mechanical_key=True)
        join(h, m, "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
        join(w, h, "press_fit", "foam rubber ring stretched over the hub rim and glued, as on the real wheels", interference_mm=0.2,
             mechanical_key=True)
        overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                         "reason": "D bore pressed on the D shaft: the turning flat passes the round side of the shaft in the sweep"})

# ------------------------------------------------------------------------------------------------ bought parts
cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], retained="pocket",
     retained_reason="ribs on four sides, soft TPU block under the screwed shell presses on it")
cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], retained="pocket",
     retained_reason="ribs on four sides, soft TPU block under the screwed shell presses on it")
cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 90], tool_free=True, marked=True, label="POWER ON/OFF",
     off_dir=[0, -1, 0], retained="screws")
for i, sy in enumerate((1, -1)):
    y = P.SW_Y + sy * P.SW_HOLE
    insert(f"ins_switch_{i}", "base", [P.SW_X, y, P.SW_SEAT - P.INSERT_L / 2])
    m2(f"scr_switch_{i}", P.SW_SCREW_L, [P.SW_X, y, P.SW_SEAT + P.SW_FLANGE_T], ["switch"], f"ins_switch_{i}", P.SW_FLANGE_T,
       access_before=["shell"], reason="the screws pull the switch flange flat onto its seat; nothing else touches the case")
for pad, what, host in (("bat_pad", "pack", "battery"), ("esc_pad", "board", "rx_esc")):
    made(pad, "other", **TPU, label=f"soft TPU block under the shell, presses on the {what}")
    join(pad, "shell", "glue", "self-adhesive soft TPU block on the underside of the shell, only pressed, never pulled")
    join(host, "base", "interlock", f"ribs on all four sides with 0.35 mm clearance hold the {what} in X and Y")
    join(host, "shell", "interlock", f"the soft TPU block under the screwed shell presses on the {what} and keeps it in its ribs")


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})


wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22)
for k, port in (("lf", "m1"), ("lb", "m1"), ("rf", "m2"), ("rb", "m2")):
    wire(f"w_m_{k}", f"rx_esc.{port}", f"motor_{k}.terminals", "motor", 26)

spec = {
    "name": "For Box Sake", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "For Box Sake", "source": "AWS fan wiki photo aws71"},
    "proven_design": {"robot": "For Box Sake", "source": "AWS 71 competitor photo (reference/)"},
    "electronics": {"failsafe": True, "radio": "2.4 GHz", "cells": 2},
    "can_run_inverted": True,
    "reference": [{"image": f"reference/{PHOTO}", "mask": f"reference/{PHOTO.replace('.webp', '_mask.png')}", "view": "front", "approximate": True}],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
