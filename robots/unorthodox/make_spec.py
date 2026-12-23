"""Regenerates spec.json from src/unorthodox/params.py. Run from the repo root: python3 robots/unorthodox/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from unorthodox import params as P  # noqa: E402
from unorthodox.parts import horn_line  # noqa: E402

PRINT = {"material": "nylon", "process": "fdm", "solid_fraction": 1.0}   # thin walls, printed solid
BODY = {**PRINT, "material": "abs"}
O = [0.0, 0.0, 0.0]
UP, DOWN, LEFT, RIGHT = [0, 0, 1], [0, 0, -1], [-1, 0, 0], [1, 0, 0]


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    return {"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], **kw,
            "shape": {"type": "model", "file": "src/build_unorthodox.py", "params": {"part": model or pid}}}


def cots(pid, kind, cid, at, rot, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw}


# ------------------------------------------------------------------------------------------------ parts
scoop_joint = {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3([0, P.PIVOT_Y, P.PIVOT_Z]),
               "min": 0.0, "max": P.LIFT, "default": 0.0}
WITH_SCOOP = {"parent": "scoop", "rotates_with": "scoop"}
parts = [
    made("tub", "structure", **BODY, print_orientation="+z", color=P.GREEN, label="printed tub with fenders, one piece"),
    made("lid", "structure", **BODY, print_orientation="-z", color=P.GREEN, serviceable=True, label="top plate, 4 x M2 button screws"),
    made("bracket", "structure", **BODY, print_orientation="+x", color=P.DARK, label="servo clamp and journal for the right arm"),
    made("scoop", "weapon", **PRINT, print_orientation="-z", color=P.DARK, joint=scoop_joint, rotates_with="scoop",
         weapon={"kind": "lifter", "motor": "servo"}, actuated_by="servo", label="full-width scoop on two arms"),
    made("scoop_lip", "other", **PRINT, print_orientation="-z", color=P.LIP_GREEN, fused_with="scoop", **WITH_SCOOP,
         label="pale front strip of the scoop, same print"),
    made("horn", "other", material="aluminium", process="cnc", color=P.PURPLE, **WITH_SCOOP, label="purple aluminium servo arm, 25T"),
]
fasteners, connections, wires, overlaps = [], [], [], []
HEAD = {"M2": (3.5, 1.3), "M3": (5.7, 1.65)}
CLEAR = {"M2": P.M2_CLEAR, "M3": P.M3_CLEAR}


def screw(sid, size, length, at, direction, through, into, grip, tool, pilot, reason, **kw):
    dk, k = HEAD[size]
    fasteners.append({"id": sid, "designation": f"{size}x{length:g}", "material": "steel", "at": r3(at), "dir": r3(direction),
                      "through": through, "threads_into": into, "tool": tool, "removable": True, "head": "button", "reason": reason,
                      "hole": {"d": float(size[1:]), "clearance_d": CLEAR[size], "into": "through", "side": "head", "length": float(length),
                               "head": "button", "head_std": "ISO 7380-1", "head_dk": dk, "head_k": k, "grip": round(grip, 3),
                               "pilot_d": pilot}, **kw})


FORMING = "thread-forming screw into a printed column, as on the real robot; engagement is over 2 diameters"
for i, (x, y) in enumerate((s * a, b) for s in (1, -1) for a, b in (P.LID_SCREW_F, P.LID_SCREW_R)):
    screw(f"scr_lid_{i}", "M2", P.LID_SCREW_L, [x, y, P.TOP_Z], DOWN, ["lid"], "tub", P.LID_T, "hex1.3", P.M2_TAP, FORMING)
for i, (x, y) in enumerate(P.FOOT_SCREWS):
    screw(f"scr_foot_{i}", "M2", P.BRACKET_SCREW_L, [x, y, P.FOOT_Z0 + P.FOOT_T], DOWN, ["bracket"], "tub", P.FOOT_T, "hex1.3", P.M2_TAP, FORMING,
          access_before=["scoop", "horn", "lid"])
screw("scr_pivot", "M2", P.PIVOT_SCREW_L, [P.ARM_R_X1, P.PIVOT_Y, P.PIVOT_Z], LEFT, ["scoop"], "bracket", P.ARM_LIP + P.FIT, "hex1.3", P.M2_TAP,
      "retains the right arm on its printed journal; the journal carries the load")
screw("scr_horn", "M3", P.HORN_SCREW_L, [P.HORN_X0, P.PIVOT_Y, P.PIVOT_Z], RIGHT, ["horn"], "servo", P.SPLINE_X - P.HORN_X0, "hex2", P.M3_TAP,
      "the servo's own centre screw holds the horn on the spline")
for i, r in enumerate(P.HORN_HOLES[1:]):
    y, z = horn_line(r)
    screw(f"scr_arm_{i}", "M3", P.HORN_BOLT_L, [P.ARM_L_X1 - P.M3_HEAD_K - P.FIT, y, z], LEFT, ["scoop"], "horn",
          P.ARM_T - P.M3_HEAD_K - P.FIT, "hex2", P.M3_TAP, "bolts the left arm to the tapped horn, tips show outside as on the photo",
          rotates_with="scoop", access_before=["servo", "bracket"])

for s, sx in (("r", 1), ("l", -1)):
    at = [sx * P.WHEEL_X, P.AXLE_Y, P.AXLE_Z]
    w, h, m = f"wheel_{s}", f"hub_{s}", f"motor_{s}"
    parts += [
        made(h, "pulley", h, at, **PRINT, print_orientation="+x", color=P.HUB, rotates_with=h, label="printed hub, D bore",
             joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(at), "min": 0, "max": 360, "default": 0}),
        made(w, "wheel", "tyre", material="silicone", process="molded", color=P.BLACK, tyre_of=h, parent=h, rotates_with=h, label="silicone tyre"),
        cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z], [0, 0, 0 if sx > 0 else 180], retained="clamp",
             retained_reason="gearbox drops between two ribs against the wall; the ribs of the screwed lid hold it down", rotates_with="fixed")]
    connections += [
        {"a": m, "b": "tub", "method": "interlock", "mechanical_key": True,
         "reason": "gearbox sits between two ribs, the bay wall and a rear post, so the tub takes the drive torque"},
        {"a": m, "b": "lid", "method": "interlock", "mechanical_key": True,
         "reason": "two ribs under the screwed lid sit 0.15 mm above the gearbox, so the motor cannot lift out"},
        {"a": h, "b": m, "method": "press_fit", "interference_mm": 0.1, "mechanical_key": True,
         "reason": "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque"},
        {"a": w, "b": h, "method": "press_fit", "interference_mm": 0.2, "mechanical_key": True,
         "reason": "silicone tyre cast onto the printed hub and stretched over its rim"}]
    overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                     "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"})

parts += [
    cots("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.SERVO_Z], [90, 0, -90], retained="clamp",
         retained_reason="case sits under the tub's rear lip and the screwed bracket's front lip"),
    cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], [0, 0, 0], retained="pocket",
         retained_reason="four corner posts, the screwed bracket's foot sits 0.15 mm above the pack"),
    cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [0, 0, 0], retained="pocket",
         retained_reason="four corner posts, the servo case sits 0.15 mm above the board"),
    cots("switch", "switch", P.SWITCH_ID, [*P.SWITCH_XY, P.SW_Z], [0, 0, 90], tool_free=True, marked=True, label="POWER ON/OFF",
         off_dir=[0, -1, 0], retained="screws"),
]
for i, s in enumerate((1, -1)):
    x, y = P.SWITCH_XY
    screw(f"scr_switch_{i}", "M2", P.SWITCH_SCREW_L, [x, y + s * P.SW_HOLE, P.SW_SEAT + P.SW_FLANGE_T], DOWN, ["switch"], "tub",
          P.SW_FLANGE_T, "hex1.3", P.M2_TAP, FORMING, access_before=["lid"])

connections += [
    {"a": "servo", "b": "tub", "method": "interlock", "mechanical_key": True,
     "reason": "rear wall with a lip over the case, ledges below and a stop at the gear end take the lifting reaction"},
    {"a": "servo", "b": "bracket", "method": "interlock", "mechanical_key": True,
     "reason": "bracket's front wall, lip and side wall close the servo's seat and are held by three M2 screws"},
    {"a": "horn", "b": "servo", "method": "shaft", "mechanical_key": True,
     "reason": "25 tooth spline carries the lifting torque, centre screw keeps the horn on"},
    {"a": "scoop", "b": "bracket", "method": "shaft", "clearance_mm": 0.15,
     "reason": "right arm turns on the bracket's printed 7.8 mm journal in line with the servo spline"},
    {"a": "battery", "b": "tub", "method": "interlock", "reason": "four corner posts carry the pack and stop it sideways, 0.15 mm clearance"},
    {"a": "battery", "b": "bracket", "method": "interlock", "reason": "the screwed bracket's foot sits 0.15 mm above the pack and holds it down"},
    {"a": "rx_esc", "b": "tub", "method": "interlock", "reason": "four corner posts carry the board and stop it sideways, 0.15 mm clearance"},
    {"a": "rx_esc", "b": "servo", "method": "interlock", "reason": "the clamped servo case sits 0.15 mm above the board and keeps it on its posts"},
]
overlaps.append({"a": "horn", "b": "servo", "max_depth_mm": 0.2, "reason": "splined bore modelled round at the spline's outside diameter"})


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})


wire("w_bat_sw", "battery.jst", "switch.in", "power", 22)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22)
wire("w_m_r", "rx_esc.m1", "motor_r.terminals", "motor", 26)
wire("w_m_l", "rx_esc.m2", "motor_l.terminals", "motor", 26)
wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 26)

spec = {
    "name": "UnorthodoX", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "UnorthodoX", "source": "AWS fan wiki photos aws74, aws76"},
    "proven_design": {"robot": "UnorthodoX", "source": "https://aws.fandom.com/wiki/UnorthodoX"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "external_pin", "note": "scoop rests on the floor under gravity and stores no energy; the switch isolates the servo"},
    "reference": [{"image": f"reference/unorthodox.{a}.webp", "mask": f"reference/unorthodox.{a}_mask.png", "view": "iso", "approximate": True}
                  for a in ("aws74", "aws76")],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
