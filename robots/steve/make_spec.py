"""Emit robots/steve/spec.json from the parametric dimensions in src/steve/params.py."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(HERE, "src")
for _p in (ROOT, SRC):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from steve import params as P  # noqa: E402


def model(part):
    return {"type": "model", "file": "src/build_steve.py", "params": {"part": part}}


def r3(p):
    return [r3(v) if isinstance(v, (list, tuple)) else round(float(v), 4) for v in p]


from steve.parts import pillar_top  # noqa: E402
from steve import parts as PP  # noqa: E402
from build123d import Box  # noqa: E402


def top_z(solid, x, y, ring=1.45):
    """Highest Z of `solid` (local frame) on the head bearing ring (radius `ring`) round a hole at (x, y)."""
    zs = []
    for dx, dy in ((ring, 0), (-ring, 0), (0, ring), (0, -ring)):
        hit = solid & Box(0.2, 0.2, 200.0).translate((x + dx, y + dy, 0.0))
        if hit.volume > 1e-6:
            zs.append(hit.bounding_box().max.Z)
    return max(zs)


def jnt(pivot, axis, lo, hi):
    return {"kind": "revolute", "axis": axis, "pivot": r3(pivot), "min": lo, "max": hi, "default": 0}


lid_xc = (P.SLOT_W / 2.0 + P.TUB_W / 2.0) / 2.0
lid_yc = (P.TUB_REAR_Y + P.TUB_DECK_END_Y) / 2.0
lid_zc = P.LID_Z + P.LID_T / 2.0 + 0.15
MOTOR = "n10_2200rpm_6v"
HORN_V = round(PP.build_horn().volume, 1)
PIN_V = round(PP.build_hinge_pin().volume, 1)

parts = [
    {"id": "tub", "kind": "structure", "material": "pla", "process": "fdm", "print_orientation": "+z",
     "color": "#0f3b1e", "shape": model("tub"), "at": [0, 0, 0]},

    {"id": "lid_l", "kind": "structure", "material": "pla", "process": "fdm", "print_orientation": "+z",
     "color": "#0f3b1e", "shape": model("lid_l"), "at": r3([lid_xc, lid_yc, lid_zc])},
    {"id": "lid_r", "kind": "structure", "material": "pla", "process": "fdm", "print_orientation": "+z",
     "color": "#0f3b1e", "shape": model("lid_r"), "at": r3([-lid_xc, lid_yc, lid_zc])},

    {"id": "guard_l", "kind": "structure", "material": "polycarbonate", "process": "cnc",
     "color": "#0f3b1e", "shape": model("guard_l"), "at": r3([P.GUARD_X + P.GUARD_T / 2.0, P.WHEEL_Y, P.AXLE_Z])},
    {"id": "guard_r", "kind": "structure", "material": "polycarbonate", "process": "cnc",
     "color": "#0f3b1e", "shape": model("guard_r"), "at": r3([-(P.GUARD_X + P.GUARD_T / 2.0), P.WHEEL_Y, P.AXLE_Z])},

    {"id": "wheel_l", "kind": "wheel", "material": "tpu_95a", "process": "fdm", "print_orientation": "+x",
     "color": "#222222", "shape": model("wheel_l"), "at": r3([P.WHEEL_X, P.WHEEL_Y, P.AXLE_Z]),
     },
    {"id": "wheel_r", "kind": "wheel", "material": "tpu_95a", "process": "fdm", "print_orientation": "+x",
     "color": "#222222", "shape": model("wheel_r"), "at": r3([-P.WHEEL_X, P.WHEEL_Y, P.AXLE_Z]),
     },

    {"id": "flipper", "kind": "weapon", "material": "nylon", "process": "fdm", "print_orientation": "+z",
     "weapon": {"kind": "flipper", "motor": "servo"}, "rotates_with": "flipper",
     "color": "#25282a", "shape": model("flipper"), "at": r3([0, P.HINGE_Y, P.HINGE_Z]),
     "joint": jnt([0, P.HINGE_Y, P.HINGE_Z], [1, 0, 0], 0, P.FLIP_OPEN_DEG)},

    {"id": "scoop", "kind": "weapon", "material": "aluminium", "process": "sheet_bent", "rotates_with": "flipper",
     "weapon": {"kind": "flipper", "motor": "servo", "reduction": 1.0},
     "color": "#b8c0c8", "shape": model("scoop"),
     "at": [0, 0, 0],
     "parent": "flipper"},

    {"id": "hinge_pin", "kind": "fastener", "material": "steel", "process": "cots", "volume_mm3": PIN_V,
     "color": "#888888", "shape": model("hinge_pin"), "at": r3([0, P.HINGE_Y, P.HINGE_Z])},

    {"id": "motor_l", "kind": "motor", "catalog": MOTOR,
     "at": r3([P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z]), "rot": [0, 0, 0]},
    {"id": "motor_r", "kind": "motor", "catalog": MOTOR,
     "at": r3([-P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z]), "rot": [0, 0, 180]},

    {"id": "servo", "kind": "actuator", "catalog": "servo_cs07",
     "at": r3([P.SERVO_X, P.SERVO_Y, P.SERVO_Z]), "rot": [90, 0, 90]},
    {"id": "horn", "kind": "structure", "material": "nylon", "process": "fdm", "print_orientation": "+x",
     "color": "#333333", "shape": model("horn"), "at": r3([P.HORN_X, P.HORN_Y, P.HORN_Z]),
     "volume_mm3": HORN_V},

    {"id": "battery", "kind": "battery", "catalog": "lipo_2s_180", "retained": "velcro",
     "retained_reason": "velcro strap round the pack to the bay floor; bay walls and the bolted lid box it in",
     "at": r3([P.BATT_X, P.BATT_Y, P.BATT_Z]), "rot": [0, 0, -90]},
    {"id": "esc_rx", "kind": "esc", "catalog": "malenki_nano", "retained": "tape",
     "retained_reason": "double-sided foam tape to the top of the pack; the lid stops it lifting",
     "at": r3([P.BATT_X, P.BATT_Y, P.ESC_Z]), "rot": [0, 0, -90]},
    {"id": "switch", "kind": "switch", "catalog": "switch_bbb_ant_rvrn2",
     "tool_free": True, "marked": True, "label": "ON/OFF", "off_dir": [0, 0, -1],
     "at": r3([P.SWITCH_X, P.SWITCH_Y, P.SWITCH_Z]), "rot": [180, 0, 0]},
]

fasteners = []
HEATSET = {"retained": "press_fit", "retained_reason": "brass heat-set insert melted into a 3.4 mm bore; the knurl locks it"}
_lids = {"l": PP.build_lid(1), "r": PP.build_lid(-1)}
for side, sx in (("l", 1.0), ("r", -1.0)):
    for i, py in enumerate(P.PILLAR_YS):
        zt = pillar_top(py)
        _lid = _lids[side]
        iid = f"ins_{side}{i}"
        parts.append({"id": iid, "kind": "insert", "catalog": "heatset_m2_4", **HEATSET,
                      "at": r3([sx * P.PILLAR_X, py, zt - 2.3])})
        fasteners.append({"id": f"bolt_lid_{side}{i}", "designation": "M2x8", "material": "steel",
                          "at": r3([sx * P.PILLAR_X, py, top_z(_lid, sx * (P.PILLAR_X - lid_xc), py - lid_yc) + lid_zc]), "dir": [0.0, 0.0, -1.0],
                          "through": [f"lid_{side}"], "threads_into": iid, "head": "button",
                          "tool": "hex1.3", "removable": True})

for side, sx in (("l", 1.0), ("r", -1.0)):
    for i, dz in enumerate((-10.0, 10.0)):
        fasteners.append({"id": f"bolt_guard_{side}{i}", "designation": "M2x8", "material": "steel",
                          "at": r3([sx * (P.GUARD_X + P.GUARD_T), P.WHEEL_Y - 15.0, P.AXLE_Z + dz]),
                          "dir": [-sx, 0.0, 0.0], "through": [f"guard_{side}"], "threads_into": "tub",
                          "head": "button", "tool": "hex1.3", "removable": True})
for i, ey in enumerate((P.SERVO_Y - 13.75, P.SERVO_Y + 13.75)):
    fasteners.append({"id": f"screw_servo{i}", "designation": "M2x8", "material": "steel",
                      "at": r3([P.SERVO_X + 6.9 - 1.25, ey, P.SERVO_Z]), "dir": [1.0, 0.0, 0.0],
                      "through": ["servo"], "threads_into": "tub", "head": "button", "tool": "hex1.3", "removable": True})
for i, dx in enumerate((-7.5, 7.5)):
    nid = f"nut_switch{i}"
    parts.append({"id": nid, "kind": "nut", "catalog": "nut_m2",
                  "at": r3([P.SWITCH_X + dx, P.SWITCH_Y, P.SWITCH_Z - 2.0 + 0.25 + 0.8]), "rot": [0, 0, 30]})
    fasteners.append({"id": f"screw_switch{i}", "designation": "M2x5", "material": "steel",
                      "at": r3([P.SWITCH_X + dx, P.SWITCH_Y, P.GROUND_CLEARANCE]), "dir": [0.0, 0.0, 1.0],
                      "through": ["tub", "switch"], "threads_into": nid, "head": "csk", "tool": "hex1.3",
                      "removable": True})
_scoop = PP.build_scoop()
for i, (bx, by) in enumerate(P.SCOOP_BOLTS):
    ly = by - P.HINGE_Y
    zt = top_z(_scoop, bx, ly) + P.HINGE_Z
    iid = f"ins_scoop{i}"
    parts.append({"id": iid, "kind": "insert", "catalog": "heatset_m2_4", "parent": "flipper", **HEATSET,
                  "rotates_with": "flipper", "at": r3([bx, ly, PP.scoop_seat_local() - 2.3])})
    fasteners.append({"id": f"bolt_scoop{i}", "designation": "M2x6", "material": "steel",
                      "at": r3([bx, by, zt]), "dir": [0.0, 0.0, -1.0],
                      "through": ["scoop", "flipper"], "threads_into": iid, "head": "button", "tool": "hex1.3",
                      "removable": True})

conn = []
for side in ("l", "r"):
    conn += [
        {"a": f"motor_{side}", "b": "tub", "method": "interlock",
         "reason": "N10 gearbox drops into a 0.25 mm-per-side pocket in the printed cradle against the side wall; the bolted lid closes the top"},
        {"a": f"wheel_{side}", "b": f"motor_{side}", "method": "press_fit", "interference_mm": 0.1,
         "mechanical_key": True,
         "reason": "TPU hub with a 3 mm D-bore pressed on the N10 D-shaft: the flat carries torque, the press stops it walking off"},
        {"a": f"guard_{side}", "b": "tub", "method": "screw",
         "reason": "two M2x6 screws through the 1.5 mm polycarbonate plate into the rear printed standoffs"},
    ]
conn += [
    {"a": "hinge_pin", "b": "tub", "method": "press_fit", "interference_mm": 0.05,
     "reason": "2 mm silver-steel pin pressed through the two slot walls"},
    {"a": "flipper", "b": "hinge_pin", "method": "pin",
     "reason": "printed arm turns on the 2 mm steel pin in a 2.2 mm bore"},
    {"a": "scoop", "b": "flipper", "method": "screw",
     "reason": "four M2 bolts with nuts clamp the aluminium scoop to the arm nose"},
    {"a": "servo", "b": "tub", "method": "screw",
     "reason": "both servo ears screwed with M2 self-tappers into the printed posts on the slot wall"},
    {"a": "esc_rx", "b": "battery", "method": "tape",
     "reason": "Malenki Nano taped to the top of the pack with double-sided foam tape; the lid stops it lifting"},
    {"a": "horn", "b": "servo", "method": "interlock",
     "reason": "horn hub splined on the servo output (25T) and held by the servo's own M2 horn screw"},
    {"a": "switch", "b": "tub", "method": "screw",
     "reason": "switch flange screwed to the bay floor with two M2 screws, lever reachable through the floor slot"},
]

spec = {
    "schema_version": "0.1",
    "name": "steve",
    "description": "Steve (Stewie) - UK 150 g antweight rear-hinged servo flipper with a wide aluminium front scoop and outboard wheel guards.",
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
            "lifter": {"group": "flipper", "up_rad": 0.7, "down_rad": 0, "torque_Nm": 0.15, "lock": []},
            "danger": [{"deg": 0, "half_deg": 35, "reach_mm": 60}]},
    "wires": [
        {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "kind": "power", "awg": 22, "slack_mm": 10,
         "via": [[31.0, -8.0, 22.0], [20.0, -28.0, 22.0]]},
        {"id": "w_sw_esc", "from": "switch.out", "to": "esc_rx.bat", "kind": "power", "awg": 22, "slack_mm": 10,
         "via": [[21.0, -28.0, 22.0], [15.5, 10.0, 22.0]]},
        {"id": "w_m1", "from": "esc_rx.m1", "to": "motor_l.terminals", "kind": "motor", "awg": 26, "slack_mm": 10,
         "via": [[12.0, -12.5, 18.0], [12.0, -20.0, 14.0]]},
        {"id": "w_m2", "from": "esc_rx.m2", "to": "motor_r.terminals", "kind": "motor", "awg": 26, "slack_mm": 10,
         "via": [[12.0, 12.0, 22.0], [12.0, -30.0, 22.0], [12.0, -38.5, 6.0], [-12.0, -38.5, 6.0], [-12.0, -20.0, 14.0]]},
        {"id": "w_servo", "from": "esc_rx.wpn", "to": "servo.signal", "kind": "signal", "awg": 28, "slack_mm": 10,
         "via": [[12.0, -10.0, 18.0], [12.5, -30.0, 22.0], [12.5, -38.5, 6.5], [-12.5, -38.5, 6.5],
                 [-12.5, -25.0, 21.0], [-16.0, -13.0, 18.0]]},
    ],
    "allow_overlap": [{"a": f"motor_{sd}", "b": f"wheel_{sd}", "max_depth_mm": 0.6,
                       "reason": "the catalog N10 shaft is drawn round; the hub's D-bore flat sits on the real shaft's flat"}
                      for sd in ("l", "r")] + [
                      {"a": "hinge_pin", "b": "tub", "max_depth_mm": 0.1,
                       "reason": "2 mm pin pressed into 1.95 mm bores in the slot walls"}] + [{"a": p["id"], "b": ("flipper" if p.get("parent") == "flipper" else "tub"), "max_depth_mm": 0.2,
                       "reason": "heat-set insert: 3.5 mm knurl melted into a 3.4 mm bore"}
                      for p in parts if p.get("kind") == "insert"],
    "parts": parts,
    "fasteners": fasteners,
    "connections": conn,
}
out_path = os.path.join(HERE, "spec.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(spec, f, indent=2)
print("Wrote", out_path)
