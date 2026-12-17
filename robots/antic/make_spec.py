"""Emit robots/antic/spec.json from src/antic/params.py (then run `robot fasteners --fill`)."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
sys.path.insert(0, SRC)

from antic import params as P  # noqa: E402
from antic import parts as PP  # noqa: E402

A = P.PLATE_ANG
AD = math.degrees(A)
HINGE = (0.0, P.HINGE_Y, P.HINGE_Z)


def model(part):
    return {"type": "model", "file": "src/build_antic.py", "params": {"part": part}}


def r3(v):
    return [round(float(c), 4) for c in v]


def world(p):
    return [p[0] + HINGE[0], p[1] + HINGE[1], p[2] + HINGE[2]]


NORMAL_DOWN = [0.0, -math.sin(A), -math.cos(A)]   # into the plate, from its top face
MOTOR = "n10_2200rpm_6v"
HEATSET = {"retained": "press_fit", "retained_reason": "brass heat-set insert melted into a 3.4 mm bore; the knurl locks it"}

parts = [
    {"id": "tub", "kind": "structure", "material": "asa", "process": "fdm", "print_orientation": "+z",
     "color": "#2b2b2b", "shape": model("tub"), "at": [0, 0, 0]},
    {"id": "hinge_pin", "kind": "pin", "material": "aluminium", "process": "cots", "color": "#9aa0a6",
     "volume_mm3": round(PP.build_pin().volume, 1), "shape": model("pin"), "at": r3(HINGE)},
    {"id": "plate", "kind": "weapon", "material": "polycarbonate", "process": "router_sheet", "color": "#1f1f1f",
     "weapon": {"kind": "flipper", "motor": "ram"}, "rotates_with": "plate",
     "shape": model("plate"), "at": r3(HINGE),
     "joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": r3(HINGE), "min": 0, "max": P.FLIP_DEG, "default": 0}},
    {"id": "knuckle", "kind": "structure", "material": "nylon", "process": "fdm", "print_orientation": "+x",
     "color": "#2b2b2b", "shape": model("knuckle"), "parent": "plate", "rotates_with": "plate", "at": [0, 0, 0]},
    {"id": "tip", "kind": "wedge", "material": "aluminium", "process": "laser", "color": "#c0567a",
     "shape": model("tip"), "parent": "plate", "rotates_with": "plate", "at": [0, 0, 0]},
    {"id": "wheel_l", "kind": "wheel", "material": "tpu", "process": "fdm", "print_orientation": "+x", "color": "#8b3a3a",
     "shape": model("wheel"), "at": r3([-P.WHEEL_X, P.AXLE_Y, P.AXLE_Z])},
    {"id": "wheel_r", "kind": "wheel", "material": "tpu", "process": "fdm", "print_orientation": "+x", "color": "#8b3a3a",
     "shape": model("wheel"), "at": r3([P.WHEEL_X, P.AXLE_Y, P.AXLE_Z])},
    {"id": "motor_l", "kind": "motor", "catalog": MOTOR, "at": r3([-P.MOTOR_X, P.AXLE_Y, P.AXLE_Z]), "rot": [0, 0, 180]},
    {"id": "motor_r", "kind": "motor", "catalog": MOTOR, "at": r3([P.MOTOR_X, P.AXLE_Y, P.AXLE_Z]), "rot": [0, 0, 0]},
    {"id": "co2", "kind": "other", "catalog": "co2_8g_threaded", "retained": "strap",
     "retained_reason": "sits in two printed saddles; a velcro strap through slots in the saddles holds it down, the regulator through the side wall stops it sliding",
     "at": r3([P.TANK_X, P.TANK_Y, P.TANK_Z])},
    {"id": "regulator", "kind": "other", "catalog": "co2_micro_regulator",
     "at": r3([P.REG_X, P.TANK_Y, P.TANK_Z])},
    {"id": "valve", "kind": "other", "catalog": "valve_10mm_2way_6v", "retained": "strap",
     "retained_reason": "cable-tied to the floor through two slots (the EV-2 body has no flat big enough for tape)",
     "at": r3([P.VALVE_X, P.VALVE_Y, P.VALVE_Z]), "rot": [0, 0, 90]},
    {"id": "ram", "kind": "other", "catalog": "ram_8bore_8stroke",
     "at": r3([P.RAM_X, P.RAM_Y, P.FLOOR_TOP + 0.5 + 12.0]), "rot": [0, -90, 0]},
    {"id": "battery", "kind": "battery", "catalog": "lipo_2s_180", "retained": "strap",
     "retained_reason": "velcro strap round the pack through two floor slots; the plate closes over it",
     "at": r3([P.BATT_X, P.BATT_Y, P.BATT_Z]), "rot": [0, 0, 90]},
    {"id": "esc_rx", "kind": "esc", "catalog": "malenki_nano", "retained": "tape",
     "retained_reason": "double-sided foam tape to the floor (3.5 g on 3.7 cm2)",
     "at": r3([P.ESC_X, P.ESC_Y, P.ESC_Z]), "rot": [0, 0, 90]},
    {"id": "valve_driver", "kind": "other", "catalog": "rc_switch_mosfet", "retained": "tape",
     "retained_reason": "heat-shrunk board on double-sided foam tape to the floor (0.6 g)",
     "at": r3([P.RCSW_X, P.RCSW_Y, P.RCSW_Z]), "rot": [0, 0, 90]},
    {"id": "switch", "kind": "switch", "catalog": "switch_bbb_ant_rvrn2", "tool_free": True, "marked": True,
     "label": "ON/OFF", "off_dir": [0, 0, -1], "at": r3([P.SWITCH_X, P.SWITCH_Y, P.SWITCH_Z]), "rot": [180, 0, 0]},
]

fasteners = []
holes = PP._plate_holes()
for i, (x, d) in enumerate(holes[:2]):
    iid = f"ins_k{i}"
    parts.append({"id": iid, "kind": "insert", "catalog": "heatset_m2_4", "parent": "plate", "rotates_with": "plate",
                  **HEATSET, "at": r3(PP._on_plate(x, d, -2.3)), "rot": [-AD, 0, 0]})
    fasteners.append({"id": f"bolt_k{i}", "designation": "M2x6", "material": "steel",
                      "at": r3(world(PP._on_plate(x, d, P.PLATE_T))), "dir": r3(NORMAL_DOWN),
                      "through": ["plate", "knuckle"], "threads_into": iid, "head": "button", "tool": "hex1.3",
                      "removable": True})
for i, (x, d) in enumerate(holes[2:]):
    nid = f"nut_tip{i}"
    parts.append({"id": nid, "kind": "nut", "catalog": "nut_m2", "parent": "plate", "rotates_with": "plate",
                  "at": r3(PP._on_plate(x, d, -P.TIP_T - 0.85)), "rot": [-AD, 0, 0]})
    fasteners.append({"id": f"bolt_tip{i}", "designation": "M2x5", "material": "steel",
                      "at": r3(world(PP._on_plate(x, d, P.PLATE_T))), "dir": r3(NORMAL_DOWN),
                      "through": ["plate", "tip"], "threads_into": nid, "head": "button", "tool": "hex1.3",
                      "removable": True})
for i, dx in enumerate((-7.5, 7.5)):
    nid = f"nut_switch{i}"
    parts.append({"id": nid, "kind": "nut", "catalog": "nut_m2",
                  "at": r3([P.SWITCH_X + dx, P.SWITCH_Y, P.SWITCH_Z - 2.0 + 0.25 + 0.8]), "rot": [0, 0, 30]})
    fasteners.append({"id": f"screw_switch{i}", "designation": "M2x5", "material": "steel",
                      "at": r3([P.SWITCH_X + dx, P.SWITCH_Y, P.GROUND_CLEARANCE]), "dir": [0.0, 0.0, 1.0],
                      "through": ["tub", "switch"], "threads_into": nid, "head": "csk", "tool": "hex1.5",
                      "removable": True})

conn = []
for sd in ("l", "r"):
    conn += [
        {"a": f"motor_{sd}", "b": "tub", "method": "interlock",
         "reason": "N10 gearbox drops into a 0.25 mm-per-side printed cradle against the side wall; an end stop under the can stops it sliding inboard"},
        {"a": f"wheel_{sd}", "b": f"motor_{sd}", "method": "press_fit", "interference_mm": 0.1, "mechanical_key": True,
         "reason": "TPU hub with a 3 mm D-bore pressed on the N10 D-shaft: the flat carries torque"},
    ]
conn += [
    {"a": "hinge_pin", "b": "tub", "method": "press_fit", "interference_mm": 0.05,
     "reason": "3 mm aluminium pin pressed through both side-wall hinge cheeks"},
    {"a": "knuckle", "b": "hinge_pin", "method": "pin", "reason": "printed hinge bar turns on the pin in a 3.2 mm bore"},
    {"a": "regulator", "b": "co2", "method": "interlock",
     "reason": "regulator screwed onto the cartridge's 3/8-24 UNF neck (pierces the seal); its body runs through the right wall"},
    {"a": "ram", "b": "tub", "method": "pin", "reason": "rear clevis on an M2 pin between the two printed floor cheeks"},
]

ins = [p["id"] for p in parts if p.get("kind") == "insert"]
allow = [{"a": f"motor_{sd}", "b": f"wheel_{sd}", "max_depth_mm": 0.6,
          "reason": f"the catalog N10 shaft is drawn round; the {sd} hub's D-bore flat sits on the real shaft flat"} for sd in ("l", "r")]
allow += [{"a": "hinge_pin", "b": "tub", "max_depth_mm": 0.1, "reason": "3 mm pin pressed into 2.95 mm wall bores"}]
allow += [{"a": i, "b": "knuckle", "max_depth_mm": 0.2, "reason": f"heat-set insert {i}: 3.5 mm knurl melted into a 3.4 mm bore"} for i in ins]

stroke_force = math.pi * 4.0 ** 2 * 10 * 0.1
spec = {
    "schema_version": "0.1",
    "name": "antic",
    "description": "AntiC - 150 g antweight CO2 pneumatic flipper: 8 g CO2 + micro regulator (10 bar) + 6 V solenoid valve "
                   "+ 8 mm single-acting ram under a rear-hinged polycarbonate plate; 2 x N10 rear drive.",
    "profile": "aws2025",
    "robot_type": "flipper",
    "locomotion": "roller",
    "units": "mm",
    "ground_z": 0.0,
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "claims": [
        {"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150},
        {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150},
    ],
    "sim": {"forward": [0, 1], "strategy": "lifter",
            "drive": {"max_rad_s": 230, "torque_Nm": 0.02},
            "lifter": {"group": "plate", "up_rad": round(math.radians(P.FLIP_DEG), 3), "down_rad": 0,
                       "torque_Nm": round(stroke_force * 0.017, 2), "lock": []},
            "danger": [{"deg": 0, "half_deg": 35, "reach_mm": 60}]},
    "wires": [
        {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "kind": "power", "awg": 22, "slack_mm": 10,
         "via": [[-28.0, 14.0, 14.0], [-28.0, -34.0, 13.0]]},
        {"id": "w_sw_esc", "from": "switch.out", "to": "esc_rx.bat", "kind": "power", "awg": 22, "slack_mm": 10,
         "via": [[-12.0, -41.0, 11.0], [4.0, -41.0, 8.0]]},
        {"id": "w_sw_drv", "from": "switch.out", "to": "valve_driver.bat", "kind": "power", "awg": 24, "slack_mm": 10,
         "via": [[-20.0, -33.0, 12.0], [9.0, -14.0, 12.0], [24.0, -1.0, 8.0]]},
        {"id": "w_m1", "from": "esc_rx.m1", "to": "motor_r.terminals", "kind": "motor", "awg": 26, "slack_mm": 10,
         "via": [[-4.0, -13.0, 10.0], [9.0, -14.0, 12.0], [9.0, -42.0, 12.0]]},
        {"id": "w_m2", "from": "esc_rx.m2", "to": "motor_l.terminals", "kind": "motor", "awg": 26, "slack_mm": 10,
         "via": [[-4.0, -41.0, 8.0], [-8.0, -44.0, 12.0]]},
        {"id": "w_wpn", "from": "esc_rx.wpn", "to": "valve_driver.sig", "kind": "signal", "awg": 28, "slack_mm": 10,
         "via": [[4.0, -13.0, 10.0], [16.0, -20.0, 9.0], [23.0, -20.0, 6.0]]},
        {"id": "w_coil", "from": "valve_driver.out", "to": "valve.coil", "kind": "power", "awg": 26, "slack_mm": 10},
    ],
    "reference": [{"image": "reference/antic_ref.png", "mask": "reference/antic_ref_mask.png", "view": "iso",
                   "approximate": True}],
    "allow_overlap": allow,
    "parts": parts,
    "fasteners": fasteners,
    "connections": conn,
}

with open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8") as f:
    json.dump(spec, f, indent=1)
print("wrote spec.json")
