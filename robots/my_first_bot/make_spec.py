"""Write robots/my_first_bot/spec.json from src/firstbot/params.py. Run from the repo root:
python robots/my_first_bot/make_spec.py [aws67]   (aws67: steel blade and clear plate on the front, black arm -> spec_blade.json)

Made parts are built in world coordinates at rest, so they sit at the origin; moving ones carry a joint.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..")), os.path.join(HERE, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from firstbot import params as P  # noqa: E402
from firstbot import parts as G  # noqa: E402

BLADE = "aws67" in sys.argv[1:]
OUT = os.path.join(HERE, "spec_blade.json" if BLADE else "spec.json")
WHITE, GREY, BLACK = "#eceee6", "#4d4f58", "#17191a"
SHELL, ARM = ("#d9b445", "#1f2b29") if BLADE else (WHITE, WHITE)
PLASTIC = "abs"
NOSE = "petg"             # stronger than ABS across the layers, where a hit on the wedge tip bends it
POSE = P.ARM67_DEG if BLADE else 0.0
UNTIL = " [expires 2028-12-31]"
parts, fasteners, connections, overlaps = [], [], [], []


def r4(p):
    return [round(float(v), 4) for v in p]


def euler(x_axis, z_axis):
    """rot [rx, ry, rz] (R = Rz Ry Rx) that sends local X and Z onto the given world axes."""
    x, z = x_axis, z_axis
    y = (z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0])
    ry = -math.asin(max(-1.0, min(1.0, x[2])))
    return r4([math.degrees(math.atan2(y[2], z[2])), math.degrees(ry), math.degrees(math.atan2(x[1], x[0]))])


def made(pid, kind, label, orient, color, material=PLASTIC, process="fdm", part=None, **kw):
    p = {"id": pid, "kind": kind, "material": material, "process": process,
         "shape": {"type": "model", "file": "src/build_first_bot.py", "params": {"part": part or pid}},
         "at": [0.0, 0.0, 0.0], "rot": r4([G.TILT.get(part or pid, 0.0), 0.0, 0.0]), "color": color, "label": label, **kw}
    if process == "fdm":
        p["print_orientation"] = orient
    parts.append(p)


def bought(pid, kind, cid, at, rot, label, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r4(at), "rot": r4(rot), "label": label, **kw})


def connect(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


# ------------------------------------------------------------------------------------------------ made parts
made("tub", "structure", "printed tub: floor, side walls, rounded rear, motor cradles, servo bed", "+z", SHELL,
     sharp_corners_ok="screw columns and wall feet are r 1.1; what is left are the corners of the lid seat, where the lid only presses down, "
                      "and the feet of 1.2 mm locating fences that carry no weight")
made("lid", "structure", "flat lid with arm slot; its ribs clamp motors, battery and servo", "-z", SHELL,
     sharp_corners_ok="ribs are r 1.1 at the root and only pressed on; what is left are the 0.3 mm deep eye recesses and rib ends in compression")
made("wedge", "wedge", "front wedge, one plane with the lid", "-z", SHELL, material=NOSE, part="wedge67" if BLADE else None)
for tag, side in (("r", "right"), ("l", "left")):
    made(f"eye_{tag}", "other", f"{side} eye dome, glued into the lid", "+z", "#f4f3f8")
    made(f"pupil_{tag}", "other", f"{side} pupil, dark second colour of the eye print", "+z", GREY, fused_with=f"eye_{tag}")
pivot = r4([P.ARM_X, P.PIVOT_Y, P.PIVOT_Z])
made("arm", "other", "cranked waving arm on the servo spline", "+x", ARM, actuated_by="servo",
     joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": pivot, "min": P.ARM_MIN, "max": P.ARM_MAX, "default": POSE})
made("prop", "other", "propeller cap on the arm", "+z", ARM, part="prop67" if BLADE else None, parent="arm")
if BLADE:
    made("blade", "wedge", "flat 0.8 mm steel scraper strip", None, "#b8b2ab", "steel", "laser")
    made("plate", "armor", "clear polycarbonate plate over the wedge, clamps the blade", None, "#dfe3ee", "pc", "cnc")

# ---------------------------------------------------------------------------------------------- bought parts
for side, tag in ((1, "r"), (-1, "l")):
    bought(f"motor_{tag}", "motor", P.MOTOR_ID, [side * P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z], [0, 0, 90 * (1 - side)],
           "N10 1000 rpm gearmotor, clamped between cradle and lid")
    made(f"wheel_{tag}", "wheel", "printed TPU wheel inside the rear corner", "+x", "#2a2c30", "tpu",
         joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4([side * P.WHEEL_X, P.WHEEL_Y, P.AXLE_Z]),
                "min": 0.0, "max": 360.0, "default": 0.0})
    connect(f"motor_{tag}", f"wheel_{tag}", "press_fit", "D-bore in the TPU wheel grips the flat of the 3 mm motor shaft and "
            "carries the drive torque; the side wall 1 mm outboard stops it walking off", interference_mm=0.1, mechanical_key=True)
    overlaps.append({"a": f"motor_{tag}", "b": f"wheel_{tag}", "max_depth_mm": 0.6, "reason": "D-shaft pressed into the TPU D-bore" + UNTIL})
    connect(f"motor_{tag}", "tub", "interlock", "gearmotor sits on saddles against rear and end stops; the L-shaped legs of the "
            "screwed lid close front and top", mechanical_key=True)
forward = (0.0, math.cos(P.A), -math.sin(P.A))
bought("servo", "servo", P.SERVO_ID, [P.SERVO_X, *P.servo_pt(-P.SERVO_OUT, 0.0)], euler(forward, (-1.0, 0.0, 0.0)),
       "9 g servo, output axis across the robot under the slot", exposed=True,
       exposed_reason="its output face looks into the arm slot, as in photos AWS66 and AWS71 where servo and horn show through the hole")
bought("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.FLOOR_Z + P.BAT_H / 2], [0, 0, 180], "2S 180 mAh LiPo", retained="pocket")
bought("esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.FLOOR_Z + P.ESC_LIFT + P.ESC_H / 2], [0, 0, 0], "Malenki Nano receiver + ESC", retained="adhesive")
bought("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.FLOOR_Z + P.SW_H / 2 + P.SW_LIFT], [180, 0, 0], "slide switch, worked through the belly",
       tool_free=True, marked=True, off_dir=[-1, 0, 0], actuation=[1, 0, 0], retained="adhesive")

# ------------------------------------------------------------------------------------------ screws and inserts
for i, (x, back) in enumerate(G.lid_screws()):
    fasteners.append({"id": f"bolt_lid{i}", "designation": f"M3x{P.SCREW_L}", "material": "steel", "at": r4([x, *P.deck(back)]),
                      "dir": r4(P.INTO_DECK), "through": ["lid"], "threads_into": "tub", "tool": "hex2", "removable": True, "head": "button",
                      "hole": {"d": P.M3, "clearance_d": P.CLEAR3_D, "into": "through", "side": "head", "length": P.SCREW_L, "head": "button",
                               "head_std": "ISO 7380-1", "head_dk": P.BTN3_D, "head_k": P.BTN3_H, "grip": P.LID_T},
                      "reason": "thread-forming screw like the black ones in the photos: 8 mm of thread in a solid 6.4 mm column, "
                                "opened between fights only"})
for i, x in enumerate(G.nose_screws()):
    y, top = P.at_back(P.NOSE_SCREW_BACK), P.BELLY_Z + P.SHELF_T + P.HOLD_CLEAR
    fasteners.append({"id": f"bolt_nose{i}", "designation": "M2x5", "material": "steel", "at": r4([x, y, P.BELLY_Z]), "dir": [0, 0, 1],
                      "through": ["tub"], "threads_into": f"insert_nose{i}", "tool": "hex1.3", "removable": True, "head": "countersunk",
                      "hole": {"d": P.M2, "clearance_d": P.CLEAR_D, "into": "through", "side": "head", "length": 5, "head": "csk",
                               "head_std": "ISO 14581", "head_dk": P.CSK_D, "head_k": P.CSK_H, "grip": round(P.SHELF_T + P.HOLD_CLEAR, 3),
                               "csk_angle": 90.0, "csk_d": P.CSK_SEAT_D, "csk_depth": P.CSK_H, "sink": 0.0}})
    bought(f"insert_nose{i}", "insert", "heatset_m2", [x, y, top + P.INSERT_L / 2], [180, 0, 0], "M2 heat-set insert in the wedge", retained="press_fit")
    connect(f"insert_nose{i}", "wedge", "press_fit", "M2 brass heat-set insert melted into the solid wedge; the knurl keys it against pull-out",
            interference_mm=0.1)
    overlaps.append({"a": f"insert_nose{i}", "b": "wedge", "max_depth_mm": 0.15, "reason": "heat-set OD 3.2 melted into the 3.0 mm printed bore" + UNTIL})

for i, (x, back) in enumerate(P.PLATE_SCREWS if BLADE else ()):
    under = ["blade"] if back < P.BLADE_IN else []
    fasteners.append({"id": f"bolt_plate{i}", "designation": "M2x5", "material": "steel", "at": r4([x, *P.deck(back, P.PLATE_T)]), "dir": r4(P.INTO_DECK),
                      "through": ["plate", *under], "threads_into": f"insert_plate{i}", "tool": "hex1.3", "removable": True, "head": "button",
                      "hole": {"d": P.M2, "clearance_d": P.CLEAR_D, "into": "through", "side": "head", "length": 5, "head": "button",
                               "head_std": "ISO 7380-1", "head_dk": P.BTN2_D, "head_k": P.BTN2_H, "grip": P.PLATE_T}})
    bought(f"insert_plate{i}", "insert", "heatset_m2", [x, *P.deck(back, -P.INSERT_L / 2)], [-P.DECK_DEG, 0, 0], "M2 heat-set insert in the wedge",
           retained="press_fit")
    connect(f"insert_plate{i}", "wedge", "press_fit", "M2 brass heat-set insert melted into the solid wedge; the knurl keys it against pull-out",
            interference_mm=0.1)
    overlaps.append({"a": f"insert_plate{i}", "b": "wedge", "max_depth_mm": 0.15, "reason": "heat-set OD 3.2 melted into the 3.0 mm printed bore" + UNTIL})
if BLADE:
    connect("blade", "wedge", "interlock", "the strip lies on the wedge, butts the rebate step of the plate behind it and is clamped under the plate by the middle screw",
            mechanical_key=True)

# ----------------------------------------------------------------------------------------------- connections
for tag in "rl":
    connect(f"eye_{tag}", "lid", "glue", "the round base sits in a recess of the lid that takes side loads; ABS cement holds it down",
            mechanical_key=True)
connect("prop", "arm", "glue", "square peg on the arm end fills the propeller hub and stops it turning; ABS cement holds it on", mechanical_key=True)
connect("arm", "servo", "shaft", "the arm hub is moulded over the servo spline horn: servo output axis is the arm's joint", clearance_mm=0.05,
        mechanical_key=True)
connect("servo", "tub", "interlock", "servo lies on two bed ribs, ribs hold both ears and both ends, and the screwed lid closes the top", mechanical_key=True)
connect("battery", "tub", "interlock", "four fence walls on the floor locate the pack and two lid ribs hold it down once the lid is screwed on",
        mechanical_key=True)
connect("esc", "tub", "glue", "receiver / ESC board bonded flat to the floor with silicone, so shocks go into the soft bond")
connect("switch", "tub", "glue", "switch body bonded with epoxy inside its printed fence, slider through the belly slot")

lane = [r4([P.LANE_X, y, P.LANE_Z]) for y in P.LANE_Y]
under = r4(P.UNDER_SERVO)
wires = [
    {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "via": lane[::-1], "awg": 22, "kind": "power", "slack_mm": 8.0},
    {"id": "w_sw_esc", "from": "switch.out", "to": "esc.bat", "via": [r4(q) for q in P.OVER_ESC], "awg": 22, "kind": "power", "slack_mm": 8.0},
    {"id": "w_esc_mr", "from": "esc.m1", "to": "motor_r.terminals", "via": [*lane, under], "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_esc_ml", "from": "esc.m2", "to": "motor_l.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_esc_servo", "from": "esc.wpn", "to": "servo.signal", "via": [*lane[1:], under], "awg": 26, "kind": "signal", "slack_mm": 6.0},
]

spec = {
    "name": "my_first_bot_blade" if BLADE else "my_first_bot", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller",
    "reference_copy": {"robot": "My First Bot", "source": "AWS wiki photos aws66, aws67, aws71"},
    "proven_design": {"robot": "My First Bot", "source": "AWS 66, 67 and 71 competitor photos (reference/)"},
    "electronics": {"failsafe": True, "radio": "2.4 GHz", "cells": 2},
    "claims": [
        {"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
        {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "reference": [{"image": f"reference/my_first_bot.{p}.webp", "mask": f"reference/my_first_bot.{p}_mask.png", "view": "iso", "approximate": True}
                  for p in ("aws67", "aws71")],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
    "service_pose": [{"parts": ["arm", "prop"], "axis_at": pivot, "axis_dir": [1, 0, 0], "deg": P.SERVICE_DEG - POSE,
                      "reason": "the servo swings the arm upright, inside its joint range, so that the lid lifts off over it"}],
    "teardown": [{"parts": ["prop"], "dir": r4(G.arm_axis(P.SERVICE_DEG)), "reason": "propeller cap pulls off its square peg along the arm"}] + [{"parts": [f"motor_{t}", f"wheel_{t}"], "dir": [0, round(G.DIAG, 4), round(G.DIAG, 4)],
                  "reason": "wheel is pressed on the shaft on the bench, then the pair slides in under the rear ridge at 45 degrees"} for t in "rl"],
    "notes": "Generated by robots/my_first_bot/make_spec.py from src/firstbot/params.py. " + ("Front of AWS67: clear plate over a steel blade." if BLADE else "White rebuild of AWS71."),
}
with open(OUT, "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections")
