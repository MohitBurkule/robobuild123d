"""Regenerates spec.json from src/termite/params.py. Run from the repo root: python3 robots/termite_cluster/make_spec.py"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from termite import params as P, sticker  # noqa: E402
from robot.specgen import buyer, maker, revolute, rounded, wirer, write_spec  # noqa: E402

ABS = {"material": "abs", "process": "fdm"}
PC = {"material": "pc", "process": "laser"}
BLACK, WHITE, BLUE, CLEAR, LIPGREEN = "#26272a", "#ececea", "#4f8fae", "#dbe6e1", "#c3e3cd"


made = maker("src/build_termite.py", "model", "at")
cots = buyer("at", "rot")


parts = [
    made("chassis", "structure", **ABS, print_orientation="+z", color=BLACK, label="H-shaped tub with both wheel frames, one print"),
    made("lid", "plate", **PC, color=CLEAR, serviceable=True, label="0.5 mm clear polycarbonate lid, 2 x M2"),
    made("lip_front", "wedge", **PC, color=LIPGREEN, label="0.5 mm clear polycarbonate lip, rests on the floor"),
    made("lip_rear", "wedge", **PC, color=LIPGREEN, label="0.5 mm clear polycarbonate lip, rests on the floor when inverted"),
    cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], [0, 0, 90], retained="pocket",
         retained_reason="four corner posts, supports below and the screwed lid above"),
    cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [0, 0, -90], retained="pocket",
         retained_reason="four corner posts, supports below and the screwed lid above"),
    cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [0, 0, 90], tool_free=True, marked=True,
         label="POWER ON/OFF", off_dir=[0, 1, 0], retained="pocket", retained_reason="printed pocket on the left wall, the screwed lid closes it"),
]
fasteners, connections, wires, overlaps = [], [], [], []

INKS = {"sticker_white": ("#f7f7f5", "square Team Termite sticker, white film"), "sticker_yellow": ("#e8e337", "smiley face of the sticker"),
        "sticker_black": ("#1b1b1b", "eyes, smile and TEAM TERMITE lettering of the sticker"),
        "sticker_steel": ("#7d7a80", "body of the saw blade that bites the smiley"), "sticker_silver": ("#c9c8d2", "teeth of the saw blade"),
        "label": ("#f1f1ee", "white name label"), "label_text": ("#2a2a2a", "Termite Cluster / Defiant, print of the name label")}
for name, (color, what) in INKS.items():
    pieces = len(sticker.PARTS[name]().solids())
    parts.append(made(name, "other", material="tape", process="laser", color=color, retained="adhesive", label=what,
                      **({"solids": pieces, "solids_reason": "separate printed areas of one film"} if pieces > 1 else {})))
    connections.append({"a": name, "b": "lid", "method": "glue", "reason": "self-adhesive film pressed on the flat top of the lid, it carries no load"})


def screw(sid, length, at, direction, through, grip, **kw):
    fasteners.append({"id": sid, "designation": f"M2x{length:g}", "material": "steel", "at": rounded(at), "dir": rounded(direction),
                      "through": through, "threads_into": "chassis", "tool": "hex1.3", "removable": True, "head": "button",
                      "reason": "thread-forming screw into the print, as on the real robot",
                      "hole": {"d": 2.0, "clearance_d": P.M2_CLEAR, "into": "through", "side": "head", "length": float(length), "head": "button",
                               "head_std": "ISO 7380-1", "head_dk": 3.5, "head_k": 1.3, "grip": round(grip, 3), "pilot_d": P.M2_PILOT}, **kw})


for e, sy in (("f", 1), ("b", -1)):
    screw(f"scr_lid_{e}", P.LID_SCREW_L, [0, sy * P.LID_SCREW_Y, P.LID_Z + P.LID_T], [0, 0, -1], ["lid"], P.LID_T)

for s, sx in (("r", 1), ("l", -1)):
    for e, sy in (("f", 1), ("b", -1)):
        w, h, m = f"wheel_{s}{e}", f"hub_{s}{e}", f"motor_{s}{e}"
        at = [sx * P.WHEEL_X, sy * P.MOTOR_Y, 0]
        parts += [
            made(h, "pulley", f"hub_{s}", at, **ABS, print_orientation="-x" if sx > 0 else "+x", color=WHITE, rotates_with=h,
                 joint=revolute(at, [1.0, 0.0, 0.0]),
                 label="white printed hub, D bore"),
            made(w, "wheel", "tyre", material="tpu", process="fdm", print_orientation="+x", color=BLUE, tyre_of=h, parent=h, rotates_with=h,
                 label="blue ten-block tyre"),
            cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, sy * P.MOTOR_Y, 0], [90, 0, 0] if sx > 0 else [90, 0, 180], retained="clamp",
                 retained_reason="gearbox drops between two ribs, the can butts on a post; the screwed lid presses on it", rotates_with="fixed"),
        ]
        connections += [
            {"a": m, "b": "chassis", "method": "interlock", "mechanical_key": True,
             "reason": "gearbox sits between two ribs, the side wall and a post behind the can, so the tub takes the drive torque"},
            {"a": m, "b": "lid", "method": "interlock", "mechanical_key": True,
             "reason": "the lid sits 0.15 mm above gearbox and can and is screwed down, so the motor cannot lift out"},
            {"a": h, "b": m, "method": "press_fit", "interference_mm": 0.1, "mechanical_key": True,
             "reason": "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque"},
            {"a": w, "b": h, "method": "press_fit", "interference_mm": 0.2, "mechanical_key": True,
             "reason": "TPU tyre stretched over the drum between the hub's two rim rings, which stop it walking off"}]
        overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                         "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"})


def lip_point(front, x, along, up):
    """World point of (x, along the lip, up) in the lip frame of parts.lip_frame."""
    a = math.radians(P.F_LIP_A if front else P.R_LIP_A)
    if front:
        return [x, P.F_TIP_Y + along * math.cos(a) + up * math.sin(a), P.F_SLOT_Z - along * math.sin(a) + up * math.cos(a)]
    return [-x, -(P.R_TIP_Y + along * math.cos(a) - up * math.sin(a)), P.R_SLOT_Z + along * math.sin(a) + up * math.cos(a)]


for name, front in (("front", True), ("rear", False)):
    _, y, low = P.lip_in(front)
    a, b = lip_point(front, 0, 0, 0), lip_point(front, 0, 1, 0)
    tilt = -P.F_LIP_A if front else -P.R_LIP_A
    for s, sx in (("r", 1), ("l", -1)):
        pid = f"pin_{name}_{s}"
        parts.append(made(pid, "pin", "pin", lip_point(front, sx * P.PIN_X, -y, P.PIN_L / 2 - low), material="steel", process="cots",
                          stock="2 mm steel rod", color="#b9bcc0", label="2 x 5 mm steel pin through the lip"))
        parts[-1]["rot"] = [round(tilt, 4), 0.0, 0.0]
        connections += [
            {"a": pid, "b": "chassis", "method": "press_fit", "interference_mm": 0.1,
             "reason": "steel pin pressed from below into the printed block, above and below the slot, so it is loaded in double shear"},
            {"a": f"lip_{name}", "b": pid, "method": "pin", "mechanical_key": True,
             "reason": "the pin passes through the sheet's tongue inside the slot and stops the lip pulling out"}]
        overlaps.append({"a": pid, "b": "chassis", "max_depth_mm": 0.15, "reason": "2 mm pin pressed into its 1.9 mm bore"})

connections += [
    {"a": "lip_front", "b": "chassis", "method": "interlock", "mechanical_key": True,
     "reason": "sheet tongue sits deep in the bar's slot, which takes the lifting load; two steel pins through it stop it pulling out"},
    {"a": "lip_rear", "b": "chassis", "method": "interlock", "mechanical_key": True,
     "reason": "sheet tongue sits deep in the bar's slot, which takes the lifting load; two steel pins through it stop it pulling out"},
    {"a": "lid", "b": "chassis", "method": "screw", "mechanical_key": True,
     "reason": "lid drops into a rebate in the tub walls that locates it on four sides; two M2 screws hold it down"},
]
for c, why in (("battery", "pack stands between four corner posts with 0.15 mm clearance"), ("rx_esc", "board stands between four corner posts with 0.15 mm clearance"),
               ("switch", "switch case sits in a printed pocket with 0.15 mm clearance")):
    connections += [{"a": c, "b": "chassis", "method": "interlock", "reason": why + " and rests on ledges between them"},
                    {"a": c, "b": "lid", "method": "interlock", "reason": "the screwed lid sits 0.1 mm above it and keeps it seated"}]


wire = wirer(into=wires, slack_mm=5.0)


wire("w_bat_sw", "battery.xt30", "switch.in", "power", 24)
LANE_Y = (P.ESC_L / 2 + P.MOTOR_Y - P.GEARBOX_W / 2) / 2              # free strip between the boards and the front motors
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 24, [[P.BAT_X - P.BAT_W / 2 - 2.0, LANE_Y, 0], [P.BAT_X + P.BAT_W / 2, LANE_Y, 0]])
UNDER = P.ESC_Z - P.ESC_H                            # wires cross to the other end below the receiver
wire("w_m_rb", "rx_esc.m1", "motor_rb.terminals", "motor", 28)
wire("w_m_lf", "rx_esc.m2", "motor_lf.terminals", "motor", 28)
cross = [[P.ESC_X, sy * LANE_Y, UNDER] for sy in (-1, 1)]
wire("w_m_rf", "rx_esc.m1", "motor_rf.terminals", "motor", 28, cross)
wire("w_m_lb", "rx_esc.m2", "motor_lb.terminals", "motor", 28, cross[::-1])

teardown = [{"parts": [f"motor_{s}{e}", f"hub_{s}{e}"], "dir": [0, 0, 1]} for s in "rl" for e in "fb"]      # motor lifts out with its wheel
for name, front in (("front", True), ("rear", False)):
    a, b = lip_point(front, 0, 0, 0), lip_point(front, 0, 1, 0)
    teardown.append({"parts": [f"lip_{name}"], "dir": rounded(v - u for u, v in zip(a, b))})             # out along its slot

spec = {
    "teardown": teardown,
    "name": "Termite Cluster (Defiant)", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller", "cluster": 2,
    "generator": "make_spec.py", "can_run_inverted": True,
    "reference_copy": {"robot": "Termite Cluster, bot Defiant", "source": "AWS fan wiki photos aws68, aws69"},
    "electronics": {"failsafe": True, "weapon_remote_disable": False, "radio": "2.4 GHz", "cells": 1},
    "reference": [{"image": f"reference/termite_cluster.{n}", "mask": f"reference/termite_cluster.{n.split('.')[0]}_mask.png", "view": "iso", "approximate": True}
                  for n in ("aws68_defiant.png", "aws69.webp")],
    "claims": [{"id": "c_mass", "text": "half of the 150 g cluster limit", "metric": "mass_total_g", "op": "<=", "value": 75.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
write_spec(HERE, spec)
