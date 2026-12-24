"""Regenerates spec.json (blades folded down, as in aws62) from src/jiggy_sawdust/params.py.
Run from the repo root: python3 robots/jiggy_sawdust/make_spec.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from jiggy_sawdust import params as P, parts as G  # noqa: E402

CLEAR = {"material": "petg", "process": "fdm", "solid_fraction": 1.0, "color": "#cfd8de"}
STEEL, ALU = {"material": "steel"}, {"material": "aluminium"}
O = [0.0, 0.0, 0.0]
UP, DOWN, FWD = [0, 0, 1], [0, 0, -1], [0, 1, 0]


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    return {"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], **kw,
            "shape": {"type": "model", "file": "src/build_jiggy_sawdust.py", "params": {"part": model or pid}}}


def cots(pid, kind, cid, at, rot, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw}


SWING = {"parent": "yoke", "rotates_with": "yoke"}
swing_joint = {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3([0, P.PIVOT_Y, P.PIVOT_Z]), "min": 0.0,
               "max": P.BLADE_UP - P.BLADE_PARK, "default": 0.0}
parts = [
    made("tub", "structure", **CLEAR, print_orientation="+z", label="clear box: side walls, floor, cross wall, plough ribs, one print"),
    made("lid", "structure", material="pc", process="waterjet", color="#dfe7ec", label="clear 1.5 mm polycarbonate top plate"),
    made("hatch", "structure", material="pc", process="waterjet", color="#dfe7ec", label="clear 1.5 mm floor plate under the motors"),
    made("skid", "other", **STEEL, process="laser", secondary_ops=["countersink"], color="#8d9096", label="1.5 mm steel plate under the nose, balance weight"),
    made("yoke", "weapon", **CLEAR, weapon={"kind": "axe", "motor": "servo"}, print_orientation="-z", joint=swing_joint, rotates_with="yoke", actuated_by="servo",
         label="clear yoke: blade arms and cross bar on the servo output"),
    made("nose", "wedge", **ALU, process="sheet_bent", color="#b9bcc2", label="1.5 mm aluminium V nose, folded along the ridge"),
    made("plate_alu", "wedge", **ALU, process="waterjet", color="#a7abb2", label="1.5 mm aluminium front plate"),
    made("plate_clear", "wedge", material="pc", process="waterjet", color="#d5dde2", label="2 mm clear polycarbonate front plate"),
]
fasteners, connections, wires, overlaps = [], [], [], []
HEADS = {"M1.6": (3.2, 0.95), "M2": (3.5, 1.3), "M2.5": (4.7, 1.5), "M3": (5.7, 1.65)}
CLEARANCE = {"M1.6": P.M16_CLEAR, "M2": P.M2_CLEAR, "M2.5": P.M25_CLEAR, "M3": P.M3_CLEAR}


def screw(sid, size, length, at, direction, through, into, grip, tool, pilot=None, **kw):
    d, head = float(size[1:]), HEADS[size]
    fasteners.append({"id": sid, "designation": f"{size}x{length:g}", "material": "steel", "at": r3(at), "dir": r3(direction),
                      "through": through, "threads_into": into, "tool": tool, "removable": True, "head": "button",
                      "hole": {"d": d, "clearance_d": CLEARANCE[size], "into": "through", "side": "head", "length": float(length),
                               "head": "button", "head_std": "ISO 7380-1", "head_dk": head[0], "head_k": head[1],
                               "grip": round(grip, 3), **({"pilot_d": pilot} if pilot else {})}, **kw})
    if pilot:
        fasteners[-1].setdefault("reason", "thread-forming screw into the print; engagement is over 2 diameters")


# plough: black M3 button screws, as in the photos
for name, slope, spots in (("alu", G.ALU, P.ALU_SCREWS), ("clear", G.CLEAR, P.PC_SCREWS)):
    for i, (x, s) in enumerate(spots):
        screw(f"scr_{name}_{i}", "M3", P.PLATE_SCREW_L, slope.at(x, s), -slope.normal, [f"plate_{name}"], "tub", slope.t, "hex2", P.M3_TAP)
for side, tag in ((1, "r"), (-1, "l")):
    n = G.nose_normal(side)
    rot = [math.degrees(math.asin(-n.Y)), math.degrees(math.atan2(n.X, n.Z)), 0.0]
    for i, spot in enumerate(G.nose_screws(side)):
        iid = f"ins_nose_{tag}{i}"
        parts.append(cots(iid, "insert", "heatset_m2", spot - n * (P.SHEET_T + P.INSERT_FIT + P.INSERT_L / 2), rot, retained="press_fit"))
        connections.append({"a": iid, "b": "tub", "method": "press_fit", "interference_mm": 0.15,
                            "reason": "M2 brass heat-set insert melted into a 2.9 mm bore; the knurl holds it against pull-out"})
        overlaps.append({"a": iid, "b": "tub", "max_depth_mm": 0.2, "reason": "3.2 mm insert melted into its 2.9 mm bore"})
        screw(f"scr_nose_{tag}{i}", "M2", P.NOSE_SCREW_L, spot + n * P.PROBE, -n, ["nose"], iid, P.SHEET_T, "hex1.3",
              reason="square to its own face of the folded nose; the two faces lean opposite ways, so no screw is square to both")

for i, (x, y) in enumerate(G.hatch_screws()):
    screw(f"scr_hatch_{i}", "M2", P.SMALL_SCREW_L, [x, y, P.BELLY_Z], UP, ["hatch"], "tub", P.HATCH_T, "hex1.3", P.M2_TAP)
for i, (x, y) in enumerate(G.skid_screws()):
    screw(f"scr_skid_{i}", "M2", P.SMALL_SCREW_L, [x, y, P.BELLY_Z - P.SKID_T], UP, ["skid"], "tub", P.SKID_T, "torx6", P.M2_TAP)
    fasteners[-1]["head"] = fasteners[-1]["hole"]["head"] = "countersunk"
    fasteners[-1]["hole"].update(head_std="ISO 14581", head_dk=2 * P.CSK_R, head_k=P.CSK_K)

for tag, sx in (("r", 1), ("l", -1)):
    for i, y in enumerate(P.LID_SCREW_Y):
        screw(f"scr_lid_{tag}{i}", "M2.5", P.LID_SCREW_L, [sx * P.LID_SCREW_X, y, P.WALL_TOP + P.LID_T], DOWN, ["lid"], "tub", P.LID_T, "hex1.5", P.M25_TAP)
    w, h, m, b, pin = f"wheel_{tag}", f"hub_{tag}", f"motor_{tag}", f"blade_{tag}", f"pin_{tag}"
    at = [sx * P.WHEEL_X, P.AXLE_Y, P.AXLE_Z]
    parts += [
        made(h, "pulley", h, at, **{**CLEAR, "color": "#1c1d20"}, print_orientation="+x", rotates_with=h, label="printed 5-spoke hub, D bore",
             joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(at), "min": 0, "max": 360, "default": 0}),
        made(w, "wheel", "tyre", material="rubber", process="molded", color="#17181a", tyre_of=h, parent=h, rotates_with=h,
             label="block-tread rubber tyre"),
        cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z], [0, 0, 0] if sx > 0 else [0, 0, 180], rotates_with="fixed",
             exposed=True, exposed_reason="the real robot's box is open at the front; its motors can be seen in every photo"),
        made(b, "weapon", **STEEL, process="laser", color="#1b1c1f", **SWING, actuated_by="servo", weapon={"kind": "axe", "motor": "servo"},
             label="black jigsaw blade, teeth down"),
        made(pin, "pin", **STEEL, process="cots", stock="3 mm steel rod", color="#8d9096", **SWING, retained="press_fit", retained_reason="pressed into the yoke hub", label="blade pivot pin"),
    ]
    for i, s in enumerate((1, -1)):
        screw(f"scr_motor_{tag}{i}", "M1.6", P.M16_LEN, [sx * P.BODY_HW, P.AXLE_Y + s * P.MOTOR_HOLE, P.AXLE_Z], [-sx, 0, 0], ["tub"], m, P.WALL, "hex1.3")
    for i, r in enumerate(P.BLADE_SCREWS):
        y, z = P.polar(r, P.BLADE_PARK)
        n = f"nut_blade_{tag}{i}"
        parts.append(cots(n, "nut", "nut_m2", [sx * (P.BLADE_X0 + P.BLADE_T + P.NUT_T / 2), y, z], [0, 90, 0], **SWING))
        screw(f"scr_blade_{tag}{i}", "M2", P.BLADE_SCREW_L, [sx * P.ARM_X0, y, z], [sx, 0, 0], ["yoke", b], n, P.ARM_T + P.BLADE_T, "hex1.3", parent="yoke")
    connections += [
        {"a": h, "b": m, "method": "press_fit", "interference_mm": 0.1, "mechanical_key": True,
         "reason": "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque"},
        {"a": w, "b": h, "method": "press_fit", "interference_mm": 0.2, "mechanical_key": True,
         "reason": "rubber tyre stretched over the hub rim and glued, as on the real wheels"},
        {"a": pin, "b": "yoke", "method": "press_fit", "interference_mm": 0.05, "mechanical_key": True,
         "reason": "3 mm pin pressed through the side wall's bore into the yoke hub; it turns with the yoke"},
        {"a": pin, "b": "tub", "method": "shaft", "reason": "pin runs in the bossed bore of the side wall and carries the blade load"},
    ]
    overlaps += [{"a": h, "b": m, "max_depth_mm": 2.0,
                  "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"}]

parts += [
    cots("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.SERVO_Z], [-90, 0, 90], retained="clamp",
         exposed=True, exposed_reason="photos aws62 and aws63 show the servo sitting open behind the front cross bar",
         retained_reason="case drops into the cross wall's notch, rear ear into a slotted rib; the screwed lid closes both"),
    cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], [90, 90, 0], retained="pocket",
         retained_reason="stands between ribs and the cross wall, the screwed lid closes it from above"),
    cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [90, 0, 0], retained="tape",
         retained_reason="VHB foam tape on the cross wall"),
    cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [0, 0, 0], tool_free=True, marked=True, label="POWER ON/OFF",
         off_dir=[-1, 0, 0], retained="screws"),
]
for i, s in enumerate((1, -1)):
    n, x = f"nut_switch_{i}", P.SW_X + s * P.SW_HOLE
    parts.append(cots(n, "nut", "nut_m2", [x, P.SW_Y, P.WALL_TOP - 0.5 - 0.8], [0, 0, 0]))
    screw(f"scr_switch_{i}", "M2", 5.0, [x, P.SW_Y, P.WALL_TOP + P.LID_T], DOWN, ["lid", "switch"], n, P.LID_T + 0.5, "hex1.3")

connections += [
    {"a": "servo", "b": "tub", "method": "interlock", "mechanical_key": True,
     "reason": "the servo case sits in the cross wall's notch and its ear in a slotted rib, which take the blade torque"},
    {"a": "servo", "b": "lid", "method": "interlock", "mechanical_key": True,
     "reason": "the lid lies on the servo case and is held by four M2.5 screws, so the servo cannot lift out"},
    {"a": "yoke", "b": "servo", "method": "shaft", "mechanical_key": True,
     "reason": "the yoke's web sits on the servo's splined output with its centre screw; the spline carries the torque"},
    {"a": "battery", "b": "tub", "method": "interlock", "reason": "ribs on three sides and the cross wall locate the pack, 0.3 mm clearance"},
    {"a": "battery", "b": "lid", "method": "interlock", "reason": "the screwed lid sits just above the pack and keeps it in its bay"},
    {"a": "rx_esc", "b": "tub", "method": "tape", "reason": "3.5 g board on 0.6 mm VHB foam tape over its whole back face, inside the closed bay"},
]


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})


wire("w_bat_sw", "battery.jst_rcy", "switch.in", "power", 22)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22)
wire("w_m_r", "rx_esc.m1", "motor_r.terminals", "motor", 26)
wire("w_m_l", "rx_esc.m2", "motor_l.terminals", "motor", 26)
wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 26)

spec = {
    "name": "Jiggy Sawdust", "profile": "aws2025", "robot_type": "other", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Jiggy Sawdust", "source": "AWS fan wiki photos aws60, aws62, aws63"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "external_pin", "note": "blades rest folded down on their own weight and store no energy; the switch isolates the servo"},
    "reference": [{"image": "reference/jiggy_sawdust.aws62.webp", "mask": "reference/jiggy_sawdust.aws62_mask.png", "view": "iso", "approximate": True}],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
