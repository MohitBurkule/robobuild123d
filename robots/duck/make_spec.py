"""Write robots/duck/spec.json from src/duck/params.py. Run from the repo root: python robots/duck/make_spec.py [fork]

Two loadouts share everything but the front: the wedge plate of photos AWS67 / AWS72 (spec.json) and the three-tine fork bar
of photo AWS71 (`fork`, writes spec_fork.json).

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

from duck import params as P  # noqa: E402
from duck import parts as G  # noqa: E402

FORK = "fork" in sys.argv[1:]
OUT = os.path.join(HERE, "spec_fork.json" if FORK else "spec.json")
BLACK, WHITE, CORAL, SILVER = "#1d2023", "#f1f0ec", "#ee7f5f", "#c9cdd3"
ORANGE, PALE_ORANGE, BLUE = "#f26a35", "#ef8a68", "#26309a"
PANEL, REAR = (ORANGE, PALE_ORANGE) if FORK else (WHITE, WHITE)
INK_COLORS = {"rim": "#17181b", "sky": "#27a3c2", "head": "#fbfbf8", "bill": "#e4513c", "eyes": "#17181b"}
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
         "shape": {"type": "model", "file": "src/build_duck.py", "params": {"part": part or pid}},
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


def insert(pid, top, direction, host, **kw):
    """Heat-set insert whose open end is flush at `top`, bore running along `direction`."""
    at = [top[i] + direction[i] * P.INSERT_L / 2 for i in range(3)]
    tilt = math.degrees(math.atan2(direction[1], -direction[2]))
    if "parent" in kw:            # into the tilted frame of the panel
        c, s = math.cos(P.A), math.sin(P.A)
        at, tilt = [at[0], c * at[1] - s * at[2], s * at[1] + c * at[2]], tilt + P.DECK_DEG
    bought(pid, "insert", "heatset_m2", at, [tilt, 0, 0], f"M2 heat-set insert in {host}", retained="press_fit", **kw)
    connect(pid, host, "press_fit", "M2 brass heat-set insert melted into its printed boss; the knurl keys it against pull-out",
            interference_mm=0.1)
    overlaps.append({"a": pid, "b": host, "max_depth_mm": 0.15, "reason": "heat-set OD 3.2 melted into the 3.0 mm printed bore [expires 2028-12-31]"})


def deck_pt(x, u, v=0.0):
    return (x, *P.slope(u, v))


# ------------------------------------------------------------------------------------------------ made parts
made("tub", "structure", "black printed tub: floor, side walls with rails and rounded rear, wheel wells, cradles", "+z", BLACK, part="tub_fork" if FORK else None)
made("deck", "structure", "black printed sloping deck under the flipper panel, clamps motors and battery", "-z", BLACK)
made("rear_plate", "armor", "fixed plate behind the hinge seam", "+z", REAR)
if FORK:
    # AWS71 shows this bar printed in blue plastic; printed it would yield under a 300 N hit on the tips, so it is milled here
    made("fork_bar", "wedge", "blue anodised aluminium bar with three tines, three screws", None, BLUE, "aluminium", "cnc")
else:
    made("wedge_plate", "wedge", "coral front wedge plate, row of eight screws", "-z", CORAL)
    made("lip", "wedge", "0.8 mm aluminium strip under the wedge plate, touches the floor", None, SILVER, "aluminium", "laser")
made("hook_r", "other", "right C hook on its three-screw foot", "+x", BLACK)
made("hook_l", "other", "left C hook on its three-screw foot", "+x", BLACK)
made("panel", "weapon", "flipper panel, hinged on the servo axis", "+z", PANEL, part="panel_plain" if FORK else None, actuated_by="servo",
     weapon={"kind": "flipper", "motor": "servo"},
     joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4([0.0, P.HINGE_Y, P.HINGE_Z]), "min": 0.0,
            "max": P.FLIP_MAX_DEG, "default": 0.0})
made("arm_drive", "other", "flipper arm on the servo spline", "+x", BLACK, parent="panel")
made("arm_idler", "other", "flipper arm on the idler pin", "-x", BLACK, parent="panel")
made("idler_pin", "pin", "3 mm steel dowel, idler side of the hinge", None, SILVER, "steel", "cots", stock="3 mm dowel pin",
     retained="press_fit", parent="panel")
for n in () if FORK else G.INKS:
    made(f"ink_{n}", "other", f"duck drawing, {n} colour (multi-colour print)", "+z", INK_COLORS[n], parent="panel", fused_with="panel")

# ---------------------------------------------------------------------------------------------- bought parts
for side, tag in ((1, "r"), (-1, "l")):
    bought(f"motor_{tag}", "motor", P.MOTOR_ID, [side * P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z], [0, 0, 90 * (1 - side)],
           "N10 1000 rpm gearmotor, clamped between cradle and deck")
    made(f"wheel_{tag}", "wheel", "printed TPU gear-tread wheel inside the rear corner", "+x", "#e9a98c", "tpu",
         joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4([side * P.WHEEL_X, P.WHEEL_Y, P.AXLE_Z]),
                "min": 0.0, "max": 360.0, "default": 0.0})
    connect(f"motor_{tag}", f"wheel_{tag}", "press_fit", "D-bore in the TPU hub grips the flat of the 3 mm motor shaft and "
            "carries the drive torque; the side wall 1 mm outboard stops it walking off", interference_mm=0.1, mechanical_key=True)
    overlaps.append({"a": f"motor_{tag}", "b": f"wheel_{tag}", "max_depth_mm": 0.6, "reason": "D-shaft pressed into the TPU D-bore [expires 2028-12-31]"})
    connect(f"motor_{tag}", "tub", "interlock", "gearmotor drops into a cradle that boxes it in on five sides; the ribs of the "
            "screwed deck close the top", mechanical_key=True)
back = (0.0, -math.cos(P.A), math.sin(P.A))
bought("servo", "servo", P.SERVO_ID, [P.SERVO_X, *P.hinge(P.SERVO_OUT, 0.0)], euler(back, (1.0, 0.0, 0.0)),
       "9 g metal servo, output axis is the flipper hinge")
bought("battery", "battery", P.BATTERY_ID, [0, P.BAT_Y, P.FLOOR_Z + P.BAT_H / 2], [0, 0, 0], "2S 180 mAh LiPo", retained="pocket")
bought("esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.FLOOR_Z + P.ESC_H / 2], [0, 0, 90], "Malenki Nano receiver + ESC", retained="adhesive")
bought("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.FLOOR_Z + 2.0 + P.SW_LIFT], [180, 0, 0], "slide switch, worked through the belly",
       tool_free=True, marked=True, off_dir=[-1, 0, 0], actuation=[1, 0, 0], retained="adhesive")

# ------------------------------------------------------------------------------------------ screws and inserts
front = ["fork_bar"] if FORK else ["wedge_plate", "lip"]
for i, (x, yz) in enumerate(G.fork_screws() if FORK else G.nose_screws()):
    screw(f"bolt_nose{i}", (x, *yz), P.WEDGE_IN, front, f"insert_nose{i}", 6, P.WEDGE_T + P.LIP_T, "csk")
    insert(f"insert_nose{i}", (x, *P.wedge(P.NOSE_SCREW_D, -P.WEDGE_T - P.LIP_T)), P.WEDGE_IN, "tub")
for i, (x, u) in enumerate(G.deck_screws()):
    screw(f"bolt_deck{i}", deck_pt(x, u), P.INTO_DECK, ["deck"], f"insert_deck{i}", 6, P.DECK_T)
    insert(f"insert_deck{i}", deck_pt(x, u, -P.DECK_T), P.INTO_DECK, "tub")
seat = P.PANEL_V1            # button heads sit on top of panel and rear plate
for i, (x, u) in enumerate(G.cover_screws()):
    screw(f"bolt_rear{i}", deck_pt(x, u, seat), P.INTO_DECK, ["rear_plate", "deck"], f"insert_rear{i}", 8, seat + P.DECK_T)
    insert(f"insert_rear{i}", deck_pt(x, u, -P.DECK_T), P.INTO_DECK, "tub")
for side, tag in ((1, "r"), (-1, "l")):
    for i, (x, u) in enumerate(G.hook_screws(side)):
        screw(f"bolt_hook_{tag}{i}", deck_pt(x, u, P.HOOK_BASE_T), P.INTO_DECK, [f"hook_{tag}"], f"insert_hook_{tag}{i}", 6, P.HOOK_BASE_T)
        insert(f"insert_hook_{tag}{i}", deck_pt(x, u), P.INTO_DECK, "deck")
    arm = "arm_drive" if side > 0 else "arm_idler"
    for i, (x, u) in enumerate(G.panel_screws(side)):
        screw(f"bolt_panel_{tag}{i}", deck_pt(x, u, seat), P.INTO_DECK, ["panel"], f"insert_panel_{tag}{i}", 6, seat - P.PANEL_V0)
        insert(f"insert_panel_{tag}{i}", deck_pt(x, u, P.PANEL_V0), P.INTO_DECK, arm, parent="panel")
for i, yz in enumerate(G.servo_screws()):
    screw(f"bolt_servo{i}", (P.EAR_X1, *yz), (-1.0, 0.0, 0.0), ["servo"], "tub", 8, P.EAR_X1 - P.EAR_X0,
          reason="servo ear screw: self-tapped along the layers into a 7 mm deep post, only undone to change the servo")

# ----------------------------------------------------------------------------------------------- connections
connect("arm_drive", "servo", "shaft", "the arm hub is moulded over the servo spline horn: servo output axis is the flipper hinge "
        "and carries the lift torque", clearance_mm=0.05, mechanical_key=True)
connect("arm_idler", "idler_pin", "press_fit", "3 mm steel dowel pressed through the idler arm; it swings with the flipper", interference_mm=0.1, mechanical_key=True)
overlaps.append({"a": "idler_pin", "b": "arm_idler", "max_depth_mm": 0.15, "reason": "dowel pressed into its 2.9 mm bore [expires 2028-12-31]"})
connect("idler_pin", "tub", "shaft", "the dowel turns in the printed idler post and takes half of the flipper load; it clicks in past a 2.8 mm neck",
        clearance_mm=0.1)
overlaps.append({"a": "idler_pin", "b": "tub", "max_depth_mm": 0.15, "reason": "3 mm dowel snaps past the 2.8 mm neck of its open seat when the flipper goes in [expires 2028-12-31]"})
connect("battery", "tub", "interlock", "four fence walls on the floor locate the pack and two deck ribs hold it down once the deck is screwed on",
        mechanical_key=True)
connect("esc", "tub", "glue", "receiver / ESC board bonded to the floor with silicone inside its printed fence, so shocks go into the soft bond")
connect("switch", "tub", "glue", "switch body bonded with epoxy inside its printed fence, slider through the belly slot")

wires = [
    {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 22, "kind": "power", "slack_mm": 8.0},
    {"id": "w_sw_esc", "from": "switch.out", "to": "esc.bat", "awg": 22, "kind": "power", "slack_mm": 8.0},
    {"id": "w_esc_mr", "from": "esc.m1", "to": "motor_r.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_esc_ml", "from": "esc.m2", "to": "motor_l.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_esc_servo", "from": "esc.wpn", "to": "servo.signal", "awg": 26, "kind": "signal", "slack_mm": 6.0},
]

photos = [("duck_ling_.aws67", "iso"), ("duck_ling_.aws71", "iso"), ("duck_ling_.aws72", "iso")]
spec = {
    "name": "duck_fork" if FORK else "duck", "profile": "aws2025", "robot_type": "flipper", "locomotion": "roller",
    "reference_copy": {"robot": "Duck(ling)", "source": "AWS wiki photos aws67, aws71, aws72"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "claims": [
        {"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
        {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "reference": [{"image": f"reference/{p}.webp", "mask": f"reference/{p}_mask.png", "view": v, "approximate": True} for p, v in photos],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
    "teardown": [{"parts": [f"motor_{t}", f"wheel_{t}"], "dir": [0, 0, 1],
                  "reason": "wheel is pressed on the shaft on the bench, then the pair drops into the open cradle"} for t in "rl"],
    "notes": "Generated by robots/duck/make_spec.py from src/duck/params.py. " + ("Fork-bar front of AWS71." if FORK else "Wedge-plate front of AWS67 / AWS72."),
}
with open(OUT, "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections")
