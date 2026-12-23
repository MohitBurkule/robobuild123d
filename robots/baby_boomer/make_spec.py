"""Regenerates spec.json from src/baby_boomer/params.py. Run from the repo root: python3 robots/baby_boomer/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from baby_boomer import params as P  # noqa: E402

NEON = {"material": "petg", "process": "fdm", "solid_fraction": 1.0}   # small parts, printed solid
INFILL = {**NEON, "solid_fraction": 0.6}                                 # chunky blocks, thick shell and 40 % infill
STEEL = {"material": "steel"}
O = [0.0, 0.0, 0.0]


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    return {"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], **kw,
            "shape": {"type": "model", "file": "src/build_baby_boomer.py", "params": {"part": model or pid}}}


def cots(pid, kind, cid, at, rot, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw}


# ------------------------------------------------------------------------------------------------ parts
FLAP = {"parent": "flap", "rotates_with": "flap"}
flap_joint = {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3([0, P.HINGE_Y, P.HINGE_Z]),
              "min": 0.0, "max": P.FLAP_TRAVEL, "default": 0.0}
horn_joint = {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3([P.HORN_X0, P.SERVO_OUT_Y, P.SERVO_Z]),
              "min": 0.0, "max": P.HORN_TRAVEL, "default": 0.0}
parts = [
    made("tub", "structure", **NEON, print_orientation="+z", color=P.GREEN, label="printed tub, one piece"),
    made("lid", "structure", **NEON, print_orientation="-z", color=P.GREEN, serviceable=True,
         label="U-shaped top plate, 4 x M3 button screws"),
    made("leaf_rear", "other", **STEEL, process="sheet_bent", color=P.STEEL, label="hinge leaf on the lid, one knuckle"),
    made("hinge_pin", "pin", **STEEL, process="cots", stock="1.5 mm steel rod", color=P.STEEL, label="hinge pin"),
    made("flap", "weapon", **NEON, print_orientation="-z", color=P.YELLOW, joint=flap_joint, rotates_with="flap",
         weapon={"kind": "flipper", "motor": "servo"}, actuated_by="servo",
         label="yellow flap and ramp on the rear hinge"),
    made("ramp_tip", "other", **NEON, print_orientation="-z", color=P.CLEARISH, fused_with="flap", **FLAP,
         label="translucent end of the ramp, same print as the flap"),
    made("leaf_front", "other", **STEEL, process="sheet_bent", color=P.STEEL, **FLAP, label="hinge leaf on the flap, one knuckle"),
    made("striker", "other", **NEON, print_orientation="-z", color=P.YELLOW, **FLAP, label="block the servo horn pushes, held by the flap screw"),
    made("horn", "other", **NEON, print_orientation="+x", color=P.BLACK, joint=horn_joint, rotates_with="horn",
         label="servo horn with a rounded end that slides on the striker"),
    made("side_block", "structure", **NEON, print_orientation="+z", color=P.DARK, fused_with="tub", label="dark green switch housing on the right side"),
]
fasteners, connections, wires, overlaps = [], [], [], []


def screw(sid, size, length, at, direction, through, into, grip, tool, pilot=None):
    d = float(size[1:])
    head = {"M2": (3.5, 1.3), "M2.5": (4.7, 1.5), "M3": (5.7, 1.65)}[size]
    clear = {"M2": P.M2_CLEAR, "M2.5": P.M25_CLEAR, "M3": P.M3_CLEAR}[size]
    fasteners.append({"id": sid, "designation": f"{size}x{length:g}", "material": "steel", "at": r3(at), "dir": r3(direction),
                      "through": through, "threads_into": into, "tool": tool, "removable": True, "head": "button",
                      "hole": {"d": d, "clearance_d": clear, "into": "through", "side": "head", "length": float(length),
                               "head": "button", "head_std": "ISO 7380-1", "head_dk": head[0], "head_k": head[1],
                               "grip": round(grip, 3), **({"pilot_d": pilot} if pilot else {})}})
    if pilot:
        fasteners[-1]["reason"] = "thread-forming screw into the print, as on the real robot; engagement is over 2.5 diameters"


def insert(pid, host, at, rot=(0, 0, 0), **kw):
    parts.append(cots(pid, "insert", "heatset_m2", at, rot, retained="press_fit", **kw))
    connections.append({"a": pid, "b": host, "method": "press_fit", "interference_mm": 0.15,
                        "reason": "M2 brass heat-set insert melted into a 2.9 mm bore; the knurl holds it against pull-out"})
    overlaps.append({"a": pid, "b": host, "max_depth_mm": 0.2, "reason": "3.2 mm insert melted into its 2.9 mm bore"})


UP, DOWN = [0, 0, 1], [0, 0, -1]
# lid screws, cut into the tub columns like the originals
for s, sx in (("r", 1), ("l", -1)):
    for e, y in (("f", P.SCREW_YF), ("b", P.SCREW_YR)):
        screw(f"scr_lid_{s}{e}", "M3", P.M3_LEN, [sx * P.SCREW_X, y, P.TOP_Z], DOWN, ["lid"], "tub", P.LID_T, "hex2", P.M3_TAP)
    # hinge screws
    for e, y, leaf, host in (("b", P.HINGE_SCREW_YR, "leaf_rear", "lid"), ("f", P.HINGE_SCREW_YF, "leaf_front", "flap")):
        iid = f"ins_hinge_{s}{e}"
        insert(iid, host, [sx * P.HINGE_SCREW_X, y, P.SEAT_Z0 + P.INSERT_L / 2 + 0.1], **(FLAP if e == "f" else {}))
        screw(f"scr_hinge_{s}{e}", "M2", P.HINGE_SCREW_L, [sx * P.HINGE_SCREW_X, y, P.TOP_Z + P.LEAF_T], DOWN, [leaf], iid, P.LEAF_T, "hex1.3")
insert("ins_flap", "striker", [0, P.FLAP_SCREW_Y, P.LID_Z0 + P.FIT - P.INSERT_L / 2], **FLAP)
screw("scr_flap", "M2", P.M2_LEN, [0, P.FLAP_SCREW_Y, P.TOP_Z], DOWN, ["flap"], "ins_flap", P.TOP_Z - P.LID_Z0 - P.FIT, "hex1.3")

# front blocks, forks, wheels, motors
for s, sx in (("r", 1), ("l", -1)):
    parts.append(made(f"block_{s}", "armor", **INFILL, print_orientation="+z", color=P.GREEN, label="front corner block, sacrificial"))
    parts.append(made(f"fork_{s}", "wedge", **STEEL, process="laser", color=P.STEEL, label="2 mm steel fork with a barb"))
    connections.append({"a": f"fork_{s}", "b": f"block_{s}", "method": "interlock", "mechanical_key": True,
                        "reason": "the fork's 7 mm tall hook sits behind the block's front skin, whose slot is only as tall as the neck: it cannot pull out forward"})
    connections.append({"a": f"fork_{s}", "b": "tub", "method": "interlock", "mechanical_key": True,
                        "reason": "the tub's floor tongue closes the hook pocket from below, so the hook cannot drop out while the block is screwed on"})
    for i, x in enumerate(P.BLOCK_SCREWS):
        screw(f"scr_block_{s}{i}", "M2.5", P.BLOCK_SCREW_L, [sx * x, P.BLOCK_SCREW_Y, P.BELLY_Z], UP, ["tub"], f"block_{s}",
              P.TONGUE_T, "hex1.5", P.M25_TAP)
    for e, y in (("f", P.AXLE_F), ("b", P.AXLE_R)):
        w, h, m = f"wheel_{s}{e}", f"hub_{s}{e}", f"motor_{s}{e}"
        at = [sx * P.WHEEL_X, y, P.AXLE_Z]
        parts.append(made(h, "pulley", f"hub_{s}", at, **NEON, print_orientation="+x", color=P.YELLOW, rotates_with=h,
                          joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(at), "min": 0, "max": 360, "default": 0},
                          label="printed 3-spoke hub, D bore"))
        parts.append(made(w, "wheel", "tyre", material="rubber", process="molded", color=P.BLACK, tyre_of=h, parent=h,
                          rotates_with=h, label="ribbed rubber band tyre"))
        parts.append(cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, y, P.AXLE_Z], [90, 0, 0] if sx > 0 else [90, 0, 180],
                          retained="clamp", retained_reason="drops into ribs on both sides; the screwed lid presses on it from above",
                          rotates_with="fixed"))
        connections += [
            {"a": m, "b": "tub", "method": "interlock", "mechanical_key": True,
             "reason": "gearbox sits between two ribs, the side wall and a rear post, so the tub takes the drive torque"},
            {"a": m, "b": "lid", "method": "interlock", "mechanical_key": True,
             "reason": "the lid sits 0.15 mm above the gearbox and motor can and is held by four M3 screws, so the motor cannot lift out"},
            {"a": h, "b": m, "method": "press_fit", "interference_mm": 0.1, "mechanical_key": True,
             "reason": "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque"},
            {"a": w, "b": h, "method": "press_fit", "interference_mm": 0.2, "mechanical_key": True,
             "reason": "rubber band tyre stretched over the hub rim and glued, as on the real wheels"}]

parts += [
    cots("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.SERVO_Z], [90, 0, 90], retained="clamp",
         retained_reason="ears sit in slotted posts, the lid holds the case down"),
    cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], [0, 0, -90], retained="pocket",
         retained_reason="walled on four sides, two ribs under the lid hold it down"),
    cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [0, 0, 90], retained="pocket",
         retained_reason="sits on four corner posts with lips, the lid closes it from above"),
    cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 90], tool_free=True, marked=True,
         label="POWER ON/OFF", off_dir=[0, 1, 0], retained="screws"),
]
for i, sy in enumerate((1, -1)):
    screw(f"scr_switch_{i}", "M2", P.SWITCH_SCREW_L, [P.SW_X, P.SW_Y + sy * P.SW_HOLE, P.SW_SEAT - P.SW_FLANGE_T], UP, ["switch"],
          "side_block", P.SW_FLANGE_T, "hex1.3", P.M2_TAP)
    fasteners[-1]["reason"] = "the screws pull the switch flange flat onto its seat; the pocket round the case is clearance only"

connections += [
    {"a": "servo", "b": "tub", "method": "interlock", "mechanical_key": True,
     "reason": "both servo ears drop into slotted posts that take the push along X and Y"},
    {"a": "servo", "b": "lid", "method": "interlock", "mechanical_key": True,
     "reason": "the hinge seat under the lid sits 0.2 mm over the servo case and stops it lifting"},
    {"a": "horn", "b": "servo", "method": "shaft", "mechanical_key": True,
     "reason": "horn hub on the servo's splined output with its centre screw; the spline carries the torque"},
    {"a": "battery", "b": "tub", "method": "interlock", "reason": "walled bay on all four sides, 0.15 mm clearance"},
    {"a": "battery", "b": "lid", "method": "interlock", "reason": "two ribs under the screwed lid sit 0.15 mm above the pack"},
    {"a": "rx_esc", "b": "tub", "method": "interlock", "reason": "board rests on four corner posts whose lips locate it in X and Y"},
    {"a": "rx_esc", "b": "lid", "method": "interlock", "reason": "the screwed lid sits 0.15 mm above the board and keeps it on its posts"},
    {"a": "hinge_pin", "b": "leaf_rear", "method": "press_fit", "interference_mm": 0.05, "mechanical_key": True,
     "reason": "pin peened into the fixed leaf's knuckle of the stock hinge"},
    {"a": "leaf_front", "b": "hinge_pin", "method": "shaft", "reason": "flap leaf's knuckle turns on the hinge pin"},
    {"a": "flap", "b": "hinge_pin", "method": "shaft", "reason": "flap is screwed to the front leaf, which turns on the pin"},
    {"a": "striker", "b": "flap", "method": "interlock", "mechanical_key": True,
     "reason": "striker is keyed between the flap's two ribs and bears flat on its underside; the screw only keeps it seated"},
]
overlaps += [
    {"a": "horn", "b": "striker", "max_depth_mm": 14.0,
     "reason": "the horn pushes the striker: it only turns while it lifts the flap, but the sweep turns the horn with the flap held shut"},
    {"a": "horn", "b": "flap", "max_depth_mm": 14.0,
     "reason": "same coupled motion: the flap is always lifted by the horn before the horn reaches this height"},
]
for s in "rl":
    for e in "fb":
        overlaps.append({"a": f"hub_{s}{e}", "b": f"motor_{s}{e}", "max_depth_mm": 2.0,
                         "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"})


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})


LOW, REAR_LANE = P.DECK_Z + 3.0, P.SERVO_Y - P.SERVO_L / 2 - 4.0       # wire lane on the floor, behind the servo
LEFT = P.SERVO_X - P.SERVO_H / 2 - 3.0                                 # lane under the ESC, left of the servo
MID = P.MOTOR_BACK - 3.0                                               # beside the motor terminals
FRONT_LANE = P.AXLE_F - P.MOTOR_H / 2                                     # lane in front of the servo
OVER = P.LID_Z0 - 2.2                                                  # over the front motor wall
behind = [[MID, REAR_LANE, LOW], [-MID, REAR_LANE, LOW]]
wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22, [[P.BAT_X, P.BAT_Y, P.BAT_TOP + 1.4], [P.BAT_X - P.BAT_W / 4, P.BAT_Y0 - 3.0, P.BAT_Z], *behind, [LEFT, P.SERVO_Y - P.SERVO_W, LOW]])
wire("w_m_lf", "rx_esc.m1", "motor_lf.terminals", "motor", 26)
wire("w_m_lb", "rx_esc.m1", "motor_lb.terminals", "motor", 26, [[LEFT, FRONT_LANE, OVER], [LEFT, P.ESC_Y, LOW], [LEFT, P.SERVO_Y - P.SERVO_W, LOW]])
wire("w_m_rf", "rx_esc.m2", "motor_rf.terminals", "motor", 26, [[P.ESC_X, P.ESC_Y, LOW], [LEFT, FRONT_LANE, LOW], [P.MOTOR_BACK - 1.0, FRONT_LANE + 1.0, LOW]])
wire("w_m_rb", "rx_esc.m2", "motor_rb.terminals", "motor", 26, [[LEFT, P.SERVO_Y - P.SERVO_W, LOW], behind[1], [MID, REAR_LANE, P.AXLE_Z]])
wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 26, [[LEFT, FRONT_LANE, LOW], [LEFT, P.ESC_Y, LOW], [LEFT, P.SERVO_Y - P.SERVO_W, LOW]])

spec = {
    "name": "Baby Boomer", "profile": "aws2025", "robot_type": "flipper", "locomotion": "roller",
    "generator": "make_spec.py",
    "reference_copy": {"robot": "Baby Boomer", "source": "AWS fan wiki photos aws69, aws72, aws73"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "external_pin", "note": "flap rests shut under gravity and stores no energy; the switch isolates the servo"},
    "can_run_inverted": True,
    "reference": [{"image": "reference/baby_boomer.aws72.webp", "mask": "reference/baby_boomer.aws72_mask.png", "view": "iso",
                   "approximate": True}],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
