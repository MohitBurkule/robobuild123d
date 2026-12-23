"""Write robots/nightwish/spec.json from src/nightwish/params.py.  Run from the repo root."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..")), os.path.join(HERE, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from nightwish import params as P  # noqa: E402

BLACK, GLITTER, ALU, RUBBER, HUB = "#1a1a20", "#2b2a3a", "#c9cdd3", "#202226", "#3a3b40"


def r3(p):
    return [round(float(v), 4) for v in p]


def made(pid, kind, material, part=None, at=(0, 0, 0), rot=(0, 0, 0), up="+z", process="fdm", **kw):
    out = {"id": pid, "kind": kind, "material": material, "process": process, "at": r3(at), "rot": r3(rot),
           "shape": {"type": "model", "file": "src/build_nightwish.py", "params": {"part": part or pid}},
           "rotates_with": "fixed"}
    if process == "fdm":
        out["print_orientation"] = up
    return {**out, **kw}


def bought(pid, kind, cid, at, rot=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": r3(rot), "rotates_with": "fixed", **kw}


parts, fasteners, connections, overlaps = [], [], [], []


def connect(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def overlap(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": reason})


def insert(pid, host, at, rot=(0, 0, 0)):
    parts.append(bought(pid, "insert", P.INSERT_ID, at, rot, retained="press_fit"))
    connect(pid, host, "press_fit", "M2 brass heat-set insert pressed hot into its printed bore", interference_mm=0.1)
    overlap(pid, host, 0.15, "heat-set insert OD 3.2 melts into the 3.0 mm bore")


def screw(pid, length, at, direction, through, into, grip, **kw):
    fasteners.append({"id": pid, "designation": f"M2x{length}", "material": "steel", "at": r3(at), "dir": r3(direction),
                      "through": list(through), "threads_into": into, "tool": "hex1.3", "removable": True,
                      "head": "button",
                      "hole": {"d": P.SCREW_D, "clearance_d": P.SCREW_HOLE, "into": "through", "side": "head",
                               "length": float(length), "head": "button", "head_std": "ISO 7380-1", "head_dk": 3.5,
                               "head_k": 1.3, "grip": round(grip, 3)}, **kw})


DOWN = (0, 0, -1)
parts.append(made("tub", "structure", "petg", color=GLITTER,
                  label="one-piece printed tub: glittered flanks, both fork wedges, motor saddles, servo pocket, arm well"))
parts.append(made("lid", "structure", "petg", color=BLACK, up="-z", label="flat black lid with the hold-down pads"))
parts.append(made("cowl", "structure", "petg", color=GLITTER, up="-z", label="glittered block over the servo's top"))
parts.append(made("arm", "weapon", "nylon", at=(P.ARM_X, P.PIVOT_Y, P.PIVOT_Z), up="+x", color=GLITTER,
                  weapon={"kind": "lifter", "motor": "servo"}, actuated_by="servo", rotates_with="arm",
                  joint={"kind": "revolute", "axis": [-1, 0, 0], "pivot": r3((P.ARM_X, P.PIVOT_Y, P.PIVOT_Z)),
                         "min": -P.ARM_UP, "max": P.ARM_DOWN, "default": -P.ARM_UP},
                  label="crescent arm: swings down over the forks to clamp, and back up to lift and self-right"))
lean = math.radians(P.HORN_LEAN)
parts.append(made("horns", "other", "nylon", parent="arm", up="+z", color=GLITTER, rotates_with="arm",
                  label="devil-horn pair, tab slotted into the arm's crest"))
for s, t in ((1, "r"), (-1, "l")):
    parts.append(made(f"fork_plate_{t}", "wedge", "aluminium", f"plate_{t}", process="sheet_bent", color=ALU,
                      label="1 mm aluminium fork face, one bend, two screws"))
    parts.append(made(f"wing_{t}", "other", "petg", up="-z", color=GLITTER, label="bat wing over the wheel"))
    parts.append(made(f"hub_{t}", "other", "petg", "hub", at=(s * P.WHEEL_X, P.WHEEL_Y, P.AXLE_Z), color=HUB,
                      rot=(0, 0, 0 if s > 0 else 180), up="+x", rotates_with=f"wheel_{t}", label="rim with a D bore"))
    parts.append(made(f"wheel_{t}", "wheel", "tpu", "tyre", at=(s * P.WHEEL_X, P.WHEEL_Y, P.AXLE_Z), color=RUBBER,
                      rot=(0, 0, 0 if s > 0 else 180), up="+x", rotates_with=f"wheel_{t}", tyre_of=f"hub_{t}",
                      label="lugged crawler tyre"))
    parts.append(bought(f"motor_{t}", "motor", P.MOTOR_ID, (s * P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z),
                        (0, 0, 0 if s > 0 else 180), retained="pocket", exposed=True,
                        exposed_reason="only the 3 mm output shaft leaves the tub, and it ends inside the wheel rim"))
    connect(f"motor_{t}", "tub", "interlock", "gearmotor drops into a printed saddle that stops it in x and y; the "
            "lid's pad holds it down with 0.15 mm play")
    connect(f"hub_{t}", f"motor_{t}", "press_fit", "D bore pressed on the 3 mm shaft; the flat carries the drive torque",
            interference_mm=0.1, mechanical_key=True)
    connect(f"wheel_{t}", f"hub_{t}", "press_fit", "TPU tyre stretched over the rim; stretch and friction drive it",
            interference_mm=0.1)
    overlap(f"wheel_{t}", f"hub_{t}", 0.2, "the tyre is stretched over the rim")
    overlap(f"hub_{t}", f"motor_{t}", 0.2, "D bore pressed on the shaft")

    a = math.radians(P.RAMP_DEG)
    n = (0, -math.sin(a), -math.cos(a))
    for i, d in enumerate(P.PLATE_SCREWS):
        insert(f"ins_plate_{t}{i}", "tub", (s * P.PLATE_X, *P.ramp_point(d, -P.PLATE_T - P.INSERT_L / 2)),
               (-P.RAMP_DEG, 0, 0))
        screw(f"scr_plate_{t}{i}", 4, (s * P.PLATE_X, *P.ramp_point(d)), n, [f"fork_plate_{t}"], f"ins_plate_{t}{i}",
              P.PLATE_T)
    for i, (x, y) in enumerate(P.WING_SCREWS):
        insert(f"ins_wing_{t}{i}", "lid", (s * x, y, P.LID_TOP - P.INSERT_L / 2))
        screw(f"scr_wing_{t}{i}", 8, (s * x, y, P.WING_Z + P.WING_T), DOWN, [f"wing_{t}"], f"ins_wing_{t}{i}",
              P.WING_T + P.WING_GAP)
    for i, (x, y) in enumerate(P.LID_SCREWS):
        insert(f"ins_lid_{t}{i}", "tub", (s * x, y, P.TUB_TOP - P.INSERT_L / 2))
        screw(f"scr_lid_{t}{i}", 5, (s * x, y, P.LID_TOP), DOWN, ["lid"], f"ins_lid_{t}{i}", P.LID_T)
for i, (x, y) in enumerate(P.COWL_SCREWS):
    insert(f"ins_cowl_{i}", "lid", (x, y, P.LID_TOP - P.INSERT_L / 2))
    screw(f"scr_cowl_{i}", 5, (x, y, P.LID_TOP + P.COWL_T), DOWN, ["cowl"], f"ins_cowl_{i}", P.COWL_T)

parts += [
    # servo: output axis (local z) -> +x, long axis (local x) -> +z
    bought("servo", "servo", P.SERVO_ID, (P.SERVO_X, P.SERVO_Y, P.SERVO_Z), (0, 90, 0), retained="pocket",
           ports={"signal": [-P.SERVO_L / 2, 0, -P.SERVO_D / 2 + 3]}),  # the lead leaves low on the output end
    bought("battery", "battery", P.BATTERY_ID, (0, P.BAT_Y, P.BAT_Z), (90, 0, 0), retained="pocket"),
    bought("rx_esc", "esc", P.ESC_ID, (P.ESC_X, P.ESC_Y, P.ESC_Z), (90, 0, 90), retained="pocket"),
    bought("switch", "switch", P.SWITCH_ID, (P.SW_X, P.SW_Y, P.SW_Z), (0, 0, 90), retained="pocket", tool_free=True,
           marked=True, off_dir=[0, -1, 0], label="POWER ON/OFF, lever through the lid slot"),
]
connect("servo", "tub", "interlock", "servo stands in a printed pocket that takes the arm torque on both long faces; "
        "the screwed cowl holds it down")
connect("arm", "servo", "shaft", "arm hub pressed on the servo's 25T spline and pulled up by the M2 horn screw",
        mechanical_key=True)
connect("horns", "arm", "press_fit", "horn tab pressed 6 mm deep into a close slot in the arm's crest; decoration only",
        interference_mm=0.05, mechanical_key=True)
connect("battery", "tub", "interlock", "pack stands between printed rails and is held down by two lid pads")
connect("rx_esc", "tub", "interlock", "board stands between the arm well wall and a printed lip, held down by a lid pad")
connect("switch", "tub", "interlock", "switch sits in a printed sleeve closed by the screwed lid")


def wire(wid, a, b, kind, awg, **kw):
    return {"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8, **kw}


wires = [
    wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22),
    wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22),
    wire("w_m_r", "rx_esc.m1", "motor_r.terminals", "motor", 26),
    wire("w_m_l", "rx_esc.m2", "motor_l.terminals", "motor", 26),
    wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 28),
]

spec = {
    "name": "nightwish", "profile": "aws2025", "robot_type": "lifter", "locomotion": "wheeled",
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "can_run_inverted": False,
    "proven_design": {"robot": "Nightwish", "source": "AWS 62 and AWS 63 event photos, robots/nightwish/reference"},
    "reference": [{"image": f"reference/{n}.webp", "mask": f"reference/{n}_mask.png", "view": "iso", "approximate": True}
                  for n in ("nightwish.aws63",)],  # aws62: black on black, see REFERENCE.json
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}

with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"spec.json: {len(parts)} parts, {len(fasteners)} fasteners")
