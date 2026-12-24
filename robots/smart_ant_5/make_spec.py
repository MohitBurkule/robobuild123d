"""Writes spec.json from src/smart_ant/params.py. Run: python3 robots/smart_ant_5/make_spec.py [door angle out.json]"""
import hashlib
import json
import sys
from math import asin, atan2, degrees
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from build123d import Axis, Vector  # noqa: E402
from smart_ant import params as P  # noqa: E402
from smart_ant.parts import PARTS  # noqa: E402

REV = hashlib.sha256(b"".join(p.read_bytes() for p in sorted((HERE / "src").rglob("*.py")))).hexdigest()[:10]
ORANGE, WHITE, BLUE, STEEL, ALU, CLEAR, BRASS, SHEET = "#f2701a", "#eceae4", "#1f5fb0", "#b9bec4", "#b4b6b0", "#cfe3ea", "#c9a545", "#30343a"
PRINT = {"material": "abs", "process": "fdm"}
SIDES = (("r", 1), ("l", -1))
TILT = [round(-P.TILT, 5), 0, 0]
parts, screws, links, overlaps, wires = [], [], [], [], []


def r4(v):
    return [round(float(a), 4) for a in v]


def tilted(x, y):
    """`rot` of a bought part whose local x and y axes point along these slope-frame directions."""
    x, y = (Vector(*v).rotate(Axis.X, -P.TILT) for v in (x, y))
    z = x.cross(y)
    return r4([degrees(a) for a in (atan2(y.Z, z.Z), asin(-x.Z), atan2(x.Y, x.X))])          # robot.xform turns X, then Y, then Z


def made(pid, kind, color, label, orient="+z", at=(0, 0, 0), rot=(0, 0, 0), **kw):
    p = {"id": pid, "kind": kind, **PRINT, "color": color, "label": label,
         "shape": {"type": "model", "file": "src/build_smart_ant.py", "params": {"part": pid, "rev": REV}},
         "at": r4(at), "rot": r4(rot), **kw}
    if p["process"] == "fdm":
        p["print_orientation"] = orient
    parts.append(p)


def bought(pid, kind, cat, at, rot=(0, 0, 0), **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cat, "at": r4(at), "rot": r4(rot), **kw})


def join(a, b, method, reason, **kw):
    links.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def overlap(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": reason})


def flush_screw(sid, length, at, d, through, host, grip, ins_at, ins_rot=(0, 0, 0), **on):
    """Countersunk M2 into a heat-set insert in `host`."""
    bought(f"ins_{sid}", "insert", "heatset_m2", ins_at, ins_rot, retained="press_fit", **on)
    join(f"ins_{sid}", host, "press_fit", "M2 brass heat-set insert melted into its printed bore; the knurl carries the pull-out", interference_mm=0.15)
    overlap(f"ins_{sid}", host, 0.2, "knurled insert melted into a smaller bore")
    screws.append({"id": f"s_{sid}", "designation": f"M2x{length}", "at": r4(at), "dir": r4(d), "through": through, "threads_into": f"ins_{sid}",
                   "head": "countersunk", "tool": "hex1.3", "removable": True, "material": "steel",
                   "hole": {"d": 2.0, "clearance_d": 2 * P.SCREW["clear"], "into": "insert", "side": "head", "length": float(length), "head": "csk",
                            "head_std": "ISO 10642", "head_dk": 2 * P.SCREW["csk_r"], "head_k": P.SCREW["csk_h"], "grip": round(grip, 3),
                            "insert_d": 2 * P.INSERT_R, "insert_len": P.INSERT_L}})


def hinge(pivot, lo, hi):
    return {"kind": "revolute", "axis": [1, 0, 0], "pivot": r4([0, *pivot]), "min": round(lo, 3), "max": round(hi, 3), "default": 0}


DOWN = -(Vector(*P.slope(0, 1)) - Vector(*P.slope(0, 0)))                 # square into the slope

# rest.weapon_drag turns a weapon a whole turn about its own Z. The door stops at 0 degrees, its lowest place, so give it the world's Z
# like every lifter whose frame is not tilted.
UP = r4(Vector(0, 0, 1).rotate(Axis.X, P.TILT))
# ---- printed body and door
made("body", "structure", ORANGE, "orange body: leaning sides with the raised name, shoulders, wheel cut-outs, shelf and tray inside", orient="-z")
made("door", "weapon", ORANGE, "orange grille door with fins, the lifter; hinged on the 2 mm pin at the rear", at=P.slope(0), rot=TILT,
     weapon={"kind": "lifter", "motor": "servo", "spin_axis": UP}, actuated_by="servo", rotates_with="door", joint=hinge(P.HINGE, 0, P.DOOR_MAX))
ON_DOOR = {"parent": "door", "rotates_with": "door"}
made("strip", "plate", ALU, "aluminium strip across the front", material="aluminium", process="laser", secondary_ops=["countersink"], **ON_DOOR)
made("sheet", "wedge", CLEAR, "clear polycarbonate sheet under the strip, its bent front half lies on the floor", material="polycarbonate",
     process="sheet_bent", secondary_ops=["countersink"], alpha=0.5, **ON_DOOR)
made("hinge_pin", "pin", STEEL, "2 mm steel hinge pin", material="steel", process="cots", stock="2 mm steel rod")
join("hinge_pin", "body", "press_fit", "2 mm rod pressed through the body's three knuckles", interference_mm=0.06, mechanical_key=True)
join("door", "hinge_pin", "shaft", "the door's two knuckles turn on the pin between the body's three", clearance_mm=0.12)
join("sheet", "strip", "screw", "the four lip screws clamp the strip over the clear sheet")
for i, x in enumerate((-P.LIP_SCREW_X[1], -P.LIP_SCREW_X[0], *P.LIP_SCREW_X)):
    n = Vector(0, 0, 1).rotate(Axis.X, -P.LIP_TILT)
    s = Vector(0, 1, 0).rotate(Axis.X, -P.LIP_TILT)
    head = Vector(x, *P.LIP_REAR) + s * P.LIP_SCREW_S
    seat = head - n * (P.STRIP_T + P.SHEET_T + P.INSERT_L / 2 + 0.02)
    t, m = P.unslope(seat.Y, seat.Z)
    flush_screw(f"lip{i}", 6, head, -n, ["strip", "sheet"], "door", P.STRIP_T + P.SHEET_T, (x, t, m), (P.TILT - P.LIP_TILT, 0, 0), **ON_DOOR)

# ---- servo, horn, link
bought("servo", "servo", P.SERVO, P.slope(P.SERVO_CT, P.SERVO_N, P.SERVO_CX), tilted((0, -1, 0), (0, 0, 1)), retained="clamp", exposed=True,
       retained_reason="both ears stand in slotted posts, a screwed strap closes them from above",
       exposed_reason="all three photos show the servo through the open grille; the replica keeps it")
join("servo", "body", "interlock", "both mounting ears drop into slotted printed posts that take the lifting reaction", mechanical_key=True)
join("servo", "servo_strap", "interlock", "the screwed strap lies on the case and both ears, so the servo cannot lift out", mechanical_key=True)
made("servo_strap", "plate", SHEET, "FR4 strap over the servo", material="fr4", process="laser", secondary_ops=["countersink"],
     at=P.slope(P.SERVO_CT, P.SERVO_TOP, sum(P.EAR_X) / 2), rot=TILT)
made("battery_strap", "plate", SHEET, "FR4 strap over the battery", material="fr4", process="laser", secondary_ops=["countersink"],
     at=P.slope(P.BATTERY_CT, P.BATTERY_TOP, P.BATTERY_CX), rot=TILT)
for strap, x, ct, screw, n in (("servo_strap", sum(P.EAR_X) / 2, P.SERVO_CT, P.SERVO_SCREW, P.SERVO_TOP),
                               ("battery_strap", P.BATTERY_CX, P.BATTERY_CT, P.BATTERY_SCREW, P.BATTERY_TOP)):
    for k, s in (("rear", -1), ("front", 1)):
        t = ct + s * screw
        flush_screw(f"{strap[:-6]}_{k}", 5, P.slope(t, n + P.STRAP_T, x), DOWN, [strap], "body", P.STRAP_T,
                    P.slope(t, n - P.SNUG - P.INSERT_L / 2, x), TILT)
        screws[-1]["access_before"] = ["door"]
made("horn", "other", WHITE, "white servo horn", orient="+x", rotates_with="horn", joint=hinge(P.SERVO_YZ, 0, P.HORN_TRAVEL))
made("link", "other", WHITE, "white link from the horn to the door", orient="+x")
made("horn_pin", "other", STEEL, "M2x6 button screw, the link turns on it", material="steel", process="cots", parent="horn", rotates_with="horn")
made("door_pin", "other", STEEL, "M2x10 button screw through the door's two lugs, the link turns on it", material="steel", process="cots", **ON_DOOR)
join("servo", "horn", "shaft", "horn hub on the servo's splined output, held by the servo's centre screw", mechanical_key=True)
join("horn_pin", "horn", "press_fit", "M2 screw threaded into the 1.6 mm bore of the horn", interference_mm=0.2)
join("door_pin", "door", "press_fit", "M2 screw threaded 5 mm deep into the 1.6 mm bore of the door's left lug", interference_mm=0.2)
join("link", "horn_pin", "shaft", "the link turns on the plain part of the screw, its head keeps the link on")
join("link", "door_pin", "shaft", "the link eye turns on the screw between the door's two lugs")
overlap("servo", "horn", 0.2, "splined output pressed into the horn")
overlap("hinge_pin", "body", 0.1, "2 mm rod pressed into a smaller bore")
overlap("horn_pin", "horn", 0.3, "thread cut into a smaller bore")
overlap("door_pin", "door", 0.3, "thread cut into a smaller bore")
LOOP = "horn, link and door are one closed loop: sweeping one of them alone breaks it; tests/test_linkage.py moves all three together " \
       "and measures the clearances"
for a, b in (("horn", "link"), ("horn_pin", "link"), ("door", "link"), ("door_pin", "link"), ("horn", "door"), ("horn_pin", "door"),
             ("horn", "door_pin")):
    overlap(a, b, 8, LOOP)

# ---- battery and electronics
bought("battery", "battery", P.BATTERY, P.slope(P.BATTERY_CT, P.BATTERY_N, P.BATTERY_CX), tilted((0, 1, 0), (-1, 0, 0)), retained="clamp", exposed=True,
       retained_reason="sits in a printed frame on the tray under a screwed strap", exposed_reason="the photos show the battery through the open grille")
join("battery", "body", "interlock", "printed frame on all four sides of the pack", mechanical_key=True)
join("battery", "battery_strap", "interlock", "the screwed strap lies on the pack, so it cannot lift out", mechanical_key=True)
bought("esc", "esc", P.ESC, P.ESC_AT, retained="pocket")
join("esc", "base", "interlock", "the board lies between printed rails on the base, the body's tray is right above it", mechanical_key=True)
sx, sy = P.SWITCH_XY
bought("switch", "switch", P.SWITCH, (sx, sy, P.SWITCH_SEAT + 2.25), (180, 0, 0), tool_free=True, marked=True, label="POWER ON/OFF", off_dir=[-1, 0, 0], retained="screws")
for k, s in (("a", 1), ("b", -1)):
    x = sx + s * P.SWITCH_EAR
    bought(f"ins_sw_{k}", "insert", "heatset_m2", (x, sy, P.SWITCH_SEAT - 0.05 - P.INSERT_L / 2), retained="press_fit")
    join(f"ins_sw_{k}", "base", "press_fit", "M2 brass heat-set insert melted into its printed bore", interference_mm=0.15)
    overlap(f"ins_sw_{k}", "base", 0.2, "knurled insert melted into a smaller bore")
    screws.append({"id": f"s_sw_{k}", "designation": "M2x4", "at": r4((x, sy, P.SWITCH_SEAT + 0.5)), "dir": [0, 0, -1], "through": ["switch"],
                   "threads_into": f"ins_sw_{k}", "head": "button", "tool": "hex1.3", "removable": True, "material": "steel", "access_before": ["body", "battery"],
                   "hole": {"d": 2.0, "clearance_d": 2.2, "into": "insert", "side": "head", "length": 4.0, "head": "button", "grip": 0.5,
                            "insert_d": 2 * P.INSERT_R, "insert_len": P.INSERT_L}})

# ---- base
made("base", "structure", ORANGE, "orange base panel: holds the motors down, carries receiver and switch", serviceable=True)
made("brass", "plate", BRASS, "0.5 mm brass floor plate, ballast over the lip", material="brass", process="laser")
for i, (x, y) in enumerate((P.REAR_POST, *P.FRONT_POSTS)):
    for k, s in SIDES:
        t = P.BRASS_T if i else 0.0
        flush_screw(f"base_{k}{i}", 6, (s * x, y, P.BASE_Z), (0, 0, 1), ["base", "brass"] if i else ["base"], "body", P.PAD_T + t,
                    (s * x, y, P.PAD_TOP + t + 0.05 + P.INSERT_L / 2))

# ---- drive
for k, s in SIDES:
    m, h, w = f"motor_{k}", f"hub_{k}", f"tyre_{k}"
    axle = (0, 0, P.AXLE_Z)
    bought(m, "motor", P.MOTOR, (s * P.MOTOR_CX, 0, P.AXLE_Z), (0, 0, 0 if s > 0 else 180), retained="clamp",
           retained_reason="between two ribs, the wall and an end stop; ribs of the screwed base press on it from below")
    made(h, "pulley", BLUE, "blue five-spoke hub", orient="+x" if s > 0 else "-x", at=axle, rotates_with=h,
         joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": r4(axle), "min": 0, "max": 360, "default": 0})
    made(w, "wheel", WHITE, "white ribbed tyre", at=(0, 0, 0), material="rubber", process="molded", tyre_of=h, parent=h, rotates_with=h)
    join(m, "body", "interlock", "gearbox sits between the wheel wall, two ribs and an end stop, so the body takes the drive torque", mechanical_key=True)
    join(m, "base", "interlock", "two ribs of the screwed base sit 0.1 mm under the motor, so it cannot drop out", mechanical_key=True)
    join(h, m, "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
    join(w, h, "press_fit", "ribbed tyre stretched over the hub and glued", interference_mm=0.2, mechanical_key=True)
    overlap(h, m, 2.0, "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep")

# ---- wires
for wid, a, b, awg, kind in (("w_bat", "battery.xt30", "switch.in", 24, "power"), ("w_sw", "switch.out", "esc.bat", 24, "power"),
                             ("w_mr", "esc.m1", "motor_r.terminals", 28, "motor"), ("w_ml", "esc.m2", "motor_l.terminals", 28, "motor"),
                             ("w_servo", "esc.wpn", "servo.signal", 28, "signal")):
    via = P.VIA.get(wid)
    wires.append({"id": wid, "from": a, "to": b, "awg": awg, "kind": kind, "slack_mm": 5} | ({"via": [r4(v) for v in via]} if via else {}))

# ---- lettering
for word, text, color in (("name", P.TEXT, "#c9560f"), ("number", P.NUMBER, "#2a2622")):
    for k, s in SIDES:
        pid = f"{word}_{k}"
        shape = PARTS[pid]()
        count = {"solids": len(shape.solids()), "solids_reason": "separate cut letters of one sticker"} if word == "name" else {}
        made(pid, "other", color, f"'{text}' in cut film", material="tape", process="laser", retained="adhesive", volume_mm3=round(shape.volume, 1), **count)
        join(pid, "body", "tape", "self-adhesive film where the real robot has its raised name and painted number; decoration, carries no load")

SOURCE = "AWS fan wiki photos, AWS 58, 61 and 63"
spec = {
    "name": "Smart Ant 5", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Smart Ant 5", "source": SOURCE}, "proven_design": {"robot": "Smart Ant 5", "source": SOURCE},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "external_pin", "note": "the door rests shut under gravity and stores no energy; the switch isolates the servo"},
    "can_run_inverted": False,
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150},
               {"id": "c_size", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150}],
    "teardown": [{"parts": ["servo", "horn", "horn_pin"], "dir": r4(-DOWN),
                  "reason": "with the door off and the strap undone the servo lifts out of its slotted posts with the horn still on it"}],
    "parts": parts, "fasteners": screws, "connections": links, "allow_overlap": overlaps, "wires": wires,
    "reference": [{"image": f"reference/smart_ant_5_.aws{n}.webp", "mask": f"reference/smart_ant_5_.aws{n}_mask.png", "view": "iso", "approximate": True}
                  for n in (61, 63)],
}
(HERE / "spec.json").write_text(json.dumps(spec, indent=1) + "\n")
print(f"{len(parts)} parts, {len(screws)} screws, {len(wires)} wires, rev {REV}")
