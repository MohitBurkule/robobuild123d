"""Writes spec.json from src/nuggets/params.py. Run from the repo root: python3 robots/the_golden_nuggets/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from nuggets import params as P  # noqa: E402
from nuggets.parts import tub_inserts  # noqa: E402

PETG = {"material": "petg", "process": "fdm"}
O, DOWN = [0.0, 0.0, 0.0], [0, 0, -1]
SIDES = (("r", 1), ("l", -1))
SELF_TAP = "axle screw cut into a solid block along the layers: it carries the wheel sideways and stays in when the wheel is serviced"
UNDER_LID = "as on the real robot (photo aws67): the bay is covered by the thick lid flipper, wires and motors show in the gap beside it"
parts, fasteners, connections, wires, overlaps, gear_pairs = [], [], [], [], [], []


def r4(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    parts.append({"id": pid, "kind": kind, "at": r4(at), "rot": O, **kw,
                  "shape": {"type": "model", "file": "src/build_nuggets.py", "params": {"part": model or pid}}})


def cots(pid, kind, cid, at, rot=O, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r4(at), "rot": r4(rot), **kw})


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def screw(sid, d, length, at, direction, through, into, grip, **kw):
    dk, k = {2: (P.M2_HEAD_D, P.M2_HEAD_H), 3: (P.M3_HEAD_D, P.M3_HEAD_H)}[d]
    clear = P.CLEAR[d] if direction == DOWN else d + P.AXLE_BORE
    fasteners.append({"id": sid, "designation": f"M{d}x{length}", "material": "steel", "at": r4(at), "dir": r4(direction), "through": through,
                      "threads_into": into, "tool": {2: "hex1.3", 3: "hex2"}[d], "removable": True, "head": "button",
                      "hole": {"d": float(d), "clearance_d": clear, "into": "through", "side": "head", "length": float(length), "head": "button",
                               "head_std": "ISO 7380-1", "head_dk": dk, "head_k": k, "grip": round(grip, 3)}, **kw})


# ------------------------------------------------------------------------------------------------ body
made("tub", "structure", **PETG, print_orientation="+z", color=P.BLUE, label="printed tub with both front pods, one piece")
for name, x, y, z in tub_inserts():
    cots(f"ins_{name}", "insert", P.INSERT_ID, [x, y, z - P.INSERT_L / 2], retained="press_fit")
    join(f"ins_{name}", "tub", "press_fit", "M2 brass heat-set insert melted into a 2.9 mm bore; the knurl holds it against pull-out", interference_mm=0.15)
    overlaps.append({"a": f"ins_{name}", "b": "tub", "max_depth_mm": 0.2, "reason": "3.2 mm insert melted into its 2.9 mm bore [expires 2028-12-31]"})
for s, sx in SIDES:
    made(f"plate_{s}", "structure", **PETG, print_orientation="-z", color=P.PLATE_BLUE, serviceable=True, label="top plate over motor and gears, 2 screws")
    for i, y in enumerate(P.PLATE_SCREW_Y):
        screw(f"scr_plate_{s}{i}", 2, 5, [sx * P.PLATE_SCREW_X, y, P.PLATE_Z1], DOWN, [f"plate_{s}"], f"ins_plate_{s}{i}", P.PLATE_T)

# ------------------------------------------------------------------------------------------------ drive
for s, sx in SIDES:
    out = [float(sx), 0.0, 0.0]
    turn = {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "min": 0, "max": 360, "default": 0}
    m = f"motor_{s}"
    cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, P.AXLES["m"], P.AXLE_Z], [0, 0, 0 if sx > 0 else 180], retained="clamp",
         retained_reason="gearbox boxed in by the side beams, the wall and the screwed top plate", rotates_with="fixed",
         exposed=True, exposed_reason=UNDER_LID)
    join(m, "tub", "interlock", "gearbox sits between the two side beams, which take the drive torque, with its face on the side wall", mechanical_key=True)
    join(m, f"plate_{s}", "interlock", "rib of the screwed top plate on the gearbox, its corner stops behind it: it can neither lift nor walk inwards", mechanical_key=True)
    for k, y in P.AXLES.items():
        h, w, at = f"hub_{s}{k}", f"wheel_{s}{k}", [0.0, y, P.AXLE_Z]
        made(h, "pulley", f"hub_drive_{s}" if k == "m" else f"hub_{s}", at, **PETG, print_orientation="+x" if sx > 0 else "-x", color=P.GOLD,
             rotates_with=h, joint={**turn, "pivot": r4(at)}, label="printed hub with its gear" + (", pressed on the motor shaft" if k == "m" else ", turns on an M3 screw"))
        made(w, "wheel", f"tyre_{s}", O, material="rubber", process="molded", color=P.FOAM, tyre_of=h, parent=h, rotates_with=h, label="foam rubber tyre")
        join(w, h, "press_fit", "foam rubber ring stretched over the hub drum and glued", interference_mm=0.2, mechanical_key=True)
        if k == "m":
            join(h, m, "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
            overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                             "reason": "D bore pressed on the D shaft: the turning flat passes the round side of the shaft in the sweep [expires 2028-12-31]"})
        else:
            screw(f"axle_{s}{k}", 3, P.AXLE_L, [sx * P.WEB_X1, y, P.AXLE_Z], [-sx, 0, 0], [h], "tub", P.WEB_X1 - P.SIDE_X, reason=SELF_TAP)
            join(h, "tub", "shaft", "hub turns on the smooth M3 screw that is fixed in the tub's side beam; the head keeps it on", clearance_mm=0.15)
    for k, y in P.IDLERS.items():
        g, at = f"idler_{s}{k}", [0.0, y, P.AXLE_Z]
        made(g, "pulley", f"idler_{s}", at, **PETG, print_orientation="+x" if sx > 0 else "-x", color=P.GOLD, rotates_with=g,
             joint={**turn, "pivot": r4(at)}, label="printed idler gear between two wheels")
        screw(f"pivot_{s}{k}", 2, P.PIVOT_L, [sx * (P.GEAR_X0 + P.IDLER_W), y, P.AXLE_Z], [-sx, 0, 0], [g], "tub", P.GEAR_X0 + P.IDLER_W - P.SIDE_X, reason=SELF_TAP)
        join(g, "tub", "shaft", "idler turns on the M2 screw that is fixed in the tub's side beam; the head keeps it on", clearance_mm=0.15)
        for a in ("m", k):
            gear_pairs.append({"a": f"hub_{s}{a}", "b": g, "teeth_a": P.TEETH, "teeth_b": P.TEETH, "module": P.MODULE})

# ------------------------------------------------------------------------------------------------ lid flipper
made("lid", "weapon", **PETG, print_orientation="-z", color=P.YELLOW, rotates_with="lid", weapon={"kind": "lifter", "motor": "servo"}, actuated_by="servo",
     label="lid flipper, hinged at the foot of its nose, its rear edge lifts",
     joint={"kind": "revolute", "axis": [-1.0, 0.0, 0.0], "pivot": [0.0, P.PIVOT_Y, P.PIVOT_Z], "min": 0.0, "max": P.LID_TRAVEL, "default": 0.0})
for s, sx in SIDES:
    made(f"pin_{s}", "pin", material="steel", process="cots", stock="2 mm steel rod", color=P.STEEL, retained="press_fit", label="hinge pin, 2 mm rod")
    join(f"pin_{s}", "tub", "press_fit", "2 mm rod pressed through the hinge knuckle, carries the lifting load in shear", interference_mm=0.05, mechanical_key=True)
    join("lid", f"pin_{s}", "shaft", "tab of the lid turns on the end of the pin", clearance_mm=0.05)
made("horn", "other", **PETG, print_orientation="+x", color=P.FOAM, rotates_with="horn", label="servo horn, its round end pushes the lid up from below",
     joint={"kind": "revolute", "axis": [-1.0, 0.0, 0.0], "pivot": r4([P.HORN_X0, P.SHAFT_Y, P.SERVO_Z]), "min": 0.0, "max": float(P.HORN_TRAVEL), "default": 0.0})
join("horn", "servo", "shaft", "horn hub on the servo's splined output with its centre screw; the spline carries the torque", mechanical_key=True)
overlaps.append({"a": "horn", "b": "lid", "max_depth_mm": 14.0,
                 "reason": "the horn lifts the lid: it only turns while the lid rises, but the sweep turns it with the lid held shut [expires 2028-12-31]"})

# ------------------------------------------------------------------------------------------------ bought parts inside
cots("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.SERVO_Z], [90, 0, 90], retained="clamp",
     exposed=True, exposed_reason=UNDER_LID, retained_reason="front ear in a slotted post, case between ribs and under the screwed clamp")
join("servo", "tub", "interlock", "front ear in a slotted post and the case between ribs on the floor take the push of the horn", mechanical_key=True)
join("servo", "servo_clamp", "interlock", "printed clamp with two M2 screws sits 0.1 mm over the servo case", mechanical_key=True)
made("servo_clamp", "structure", **PETG, print_orientation="-z", color=P.BLUE, label="clamp over the servo, 2 screws")
for n, (x, y) in (("side", P.CLAMP_SIDE), ("front", P.CLAMP_FRONT)):
    screw(f"scr_clamp_{n}", 2, 5, [x, y, P.CLAMP_FOOT_Z + P.CLAMP_T], DOWN, ["servo_clamp"], f"ins_clamp_{n}", P.CLAMP_T, access_before=["lid", "plate_l"])
cots("battery", "battery", P.BATTERY_ID, [0, P.BAT_Y, P.BAT_Z], exposed=True, exposed_reason=UNDER_LID, retained="clamp", retained_reason="boxed in on four sides, strap with two screws over it")
join("battery", "tub", "interlock", "blocks, rear wall and front rib box the pack in on all four sides", mechanical_key=True)
join("battery", "strap", "interlock", "printed strap with two M2 screws lies 0.1 mm over the pack", mechanical_key=True)
made("strap", "structure", **PETG, print_orientation="+y", color=P.BLUE, serviceable=True, label="battery strap, 2 screws")
for s, sx in SIDES:
    screw(f"scr_strap_{s}", 2, 5, [sx * P.STRAP_X, P.STRAP_Y, P.STRAP_FOOT_Z + P.STRAP_T], DOWN, ["strap"], f"ins_strap_{s}", P.STRAP_T, access_before=["lid", f"plate_{s}"])
cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [0, 0, -90], retained="adhesive")
join("rx_esc", "tub", "glue", "receiver / ESC board bonded to the floor with silicone between its printed fence and the side beam, so shocks go into the soft bond")
cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.DECK_Z + P.SW_LIFT + P.SW_H / 2], [180, 0, 0], tool_free=True, marked=True, label="POWER ON/OFF",
     off_dir=[-1, 0, 0], actuation=[1, 0, 0], retained="adhesive")
join("switch", "tub", "glue", "switch body bonded with epoxy inside its printed fence, slider through the belly slot")


def wire(wid, a, b, kind, awg, via=(), slack=8.0):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": slack, **({"via": [r4(v) for v in via]} if via else {})})


OVER_ESC = P.ESC_X + 6.0
wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22, [[7.0, P.AXLE_M, 6.6], [OVER_ESC - 6, 3.0, 8.0], [OVER_ESC, 24.0, 9.5]])
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22)
LOW, BEHIND = 7.0, P.AXLE_M + P.MOTOR_BAY + 1.6        # lane between motor and board, clear of the horn
wire("w_m_r", "rx_esc.m2", "motor_r.terminals", "motor", 26, [[OVER_ESC - 1, 24.0, 9.0], [13.0, BEHIND, 9.5]], slack=6.0)
wire("w_m_l", "rx_esc.m1", "motor_l.terminals", "motor", 26, [[12.0, BEHIND, LOW], [7.5, P.AXLE_M, LOW]], slack=6.0)
wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 26, slack=6.0)

PHOTO = "the_golden_nugget.aws67"
spec = {
    "name": "The Golden Nuggets", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "The Golden Nuggets They Taste Yeee Haa Conspiracy To Commit Mass Murder", "source": "AWS fan wiki photo aws67"},
    "proven_design": {"robot": "The Golden Nuggets They Taste Yeee Haa Conspiracy To Commit Mass Murder", "source": "AWS fan wiki photo aws67"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "reference": [{"image": f"reference/{PHOTO}.webp", "mask": f"reference/{PHOTO}_mask.png", "view": "iso", "approximate": True}],
    "gears": gear_pairs,
    "teardown": [{"parts": [f"motor_{s}"], "path": [[-sx * 10.0, 0, 0], [0, 0, 60.0]],
                  "reason": "with its wheel and top plate off, the motor slides inwards until the shaft leaves the wall, then lifts out"} for s, sx in SIDES]
    + [{"parts": ["rx_esc"], "path": [[0, 0, 8.0], [0, -6.0, 0], [0, 0, 60.0]], "reason": "the board lifts out of its fence and comes back from under the front pod's roof"},
       {"parts": ["switch"], "path": [[0, -10.1, 0], [0, 0, 60.0]], "reason": "with the board out, the switch slides back out of the pod's hollow, its fence is open there"}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires, {len(gear_pairs)} gear pairs")
