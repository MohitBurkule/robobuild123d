"""Write robots/orion/spec.json from src/orion/params.py. Run from the repo root: python robots/orion/make_spec.py

Made parts are built in world coordinates at rest, so they sit at the origin; moving ones carry a joint.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..")), os.path.join(HERE, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from orion import params as P  # noqa: E402
from orion import parts as G  # noqa: E402

WHITE, GREY, SILVER, BLACK = "#ecebe6", "#8d9098", "#c9cdd3", "#1d2023"
PLASTIC = "abs"
EXPIRES = "[expires 2028-12-31]"
parts, fasteners, connections, overlaps = [], [], [], []


def r4(p):
    return [round(float(v), 4) for v in p]


def made(pid, kind, label, orient, color=WHITE, material=PLASTIC, process="fdm", **kw):
    p = {"id": pid, "kind": kind, "material": material, "process": process,
         "shape": {"type": "model", "file": "src/build_orion.py", "params": {"part": pid}},
         "at": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "color": color, "label": label, **kw}
    if process == "fdm":
        p["print_orientation"] = orient
    parts.append(p)


def bought(pid, kind, cid, at, rot, label, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r4(at), "rot": r4(rot), "label": label, **kw})


def connect(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def overlap(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": f"{reason} {EXPIRES}"})


HEADS = {"button": ("button", "button", "ISO 7380-1", P.BTN_D, P.BTN_H), "csk": ("countersunk", "csk", "ISO 14581", P.CSK_D, P.CSK_H)}


def screw(fid, at, direction, through, into, length, grip, head, **kw):
    spec_head, rec_head, std, dk, k = HEADS[head]
    hole = {"d": P.M2, "clearance_d": P.CLEAR_D, "into": "through", "side": "head", "length": length, "head": rec_head,
            "head_std": std, "head_dk": dk, "head_k": k, "grip": round(grip, 3)}
    if head == "csk":
        hole.update(csk_angle=90.0, csk_d=P.CSK_SEAT_D, csk_depth=P.CSK_H, sink=0.0)
    fasteners.append({"id": fid, "designation": f"M2x{length}", "material": "steel", "at": r4(at), "dir": r4(direction),
                      "through": through, "threads_into": into, "tool": "hex1.3", "removable": True, "head": spec_head,
                      "hole": hole, **kw})


def joint(pivot, hi, sign=1.0):
    return {"kind": "revolute", "axis": [sign, 0.0, 0.0], "pivot": r4(pivot), "min": 0.0, "max": hi, "default": 0.0}


HINGE, OUTPUT = (0.0, P.PIN_Y, P.PIN_Z), (0.0, P.OUT_Y, P.SERVO_Z)

# ------------------------------------------------------------------------------------------------ made parts
made("floor", "structure", "printed floor plate with motor cradles, servo frame and fences", "+z")
made("shell", "structure", "printed shell: side wedges with wheel arms, pods over the wheels, rails with hinge lugs", "+z")
for side, tag in ((1, "r"), (-1, "l")):
    made(f"cone_{tag}", "other", "printed ribbed thruster on the pod", "+y", GREY)
    connect(f"cone_{tag}", "shell", "glue", "decorative thruster bonded with epoxy along its whole flat side to the outer face of the pod, as on the real robot")
made("flipper", "weapon", "printed flipper plate with the ORION logo", "+z", actuated_by="servo",
     weapon={"kind": "flipper", "motor": "servo"}, joint=joint(HINGE, P.FLIP_MAX))
made("hinge_pin", "pin", "3 mm steel hinge pin, ends stick out of both knuckles", None, SILVER, "steel", "cots", stock="3 mm dowel pin",
     retained="press_fit")
made("lug_pin", "other", "2 mm steel dowel across the flipper ears", None, SILVER, "steel", "cots", stock="2 mm dowel pin",
     retained="press_fit", parent="flipper")
made("horn", "other", "servo horn", "+x", BLACK, "nylon", joint=joint(OUTPUT, P.FLIP_MAX), rotates_with="horn")
made("crank_pin", "other", "2 mm steel dowel in the horn", None, SILVER, "steel", "cots", stock="2 mm dowel pin",
     retained="press_fit", parent="horn", rotates_with="horn")
made("link", "other", "clip-on link from horn to flipper", "+x", BLACK, "nylon", parent="flipper", rotates_with="flipper")

# ---------------------------------------------------------------------------------------------- bought parts
for side, tag in ((1, "r"), (-1, "l")):
    m, w = f"motor_{tag}", f"wheel_{tag}"
    bought(m, "motor", P.MOTOR_ID, [side * P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z], [0, 0, 90 * (1 - side)],
           "N10 1000 rpm gearmotor in its cradle, held down by the shell")
    made(w, "wheel", "printed TPU wheel inside the pod", "+x", BLACK, "tpu",
         joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4([side * (P.WHEEL_X0 + P.WHEEL_X1) / 2, P.WHEEL_Y, P.AXLE_Z]),
                "min": 0.0, "max": 360.0, "default": 0.0})
    connect(m, w, "press_fit", "D-bore in the TPU hub grips the flat of the 3 mm motor shaft and carries the drive torque; "
            "the pod wall 1 mm outboard stops it walking off", interference_mm=0.1, mechanical_key=True)
    overlap(m, w, 0.6, "D-shaft pressed into the TPU D-bore")
    connect(m, "floor", "interlock", "gearmotor drops into a cradle that boxes it in on five sides; the post under the rail of the "
            "screwed shell closes the top", mechanical_key=True)
bought("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.SERVO_Z], [-90, 0, -90], "9 g metal servo, drives the flipper through horn and link")
bought("battery", "battery", P.BATTERY_ID, [0, P.BAT_Y, P.FLOOR_Z + P.BAT_H / 2], [0, 0, 180], "2S 180 mAh LiPo", retained="pocket")
bought("esc", "esc", P.ESC_ID, [0, P.ESC_Y, P.FLOOR_Z + P.ESC_H / 2], [0, 0, 0], "Malenki Nano receiver + ESC", retained="adhesive")
bought("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.FLOOR_Z + 2.0 + P.SW_LIFT], [180, 0, 0], "slide switch, worked through the belly",
       tool_free=True, marked=True, off_dir=[-1, 0, 0], actuation=[1, 0, 0], retained="adhesive")

# ------------------------------------------------------------------------------------------ screws and inserts
for host, xys in (("shell", G.shell_screws()),):
    for i, (x, y) in enumerate(xys):
        pid = f"insert_{host}{i}"
        bought(pid, "insert", "heatset_m2", [x, y, P.FLOOR_Z + P.INSERT_L / 2], [180, 0, 0], f"M2 heat-set insert in the {host}", retained="press_fit")
        connect(pid, host, "press_fit", "M2 brass heat-set insert melted into its printed boss; the knurl keys it against pull-out",
                interference_mm=0.1)
        overlap(pid, host, 0.15, "heat-set OD 3.2 melted into the 3.0 mm printed bore")
        screw(f"bolt_{host}{i}", (x, y, P.BELLY_Z), (0, 0, 1), ["floor"], pid, 5, P.FLOOR_T, "csk")
for i, at in enumerate(G.servo_screws()):
    screw(f"bolt_servo{i}", at, (-1.0, 0.0, 0.0), ["servo"], "floor", 8, P.EAR_X1 - P.EAR_X0, "button", access_before=["flipper", "link", "lug_pin", "hinge_pin", "shell"],
          reason="servo ear screw: self-tapped along the layers into a 7 mm deep frame, only undone to change the servo")

# ----------------------------------------------------------------------------------------------- connections
connect("shell", "hinge_pin", "press_fit", "3 mm steel pin pressed through both 6 mm thick lugs of the shell; carries the whole flipper load in double shear",
        interference_mm=0.1, mechanical_key=True)
overlap("hinge_pin", "shell", 0.15, "3 mm pin pressed into its 2.9 mm bores")
connect("flipper", "hinge_pin", "shaft", "the flipper's hinge bar turns on the steel pin along its whole width", clearance_mm=0.1)
connect("lug_pin", "flipper", "press_fit", "2 mm dowel pressed through both ears under the flipper", interference_mm=0.1, mechanical_key=True)
overlap("lug_pin", "flipper", 0.15, "dowel pressed into its 1.9 mm bores")
connect("link", "lug_pin", "shaft", "the link's open eye clips over the dowel; lifting load pushes into the closed side of the eye", clearance_mm=0.1)
overlap("link", "lug_pin", 0.2, "the dowel snaps past the 1.8 mm neck of the link eye when the flipper goes on or off")
connect("crank_pin", "horn", "press_fit", "2 mm dowel pressed into the horn", interference_mm=0.1, mechanical_key=True)
overlap("crank_pin", "horn", 0.15, "dowel pressed into its 1.9 mm bore")
connect("link", "crank_pin", "shaft", "the lower link eye turns on the crank dowel", clearance_mm=0.1)
connect("horn", "servo", "shaft", "horn hub on the servo output spline, held by the servo's own centre screw", clearance_mm=0.05, mechanical_key=True)
LOOP = ("horn, link and flipper are one parallelogram loop; the sweep turns one joint at a time and breaks the loop. "
        "tests/test_linkage.py moves all of it together and measures the clearances")
for a in ("horn", "crank_pin"):
    for b in ("link", "flipper", "lug_pin"):
        overlap(a, b, 8.0, LOOP)
connect("battery", "floor", "interlock", "fence on the floor locates the pack and the shell's cross strap holds it down", mechanical_key=True)
connect("esc", "floor", "glue", "receiver / ESC board bonded to the floor with silicone inside its printed fence, so shocks go into the soft bond")
connect("switch", "floor", "glue", "switch body bonded with epoxy inside its printed fence, slider through the belly slot")

wires = [
    {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 22, "kind": "power", "slack_mm": 8.0},
    {"id": "w_sw_esc", "from": "switch.out", "to": "esc.bat", "awg": 22, "kind": "power", "slack_mm": 8.0},
    {"id": "w_esc_mr", "from": "esc.m1", "to": "motor_r.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_esc_ml", "from": "esc.m2", "to": "motor_l.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_esc_servo", "from": "esc.wpn", "to": "servo.signal", "awg": 26, "kind": "signal", "slack_mm": 6.0},
]

SOURCE = "AWS wiki photos aws69, aws70, aws72"
spec = {
    "name": "orion", "profile": "aws2025", "robot_type": "flipper", "locomotion": "roller",
    "reference_copy": {"robot": "Orion", "source": SOURCE},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "claims": [
        {"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
        {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "reference": [{"image": f"reference/orion.{p}.webp", "mask": f"reference/orion.{p}_mask.png", "view": v, "approximate": True}
                  for p, v in (("aws72", "iso"),)],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
    "teardown": [{"parts": [f"motor_{t}", f"wheel_{t}"], "dir": [0, 0, 1],
                  "reason": "wheel is pressed on the shaft on the bench, then the pair drops into the open cradle"} for t in "rl"],
    "notes": "Generated by robots/orion/make_spec.py from src/orion/params.py.",
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections")
