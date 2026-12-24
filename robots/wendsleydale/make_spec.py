"""Write robots/wendsleydale/spec.json from src/wendsleydale (run after any change to params.py)."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..")), os.path.join(HERE, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from wendsleydale import params as P  # noqa: E402
from wendsleydale import parts as PP  # noqa: E402

BLUE, ORANGE, CLEAR, BLACK = "#1f57b8", "#f28a1e", "#c9d6de", "#1b1b1b"
SIDES = ((1, "r"), (-1, "l"))
parts, fasteners, connections, overlaps = [], [], [], []


def r4(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, material, process, color, label, **kw):
    p = {"id": pid, "kind": kind, "material": material, "process": process, "color": color,
         "shape": {"type": "model", "file": "src/build_wendsleydale.py", "params": {"part": pid}},
         "at": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "label": label, **kw}
    parts.append(p)


def bought(pid, kind, catalog, at, rot, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": catalog, "at": r4(at), "rot": r4(rot), **kw})


def screw(fid, size, at, dir_, through, into, grip, head="button", sink=0.0, **kw):
    length = float(size.split("x")[1])
    fasteners.append({
        "id": fid, "designation": size, "material": "steel", "at": r4(at), "dir": r4(dir_), "through": through,
        "threads_into": into, "tool": "hex1.3" if head == "button" else "hex1.5", "removable": True, "head": head,
        "hole": {"d": 2.0, "length": length, "head": head, "head_std": "ISO 7380-1", "head_dk": 3.5, "head_k": 1.3,
                 "clearance_d": P.SCREW_CLR, "into": "tapped", "side": "both", "cbore_d": 2 * (P.SINK_R if sink else P.HEAD_CLR_R), "cbore_depth": sink,
                 "grip": round(grip + sink, 3), "tap_d": P.SCREW_PILOT, "thread_depth": round(length - grip, 3)}, **kw})


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def allow(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": reason})


# ------------------------------------------------------------------------------------------------------ made parts
PETG = P.PRINT_MAT
made("chassis", "structure", PETG, "fdm", BLUE, "blue printed tub: rear housing with two ears, motor pockets, two bays",
     print_orientation="+z")
made("flipper", "weapon", PETG, "fdm", BLUE, "blue flipper: hump over the servo, arm and full-width front plate in one",
     print_orientation="-z", rotates_with="flipper", weapon={"kind": "lifter", "motor": "servo"},
     joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": [0.0, P.HINGE_Y, P.HINGE_Z], "min": 0.0,
            "max": P.LIFT_DEG, "default": 0.0})
made("horn", "other", "nylon", "fdm", "#e8e8e8", "servo horn keyed into the flipper's right cheek", parent="flipper",
     print_orientation="+x", rotates_with="flipper")
join("horn", "flipper", "press_fit", "Horn arm is pressed into a matching pocket in the cheek, so its shape carries the lift "
     "torque", interference_mm=0.05, mechanical_key=True)
join("horn", "servo", "shaft", "Horn sits on the servo's splined output on the hinge axis and carries the lift torque")

for s, t in SIDES:
    made(f"lid_{t}", "armor", PETG, "fdm", BLUE, f"blue bay lid ({t})", print_orientation="-z")
    made(f"pad_{t}", "other", "tpu", "fdm", ORANGE, f"orange wear pad on the lid front ({t})", print_orientation="+z")
    made(f"side_plate_{t}", "armor", "pc", "laser", CLEAR, f"clear polycarbonate wedge side plate ({t})")
    made(f"guard_{t}", "other", PETG, "fdm", ORANGE, f"orange curved strip clamping the side plate by the hub ({t})",
         print_orientation="+x")
    made(f"fender_{t}", "other", PETG, "fdm", ORANGE, f"orange wheel fender ({t})", print_orientation="+x")
    made(f"hinge_pin_{t}", "pin", "steel", "cots", "#b8bec4", f"3 mm steel hinge pin ({t})", stock="3 mm dowel pin x 10")
    spin = {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": [0.0, P.AXLE_Y, P.AXLE_Z], "min": 0.0, "max": 360.0,
            "default": 0.0}
    made(f"hub_{t}", "other", PETG, "fdm", "#3f7fd6", f"blue cup hub over the gearbox ({t})", print_orientation="+x",
         rotates_with=f"wheel_{t}", joint=spin)
    made(f"tyre_{t}", "wheel", "rubber", "cots", BLACK, f"grooved black tyre ({t})", parent=f"hub_{t}",
         tyre_of=f"hub_{t}", rotates_with=f"wheel_{t}", stock="27 x 12.5 mm rubber tyre, 19.8 mm seat")
    bought(f"motor_{t}", "motor", P.MOTOR_ID, (s * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z), (0, 0, 0 if s > 0 else 180),
           retained="press_fit")
    made(f"motor_clamp_{t}", "structure", PETG, "fdm", BLUE, f"belly plate that clamps the gearmotor in its pocket ({t})",
         print_orientation="-z")
    join(f"motor_{t}", "chassis", "interlock", "Gearmotor lies in a box pocket; the pocket walls take the drive "
         "torque", mechanical_key=True)
    join(f"motor_{t}", f"motor_clamp_{t}", "press_fit", "Two M2 screws squeeze the gearmotor between the belly plate and the pocket "
         "roof", interference_mm=0.05, mechanical_key=True)
    join(f"hub_{t}", f"motor_{t}", "press_fit", "D-bore of the hub pressed on the motor's 3 mm D-shaft; the flat carries "
         "the drive torque", interference_mm=0.05, mechanical_key=True)
    join(f"tyre_{t}", f"hub_{t}", "press_fit", "Rubber tyre stretched over the hub ring", interference_mm=0.2,
         mechanical_key=True)
    join(f"hinge_pin_{t}", "chassis", "press_fit", "Steel pin pressed into the 8 mm deep bore of the ear, carries the "
         "flipper's hinge load", interference_mm=0.05, mechanical_key=True)
    join("flipper", f"hinge_pin_{t}", "shaft", "Flipper cheek turns on the steel pin", clearance_mm=P.FIT)
    join(f"fender_{t}", "chassis", "interlock", "Printed peg sits in a socket in the ear, a screw through the side plate holds the other end",
         mechanical_key=True)
    allow(f"motor_{t}", f"hub_{t}", 1.5, "hub turns with the D-shaft; a sweep about a still shaft is a motion that never "
          "happens [expires 2027-12-31]")

    # screws
    for i, (x, y) in enumerate((*P.LID_SCREWS, *P.PAD_SCREWS)):
        a = math.radians(P.lid_slope(y))
        n = (0.0, math.sin(a), math.cos(a))
        pad = i >= len(P.LID_SCREWS)
        up = P.PAD_T if pad else 0.0
        at = (s * x, y + n[1] * up, P.lid_top(y) + n[2] * up)
        screw(f"s_lid_{t}{i}", "M2x10" if pad else "M2x8", at, [-c for c in n],
              ([f"pad_{t}"] if pad else []) + [f"lid_{t}"], "chassis", P.SKIN + up)
    for i, (y, z) in enumerate(P.PLATE_SCREWS):
        screw(f"s_side_{t}{i}", "M2x8", (s * P.PLATE_OUT, y, z), (-s, 0, 0), [f"side_plate_{t}"], "chassis", P.PLATE_T)
    for i, (y, z) in enumerate(P.GUARD_SCREWS):
        screw(f"s_guard_{t}{i}", "M2x10", (s * (P.PLATE_OUT + P.GUARD_T), y, z), (-s, 0, 0),
              [f"guard_{t}", f"side_plate_{t}"], "chassis", P.PLATE_T + P.GUARD_T)
    for i, (y, z) in enumerate(P.FEND_SCREWS):
        screw(f"s_fender_{t}{i}", "M2x8", (s * P.PLATE_OUT, y, z), (-s, 0, 0), [f"side_plate_{t}"], f"fender_{t}",
              P.PLATE_T)
    for i, dy in enumerate((-P.CLAMP_SCREW_DY, P.CLAMP_SCREW_DY)):
        z = P.HOUSE_Z0 + P.CLAMP_SINK
        screw(f"s_clamp_{t}{i}", f"M2x{P.CLAMP_SCREW_L:.0f}", (s * P.CLAMP_SCREW_X, P.AXLE_Y + dy, z), (0, 0, 1), [f"motor_clamp_{t}"], "chassis",
              P.CLAMP_TOP - z, sink=P.CLAMP_SINK)

# --------------------------------------------------------------------------------------------------- bought-in parts
bought("servo", "servo", P.SERVO_ID, (P.SERVO_X, P.SERVO_Y, P.HINGE_Z), (90, 0, 90), exposed=True,
       exposed_reason="AWS 65 shows the servo through the open rear window of the housing; the replica keeps it")
screw("s_servo", "M2x8", (P.TAB_X + P.TAB_T, P.SERVO_Y + P.TAB_HOLE, P.HINGE_Z), (-1, 0, 0), ["servo"], "chassis", P.TAB_T,
      access_before=["flipper", "lid_r"],
      reason="the ears of an SG90-class servo take screws along its output shaft only; the cradle under the case carries the "
             "lift reaction, the screw only keeps the ear on its post")
join("servo", "chassis", "screw", "Front ear is screwed to its post, the cradle rib carries the case, and the horn on the hinge axis "
     "holds the rear", mechanical_key=True)
bought("battery", "battery", P.BATTERY_ID, P.BAT, (0, 0, -90), retained="pocket")
bought("esc", "esc", P.ESC_ID, P.ESC, (0, 0, 90), retained="tape")
sw = PP.switch_pose()
bought("switch", "switch", P.SWITCH_ID, tuple(sw.position), tuple(sw.orientation), retained="press_fit", tool_free=True,
       marked=True, off_dir=[-1, 0, 0])
join("switch", "lid_r", "press_fit", "Flange pressed into a printed socket under the lid, lever comes up through a slot",
     interference_mm=0.05, mechanical_key=True)
join("battery", "chassis", "interlock", "Pack stands in a box of low walls, screw posts and the outer wall; a rib under the lid "
     "holds it down", mechanical_key=True)
join("esc", "chassis", "tape", "Double-sided foam tape on the bay floor; a rib under the lid holds the board down")

wires = [
    {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 24, "kind": "power", "slack_mm": 8.0,
     "connector": "2 mm bullet"},
    {"id": "w_sw_esc", "from": "switch.out", "to": "esc.bat", "awg": 24, "kind": "power", "slack_mm": 8.0,
     "connector": "2 mm bullet"},
    {"id": "w_esc_mr", "from": "esc.m1", "to": "motor_r.terminals", "awg": 26, "kind": "motor", "slack_mm": 8.0},
    {"id": "w_esc_ml", "from": "esc.m2", "to": "motor_l.terminals", "awg": 26, "kind": "motor", "slack_mm": 8.0},
    {"id": "w_servo", "from": "esc.wpn", "to": "servo.signal", "awg": 28, "kind": "signal", "slack_mm": 8.0},
]
SIM = {"forward": [0, 1], "strategy": "lifter", "drive": {"max_rad_s": P.DRIVE_RAD_S, "torque_Nm": P.DRIVE_NM},
       "lifter": {"group": "flipper", "up_rad": round(math.radians(P.LIFT_DEG), 3), "down_rad": 0, "torque_Nm": P.LIFT_NM,
                  "lock": ["horn"]},
       "danger": [{"deg": 0, "half_deg": 40, "reach_mm": 70}], "battery": {"cells": 2, "mAh": 180, "r_int_ohm": 0.08}}
SRC = "AWS wiki photos, AWS 63, 65 and 68 (robots/wendsleydale/REFERENCE.md)"
spec = {
    "name": "Wendsleydale", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller",
    "generator": "make_spec.py", "reference_copy": {"robot": "Wendsleydale", "source": SRC},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "reference": [{"image": f"reference/wendsleydale.aws{n}.webp", "mask": f"reference/wendsleydale.aws{n}_mask.png",
                   "view": "iso", "approximate": True} for n in (65, 68)],
    "parts": parts, "fasteners": fasteners, "wires": wires, "sim": SIM, "teardown": [
        {"parts": ["lid_r", "switch"], "dir": [0, 0, 1], "reason": "the switch is pressed into the lid and lifts off with it"}],
    "modules": [{"id": "lid_switch", "root": "lid_r", "parts": ["switch"],
                                  "note": "the power switch stays pressed in its lid"}],
    "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"spec.json: {len(parts)} parts, {len(fasteners)} screws")
