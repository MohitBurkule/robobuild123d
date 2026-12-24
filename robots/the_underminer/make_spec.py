"""Regenerates spec.json from src/the_underminer/params.py. Run from the repo root: python3 robots/the_underminer/make_spec.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from the_underminer import params as P  # noqa: E402

SHELL = {"material": "asa", "process": "fdm", "solid_fraction": 1.0}     # thin walls print solid
FRONT = {**SHELL, "material": "nylon"}
INFILL = {**SHELL, "solid_fraction": 0.45}                               # the arm is a bar: walls plus 25 % infill
O = [0.0, 0.0, 0.0]
UP, DOWN = [0, 0, 1], [0, 0, -1]


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    return {"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], **kw,
            "shape": {"type": "model", "file": "src/build_the_underminer.py", "params": {"part": model or pid}}}


def cots(pid, kind, cid, at, rot, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw}


# ------------------------------------------------------------------------------------------------ parts
SPLIT = {"split_cover_deviation": "the lifter arm swings up out of a channel along the whole deck, so the deck has a left and a right half as in the photos"}
ARM_X = (P.ARM_X0 + P.ARM_X1) / 2
arm_joint = {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3([ARM_X, P.PIVOT_Y, P.PIVOT_Z]), "min": 0.0,
             "max": P.ARM_TRAVEL, "default": 0.0}


def in_servo(x, y, z):
    """World point in the servo's own frame, for its placement rot (90, 0, -90)."""
    return r3([P.SERVO_Y - y, z - P.SERVO_Z, P.SERVO_X - x])


horn_joint = {"kind": "revolute", "axis": [0.0, 0.0, -1.0], "pivot": in_servo(P.HORN_X0, P.SERVO_OUT_Y, P.SERVO_Z), "min": 0.0,
              "max": P.HORN_TRAVEL, "default": 0.0}
parts = [
    made("tub", "structure", **SHELL, print_orientation="+z", color=P.BLACK, label="printed tub, one piece"),
    made("lid_right", "structure", **SHELL, print_orientation="+z", color=P.BLACK, serviceable=True, label="right deck with the servo window", **SPLIT),
    made("lid_left", "structure", **SHELL, print_orientation="-z", color=P.BLACK, serviceable=True, label="left deck, open under the battery cover", **SPLIT),
    made("cover", "structure", **SHELL, print_orientation="-z", color=P.BLACK, serviceable=True, label="raised battery cover"),
    *[made(f"letter_{i}", "other", **SHELL, print_orientation="+z", color=P.WHITE, fused_with="lid_right", label="white letter of the name")
      for i in range(P.LETTERS)],
    made("led_0", "other", **SHELL, print_orientation="+z", color=P.RED, fused_with="lid_right", label="red window, outer"),
    made("led_1", "other", **SHELL, print_orientation="+z", color=P.RED, fused_with="lid_right", label="red window, inner"),
    made("arm", "weapon", **INFILL, print_orientation="+x", color=P.BLACK, joint=arm_joint, rotates_with="arm",
         weapon={"kind": "lifter", "motor": "servo"}, actuated_by="servo", label="lifter arm, hinged at the rear"),
    made("scoop", "wedge", **FRONT, print_orientation="+y", color=P.ORANGE, parent="arm", rotates_with="arm",
         label="centre scoop on the arm's nose, 3 x M2"),
    made("pin", "pin", material="steel", process="cots", stock="2 mm steel rod", color=P.STEEL, label="arm pivot pin"),
    made("horn", "other", at=in_servo(0, 0, 0), **FRONT, print_orientation="+x", color=P.WHITE, joint=horn_joint, rotates_with="horn", parent="servo",
         label="servo horn, slides under the arm's roof"),
    cots("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.SERVO_Z], [90, 0, -90], retained="clamp",
         retained_reason="ears sit between posts, the screwed deck closes over them",
         exposed=True, exposed_reason="copy of the real robot: aws64, aws66 and aws67 show the metal servo case lying in a window of the deck"),
    cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], [0, 0, 90], retained="pocket",
         retained_reason="four corner posts locate it, two ribs under the screwed cover hold it down"),
    cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [0, 0, 180], retained="pocket",
         retained_reason="sits on four ledged posts, the pad under the screwed deck closes it from above"),
    cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 0], tool_free=True, marked=True,
         label="POWER ON/OFF", off_dir=[1, 0, 0], retained="screws"),
]
next(p for p in parts if p["id"] == "horn")["rot"] = [-90.0, 90.0, 0.0]      # undoes the servo's placement: the horn is drawn in world axes
fasteners, connections, wires, overlaps = [], [], [], []


def screw(sid, length, at, direction, through, into, grip, reason):
    fasteners.append({"id": sid, "designation": f"M2x{length:g}", "material": "steel", "at": r3(at), "dir": r3(direction),
                      "through": through, "threads_into": into, "tool": "hex1.3", "removable": True, "head": "button", "reason": reason,
                      "hole": {"d": 2.0, "clearance_d": P.M2_CLEAR, "into": "through", "side": "head", "length": float(length),
                               "head": "button", "head_std": "ISO 7380-1", "head_dk": 3.5, "head_k": 1.3, "grip": round(grip, 3),
                               "pilot_d": P.M2_TAP}})


DECK = "thread-forming screw into the print with its head on the deck, as the photos show; engagement is over 2.5 diameters"
for i, (x, y) in enumerate(P.right_screws()):
    screw(f"scr_right_{i}", P.LID_SCREW_L, [x, y, P.TOP_Z], DOWN, ["lid_right"], "tub", P.LID_T, DECK)
for i, (x, y) in enumerate(P.left_screws()):
    screw(f"scr_left_{i}", P.LID_SCREW_L, [x, y, P.TOP_Z], DOWN, ["lid_left"], "tub", P.LID_T, DECK)
for i, (x, y) in enumerate(P.cover_screws()):
    screw(f"scr_cover_{i}", P.COVER_SCREW_L, [x, y, P.TOP_Z + P.COVER_H], DOWN, ["cover", "lid_left"], "tub", P.LID_T + P.COVER_H, DECK)
tilt = math.radians(P.SCOOP_ANGLE)
for i, y in enumerate(P.SCOOP_SCREWS_Y):
    z = P.LIP_Z + P.LIP_T + (P.SCOOP_TIP_Y - y) * math.tan(tilt)
    screw(f"scr_scoop_{i}", P.SCOOP_SCREW_L, [ARM_X, y, z], [0, -math.sin(tilt), -math.cos(tilt)], ["scoop"], "arm", P.SKIN,
          "one of three screws down the scoop's centre line, as in the aws67 photo; they pull it flat onto the arm's nose")
for i, s in enumerate((1, -1)):
    screw(f"scr_switch_{i}", P.SWITCH_SCREW_L, [P.SW_X + s * P.SW_HOLE, P.SW_Y, P.SW_SEAT - P.SW_FLANGE_T], UP, ["switch"], "tub",
          P.SW_FLANGE_T, "the screws pull the switch flange flat onto its seat; the pocket round the case is clearance only")

# wedges, wheels, motors
for s, sx in (("r", 1), ("l", -1)):
    parts.append(made(f"wedge_{s}", "wedge", **FRONT, print_orientation="-z", color=P.ORANGE, label="side wedge in front of the wheel"))
    for i, (x, y) in enumerate(P.WEDGE_SCREWS):
        screw(f"scr_wedge_{s}{i}", P.WEDGE_SCREW_L, [sx * x, y, P.TONGUE_Z0], UP, ["tub"], f"wedge_{s}", P.TONGUE_T,
              "driven up through the tub's tongue; the wedge's back edge bears on the tub so the screws only hold it down")
    for e, y in (("f", P.AXLE_F), ("b", P.AXLE_R)):
        w, h, m = f"wheel_{s}{e}", f"hub_{s}{e}", f"motor_{s}{e}"
        at = [sx * P.WHEEL_X, y, P.AXLE_Z]
        parts.append(made(h, "pulley", f"hub_{s}", at, **SHELL, print_orientation="+x" if sx > 0 else "-x", color=P.WHITE, rotates_with=h,
                          joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(at), "min": 0, "max": 360, "default": 0},
                          label="white printed hub, D bore"))
        parts.append(made(w, "wheel", "tyre", material="rubber", process="molded", color=P.BLUE, tyre_of=h, parent=h,
                          rotates_with=h, label="blue ribbed tyre"))
        parts.append(cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, y, P.AXLE_Z], [0, 0, 0] if sx > 0 else [0, 0, 180],
                          retained="clamp", retained_reason="drops between ribs; the screwed deck presses on it from above",
                          rotates_with="fixed"))
        lid = "lid_right" if sx > 0 else "lid_left"
        connections += [
            {"a": m, "b": "tub", "method": "interlock", "mechanical_key": True,
             "reason": "gearbox sits between two ribs, the side wall and a rear stop, so the tub takes the drive torque"},
            {"a": m, "b": lid, "method": "interlock", "mechanical_key": True,
             "reason": "the deck sits 0.15 mm above the gearbox and is held by M2 screws beside it, so the motor cannot lift out"},
            {"a": h, "b": m, "method": "press_fit", "interference_mm": 0.1, "mechanical_key": True,
             "reason": "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque"},
            {"a": w, "b": h, "method": "press_fit", "interference_mm": 0.2, "mechanical_key": True,
             "reason": "soft tyre stretched over the hub rim and glued, as on the real wheels"}]
        overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                         "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"})

connections += [
    {"a": "servo", "b": "tub", "method": "interlock", "mechanical_key": True,
     "reason": "both servo ears drop between posts that take the push along X and Y"},
    {"a": "servo", "b": "lid_right", "method": "interlock", "mechanical_key": True,
     "reason": "the deck's window is narrower than the ears: it closes over them and stops the servo lifting"},
    {"a": "horn", "b": "servo", "method": "shaft", "mechanical_key": True,
     "reason": "horn hub on the servo's splined output with its centre screw; the spline carries the torque"},
    {"a": "battery", "b": "tub", "method": "interlock", "reason": "four corner posts round the pack with 0.35 mm clearance"},
    {"a": "battery", "b": "cover", "method": "interlock", "reason": "two ribs under the screwed cover sit 0.15 mm above the pack"},
    {"a": "rx_esc", "b": "tub", "method": "interlock", "reason": "board rests on four ledged posts that locate it in X and Y"},
    {"a": "rx_esc", "b": "lid_right", "method": "interlock", "reason": "the pad under the screwed deck sits 0.15 mm above the board"},
    {"a": "pin", "b": "tub", "method": "press_fit", "interference_mm": 0.05, "mechanical_key": True,
     "reason": "steel pin pressed through both rear lugs of the tub; it carries the lifting reaction in double shear"},
    {"a": "arm", "b": "pin", "method": "shaft", "reason": "the arm's rear eye turns on the steel pin between the two lugs"},
]
overlaps += [
    {"a": "horn", "b": "arm", "max_depth_mm": 14.0,
     "reason": "the horn pushes the arm: it only turns while it lifts the arm, but the sweep turns the horn with the arm held down"},
    {"a": "horn", "b": "servo", "max_depth_mm": 0.1, "reason": "horn pressed on the servo's output spline"},
]


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})


LOW = P.DECK_Z + 2.0                                                   # lane on the floor
DUCT_L, DUCT_R = P.CH_X0 - 4.0, P.CH_X1 + 3.0                          # both ends of the duct under the arm
DUCT_Z = (P.DECK_Z + P.DUCT_TOP) / 2
DUCT = [[DUCT_L, P.DUCT_Y, DUCT_Z], [DUCT_R, P.DUCT_Y, DUCT_Z]]
OUTER = (P.SERVO_OUTER + P.INNER_HW) / 2 + 0.4                         # lane between servo and side wall
wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22, DUCT)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22)
wire("w_m_lf", "rx_esc.m1", "motor_lf.terminals", "motor", 26, DUCT[::-1])
wire("w_m_lb", "rx_esc.m1", "motor_lb.terminals", "motor", 26, DUCT[::-1])
wire("w_m_rf", "rx_esc.m2", "motor_rf.terminals", "motor", 26)
wire("w_m_rb", "rx_esc.m2", "motor_rb.terminals", "motor", 26)
wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 26)

spec = {
    "name": "The Underminer", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller",
    "generator": "make_spec.py",
    "reference_copy": {"robot": "The Underminer", "source": "AWS fan wiki photos aws64, aws66, aws67"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "external_pin", "note": "the arm rests down under gravity and stores no energy; the switch isolates the servo"},
    "can_run_inverted": False,
    "reference": [{"image": "reference/the_underminer.aws67.webp", "mask": "reference/the_underminer.aws67_mask.png", "view": "iso",
                   "approximate": True}],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")

