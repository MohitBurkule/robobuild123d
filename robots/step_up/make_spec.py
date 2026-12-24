"""Regenerates spec.json from src/stepup/params.py. Run from the repo root: python3 robots/step_up/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from stepup import params as P  # noqa: E402
from stepup.parts import STROKES  # noqa: E402

PRINT = {"material": "petg", "process": "fdm", "solid_fraction": 1.0}
UP, DOWN, RIGHT = [0, 0, 1], [0, 0, -1], [1, 0, 0]
CORNERS = [("rf", 1, 1), ("rb", 1, -1), ("lf", -1, 1), ("lb", -1, -1)]


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, **kw):
    return {"id": pid, "kind": kind, "at": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], **PRINT, **kw,
            "shape": {"type": "model", "file": "src/build_step_up.py", "params": {"part": pid}}}


def cots(pid, kind, cid, at, rot, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw}


ARM = {"parent": "paddle", "rotates_with": "paddle"}
parts = [
    made("tub", "structure", print_orientation="+z", color=P.GREEN, label="green tub: floor, walls, motor cradles, servo seat"),
    made("rear_plate", "structure", print_orientation="+z", color=P.WHITE, fused_with="tub", label="white rear plate, printed in one with the tub"),
    made("scoop", "armor", print_orientation="+z", color=P.WHITE, label="white half-pipe scoop, 3 x M2 from the front"),
    made("skin", "structure", print_orientation="-z", color=P.GREEN, serviceable=True, label="green top skin with the box over the servo, 5 x M2 from below"),
    made("paddle", "weapon", print_orientation="-y", color=P.WHITE, rotates_with="paddle", weapon={"kind": "lifter", "motor": "servo"}, actuated_by="servo",
         joint={"kind": "revolute", "axis": [-1.0, 0.0, 0.0], "pivot": r3([0, *P.PIVOT]), "min": 0.0, "max": P.TRAVEL, "default": 0.0},
         label="white angle-section paddle, swings down over the scoop"),
    made("horn", "other", print_orientation="-x", color=P.HORN_WHITE, **ARM, label="long servo arm on the output spline"),
    *(made(f"letter_{n}", "other", print_orientation="-z", color=P.INK, fused_with="skin", label=f'letter {n[0]} of the hand-written "Step up", printed into the skin') for n in STROKES),
    made("tape", "other", print_orientation="-y", color=P.GREEN, fused_with="paddle", **ARM, label="green strip on the paddle, printed into it"),
]
fasteners, connections, wires, overlaps = [], [], [], []


def link(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def overlap(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": reason})


def screw(sid, length, at, direction, through, into, grip, kind="insert", csk=False, **kw):
    hole = {"d": 2.0, "clearance_d": P.M2_CLEAR, "into": kind, "side": "head", "length": float(length), "head": "button",
            "head_std": "ISO 7380-1", "head_dk": 3.5, "head_k": 1.3, "grip": round(grip, 3)}
    if csk:
        hole.update(head="csk", head_std="ISO 14581", head_dk=P.CSK_D, head_k=P.CSK_H, csk_angle=90.0, csk_d=P.CSK_D + 2 * P.FIT, csk_depth=P.CSK_H, sink=0.0)
    if kind == "insert":
        hole.update(insert_d=2 * P.INSERT_R, insert_len=P.INSERT_L)
    else:
        hole.update(pilot_d=P.M2_TAP)
        kw["reason"] = "thread-forming screw into the servo arm, as on the real robot (its tips show in all three photos); 5 mm of grip is 2.5 diameters"
    fasteners.append({"id": sid, "designation": f"M2x{length:g}", "material": "steel", "at": r3(at), "dir": r3(direction), "through": through,
                      "threads_into": into, "tool": "hex1.3", "removable": True, "head": "countersunk" if csk else "button", "hole": hole, **kw})


def insert(pid, host, at, rot=(0, 0, 0)):
    parts.append(cots(pid, "insert", "heatset_m2", at, rot, retained="press_fit"))
    link(pid, host, "press_fit", "M2 brass heat-set insert melted into a 2.9 mm bore; the knurl holds it against pull-out", interference_mm=0.15)
    overlap(pid, host, 0.2, "3.2 mm insert melted into its 2.9 mm bore")


seat = P.POST_Z - P.POST_WEB
for i, (x, y) in enumerate(P.LID_SCREWS):
    insert(f"ins_skin_{i}", "skin", [x, y, P.POST_Z + P.INSERT_L / 2 + 0.05])
    screw(f"scr_skin_{i}", P.M2_LID, [x, y, seat], UP, ["tub"], f"ins_skin_{i}", P.POST_WEB)

for i, x in enumerate(P.SCOOP_SCREWS):
    insert(f"ins_scoop_{i}", "tub", [x, P.FRONT_Y - P.INSERT_L / 2 - 0.05, P.SCOOP_SCREW_Z], (90, 0, 0))
    screw(f"scr_scoop_{i}", P.M2_SCOOP, [x, P.scoop_face(P.SCOOP_SCREW_Z), P.SCOOP_SCREW_Z], [0, -1, 0], ["scoop"], f"ins_scoop_{i}",
          P.scoop_face(P.SCOOP_SCREW_Z) - P.FRONT_Y, csk=True)

for i, u in enumerate(P.SCREW_U):
    y, z = P.on_arm(u, 0)
    screw(f"scr_arm_{i}", P.M2_ARM, [P.PAD_X[0], y, z], RIGHT, ["paddle"], "horn", P.FLANGE_T, kind="through")

for c, sx, sy in CORNERS:
    w, m, y = f"wheel_{c}", f"motor_{c}", sy * P.AXLE
    at = [sx * P.TRACK, y, P.AXLE_Z]
    parts.append(cots(w, "wheel", P.WHEEL_ID, at, [0, 0, 0 if sx > 0 else 180], rotates_with=w,
                      joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(at), "min": 0, "max": 360, "default": 0}, label="34 mm kit wheel, three spokes"))
    parts.append(cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, y, P.AXLE_Z], [0, 0, 0 if sx > 0 else 180], retained="clamp",
                      retained_reason="drops between ribs and a stop; bars under the screwed skin close it from above", rotates_with="fixed"))
    link(m, "tub", "interlock", "gearbox sits between the side wall, two ribs and a rear stop, so the tub takes the drive torque", mechanical_key=True)
    link(m, "skin", "interlock", "bars under the skin end 0.15 mm above the motor and five M2 screws hold the skin, so the motor cannot lift out", mechanical_key=True)
    link(w, m, "press_fit", "wheel's D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.05, mechanical_key=True)
    overlap(w, m, 2.0, "D bore pressed on the D shaft: the turning wheel's flat passes the round side of the shaft in the sweep")

parts += [
    cots("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.SERVO_Z], [-90, 0, 90], retained="clamp",
         retained_reason="ears stand in slotted posts, the box of the screwed skin closes them from above", exposed=True,
         exposed_reason="AWS 64 photo: the servo shows through the open notch in the scoop beside the arm"),
    cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], [0, 0, 180], retained="pocket",
         retained_reason="corner posts on four sides, two ribs under the skin hold it down"),
    cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [0, 0, 0], retained="adhesive",
         retained_reason="foam tape on the floor inside four corner posts"),
    cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 0], tool_free=True, marked=True,
         label="POWER ON/OFF", off_dir=[-1, 0, 0], retained="screws"),
]
for i, sx in enumerate((1, -1)):
    x = P.SW_X + sx * P.SW_HOLE
    insert(f"ins_switch_{i}", "tub", [x, P.SW_Y, P.SW_SEAT - P.INSERT_L / 2 - 0.05])
    screw(f"scr_switch_{i}", P.M2_SWITCH, [x, P.SW_Y, P.SW_SEAT + P.SW_FLANGE_T], DOWN, ["switch"], f"ins_switch_{i}", P.SW_FLANGE_T, access_before=["skin"])

link("servo", "tub", "interlock", "both ears stand in slots of the tub that take the push along X and Y", mechanical_key=True)
link("servo", "skin", "interlock", "the box of the screwed skin lies 0.2 mm over the servo case, so it cannot lift out", mechanical_key=True)
link("horn", "servo", "shaft", "hub of the servo arm on the splined output with its centre screw; the spline carries the torque", mechanical_key=True)
link("battery", "tub", "interlock", "corner posts on all four sides with 0.15 mm clearance")
link("battery", "skin", "interlock", "two ribs under the screwed skin sit just above it, so it cannot lift off the floor")
link("rx_esc", "tub", "tape", "3.5 g board on foam tape, corner posts on all four sides take the sideways push", mechanical_key=True)


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})


wire("w_bat_sw", "battery.xt30", "switch.in", "power", 24)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 24)
wire("w_m_rf", "rx_esc.m1", "motor_rf.terminals", "motor", 26)
wire("w_m_rb", "rx_esc.m1", "motor_rb.terminals", "motor", 26)
wire("w_m_lf", "rx_esc.m2", "motor_lf.terminals", "motor", 26)
wire("w_m_lb", "rx_esc.m2", "motor_lb.terminals", "motor", 26)
wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 26)

SOURCE = "AWS 64, 65 and 72 photos on the AWS fan wiki (reference/)"
spec = {
    "name": "Step Up", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Step Up", "source": SOURCE}, "proven_design": {"robot": "Step Up", "source": SOURCE},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "external_pin", "note": "servo paddle stores no energy; the switch isolates the servo"},
    "can_run_inverted": False,
    "reference": [{"image": "reference/step_up.aws72.webp", "mask": "reference/step_up.aws72_mask.png", "view": "iso", "approximate": True}],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
    "teardown": [{"parts": [f"motor_{c}", f"wheel_{c}"], "dir": UP} for c, _, _ in CORNERS],
}

if __name__ == "__main__":
    with open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=1)
    print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
