"""Regenerates spec.json from src/counterinsurgency/params.py. Run from the repo root: python3 robots/counterinsurgency/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from counterinsurgency import params as P  # noqa: E402
from counterinsurgency import parts as G  # noqa: E402
from robot.cad.holes import hole_plan  # noqa: E402

PETG = {"material": "petg", "process": "fdm", "solid_fraction": 1.0}
O = [0.0, 0.0, 0.0]
A = P.TILT
RIGHT, LEFT = [-A, 0, 0], [A, 0, 180]       # parallel to the lid, facing right / left


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    return {"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], **kw,
            "shape": {"type": "model", "file": "src/build_counterinsurgency.py", "params": {"part": model or pid}}}


def cots(pid, kind, cid, at, rot, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": r3(rot), **kw}


parts = [
    made("tub", "structure", **PETG, print_orientation="+z", color=P.BLACK, label="printed tub with five prongs and wheel guards, one piece"),
    made("clear_tip", "other", **PETG, print_orientation="+z", color=P.CLEARISH, fused_with="tub", label="clear end of the middle prong, same print"),
    made("lid", "structure", **PETG, print_orientation="-z", color=P.DARK, serviceable=True, label="flat lid, 4 x M2 countersunk screws"),
]
fasteners, connections, wires, overlaps = [], [], [], []
THREAD_WHY = "thread-forming screw straight into the print, as on the real robot; engagement is over 2.5 diameters"

for key in P.SCREWS:
    rec = hole_plan(P.on_lid(*P.SCREWS[key]), [-c for c in P.NORMAL], P.LID_SCREW, "csk", "tapped", grip=P.LID_T)[1]
    fasteners.append(rec.to_spec(f"scr_lid_{key}", ["lid"], "tub", "ph1", material="steel", removable=True, reason=THREAD_WHY))

for s, sx, rot in (("r", 1, RIGHT), ("l", -1, LEFT)):
    w, h, m = f"wheel_{s}", f"hub_{s}", f"motor_{s}"
    # the wheel is pressed on the motor on the bench; the three drop into the tub together from above
    at = [P.WHEEL_X - P.MOTOR_X, 0, 0]
    parts.append(made(h, "pulley", "hub", at, **PETG, print_orientation="+x", color=P.HUB, rotates_with=h, parent=m,
                      joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(at), "min": 0, "max": 360, "default": 0},
                      label="printed 4-spoke hub, D bore"))
    parts.append(made(w, "wheel", "tyre", O, material="rubber", process="molded", color=P.TYRE, tyre_of=h, rotates_with=h, parent=h,
                      label="cast rubber tyre"))
    parts.append(cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z], rot, retained="clamp",
                      retained_reason="drops between the rear wall and a rib; the screwed lid presses on it from above", rotates_with="fixed"))
    connections += [
        {"a": m, "b": "tub", "method": "interlock", "mechanical_key": True,
         "reason": "gearbox sits between the rear wall, a rib, the side wall and an end stop, so the tub takes the drive torque"},
        {"a": m, "b": "lid", "method": "interlock", "mechanical_key": True,
         "reason": "the lid sits 0.15 mm above the gearbox and is held by four M2 screws, so the motor cannot lift out"},
        {"a": h, "b": m, "method": "press_fit", "interference_mm": 0.1, "mechanical_key": True,
         "reason": "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque"},
        {"a": w, "b": h, "method": "press_fit", "interference_mm": 0.2, "mechanical_key": True,
         "reason": "rubber tyre stretched over the hub rim and glued, white glue shows in the photo"}]
    overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                     "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"})

parts += [
    cots("battery", "battery", P.BATTERY_ID, P.BAT_AT, LEFT, retained="pocket", retained_reason="stops on all sides, two ribs under the lid hold it down"),
    cots("rx_esc", "esc", P.ESC_ID, P.ESC_AT, LEFT, retained="pocket", retained_reason="on two ledges with lips, the lid closes it from above"),
    cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 0], tool_free=True, marked=True,
         label="POWER ON/OFF", off_dir=[1, 0, 0], retained="screws"),
]
for i, (x, y) in enumerate(G.switch_screws()):
    rec = hole_plan((x, y, P.SW_SEAT - P.SW_FLANGE_T), (0, 0, 1), P.SWITCH_SCREW, "button", "tapped", grip=P.SW_FLANGE_T)[1]
    fasteners.append(rec.to_spec(f"scr_switch_{i}", ["switch"], "tub", "hex1.3", material="steel", removable=True, reason=THREAD_WHY))

connections += [
    {"a": "battery", "b": "tub", "method": "interlock", "reason": "stops on all four sides and two rails under the pack locate it"},
    {"a": "battery", "b": "lid", "method": "interlock", "reason": "two ribs under the screwed lid sit 0.15 mm above the pack"},
    {"a": "rx_esc", "b": "tub", "method": "interlock", "reason": "board rests on two ledges whose lips locate it in X and Y"},
    {"a": "rx_esc", "b": "lid", "method": "interlock", "reason": "the screwed lid sits 0.15 mm above the board and keeps it on its ledges"},
]


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})


# out past the end of the board, back under it, then behind its rear ledge
UNDER_ESC = [[P.ESC_X - P.ESC_L / 2 - 2 * P.RUN, P.ESC_AT[1] - P.POST, P.LOW_LANE + P.POST], [P.ESC_X - 2 * P.POST, P.ESC_AT[1], P.LOW_LANE],
             [P.ESC_X + 2 * P.POST, P.ESC_AT[1] - 2 * P.POST, P.LOW_LANE]]
wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22)
wire("w_m_r", "rx_esc.m2", "motor_r.terminals", "motor", 26)
wire("w_m_l", "rx_esc.m1", "motor_l.terminals", "motor", 26, UNDER_ESC)

spec = {
    "name": "Counterinsurgency", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller",
    "generator": "make_spec.py",
    "reference_copy": {"robot": "Counterinsurgency", "source": "AWS fan wiki photo aws76"},
    "electronics": {"failsafe": True, "weapon_remote_disable": False, "radio": "2.4 GHz", "cells": 2},
    "can_run_inverted": False,
    "reference": [{"image": "reference/counterinsurgency.aws76.webp", "mask": "reference/counterinsurgency.aws76_mask.png", "view": "iso",
                   "approximate": True}],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
