"""Write robots/gnc/spec.json from src/gnc/params.py. Run from the repo root: python robots/gnc/make_spec.py

Made parts are built in world coordinates in the pose of the photo, so they sit at the origin; moving ones carry a joint.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..")), os.path.join(HERE, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from gnc import params as P  # noqa: E402
from gnc import parts as G  # noqa: E402

BLACK, YELLOW, WHITE, INK, GREEN, SILVER = "#1b1f1d", "#e2ee12", "#f3f4f2", "#101211", "#2f6b46", "#c9cdd3"
PLASTIC = "abs"
SIDES = ((1, "r"), (-1, "l"))
ENDS = (("f", P.AXLE_FRONT), ("r", P.AXLE_REAR))
EXPIRES = "[expires 2028-12-31]"
parts, fasteners, connections, overlaps = [], [], [], []


def r4(p):
    return [round(float(v), 4) for v in p]


def made(pid, kind, label, orient, color, material=PLASTIC, process="fdm", **kw):
    p = {"id": pid, "kind": kind, "material": material, "process": process,
         "shape": {"type": "model", "file": "src/build_gnc.py", "params": {"part": pid}},
         "at": [0.0, 0.0, 0.0], "rot": r4([G.TILT.get(pid, 0.0), 0.0, 0.0]), "color": color, "label": label, **kw}
    if process == "fdm":
        p["print_orientation"] = orient
    parts.append(p)


def bought(pid, kind, cid, at, rot, label, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r4(at), "rot": r4(rot), "label": label, **kw})


def connect(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def overlap(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": f"{reason} {EXPIRES}"})


def hinge(y, z, lo, hi):
    return {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4([0.0, y, z]), "min": lo, "max": hi, "default": 0.0}


def screw(fid, at, direction, through, into, length, grip, **kw):
    hole = {"d": P.M2, "clearance_d": P.CLEAR_D, "into": "through", "side": "head", "length": length, "head": "button",
            "head_std": "ISO 7380-1", "head_dk": P.BTN_D, "head_k": P.BTN_H, "grip": round(grip, 3)}
    fasteners.append({"id": fid, "designation": f"M2x{length}", "material": "steel", "at": r4(at), "dir": r4(direction),
                      "through": through, "threads_into": into, "tool": "hex1.3", "removable": True, "head": "button", "hole": hole, **kw})


def insert(pid, top, direction, rot, host, **kw):
    """Heat-set insert whose open end is flush at `top`, bore running along `direction`."""
    bought(pid, "insert", "heatset_m2", [top[i] + direction[i] * P.INSERT_L / 2 for i in range(3)], rot,
           f"M2 heat-set insert in {host}", retained="press_fit", **kw)
    connect(pid, host, "press_fit", "M2 brass heat-set insert melted into its printed boss; the knurl keys it against pull-out",
            interference_mm=0.1)
    overlap(pid, host, 0.15, "heat-set OD 3.2 melted into the 3.0 mm printed bore")


# ------------------------------------------------------------------------------------------------ made parts
made("tub", "structure", "black printed twin-pod tub with the bridge and wire duct between the pods", "+z", BLACK)
for s, t in SIDES:
    made(f"lid_{t}", "plate", "printed lid: flat top and sloped front in one piece, hold-down ribs inside", "-z", BLACK)
    made(f"wedgelet_{t}", "wedge", "milled aluminium wedge block, anodised black, on two screws, carries the fork hinge", None, BLACK, "aluminium", "milled")
    made(f"fork_{t}", "fork", "3 mm titanium fork with raised wedge tip, painted green", None, GREEN, "titanium", "waterjet",
         role="fork", joint=hinge(P.FORK_PIN_Y, P.FORK_PIN_Z, 0.0, P.FORK_LIFT_DEG - 2),
         secondary_ops=["drilled"])
    made(f"pin_{t}", "pin", "2 mm steel dowel, fork hinge", None, SILVER, "steel", "cots", stock="2 mm dowel pin", retained="press_fit")
    made(f"eye_{t}", "other", "white vinyl eye sticker", None, WHITE, "tape", "laser", retained="adhesive")
    made(f"ink_{t}", "other", "black print of the eye sticker", None, INK, "tape", "laser", retained="adhesive",
         solids=len(G.PARTS[f"ink_{t}"]().solids()), solids_reason="separate printed strokes of one sticker, carried by its white backing")
made("arm", "weapon", "yellow printed five-tine rake arm, swings over the front and clamps on the forks", "+x", YELLOW,
     solid_fraction=0.6, actuated_by="servo", weapon={"kind": "lifter", "motor": "servo"},
     joint=hinge(P.PIVOT_Y, P.PIVOT_Z, -P.ARM_FWD_DEG, P.ARM_BACK_DEG))
made("horn", "other", "white nylon servo horn, screwed to the arm", "+x", WHITE, "nylon", parent="arm")

# ---------------------------------------------------------------------------------------------- bought parts
for s, t in SIDES:
    for e, y in ENDS:
        m, w = f"motor_{e}{t}", f"wheel_{e}{t}"
        bought(m, "motor", P.MOTOR_ID, [s * P.MOTOR_X, y, P.AXLE_Z], [s * 90 if e == "r" else 0, 0, 90 * (1 - s)],
               "N10 1000 rpm gearmotor, lies in a cradle, held down by the lid")
        made(w, "wheel", "printed TPU wheel, ribbed tread", "-x" if s > 0 else "+x", BLACK, "tpu", joint=hinge(y, P.AXLE_Z, 0.0, 360.0))
        connect(m, w, "press_fit", "D-bore in the TPU hub grips the flat of the 3 mm motor shaft over 7 mm and carries the drive torque",
                interference_mm=0.1, mechanical_key=True)
        overlap(m, w, 0.6, "D-shaft pressed into the TPU D-bore")
        connect(m, "tub", "interlock", "gearmotor drops into a cradle that boxes it in on five sides; the ribs of the screwed lid close the top",
                mechanical_key=True)
bought("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.PIVOT_Z], [90, 0, 90], "9 g metal-gear servo lying in the left pod, output is the arm's axis")
bought("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z0 + P.BAT_H / 2], [0, 0, -90], "2S 180 mAh LiPo on four corner posts", retained="pocket")
bought("esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.FLOOR_Z + P.ESC_H / 2], [0, 0, 90], "Malenki Nano receiver + ESC under the battery", retained="adhesive")
bought("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [0, 0, 0], "slide switch, worked through the right lid", color=WHITE,
       tool_free=True, marked=True, off_dir=[1, 0, 0], actuation=[-1, 0, 0], retained="adhesive")

# ------------------------------------------------------------------------------------------ screws and inserts
for s, t in SIDES:
    for i, (x, y) in enumerate(G.lid_bores(s)):
        screw(f"bolt_lid_{t}{i}", (x, y, P.TOP_Z), G.DOWN, [f"lid_{t}"], f"insert_lid_{t}{i}", 5, P.LID_T)
        insert(f"insert_lid_{t}{i}", (x, y, P.RIM_Z), G.DOWN, [0, 0, 0], "tub")
    for i, (x, y, z) in enumerate(G.wedge_screws(s)):
        screw(f"bolt_wedge_{t}{i}", (x, y, z), G.BACK, [f"wedgelet_{t}"], f"insert_wedge_{t}{i}", 6, P.WEDGE_SEAT_Y - P.NOSE_Y1)
        insert(f"insert_wedge_{t}{i}", (x, P.NOSE_Y1, z), G.BACK, [90, 0, 0], "tub")
for i, d in enumerate(P.HORN_SCREWS):
    yz = G.stem_point(d, G.stem_front() - P.STEM_T / 2)
    screw(f"bolt_horn{i}", (P.HORN_X - P.HORN_T, *yz), (1, 0, 0), ["horn"], f"insert_horn{i}", 6, P.HORN_T, access_before=["lid_l", "tub", "servo"])
    insert(f"insert_horn{i}", (P.HORN_X, *yz), (1, 0, 0), [0, 90, 0], "arm", parent="arm")

# ----------------------------------------------------------------------------------------------- connections
connect("horn", "servo", "shaft", "splined horn hub on the servo output with its centre screw: output axis is the arm's axis and carries the clamp torque",
        clearance_mm=0.05, mechanical_key=True)
connect("servo", "tub", "interlock", "the servo's ears drop into slots of two posts that take torque and side load; the ribs of the screwed lid hold it down",
        mechanical_key=True)
connect("battery", "tub", "interlock", "four corner posts carry and locate the pack and two lid ribs hold it down once the lid is screwed on", mechanical_key=True)
connect("esc", "tub", "glue", "receiver / ESC board bonded to the pod floor with silicone, so shocks go into the soft bond")
connect("switch", "lid_r", "glue", "switch body bonded with epoxy inside its printed frame, slider through the lid")
for s, t in SIDES:
    connect(f"pin_{t}", f"wedgelet_{t}", "press_fit", "2 mm steel dowel pressed through both cheeks of the aluminium wedge block", interference_mm=P.PIN_PRESS, mechanical_key=True)
    overlap(f"pin_{t}", f"wedgelet_{t}", 0.15, "dowel pressed into its reamed bore")
    connect(f"fork_{t}", f"pin_{t}", "shaft", "the fork turns on the steel dowel and drops onto the floor by its own weight", clearance_mm=0.1)
    connect(f"eye_{t}", f"lid_{t}", "tape", "self-adhesive vinyl sticker, stuck flat on the slope over its whole face")
    connect(f"ink_{t}", f"eye_{t}", "tape", "printed ink layer of the vinyl sticker; decoration, carries no load")

wires = [
    {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 22, "kind": "power", "slack_mm": 10.0},
    {"id": "w_sw_esc", "from": "switch.out", "to": "esc.bat", "awg": 22, "kind": "power", "slack_mm": 10.0},
    *({"id": f"w_esc_{e}{t}", "from": f"esc.m{1 if s > 0 else 2}", "to": f"motor_{e}{t}.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0}
      for s, t in SIDES for e, _ in ENDS),
    {"id": "w_esc_servo", "from": "esc.wpn", "to": "servo.signal", "awg": 26, "kind": "signal", "slack_mm": 6.0},
]

spec = {
    "name": "gnc", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller",
    "reference_copy": {"robot": "GNC", "source": "AWS wiki photo (reference/ref.png)"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "claims": [
        {"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
        {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "reference": [{"image": "reference/ref.png", "mask": "reference/ref_mask.png", "view": "iso", "approximate": True}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
    "teardown": [{"parts": [f"motor_{e}{t}", f"wheel_{e}{t}"], "dir": [0, 0, 1],
                  "reason": "wheel is pressed on the shaft on the bench, then the pair drops into the open cradle"} for _, t in SIDES for e, _ in ENDS],
    "notes": "Generated by robots/gnc/make_spec.py from src/gnc/params.py.",
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections")
