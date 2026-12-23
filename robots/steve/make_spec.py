"""Write robots/steve/spec.json from src/steve/params.py. Run from the repo root: python robots/steve/make_spec.py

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

from steve import params as P  # noqa: E402
from steve import parts as G  # noqa: E402

GREEN, BLACK, ARM, SILVER, RUBBER = "#0b5a3a", "#16281f", "#34383a", "#c3c7c9", "#3c4244"
INK_COLORS = {"yellow": "#ecd94f", "red": "#b5483f", "eye_a": "#f4f4f0", "eye_b": "#f4f4f0"}
PLASTIC = "abs"
SIDES = ((1, "r"), (-1, "l"))
EXPIRES = " [expires 2028-12-31]"
parts, fasteners, connections, overlaps = [], [], [], []


def r4(p):
    return [round(float(v), 4) for v in p]


def euler(x_axis, z_axis):
    """rot [rx, ry, rz] (R = Rz Ry Rx) that sends local X and Z onto the given world axes."""
    x, z = x_axis, z_axis
    y = (z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0])
    ry = -math.asin(max(-1.0, min(1.0, x[2])))
    return r4([math.degrees(math.atan2(y[2], z[2])), math.degrees(ry), math.degrees(math.atan2(x[1], x[0]))])


def made(pid, kind, label, orient, color, material=PLASTIC, process="fdm", **kw):
    p = {"id": pid, "kind": kind, "material": material, "process": process,
         "shape": {"type": "model", "file": "src/build_steve.py", "params": {"part": pid}},
         "at": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "color": color, "label": label, **kw}
    if process == "fdm":
        p["print_orientation"] = orient
    parts.append(p)


def bought(pid, kind, cid, at, rot, label, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r4(at), "rot": r4(rot), "label": label, **kw})


def connect(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def overlap(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": reason + EXPIRES})


def screw(fid, at, direction, through, into, length, grip, **kw):
    hole = {"d": P.M2, "clearance_d": P.CLEAR_D, "into": "through", "side": "head", "length": length, "head": "button",
            "head_std": "ISO 7380-1", "head_dk": P.BTN_D, "head_k": P.BTN_H, "grip": round(grip, 3)}
    fasteners.append({"id": fid, "designation": f"M2x{length}", "material": "steel", "at": r4(at), "dir": r4(direction),
                      "through": through, "threads_into": into, "tool": "hex1.3", "removable": True, "head": "button",
                      "hole": hole, **kw})


def insert(pid, top, direction, host, **kw):
    """Heat-set insert whose open end is flush at `top`, bore running along `direction`."""
    at = [top[i] + direction[i] * P.INSERT_L / 2 for i in range(3)]
    rot = [0, 90, 0] if abs(direction[0]) > 0.9 else [math.degrees(math.atan2(direction[1], -direction[2])), 0, 0]
    bought(pid, "insert", "heatset_m2", at, rot, f"M2 heat-set insert in {host}", retained="press_fit", **kw)
    connect(pid, host, "press_fit", "M2 brass heat-set insert melted into its printed boss; the knurl keys it against pull-out",
            interference_mm=0.1)
    overlap(pid, host, 0.15, "heat-set OD 3.2 melted into the 3.0 mm printed bore")


# ------------------------------------------------------------------------------------------------ made parts
made("tub", "structure", "printed tub: floor, side walls, sloping nose, wheel-guard brackets, cradles", "+z", BLACK)
made("plate", "structure", "arched green top plate with the arm slot, clamps motors and battery", "+x", GREEN)
for n in G.INKS:
    made(f"ink_{n}", "other", f"devil sticker, {n} (multi-colour print)", "+x", INK_COLORS[n], fused_with="plate")
made("scoop", "weapon", "flipper scoop: 1.2 mm aluminium sheet with a folded wing on each side", None, SILVER, "aluminium", "sheet_bent",
     weapon={"kind": "flipper", "motor": "servo"}, actuated_by="servo",
     joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4([0.0, P.HINGE_Y, P.HINGE_Z]), "min": 0.0, "max": P.FLIP_MAX_DEG, "default": 0.0})
made("arm", "other", "printed lifting arm in the plate slot, on the servo spline", "+x", ARM, "nylon", parent="scoop")
made("idler_pin", "pin", "3 mm steel dowel, idler side of the hinge", None, SILVER, "steel", "cots", stock="3 mm dowel pin",
     retained="press_fit", parent="scoop")
for side, tag in SIDES:
    made(f"guard_{tag}", "armor", "wheel guard sheet, three screws", None, GREEN, "polycarbonate", "waterjet")

# ---------------------------------------------------------------------------------------------- bought parts
for side, tag in SIDES:
    bought(f"motor_{tag}", "motor", P.MOTOR_ID, [side * P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z], [0, 0, 90 * (1 - side)],
           "N10 1000 rpm gearmotor, clamped between cradle and top plate")
    made(f"wheel_{tag}", "wheel", "printed TPU wheel with five tread rings", "+x", RUBBER, "tpu",
         joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4([side * P.WHEEL_X, P.WHEEL_Y, P.AXLE_Z]),
                "min": 0.0, "max": 360.0, "default": 0.0})
    connect(f"motor_{tag}", f"wheel_{tag}", "press_fit", "D-bore in the TPU hub grips the flat of the 3 mm motor shaft and "
            "carries the drive torque; the guard outboard stops it walking off", interference_mm=0.1, mechanical_key=True)
    overlap(f"motor_{tag}", f"wheel_{tag}", 0.6, "D-shaft pressed into the TPU D-bore")
    connect(f"motor_{tag}", "tub", "interlock", "gearmotor drops into a cradle that boxes it in on five sides; the ribs of the "
            "screwed top plate close the top", mechanical_key=True)
bought("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.HINGE_Z], euler((0.0, -1.0, 0.0), (-1.0, 0.0, 0.0)),
       "9 g metal servo, output axis is the flipper hinge")
bought("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.FLOOR_Z + P.BAT_H / 2], [0, 0, -90], "2S 180 mAh LiPo", retained="pocket")
bought("esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.FLOOR_Z + P.ESC_H / 2], [0, 0, 0], "Malenki Nano receiver + ESC", retained="adhesive")
bought("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.FLOOR_Z + P.SW_H / 2 + P.SW_LIFT], [180, 0, 0], "slide switch, worked through the belly",
       tool_free=True, marked=True, off_dir=[-1, 0, 0], actuation=[1, 0, 0], retained="adhesive")

# ------------------------------------------------------------------------------------------ screws and inserts
for i, (x, y) in enumerate(P.PLATE_SCREWS):
    into = P.neg(P.arch_normal(y))
    screw(f"bolt_plate{i}", (x, *P.arch(y)), into, ["plate"], f"insert_plate{i}", 6, P.SEAT)
    insert(f"insert_plate{i}", (x, *P.arch(y, -P.SEAT)), into, "tub")
for i, (x, d) in enumerate(P.SCOOP_SCREWS):
    into = P.neg(P.SCOOP_N)
    screw(f"bolt_scoop{i}", (x, *P.scoop(d)), into, ["scoop"], f"insert_scoop{i}", 5, P.SHEET_T)
    insert(f"insert_scoop{i}", (x, *P.scoop(d, -P.SHEET_T)), into, "arm", parent="scoop")
for side, tag in SIDES:
    for i, (y, z) in enumerate(P.GUARD_SCREWS):
        screw(f"bolt_guard_{tag}{i}", (side * P.GUARD_OUT, y, z), (-side, 0.0, 0.0), [f"guard_{tag}"], f"insert_guard_{tag}{i}", 5, P.GUARD_T)
        insert(f"insert_guard_{tag}{i}", (side * P.GUARD_X, y, z), (-side, 0.0, 0.0), "tub")
for i, y in enumerate(P.SERVO_SCREWS):
    screw(f"bolt_servo{i}", (P.EAR_HEAD, y, P.HINGE_Z), (1.0, 0.0, 0.0), ["servo"], "tub", 8, P.EAR_X1 - P.EAR_X0, access_before=["scoop", "arm", "plate"],
          reason="servo ear screw: self-tapped along the layers into a 7 mm deep post, only undone to change the servo")

# ----------------------------------------------------------------------------------------------- connections
connect("arm", "servo", "shaft", "the arm hub is moulded over the servo spline horn: servo output axis is the flipper hinge "
        "and carries the lift torque", clearance_mm=0.05, mechanical_key=True)
connect("arm", "idler_pin", "press_fit", "3 mm steel dowel pressed through the arm hub; it swings with the flipper", interference_mm=0.1, mechanical_key=True)
overlap("idler_pin", "arm", 0.15, "dowel pressed into its 2.9 mm bore")
connect("idler_pin", "tub", "shaft", "the dowel turns in the printed idler post and takes half of the flipper load; it clicks in past a 2.8 mm neck",
        clearance_mm=0.1)
overlap("idler_pin", "tub", 0.15, "3 mm dowel snaps past the 2.8 mm neck of its open seat when the flipper goes in")
connect("battery", "tub", "interlock", "four fence walls on the floor locate the pack and a rib of the screwed top plate holds it down",
        mechanical_key=True)
connect("esc", "tub", "glue", "receiver / ESC board bonded to the floor with silicone, so shocks go into the soft bond")
connect("switch", "tub", "glue", "switch body bonded with epoxy inside its printed fence, slider through the belly slot")

wires = [
    {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 22, "kind": "power", "slack_mm": 8.0},
    {"id": "w_sw_esc", "from": "switch.out", "to": "esc.bat", "awg": 22, "kind": "power", "slack_mm": 8.0},
    {"id": "w_esc_mr", "from": "esc.m1", "to": "motor_r.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_esc_ml", "from": "esc.m2", "to": "motor_l.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_esc_servo", "from": "esc.wpn", "to": "servo.signal", "awg": 26, "kind": "signal", "slack_mm": 6.0},
]

spec = {
    "name": "steve", "profile": "aws2025", "robot_type": "flipper", "locomotion": "roller",
    "reference_copy": {"robot": "Stewie", "source": "AWS wiki photo (aws.fandom.com/wiki/Stewie)"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "claims": [
        {"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
        {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "reference": [{"image": "reference/stewie.png", "mask": "reference/stewie_mask.png", "view": "iso", "approximate": True}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
    "notes": "Generated by robots/steve/make_spec.py from src/steve/params.py.",
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections")
