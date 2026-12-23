"""Writes robots/bolt/spec.json from src/bolt/params.py. Run from the repo root: python3 robots/bolt/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))
from bolt import params as P  # noqa: E402

CYAN, BLACK, CLEAR, WHITE, STEEL = "#23a7c0", "#202124", "#d5dde2", "#f2f2f0", "#b9bcc0"
SIDES = (("l", -1), ("r", 1))


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, material, process, color, label, up="+z", **kw):
    d = {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "label": label,
         "shape": {"type": "model", "file": "src/build_bolt.py", "params": {"part": pid}}, "at": [0, 0, 0], "rot": [0, 0, 0]}
    if process == "fdm":
        d["print_orientation"] = up
    return {**d, **kw}


def bought(pid, kind, cid, at, rot, label, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": rot, "label": label, **kw}


def joint(pivot, lo, hi):
    return {"kind": "revolute", "axis": [1, 0, 0], "pivot": r3((0, *pivot)), "min": lo, "max": round(hi, 2), "default": 0.0}


OPEN_CHANNEL = ("the photos show this part in the open centre channel under the push link: the real robot runs it "
                "uncovered, between the two panels and below the lift arms")
LIFT = {"parent": "scoop", "rotates_with": "lifter"}

parts = [
    made("tub", "structure", "petg", "fdm", CYAN, "printed cyan tub with side prongs, rear pods and motor beds", solid_fraction=0.7),
    *[made(f"panel_{s}", "armor", "petg", "fdm", CYAN, "printed cyan top panel", up="-z",
           split_cover_deviation="the real Bolt has two panels: the push link works in the open channel between them")
      for s, _ in SIDES],
    *[made(f"guard_{s}", "armor", "polycarbonate", "laser", CLEAR, "1.5 mm clear polycarbonate wheel guard") for s, _ in SIDES],
    made("scoop", "weapon", "polycarbonate", "laser", CLEAR, "1.5 mm clear polycarbonate lifting scoop", rotates_with="lifter",
         weapon={"kind": "lifter", "motor": "servo"}, actuated_by="servo", joint=joint(P.PIVOT, 0.0, P.LIFT_DEG)),
    *[made(f"arm_{s}", "other", "nylon", "fdm", BLACK, "printed black lift arm", up="+x", **LIFT) for s, _ in SIDES],
    made("rear_plate", "other", "nylon", "fdm", BLACK, "printed black cross plate with the link knuckles", up="-y",
         sharp_corners_ok="foot of the knuckle against the thick end tab, loaded in compression by the push link", **LIFT),
    made("link_pin", "other", "steel", "cots", STEEL, "M3 bolt shank through the knuckles and the link", stock="3 mm rod", **LIFT),
    made("link", "other", "nylon", "fdm", BLACK, "printed black push link", up="+x", rotates_with="link",
         joint=joint(P.KNUCKLE, 0.0, P.LINK_MAX_DEG)),
    made("horn", "other", "nylon", "fdm", WHITE, "white servo horn", up="+x", rotates_with="horn", actuated_by="servo",
         joint=joint((P.HORN_Y, P.HORN_Z), 0.0, P.HORN_MAX_DEG)),
    made("horn_pin", "other", "steel", "cots", STEEL, "M2 pin, horn to link", stock="2 mm rod", parent="horn", rotates_with="horn"),
    *[made(f"pivot_pin_{s}", "pin", "steel", "cots", STEEL, "3 mm dowel the lift arm turns on", stock="3 mm rod") for s, _ in SIDES],
    *[bought(f"motor_{s}", "motor", P.MOTOR_ID, (k * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z), [0, 0, 0 if k > 0 else 180],
             "N20 gearmotor", ports={"terminals": list(P.MOTOR_TAB)}, exposed=True, exposed_reason="as on the real robot: the gearbox end shows in the wheel well, "
             "between the lift arm, the wheel and the clear guard") for s, k in SIDES],
    *[bought(f"wheel_{s}", "wheel", P.WHEEL_ID, (k * P.WHEEL_X, P.AXLE_Y, P.AXLE_Z), [90, 0, 0 if k > 0 else 180],
             "ribbed 25 mm wheel") for s, k in SIDES],
    bought("servo", "servo", P.SERVO_ID, (P.SERVO_X, P.SERVO_Y, P.SERVO_Z), [90, 0, 90], "lift servo on its side, output inboard",
           exposed=True, exposed_reason=OPEN_CHANNEL),
    bought("battery", "battery", P.BATTERY_ID, (P.BAT_X, P.BAT_Y, P.BAT_Z), [0, 0, 90], "2S 180 mAh pack", retained="tape",
           exposed=True, exposed_reason=OPEN_CHANNEL),
    bought("esc", "esc", P.ESC_ID, (P.ESC_X, P.ESC_Y, P.ESC_Z), [0, 0, 90], "Malenki Nano receiver and drive ESC", retained="tape",
           exposed=True, exposed_reason=OPEN_CHANNEL),
    bought("switch", "switch", P.SWITCH_ID, (P.SWITCH_X, P.SWITCH_Y, P.SWITCH_Z), [0, 0, 90], "power switch, marked ON/OFF",
           tool_free=True, marked=True, off_dir=[0, -1, 0]),
]
fasteners, connections = [], []


def screw(sid, size, at, d, through, insert, label, parent=None):
    """Button-head screw into a heat-set; the insert sits right behind the clamped part."""
    grip = P.PANEL_T if through != ["rear_plate"] else P.PLATE_T
    host = label
    at, d = r3(at), r3(d)
    mid = [a + (grip + P.INSERT_L / 2) * v for a, v in zip(at, d)]
    rot = [0, 0, 0] if abs(d[2]) == 1 else [0, 90, 0] if abs(d[0]) == 1 else [90, 0, 0]
    if insert.startswith("ins_scoop"):
        rot = [-P.SCOOP_DEG, 0, 0]
    p = bought(insert, "insert", "heatset_m2", mid, rot, f"M2 heat-set in {host}")
    if parent:
        p.update(LIFT)
    parts.append(p)
    fasteners.append({"id": sid, "designation": size, "material": "steel", "at": at, "dir": d, "through": through,
                      "threads_into": insert, "tool": "hex1.3", "removable": True, "head": "button"})
    connections.append({"a": insert, "b": host, "method": "press_fit", "interference_mm": 0.05,
                        "reason": "M2 brass heat-set pressed hot into its printed boss, carries the screw's clamp load"})


for s, k in SIDES:
    for i, (x, y) in enumerate(P.PANEL_SCREWS):
        screw(f"s_panel_{s}{i}", "M2x5", (k * x, y, P.DECK_Z), (0, 0, -1), [f"panel_{s}"], f"ins_panel_{s}{i}", "tub")
    for i, (y, z) in enumerate((y, z) for y in P.GUARD_SCREW_Y for z in P.GUARD_SCREW_Z):
        screw(f"s_guard_{s}{i}", "M2x5", (k * (P.HALF_W + P.GUARD_T), y, z), (-k, 0, 0), [f"guard_{s}"], f"ins_guard_{s}{i}", "tub")
    for i, z in enumerate(P.PLATE_SCREW_Z):
        screw(f"s_plate_{s}{i}", "M2x8", (k * P.ARM_X, P.ARM_Y0 - P.PLATE_T, z), (0, 1, 0), ["rear_plate"], f"ins_plate_{s}{i}",
              f"arm_{s}", parent=True)
    for i, d in enumerate(P.SCOOP_SCREW_S):
        y, z = P.scoop_point(d, P.SCOOP_T)
        n0, n1 = P.scoop_point(d, 0), P.scoop_point(d, 1)
        screw(f"s_scoop_{s}{i}", "M2x5", (k * P.ARM_X, y, z), (0, n0[0] - n1[0], n0[1] - n1[1]), ["scoop"], f"ins_scoop_{s}{i}",
              f"arm_{s}", parent=True)
    connections += [
        {"a": f"pivot_pin_{s}", "b": "tub", "method": "press_fit", "interference_mm": 0.05,
         "reason": "3 mm steel dowel pressed through both pivot ears of the tub, carries the lift reaction in double shear"},
        {"a": f"arm_{s}", "b": f"pivot_pin_{s}", "method": "shaft", "clearance_mm": 0.1,
         "reason": "the arm lug turns on the fixed dowel with 0.1 mm radial running clearance"},
        {"a": f"motor_{s}", "b": f"wheel_{s}", "method": "press_fit", "interference_mm": 0.05, "mechanical_key": True,
         "reason": "3 mm D-shaft pressed into the D-bore of the wheel hub, the flat carries the drive torque"},
        {"a": f"motor_{s}", "b": "tub", "method": "interlock", "mechanical_key": True,
         "reason": "gearbox sits in a snug printed bed with an outboard lip and can ribs; the screwed panel's rib closes the top"},
    ]
connections += [
    {"a": "servo", "b": "horn", "method": "shaft", "mechanical_key": True,
     "reason": "horn boss keyed on the servo output spline with the centre screw, carries the lift torque"},
    {"a": "horn", "b": "horn_pin", "method": "press_fit", "interference_mm": 0.05,
     "reason": "2 mm pin pressed in the horn tip, carries the push load of the link in shear"},
    {"a": "horn_pin", "b": "link", "method": "shaft", "clearance_mm": 0.1,
     "reason": "the link's front eye turns on the horn pin, second joint of the four-bar"},
    {"a": "link_pin", "b": "rear_plate", "method": "press_fit", "interference_mm": 0.05,
     "reason": "M3 bolt clamped across the two knuckles with a lock nut, carries the push load in double shear"},
    {"a": "link", "b": "link_pin", "method": "shaft", "clearance_mm": 0.1,
     "reason": "the link's rear eye turns on the knuckle bolt between the two knuckles"},
    {"a": "servo", "b": "tub", "method": "interlock", "mechanical_key": True,
     "reason": "both servo ears drop into slotted printed posts that take the horn thrust; the left panel's rib holds it down"},
    {"a": "battery", "b": "tub", "method": "tape", "reason": "pack taped in its printed fence and pressed down by the right panel's rib"},
    {"a": "esc", "b": "tub", "method": "tape", "reason": "2 g board on foam tape on the flat tub floor, normal antweight practice"},
    {"a": "switch", "b": "tub", "method": "press_fit", "interference_mm": 0.05,
     "reason": "slide switch glued and pressed in its printed tray, slider up in the open channel"},
]
LOOP = ("four-bar loop: frame, link and horn move together; a sweep that turns one joint alone pulls this pin out of its own eye, "
        "which the real linkage cannot do")
allow = [{"a": a, "b": b, "max_depth_mm": 4.0, "reason": LOOP}
         for a, b in (("link", "link_pin"), ("link", "rear_plate"), ("link", "horn_pin"), ("link", "horn"))]

def lead(where):
    return {"external": True, "strain_relief": "hot glue", "exposed_reason": where}


LEAD_Z = P.ESC_Z + 4.0
wires = [
    {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 24, "kind": "power", "slack_mm": 6,
     **lead("pack lead crosses the open channel to the switch beside it, as the red lead does in the AWS 60 photo")},
    {"id": "w_sw_esc", "from": "switch.out", "to": "esc.bat", "awg": 24, "kind": "power", "slack_mm": 6,
     **lead("switched lead runs back along the open channel under the push link, seen in the AWS 63 photo")},
    {"id": "w_esc_ml", "from": "esc.m1", "to": "motor_l.terminals", "awg": 26, "kind": "motor", "slack_mm": 5,
     **lead("leaves the front of the board in the open channel, then goes under the left panel to the motor")},
    {"id": "w_esc_mr", "from": "esc.m2", "to": "motor_r.terminals", "awg": 26, "kind": "motor", "slack_mm": 5,
     **lead("leaves the rear of the board in the open channel, then goes under the right panel to the motor")},
    {"id": "w_esc_servo", "from": "esc.wpn", "to": "servo.signal", "awg": 26, "kind": "signal", "slack_mm": 5,
     **lead("servo lead crosses the channel floor behind the horn, below the push link"),
     "via": [[2.0, 24.3, LEAD_Z], [-14.0, 24.0, LEAD_Z], [P.SERVO_X, 26.0, P.SERVO_Z]]},
]
spec = {
    "name": "Bolt", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller", "generator": "make_spec.py", "ground_z": 0.0,
    "proven_design": {"robot": "Bolt", "source": "https://aws.fandom.com/wiki/Bolt"},
    "reference_copy": {"robot": "Bolt", "source": "AWS wiki photos aws57, aws60, aws63"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "can_run_inverted": False,
    "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": allow,
    "reference": [{"image": f"reference/bolt.{e}.webp", "mask": f"reference/bolt.{e}_mask.png", "view": "iso", "approximate": True}
                  for e in ("aws57", "aws63")],      # aws60: see `unused` in REFERENCE.json
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(len(parts), "parts", len(fasteners), "screws")
