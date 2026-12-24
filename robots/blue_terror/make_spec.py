"""Writes spec.json from src/blue_terror/params.py. Run from the repo root: python3 robots/blue_terror/make_spec.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from blue_terror import params as P  # noqa: E402
from blue_terror.parts import clamp_inserts, lid_screws, scoop_screws, slope  # noqa: E402

PETG = {"material": "petg", "process": "fdm"}
O, DOWN = [0.0, 0.0, 0.0], [0.0, 0.0, -1.0]
SIDES = (("r", 1), ("l", -1))
PHOTO = "blue-terror.aws72"
PAN = "low round heads stand proud of the surface, as on the real robot: nothing can hook them"
parts, fasteners, connections, wires, overlaps = [], [], [], [], []


def r4(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    parts.append({"id": pid, "kind": kind, "at": r4(at), "rot": O, **kw,
                  "shape": {"type": "model", "file": "src/build_blue_terror.py", "params": {"part": model or pid}}})


def cots(pid, kind, cid, at, rot=O, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r4(at), "rot": r4(rot), **kw})


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def screw(sid, d, length, at, direction, through, into, grip, clear, tool="hex1.3", **kw):
    dk, k = {2: (P.M2_HEAD, P.M2_K), 3: (5.7, 1.65)}[d]
    fasteners.append({"id": sid, "designation": f"M{d}x{length}", "material": "steel", "at": r4(at), "dir": r4(direction), "through": through,
                      "threads_into": into, "tool": tool, "removable": True, "head": "button",
                      "hole": {"d": float(d), "clearance_d": clear, "into": "through", "side": "head", "length": float(length), "head": "button",
                               "head_std": "ISO 7380-1", "head_dk": dk, "head_k": k, "grip": round(grip, 3)}, **kw})


def insert(pid, host, at, rot=O):
    cots(pid, "insert", P.INSERT_ID, at, rot, retained="press_fit")
    join(pid, host, "press_fit", "M2 brass heat-set insert melted into a 2.9 mm bore; the knurl holds it against pull-out", interference_mm=0.15)
    overlaps.append({"a": pid, "b": host, "max_depth_mm": 0.2, "reason": "3.2 mm insert melted into its 2.9 mm bore"})


# ------------------------------------------------------------------------------------------------ body
made("tub", "structure", **PETG, print_orientation="+z", color=P.BLUE, label="blue printed box with scoop lugs and rear motor bay, one piece")
made("lid", "plate", material="pc", process="laser", color=P.CLEAR, serviceable=True, label="clear polycarbonate lid, 5 screws")
for name, (x, y) in lid_screws().items():
    insert(f"ins_lid_{name}", "tub", [x, y, P.RIM_Z - P.INSERT_L / 2])
    screw(f"scr_lid_{name}", 2, 5, [x, y, P.LID_TOP], DOWN, ["lid"], f"ins_lid_{name}", P.LID_T, P.M2_CLEAR, reason=PAN)
made("scoop", "wedge", material="pc", process="sheet_bent", color=P.CLEAR, serviceable=True, label="clear polycarbonate scoop, one sheet with a folded flap each side")
tilt = math.degrees(math.atan2(P.S_OUT[0], P.S_OUT[1]))
for s, sx in SIDES:
    for i, d in enumerate(scoop_screws()):
        y, z = slope(d)
        iy, iz = slope(d, -P.SCOOP_T - P.EPS - P.INSERT_L / 2)
        insert(f"ins_scoop_{s}{i}", "tub", [sx * P.SCREW_X, iy, iz], [-tilt, 0, 0])
        screw(f"scr_scoop_{s}{i}", 2, 5, [sx * P.SCREW_X, y, z], [0, -P.S_OUT[0], -P.S_OUT[1]], ["scoop"], f"ins_scoop_{s}{i}", P.SCOOP_T + P.EPS,
              P.M2_CLEAR, reason=PAN)

# ------------------------------------------------------------------------------------------------ drive
made("clamp", "structure", **PETG, print_orientation="+y", color=P.BLUE, label="bridge that holds the two middle motors down, 2 screws")
made("cap", "structure", **PETG, print_orientation="-z", color=P.BLUE, serviceable=True, label="roof of the rear motor bay with its two ears, 2 screws")
for i, (x, y, z) in enumerate(clamp_inserts()):
    part, grip = ("clamp", P.CLAMP_T) if i < 2 else ("cap", P.CAP_TOP - P.CAP_Z)
    insert(f"ins_{part}_{i % 2}", "tub", [x, y, z - P.INSERT_L / 2])
    screw(f"scr_{part}_{i % 2}", 2, 6 if i < 2 else 10, [x, y, z + grip], DOWN, [part], f"ins_{part}_{i % 2}", grip, P.M2_CLEAR, **({"access_before": ["lid"]} if i < 2 else {"reason": PAN}))
for s, sx in SIDES:
    turn = {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "min": 0, "max": 360, "default": 0}
    for k, y in P.AXLES.items():
        h, w, m, at = f"hub_{k}{s}", f"wheel_{k}{s}", f"motor_{k}{s}", [0.0, y, P.AXLE_Z]
        free = k == "f"
        made(h, "pulley", f"hub_{'free' if free else 'drive'}_{s}", at, **PETG, print_orientation="-x" if sx > 0 else "+x", color=P.BLACK, rotates_with=h,
             joint={**turn, "pivot": r4(at)}, label="black printed hub" + (", turns on an M3 screw" if free else ", pressed on the motor shaft"))
        made(w, "wheel", f"tyre_{s}", O, material="rubber", process="molded", color=P.RUBBER, tyre_of=h, parent=h, rotates_with=h, label="ribbed rubber tyre",
             **({"driven": False, "driven_reason": "free front wheel: the pack fills the space between the front wheels in the photo, so no motor fits there"} if free else {}))
        join(w, h, "press_fit", "ribbed rubber ring stretched over the hub drum and glued", interference_mm=0.2, mechanical_key=True)
        if free:
            screw(f"axle_{s}", 3, int(P.AXLE_L), [sx * P.SEAT_X, y, P.AXLE_Z], [-sx, 0, 0], [h], "tub", P.SEAT_X - P.BOX_HW, P.AXLE_D + P.AXLE_BORE, tool="hex2",
                  reason="axle screw cut into the thick block of the side wall along the layers: it carries the wheel sideways and stays in for good")
            join(h, "tub", "shaft", "free front wheel turns on the smooth M3 screw fixed in the side wall; the head keeps it on", clearance_mm=0.15)
            continue
        holder = "clamp" if k == "m" else "cap"
        cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, y, P.AXLE_Z], [90 * sx, 0, 0 if sx > 0 else 180], retained="clamp", rotates_with="fixed",
             exposed=True, exposed_reason="only the output shaft and the hub on it stand outside the box, as on the real robot",
             retained_reason="gearbox drops into a close cradle; the screwed part above holds it down")
        join(m, "tub", "interlock", "gearbox sits in a close cradle of the box, which takes drive torque and side loads", mechanical_key=True)
        join(m, holder, "interlock", "the screwed part above lies 0.1 mm over the gearbox and can and keeps the motor in its cradle", mechanical_key=True)
        join(h, m, "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
        overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                         "reason": "D bore pressed on the D shaft: the turning flat passes the round side of the shaft in the sweep"})

# ------------------------------------------------------------------------------------------------ inside
cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], [0, 0, 180], retained="pocket",
     retained_reason="stops on four sides, foam block under the screwed lid presses on it")
made("pad", "other", material="tpu", process="fdm", print_orientation="+z", solid_fraction=0.4, color=P.FOAM, retained="adhesive",
     label="soft TPU block between pack and lid")
join("pad", "lid", "glue", "self-adhesive soft TPU block on the underside of the lid, only pressed, never pulled")
join("battery", "tub", "interlock", "shelf below and stops on all four sides hold the pack", mechanical_key=True)
join("battery", "lid", "interlock", "soft block between pack and screwed lid keeps the pack on its shelf")
cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], retained="adhesive")
join("rx_esc", "tub", "glue", "receiver / ESC board bonded to the floor with silicone inside its printed fence, so shocks go into the soft bond")
cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 0], tool_free=True, marked=True, label="POWER ON/OFF", off_dir=[-1, 0, 0], retained="screws")
for i, v in enumerate((1, -1)):
    x = P.SW_X + v * P.SW_HOLE
    insert(f"ins_switch_{i}", "tub", [x, P.SW_Y, P.SW_SEAT - P.INSERT_L / 2])
    screw(f"scr_switch_{i}", 2, 4, [x, P.SW_Y, P.SW_SEAT + P.SW_FLANGE_T], DOWN, ["switch"], f"ins_switch_{i}", P.SW_FLANGE_T, P.M2_CLEAR, access_before=["lid"],
          reason="the screws pull the switch flange flat onto its seat; nothing else touches the case")
made("label", "other", material="tape", process="laser", color=P.TAPE, retained="adhesive", label="black tape with the robot's name")
join("label", "lid", "tape", "strip of black tape stuck on the clear lid, it carries no load at all")

made("ink", "other", material="tape", process="laser", color=P.INK, retained="adhesive", label="BLUE TERROR in blue marker",
     solids=sum(map(len, P.WORDS)), solids_reason="ten separate hand-written letters, ink on the tape")
join("ink", "label", "tape", "marker ink on the tape, drawn as a very thin layer; it carries no load")


def wire(wid, a, b, kind, awg, via=(), slack=8.0):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": slack, **({"via": [r4(v) for v in via]} if via else {})})


wire("w_bat_sw", "battery.jst_rcy", "switch.in", "power", 22)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22)
for s, port in (("r", "m1"), ("l", "m2")):
    for k in "mr":
        wire(f"w_{k}{s}", f"rx_esc.{port}", f"motor_{k}{s}.terminals", "motor", 26)

spec = {
    "name": "Blue Terror", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Blue Terror", "source": "AWS fan wiki photo aws72"},
    "proven_design": {"robot": "Blue Terror", "source": "https://aws.fandom.com/wiki/Blue-Terror"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "reference": [{"image": f"reference/{PHOTO}.webp", "mask": f"reference/{PHOTO}_mask.png", "view": "iso", "approximate": True}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
