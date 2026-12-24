"""Write robots/infernal/spec.json from src/infernal/params.py. Run from the repo root: python robots/infernal/make_spec.py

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

from infernal import params as P  # noqa: E402
from infernal import parts as G  # noqa: E402

BLACK, WHITE, ALU, CLEAR, RED, SILVER = "#1b1c20", "#eceae4", "#b9bec4", "#cfe0da", "#d8332a", "#c9cdd3"
PLASTIC = "petg"
SIDES = ((1, "r"), (-1, "l"))
DOWN, UP = G.DOWN, G.UP
parts, fasteners, connections, overlaps, wires = [], [], [], [], []


def r4(p):
    return [round(float(v), 4) for v in p]


def made(pid, kind, label, orient, color, material=PLASTIC, process="fdm", part=None, at=(0, 0, 0), rot=None, **kw):
    p = {"id": pid, "kind": kind, "material": material, "process": process,
         "shape": {"type": "model", "file": "src/build_infernal.py", "params": {"part": part or pid}},
         "at": r4(at), "rot": r4(rot or [G.TILT.get(part or pid, 0.0), 0.0, 0.0]), "color": color, "label": label, **kw}
    if process == "fdm":
        p["print_orientation"] = orient
    parts.append(p)


def bought(pid, kind, cid, at, rot=(0, 0, 0), **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r4(at), "rot": r4(rot), **kw})


def connect(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def overlap(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": reason})


def screw(fid, at, direction, through, into, length, grip, pilot=None, nut=False, **kw):
    """M2 button head screw, seat at `at`."""
    hole = {"d": 2.0, "clearance_d": P.CLEAR_D, "into": "nut" if nut else "through", "side": "head", "length": float(length), "head": "button",
            "head_std": "ISO 7380-1", "head_dk": P.BTN_D, "head_k": P.BTN_H, "grip": round(grip, 3)}
    if pilot:
        hole["pilot_d"] = P.TAP_D
        kw.setdefault("reason", pilot)
    if nut:
        hole.update(nut_af=P.NUT_AF, nut_m=P.NUT_T, nut_z=round(grip, 3), nut_fit="surface")
    fasteners.append({"id": fid, "designation": f"M2x{length}", "material": "steel", "at": r4(at), "dir": r4(direction), "through": through,
                      "threads_into": into, "tool": "hex1.3", "removable": True, "head": "button", "hole": hole, **kw})


def insert(pid, top, direction, host, **kw):
    """Heat-set insert whose open end is flush at `top`, bore running along `direction`."""
    at = [top[i] + direction[i] * P.INSERT_L / 2 for i in range(3)]
    rot = [0, 90, 0] if abs(direction[0]) > 0.5 else [math.degrees(math.atan2(direction[1], -direction[2])), 0, 0]
    bought(pid, "insert", "heatset_m2", at, rot, label=f"M2 heat-set insert in {host}", retained="press_fit", **kw)
    connect(pid, host, "press_fit", "M2 brass heat-set insert melted into its printed bore; the knurl keys it against pull-out", interference_mm=0.15)
    overlap(pid, host, 0.2, "3.2 mm insert melted into its 2.9 mm bore [expires 2028-12-31]")


def washer(pid, host, at, direction):
    """Steel washer lying on `host` at `at`, under a screw that points along `direction`."""
    made(pid, "other", "M2 steel washer, 5 mm", None, SILVER, "steel", "laser", part="washer", at=at,
         rot=[math.degrees(math.atan2(direction[1], -direction[2])), 0, 0])
    connect(pid, host, "screw", "clamped under the screw head, spreads its load on the sheet", mechanical_key=True)
    return [at[i] - direction[i] * P.WASHER_T for i in range(3)]


SWING = {"parent": "fin_r", "rotates_with": "fin_r"}
SHEET = {"material": "polycarbonate", "process": "waterjet"}
# ------------------------------------------------------------------------------------------------ made parts
made("tub", "structure", "black printed body: faceted flanks, front bay, motor cradles, servo posts", "+z", BLACK)
made("deck", "armor", "1 mm aluminium top plate, front edge trapped under the front plate", None, ALU, "aluminium", "waterjet", serviceable=True)
made("front_plate", "wedge", "1.5 mm aluminium front plate", None, ALU, "aluminium", "waterjet")
if P.STICKER:
    made("patch", "other", "black vinyl sticker", None, BLACK, "tape", "laser", retained="adhesive")
    connect("patch", "front_plate", "tape", "self-adhesive vinyl sticker, stuck flat on the plate over its whole face")
    for t in "rl":
        made(f"eye_{t}", "other", "red flame eye of the sticker", None, RED, "tape", "laser", retained="adhesive")
        connect(f"eye_{t}", "patch", "tape", "printed red layer of the vinyl sticker; decoration, carries no load")
for s, t in SIDES:
    made(f"guard_{t}", "armor", "1.5 mm clear polycarbonate wheel guard", None, CLEAR, **SHEET)
made("fin_r", "weapon", "2 mm clear polycarbonate lifter fin, turns on the idler screw", None, CLEAR, **SHEET, actuated_by="servo",
     weapon={"kind": "lifter", "motor": "servo"}, rotates_with="fin_r",
     joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4([0.0, *P.PIVOT]), "min": 0.0, "max": P.LIFT_MAX, "default": 0.0})
made("fin_l", "other", "2 mm clear polycarbonate lifter fin, bolted to the servo horn", None, CLEAR, **SHEET, **SWING)
made("beam", "other", "printed cross beam between the fins", "+z", BLACK, **SWING)
made("horn", "other", "white servo horn", "+x", WHITE, "nylon", **SWING)
made("idler", "structure", "bracket behind the servo, carries the right fin's pivot screw", "-x", BLACK)
made("pad", "other", "soft TPU block under the top plate, presses on the battery", "+z", BLACK, "tpu")

# ----------------------------------------------------------------------------------------------------- drive
for s, t in SIDES:
    m, w, c = f"motor_{t}", f"wheel_{t}", f"motor_cap_{t}"
    bought(m, "motor", P.MOTOR_ID, [s * P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z], [0, 0, 90 * (1 - s)], retained="clamp",
           retained_reason="drops between ribs; the cap under the screwed top plate shuts it in", rotates_with="fixed", exposed=True,
           exposed_reason="copy of the real robot: both photos show the open servo window beside the motors and the gearbox end beside the wheel")
    made(c, "other", "white block that clamps the gearmotor under the top plate's tab", "+z", WHITE)
    made(w, "wheel", "printed TPU wheel with fine ribbed tread", "-x" if s > 0 else "+x", BLACK, "tpu",
         joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4([s * P.WHEEL_X, P.WHEEL_Y, P.AXLE_Z]), "min": 0.0, "max": 360.0, "default": 0.0})
    connect(m, w, "press_fit", "D-bore in the TPU hub grips the flat of the 3 mm motor shaft and carries the drive torque", interference_mm=0.1, mechanical_key=True)
    overlap(m, w, 2.0, "D-shaft pressed into the TPU D-bore; in the sweep the bore's flat passes the round side of the shaft [expires 2028-12-31]")
    connect(m, "tub", "interlock", "gearmotor sits between two ribs, the gearbox wall and a rear stop, so the tub takes the drive torque", mechanical_key=True)
    connect(m, c, "interlock", "the cap lies on the gearbox, so the motor cannot lift out", mechanical_key=True)
    connect(c, "tub", "interlock", "keys on both sides of the cap drop into slots of the ribs and stop it sliding", mechanical_key=True)
    connect(c, "deck", "interlock", "the top plate's tab shuts the cap in from above", mechanical_key=True)

# ---------------------------------------------------------------------------------------------- bought parts
bought("servo", "servo", P.SERVO_ID, [0, P.SERVO_Y, P.SERVO_Z], [90, 0, -90], retained="screws", exposed=True,
       exposed_reason="copy of the real robot: aws69 and aws71 show the servo lying in the window of the top plate, under the lifter")
bought("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.FLOOR_Z + P.BAT_H / 2], [0, 0, 180], retained="pocket",
       retained_reason="corner fences on four sides, soft block under the screwed top plate presses on it")
bought("esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.FLOOR_Z + P.ESC_H / 2], [0, 0, 0], retained="adhesive")
bought("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 90], tool_free=True, marked=True, label="POWER ON/OFF", off_dir=[0, -1, 0], retained="screws")

# --------------------------------------------------------------------------------------------------- screws
OPEN = ["deck"]
for s, t in SIDES:
    at = P.on_plate(s * P.FP_SCREW[0], P.FP_SCREW[1])
    seat = washer(f"washer_front_{t}", "front_plate", at, P.IN_PLATE)
    screw(f"bolt_front_{t}", seat, P.IN_PLATE, [f"washer_front_{t}", "front_plate"], f"insert_front_{t}", 6, P.FP_T + P.WASHER_T, washer=True,
          reason="pan head on a washer stands proud as on the real robot, two screws only")
    insert(f"insert_front_{t}", P.on_plate(s * P.FP_SCREW[0], P.FP_SCREW[1], P.FP_T), P.IN_PLATE, "tub")
    x, y = P.DECK_SCREW
    seat = washer(f"washer_deck_{t}", "deck", (s * x, y, P.DECK_Z), DOWN)
    screw(f"bolt_deck_{t}", seat, DOWN, [f"washer_deck_{t}", "deck"], f"insert_deck_{t}", 5, P.DECK_T + P.WASHER_T, washer=True,
          reason="pan head on a washer stands proud as on the real robot, two screws only")
    insert(f"insert_deck_{t}", (s * x, y, P.DECK_Z0), DOWN, "tub")
    (y0, z0), (y1, z1) = P.GUARD_SCREWS
    face, inward = s * (P.BODY_X + P.GUARD_T), (-s, 0, 0)
    screw(f"bolt_guard_{t}0", (face, y0, z0), inward, [f"guard_{t}"], f"insert_guard_{t}", 5, P.GUARD_T, reason="round head stands proud as on the real robot")
    insert(f"insert_guard_{t}", (s * P.BODY_X, y0, z0), inward, "tub")
    screw(f"bolt_guard_{t}1", (face, y1, z1), inward, [f"guard_{t}"], "tub", 8, P.GUARD_T,
          pilot="thread-forming screw, over three diameters deep; no room for an insert beside the wheel")
for i, (end, k) in enumerate((("rear", -1), ("front", 1))):
    screw(f"bolt_servo_{end}", (P.EAR_FACE, P.SERVO_Y + k * P.EAR_PITCH, P.SERVO_Z), (1, 0, 0), ["servo"], "tub", 8, P.EAR_T,
          pilot="thread-forming servo screw, three diameters deep in the post", access_before=[*OPEN, "fin_l", "fin_r", "beam", "horn", "guard_l"])
    screw(f"bolt_switch_{end}", (P.SW_X, P.SW_Y + k * P.SW_HOLE, P.SW_SEAT + P.SW_FLANGE_T), DOWN, ["switch"], f"insert_switch_{end}", 4, P.SW_FLANGE_T, access_before=["front_plate", *OPEN])
    insert(f"insert_switch_{end}", (P.SW_X, P.SW_Y + k * P.SW_HOLE, P.SW_SEAT), DOWN, "tub")
for i, x in enumerate(P.FOOT_SCREWS):
    screw(f"bolt_idler_{i}", (x, P.FOOT_SCREW_Y, P.FOOT_Z1), DOWN, ["idler"], f"insert_idler_{i}", 8, P.FOOT_Z1 - P.REAR_Z)
    insert(f"insert_idler_{i}", (x, P.FOOT_SCREW_Y, P.REAR_Z), DOWN, "tub")
screw("bolt_pivot", (P.FIN_X1, *P.PIVOT), (-1, 0, 0), ["fin_r"], "insert_pivot", 5, P.FIN_X1 - P.FIN_X0, access_before=OPEN, reason="one screw is the pivot: the fin turns on its shank")
insert("insert_pivot", (P.FIN_X0, *P.PIVOT), (-1, 0, 0), "idler")
for s, t in SIDES:
    at = (s * P.FIN_X1, *G.up(P.FIN_BEAM))
    screw(f"bolt_beam_{t}", at, (-s, 0, 0), [f"fin_{t}"], f"insert_beam_{t}", 6, P.FIN_T, reason="one screw per end as on the real robot: the beam only ties the fins together, turning on its screws would do no harm")
    insert(f"insert_beam_{t}", (s * P.FIN_X0, at[1], at[2]), (-s, 0, 0), "beam", **SWING)
for i, q in enumerate(P.FIN_HOLES):
    y, z = G.up(q)
    screw(f"bolt_horn_{i}", (-P.FIN_X0, y, z), (-1, 0, 0), ["fin_l", "horn"], f"nut_horn_{i}", 6, P.FIN_T + P.HORN_T, nut=True,
          access_before=["servo", "deck", "beam", "fin_r", "idler"], reason="horn and fin are bolted together on the bench; nuts outside as in aws69")
    bought(f"nut_horn_{i}", "nut", "nut_m2", [-P.HORN_X1 - P.NUT_T / 2, y, z], [0, 90, 0], **SWING)

# ----------------------------------------------------------------------------------------------- connections
connect("horn", "servo", "shaft", "horn hub on the servo's splined output with its centre screw; the spline carries the lift torque", mechanical_key=True)
overlap("horn", "servo", 0.1, "horn pressed on the servo's output spline [expires 2028-12-31]")
connect("fin_r", "idler", "shaft", "the fin turns on the pivot screw, in line with the servo output", clearance_mm=0.2)
connect("deck", "front_plate", "interlock", "front edge of the top plate is trapped under the screwed front plate", mechanical_key=True)
connect("battery", "tub", "interlock", "corner fences on all four sides with 0.3 mm clearance")
connect("battery", "deck", "interlock", "soft TPU block under the screwed top plate presses on the pack")
connect("pad", "battery", "tape", "soft TPU block taped on top of the pack; the top plate presses on it, nothing pulls it off")
connect("pad", "deck", "interlock", "squeezed under the screwed top plate")
connect("esc", "tub", "glue", "receiver / ESC board bonded to the floor with silicone inside its printed fence, so shocks go into the soft bond")


def wire(wid, a, b, kind, awg, via=(), slack=8.0, **kw):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": slack, **({"via": [r4(v) for v in via]} if via else {}), **kw})


wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22)
wire("w_sw_esc", "switch.out", "esc.bat", "power", 22)
wire("w_esc_mr", "esc.m2", "motor_r.terminals", "motor", 26)
wire("w_esc_ml", "esc.m1", "motor_l.terminals", "motor", 26)
wire("w_esc_servo", "esc.wpn", "servo.signal", "signal", 26, external=True,
     exposed_reason="copy of the real robot: aws69 shows the orange servo lead lying open in the window of the top plate, in front of the servo")

VIEWS = {"infernal.aws71": "front_right_iso"}      # aws69 is left out, REFERENCE.json says why
spec = {
    "name": "Infernal", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Infernal", "source": "AWS wiki photos aws69 and aws71"},
    "proven_design": {"robot": "Infernal", "source": "AWS 69 and AWS 71 competitor photos (reference/)"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "reference": [{"image": f"reference/{p}.webp", "mask": f"reference/{p}_mask.png", "view": v, "approximate": True} for p, v in VIEWS.items()],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
    "service_pose": [{"parts": ["fin_r", "fin_l", "beam", "horn", "insert_beam_r", "insert_beam_l", "nut_horn_0", "nut_horn_1", "bolt_beam_r", "bolt_beam_l", "bolt_horn_0", "bolt_horn_1"],
                      "axis_at": r4([0.0, *P.PIVOT]), "axis_dir": [1, 0, 0], "deg": P.SERVICE_LIFT, "reason": "the servo swings the lifter upright, inside its joint range, so that the top plate lifts off past it"}],
    "teardown": [{"parts": [f"motor_{t}", f"wheel_{t}"], "dir": [0, 0, 1], "reason": "wheel is pressed on the shaft on the bench, then the pair drops into the open cradle"} for t in "rl"]
    + [{"parts": ["servo", "fin_r", "fin_l", "beam", "horn", "idler"], "dir": [0, 0, 1], "reason": "lifter, horn and idler bracket go on the servo on the bench, then the whole unit drops in"}],
    "notes": "Generated by robots/infernal/make_spec.py from src/infernal/params.py.",
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections")
