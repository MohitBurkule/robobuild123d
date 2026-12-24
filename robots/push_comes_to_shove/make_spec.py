"""Regenerates spec.json from src/pcts/params.py. Run from the repo root: python3 robots/push_comes_to_shove/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from pcts import params as P  # noqa: E402
from pcts.parts import side_holes  # noqa: E402

O = [0.0, 0.0, 0.0]
UP = [0, 0, 1]
CLEAR, ALU, WHITE, BLACK, BLUE = "#c9d6dc", "#b4b7ba", "#eef0f0", "#17181a", "#2c3c74"
parts, fasteners, connections, wires, overlaps = [], [], [], [], []


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, material, process, model=None, at=O, **kw):
    parts.append({"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], "material": material, "process": process, **kw,
                  "shape": {"type": "model", "file": "src/build_pcts.py", "params": {"part": model or pid}}})


def cots(pid, kind, cid, at, rot=O, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw})


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def bolt(sid, length, at, d, through, grip, later=()):
    """M2 button screw through a stack, with its nut tightened on the far face."""
    on, d = through[-1], [float(c) for c in d]
    centre = [a + c * (grip + P.M2_NUT_H / 2) for a, c in zip(at, d)]
    nut = sid.replace("scr", "nut")
    cots(nut, "nut", "nut_m2", centre, [0, 90, 0] if abs(d[0]) > 0.5 else O)
    join(nut, on, "screw", "standard M2 nut tightened down on this face by its own screw, thread locker on the thread")
    fasteners.append({"id": sid, "designation": f"M2x{length}", "material": "steel", "at": r3(at), "dir": d, "through": through,
                      "threads_into": nut, "tool": "hex1.3", "removable": True, "head": "button",
                      "hole": {"d": 2.0, "clearance_d": P.M2_CLEAR, "into": "through", "side": "head", "length": float(length), "head": "button",
                               "head_std": "ISO 7380-1", "head_dk": 3.8, "head_k": 1.1, "grip": round(grip, 3), "nut_fit": "surface"}})
    if later:
        fasteners[-1]["access_before"] = list(later)


SIDES = (("r", 1), ("l", -1))
# ------------------------------------------------------------------------------------------------ box
made("floor", "structure", "pc", "sheet_bent", color=CLEAR, label="clear polycarbonate floor, a cross with a folded tab at each wing")
made("top", "armor", "pc", "sheet_bent", color=CLEAR, serviceable=True, label="clear polycarbonate top, same cross, tabs folded down")
made("wedge", "wedge", "aluminium", "sheet_bent", color=ALU, label="1 mm aluminium front plate with two folded ears")
made("rear", "armor", "aluminium", "sheet_bent", color=ALU, label="the same aluminium plate turned over: the wedge when inverted")
CLAMPS = {"front": ("wedge", P.WEDGE_T), "rear": ("rear", P.WEDGE_T), "top": ("top", P.TOP_T), "floor": ("floor", P.FLOOR_T)}
for s, sx in SIDES:
    made(f"side_{s}", "structure", "pc", "laser", color=CLEAR, label="1.5 mm clear polycarbonate side plate")
    for name, (y, z) in side_holes().items():
        part, t = CLAMPS[name.rstrip("01")]
        bolt(f"scr_{name}_{s}", 5, [sx * P.HALF_W, y, z], [-sx, 0, 0], [f"side_{s}", part], P.SIDE_T + P.FIT + t)

# ------------------------------------------------------------------------------------------------ drive
for e, y in P.WHEEL_Y.items():
    for s, sx in SIDES:
        k = e + s
        m, b, h, w = f"motor_{k}", f"block_{k}", f"hub_{k}", f"wheel_{k}"
        cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, y, P.AXLE_Z], [0, 0, 0 if sx > 0 else 180], rotates_with="fixed")
        made(b, "structure", "nylon", "fdm", solid_fraction=1.0, print_orientation="-z", color=WHITE, label="white printed motor block")
        join(m, b, "screw", "two M1.6 screws through the block's cheek into the taps of the gearbox face, the usual face mount of a micro metal gearmotor")
        for i, v in enumerate((1, -1)):
            fasteners.append({"id": f"scr_face_{k}{i}", "designation": "M1.6x4", "material": "steel",
                              "at": r3([sx * P.BLOCK_X1, y + v * P.FACE_SCREW, P.AXLE_Z]), "dir": [-float(sx), 0.0, 0.0], "through": [b], "threads_into": m,
                              "tool": "hex0.9", "removable": True, "head": "countersunk", "access_before": [h, w, f"side_{s}"],
                              "hole": {"d": 1.6, "length": 4.0, "head": "csk", "head_std": "ISO 14581", "head_dk": 3.0, "head_k": 0.96,
                                       "clearance_d": P.FACE_CLEAR, "into": "tapped", "side": "both", "csk_angle": 90.0, "csk_d": P.FACE_CSK_D,
                                       "csk_depth": P.FACE_CSK_DEPTH, "sink": 0.0, "grip": P.CHEEK_T, "tap_d": 1.25, "thread_depth": 2.9},
                              "reason": "face mount: the screws clamp the gearbox face to the cheek"})
        for i, v in enumerate((1, -1)):
            bolt(f"scr_block_{k}{i}", 6, [sx * P.EAR_X, y + v * P.EAR_OFF, P.Z0], UP, ["floor", b], P.FLOOR_T + P.EAR_T)
        at = [sx * P.WHEEL_X, y, P.AXLE_Z]
        made(h, "pulley", "petg", "fdm", f"hub_{s}", at=at, solid_fraction=1.0, print_orientation="-x" if sx > 0 else "+x", color=BLACK, rotates_with=h,
             joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(at), "min": 0, "max": 360, "default": 0}, label="printed six-spoke hub, D bore")
        made(w, "wheel", "rubber", "molded", "tyre", color="#232323", tyre_of=h, parent=h, rotates_with=h, label="ribbed rubber tyre")
        join(h, m, "press_fit", "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
        join(w, h, "press_fit", "tyre stretched over the hub rim and bonded with contact glue", interference_mm=0.2, mechanical_key=True)
        overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                         "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"})

# ------------------------------------------------------------------------------------------------ electronics
made("cradle", "structure", "petg", "fdm", solid_fraction=1.0, print_orientation="-z", color=BLUE, label="printed cover holding battery and receiver on the floor, with the pad under the switch")
bolt("scr_cradle", 6, [P.CR_EAR_X, P.BAY_Y, P.Z0], UP, ["floor", "cradle"], P.FLOOR_T + P.FOOT_GAP + P.CR_EAR_T)
cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAY_Y, P.FLOOR_Z + P.BAT[2] / 2], retained="pocket",
     retained_reason="cradle walls on four sides and its deck above, floor plate below")
cots("rx_esc", "esc", P.RX_ID, [P.RX_X, P.BAY_Y, P.FLOOR_Z + P.RX[2] / 2], [0, 0, 90], retained="pocket",
     retained_reason="cradle walls on four sides and its deck above, floor plate below")
for a in ("battery", "rx_esc"):
    join(a, "cradle", "interlock", "pocket walls locate it in X and Y, the deck 0.15 mm above stops it lifting", mechanical_key=True)
    join(a, "floor", "interlock", "lies flat on the floor plate, which carries its weight and every landing load", mechanical_key=True)
cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, -90], tool_free=True, marked=True, label="POWER ON/OFF",
     off_dir=[0, -1, 0], retained="screws")
for i, v in enumerate((1, -1)):
    bolt(f"scr_sw_{i}", 5, [P.SW_X, P.SW_Y + v * P.SW_HOLE, P.Z0], UP, ["floor", "cradle", "switch"], P.FLOOR_T + P.SW_PAD + P.SW_FLANGE_T)


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})


wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22)
wire("w_sw_rx", "switch.out", "rx_esc.bat", "power", 22)
for s, port in (("r", "m1"), ("l", "m2")):
    for e in P.WHEEL_Y:
        wire(f"w_{e}{s}", f"rx_esc.{port}", f"motor_{e}{s}.terminals", "motor", 26)

spec = {
    "name": "Push Comes to Shove", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Push Comes to Shove", "source": "AWS fan wiki photos Push Mk 1 and Push Mk 2"},
    "proven_design": {"robot": "Push Comes to Shove", "source": "https://aws.fandom.com/wiki/Push_Comes_to_Shove"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "can_run_inverted": True,
    "reference": [{"image": f"reference/push_mk_{n}.webp", "mask": f"reference/push_mk_{n}_mask.png", "view": "iso", "approximate": True} for n in (1, 2)],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
