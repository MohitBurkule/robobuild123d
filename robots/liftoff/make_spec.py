"""Write robots/liftoff/spec.json from src/liftoff/params.py. Run from the repo root: python robots/liftoff/make_spec.py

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

from liftoff import params as P  # noqa: E402
from liftoff import parts as G  # noqa: E402

OUT = os.path.join(HERE, "spec.json")
BLACK, WHITE, CLEAR, SILVER = "#1b1c20", "#f2efe4", "#dcdcd6", "#c9cdd3"
PLASTIC = "abs"
parts, fasteners, connections, overlaps = [], [], [], []


def r4(p):
    return [round(float(v), 4) for v in p]


def euler(x_axis, z_axis):
    """rot [rx, ry, rz] (R = Rz Ry Rx) that sends local X and Z onto the given world axes."""
    x, z = x_axis, z_axis
    y = (z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0])
    ry = -math.asin(max(-1.0, min(1.0, x[2])))
    if abs(x[2]) > 0.9999:
        return r4([math.degrees(math.atan2(-z[1], y[1])), math.degrees(ry), 0.0])
    return r4([math.degrees(math.atan2(y[2], z[2])), math.degrees(ry), math.degrees(math.atan2(x[1], x[0]))])


def made(pid, kind, label, orient, color, material=PLASTIC, process="fdm", part=None, **kw):
    p = {"id": pid, "kind": kind, "material": material, "process": process,
         "shape": {"type": "model", "file": "src/build_liftoff.py", "params": {"part": part or pid}},
         "at": [0.0, 0.0, 0.0], "rot": r4([0.0 if "parent" in kw else G.TILT.get(part or pid, 0.0), 0.0, 0.0]), "color": color, "label": label, **kw}
    if process == "fdm":
        p["print_orientation"] = orient
    parts.append(p)


def bought(pid, kind, cid, at, rot, label, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r4(at), "rot": r4(rot), "label": label, **kw})


def connect(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


HEADS = {"button": ("button", "button", "ISO 7380-1", P.BTN_D, P.BTN_H), "csk": ("countersunk", "csk", "ISO 14581", P.CSK_D, P.CSK_H)}


def screw(fid, at, direction, through, into, length, grip, head="button", **kw):
    spec_head, rec_head, std, dk, k = HEADS[head]
    hole = {"d": P.M2, "clearance_d": P.CLEAR_D, "into": "through", "side": "head", "length": length, "head": rec_head,
            "head_std": std, "head_dk": dk, "head_k": k, "grip": round(grip, 3)}
    if head == "csk":
        hole.update(csk_angle=90.0, csk_d=P.CSK_SEAT_D, csk_depth=P.CSK_H, sink=0.0)
    fasteners.append({"id": fid, "designation": f"M2x{length}", "material": "steel", "at": r4(at), "dir": r4(direction),
                      "through": through, "threads_into": into, "tool": "hex1.3", "removable": True, "head": spec_head,
                      "hole": hole, **kw})


def insert(pid, top, direction, host):
    """Heat-set insert whose open end is flush at `top`, bore running along `direction`."""
    at = [top[i] + direction[i] * P.INSERT_L / 2 for i in range(3)]
    tilt = math.degrees(math.atan2(direction[1], -direction[2]))
    bought(pid, "insert", "heatset_m2", at, [tilt, 0, 0], f"M2 heat-set insert in {host}", retained="press_fit")
    connect(pid, host, "press_fit", "M2 brass heat-set insert melted into its printed boss; the knurl keys it against pull-out",
            interference_mm=0.1)
    overlaps.append({"a": pid, "b": host, "max_depth_mm": 0.15, "reason": "heat-set OD 3.2 melted into the 3.0 mm printed bore [expires 2028-12-31]"})


# ------------------------------------------------------------------------------------------------ made parts
SIDES = ((1, "r"), (-1, "l"))
made("tub", "structure", "white printed tub: two pods joined by the floor under the lifter", "+z", WHITE)
made("cover", "armor", "fixed black cap behind the seam, over battery and switch", "-z", BLACK)
for side, tag in SIDES:
    made(f"lid_{tag}", "armor", "flat white pod lid with the jog ahead of the wheel", "-z", WHITE,
         split_cover_deviation="photo: two separate pod lids with the lifter running between them")
    made(f"wedge_{tag}", "wedge", "clear screwed wear plate with a solid toe, touches the floor", "-z", CLEAR, material="pc", process="cnc")
made("lifter", "weapon", "black lifter ramp, hinged on the servo axis", "+x", BLACK, actuated_by="servo",
     weapon={"kind": "lifter", "motor": "servo"},
     joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4([0.0, P.HINGE_Y, P.HINGE_Z]), "min": 0.0,
            "max": P.LIFT_MAX_DEG, "default": 0.0})
made("hinge_pin", "pin", "3 mm steel dowel, idler side of the hinge", None, SILVER, "steel", "cots", stock="3 mm dowel pin",
     retained="press_fit", parent="lifter")

# ---------------------------------------------------------------------------------------------- bought parts
for side, tag in SIDES:
    bought(f"motor_{tag}", "motor", P.MOTOR_ID, [side * P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z], [0, 0, 90 * (1 - side)],
           "N10 1000 rpm gearmotor, clamped between cradle and lid")
    made(f"wheel_{tag}", "wheel", "printed TPU wheel with fine ribbed tread", "+x" if side < 0 else "-x", BLACK, "tpu",
         joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4([side * P.WHEEL_X, P.WHEEL_Y, P.AXLE_Z]),
                "min": 0.0, "max": 360.0, "default": 0.0})
    connect(f"motor_{tag}", f"wheel_{tag}", "press_fit", "D-bore in the TPU hub grips the flat of the 3 mm motor shaft and "
            "carries the drive torque", interference_mm=0.1, mechanical_key=True)
    overlaps.append({"a": f"motor_{tag}", "b": f"wheel_{tag}", "max_depth_mm": 0.6, "reason": "D-shaft pressed into the TPU D-bore [expires 2028-12-31]"})
    connect(f"motor_{tag}", "tub", "interlock", "gearmotor drops into a cradle that boxes it in on five sides; the screwed lid "
            "closes the top", mechanical_key=True)
bought("servo", "servo", P.SERVO_ID, [-P.SERVO_X, P.SERVO_Y, P.HINGE_Z], euler((0.0, -1.0, 0.0), (1.0, 0.0, 0.0)),
       "9 g metal servo, output axis is the lifter hinge")
bought("battery", "battery", P.BATTERY_ID, [0, P.BAT_Y, P.FLOOR_Z + P.BAT_H / 2], [0, 0, 180], "2S 180 mAh LiPo", retained="pocket")
bought("esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.FLOOR_Z + P.ESC_H / 2], [0, 0, -90], "Malenki Nano receiver + ESC", retained="adhesive")
bought("switch", "switch", P.SWITCH_ID, [0, P.SW_Y, P.FLOOR_Z + 2.0 + P.SW_LIFT], [180, 0, 0], "slide switch, worked through the belly",
       tool_free=True, marked=True, off_dir=[-1, 0, 0], actuation=[1, 0, 0], retained="adhesive")

# ------------------------------------------------------------------------------------------ screws and inserts
for side, tag in SIDES:
    for i, (x, y) in enumerate(P.WEDGE_SCREWS):
        screw(f"bolt_wedge_{tag}{i}", G.wedge_pt(side * x, y), P.WEDGE_IN, [f"wedge_{tag}"], f"insert_wedge_{tag}{i}", 6, P.PLATE_T, "csk")
        insert(f"insert_wedge_{tag}{i}", G.wedge_pt(side * x, y, P.PLATE_T), P.WEDGE_IN, "tub")
    for i, (x, y) in enumerate(P.LID_SCREWS):
        screw(f"bolt_lid_{tag}{i}", (side * x, y, P.DECK_Z), G.DOWN, [f"lid_{tag}"], f"insert_lid_{tag}{i}", 5, P.LID_T)
        insert(f"insert_lid_{tag}{i}", (side * x, y, P.LID_Z), G.DOWN, "tub")
for i, (x, y) in enumerate(G.columns()):
    screw(f"bolt_cover{i}", (x, y, P.BELLY_Z), G.UP, ["tub"], f"insert_cover{i}", 16, P.COL_Z - P.BELLY_Z, "csk",
          reason="holds the front of the cap down on its two columns from below: the photo shows no screws on top")
    insert(f"insert_cover{i}", (x, y, P.COL_Z), G.UP, "cover")

for i, (x, y, z) in enumerate(G.skirt_screws()):
    screw(f"bolt_skirt{i}", (x, y, z), G.BACK_IN, ["cover"], f"insert_skirt{i}", 6, P.BAY_REAR_Y - P.TAIL_Y, "csk")
    insert(f"insert_skirt{i}", (x, P.BAY_REAR_Y, z), G.BACK_IN, "tub")

# ----------------------------------------------------------------------------------------------- connections
connect("lifter", "servo", "shaft", "the hinge tube is moulded over the servo spline horn: servo output axis is the lifter hinge "
        "and carries the lift torque", clearance_mm=0.05, mechanical_key=True)
connect("servo", "tub", "interlock", "servo body stands in a slot of the pod wall, its ears between wall and two ribs take the "
        "reaction torque; ribs under the screwed lid hold it down", mechanical_key=True)
connect("lifter", "hinge_pin", "press_fit", "3 mm steel dowel pressed into the hinge tube; it swings with the lifter", interference_mm=0.1, mechanical_key=True)
overlaps.append({"a": "hinge_pin", "b": "lifter", "max_depth_mm": 0.15, "reason": "dowel pressed into its 2.9 mm bore [expires 2028-12-31]"})
connect("hinge_pin", "tub", "shaft", "the dowel turns in the printed pod wall post and takes half of the lifter load; it clicks in past a 2.8 mm neck",
        clearance_mm=0.1)
overlaps.append({"a": "hinge_pin", "b": "tub", "max_depth_mm": 0.15, "reason": "3 mm dowel snaps past the 2.8 mm neck of its open seat when the lifter goes in [expires 2028-12-31]"})
connect("battery", "tub", "interlock", "four fence walls on the floor locate the pack and two cover ribs hold it down once the cover is screwed on",
        mechanical_key=True)
connect("esc", "tub", "glue", "receiver / ESC board bonded to the floor with silicone inside its printed fence, so shocks go into the soft bond")
connect("switch", "tub", "glue", "switch body bonded with epoxy inside its printed fence, slider through the belly slot")

wires = [
    {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 22, "kind": "power", "slack_mm": 8.0},
    {"id": "w_sw_esc", "from": "switch.out", "to": "esc.bat", "awg": 22, "kind": "power", "slack_mm": 8.0},
    {"id": "w_esc_mr", "from": "esc.m2", "to": "motor_r.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_esc_ml", "from": "esc.m1", "to": "motor_l.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_esc_servo", "from": "esc.wpn", "to": "servo.signal", "awg": 26, "kind": "signal", "slack_mm": 6.0,
     "via": [r4(p) for p in G.servo_lead()]},
]

spec = {
    "name": "liftoff", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller",
    "reference_copy": {"robot": "Liftoff", "source": "AWS wiki photo aws76"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "claims": [
        {"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
        {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "reference": [{"image": "reference/liftoff.aws76.webp", "mask": "reference/liftoff.aws76_mask.png", "view": "front_left_iso", "approximate": True}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
    "teardown": [{"parts": [f"motor_{t}", f"wheel_{t}"], "dir": [0, 0, 1],
                  "reason": "wheel is pressed on the shaft on the bench, then the pair drops into the open cradle"} for t in "rl"]
    + [{"parts": ["servo", "lifter", "hinge_pin"], "dir": [0, 0, 1],
        "reason": "lifter and pin go on the servo on the bench, then the three drop into the open slots of both pod walls"}],
    "notes": "Generated by robots/liftoff/make_spec.py from src/liftoff/params.py.",
}
with open(OUT, "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections")
