"""Regenerates spec.json (bar as in aws71) and spec_aws74.json / spec_aws76.json (same robot, bar turned as in those
photos) from src/vampire/params.py. Run from the repo root: python3 robots/vampire/make_spec.py"""
import copy
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from vampire import params as P  # noqa: E402

O = [0.0, 0.0, 0.0]
UP, DOWN = [0, 0, 1], [0, 0, -1]
BLACK, ALU, STEEL, CARBON, CLEAR = "#17181a", "#aebfb8", "#98a39f", "#23272a", "#b7c6c3"
parts, fasteners, connections, wires, overlaps = [], [], [], [], []


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, material, process, model=None, at=O, **kw):
    parts.append({"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], "material": material, "process": process, **kw,
                  "shape": {"type": "model", "file": "src/build_vampire.py", "params": {"part": model or pid}}})


def cots(pid, kind, cid, at, rot=O, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw})


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


HEADS = {"button": ("ISO 7380-1", 1.9, 0.55), "cap": ("ISO 4762", 1.9, 1.0)}


def screw(sid, size, length, at, direction, through, into, grip, head="button", later=(), **hole):
    """`later`: parts fitted after this screw is driven."""
    d = float(size[1:])
    std, dk, k = HEADS[head]
    tool = {("button", 2): "hex1.3", ("button", 3): "hex2", ("cap", 2): "hex1.5", ("cap", 1.6): "hex1.5"}[(head, d)]
    fasteners.append({"id": sid, "designation": f"{size}x{length:g}", "material": "steel", "at": r3(at), "dir": r3(direction),
                      "through": through, "threads_into": into, "tool": tool, "removable": True,
                      "head": "button" if head == "button" else "socket",
                      "hole": {"d": d, "clearance_d": {1.6: P.FACE_CLEAR, 2: P.M2_CLEAR, 3: P.M3_CLEAR}[d], "into": "through", "side": "head",
                               "length": float(length), "head": head, "head_std": std, "head_dk": round(dk * d, 2),
                               "head_k": round(k * d, 2), "grip": round(grip, 3), **hole}})
    if later:
        fasteners[-1]["access_before"] = list(later)


def nut(pid, x, y, z0, on):
    """M2 nut lying on a surface at height z0."""
    cots(pid, "nut", "nut_m2", [x, y, z0 + P.M2_NUT_H / 2])
    join(pid, on, "screw", "standard M2 nut tightened down on this face by its own screw, thread locker on the thread")


def on_bar(u, v, deg):
    """World position of the point (u, v) on top of the bar turned to `deg`."""
    c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return r3([u * c - v * n, P.MOTOR_Y + u * n + v * c, P.BAR_Z + P.BAR_T])


SIDES = (("r", 1), ("l", -1))
# ------------------------------------------------------------------------------------------------ chassis
made("base", "structure", "cf_plate", "laser", color=CARBON, label="1 mm carbon base plate, bat-wing front edge")
made("wall", "structure", "aluminium", "sheet_bent", color=ALU, label="1 mm aluminium wall, one strip with six creases and four feet")
made("plate", "structure", "pc", "sheet_bent", color=CLEAR, serviceable=True, label="1 mm clear polycarbonate top with two folded legs")
made("cradle", "structure", "petg", "fdm", solid_fraction=1.0, print_orientation="-z", color=BLACK,
     label="printed frame under the clear top: posts and pads hold battery, receiver and ESC, curtain hides them from the front")
join("cradle", "base", "interlock", "posts stand on the carbon with 0.05 mm play and the screwed clear plate closes the top", mechanical_key=True)
join("cradle", "plate", "interlock", "the frame lies flat under the clear plate, which two M3 screws pull down on the standoffs", mechanical_key=True)
for s, sx in SIDES:
    x, y = sx * P.STANDOFF[0], P.STANDOFF[1]
    so = f"standoff_{s}"
    made(so, "other", "aluminium", "turned", secondary_ops=["drilled", "tap M3"], color=STEEL, label="M3 tapped standoff between carbon and clear plate")
    join("cradle", so, "interlock", "collar round the standoff with 0.15 mm play locates the frame in X and Y", mechanical_key=True)
    screw(f"scr_top_{s}", "M3", 6, [x, y, P.PLATE_Z1], DOWN, ["plate"], so, P.PLATE_T, pilot_d=P.M3_TAP, later=["bar"])
    screw(f"scr_rear_{s}", "M3", 8, [x, y, P.WALL_Z0], UP, ["wall", "base"], so, P.WALL_T + P.BASE_T, pilot_d=P.M3_TAP)
    x, y = sx * P.FRONT_NUT[0], P.FRONT_NUT[1]
    nut(f"nut_front_{s}", x, y, P.BASE_Z1, "base")
    screw(f"scr_front_{s}", "M2", 6, [x, y, P.WALL_Z0], UP, ["wall", "base"], f"nut_front_{s}", P.WALL_T + P.BASE_T, nut_fit="surface")

# ------------------------------------------------------------------------------------------------ drive
for s, sx in SIDES:
    m, br, h, w = f"motor_{s}", f"bracket_{s}", f"hub_{s}", f"wheel_{s}"
    cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z], [0, 0, 0 if sx > 0 else 180], rotates_with="fixed")
    made(br, "structure", "nylon", "fdm", solid_fraction=1.0, print_orientation="+z", color=BLACK, label="gearmotor bracket, two nuts on its ears")
    join(m, br, "screw", "two M1.6 screws through the bracket's cheek into the taps of the gearbox face, the usual face mount of a micro metal gearmotor")
    for i, sy in enumerate((1, -1)):
        screw(f"scr_face_{s}{i}", "M1.6", 3, [sx * P.BR_X1, P.AXLE_Y + sy * P.FACE_SCREW, P.AXLE_Z], [-sx, 0, 0], [br], m, P.CHEEK_T, "cap",
              later=[f"hub_{s}", f"wheel_{s}", "wall"])
        fasteners[-1]["reason"] = "face mount: the screws clamp the gearbox face to the cheek; the arch beside it has 1 mm of air and carries nothing"
    for e, sy in (("f", 1), ("b", -1)):
        x, y = sx * P.EAR_X, P.AXLE_Y + sy * P.EAR_PITCH / 2
        nut(f"nut_br_{s}{e}", x, y, P.BASE_Z1 + P.EAR_T, br)
        screw(f"scr_br_{s}{e}", "M2", 8, [x, y, P.BASE_Z0], UP, ["base", br], f"nut_br_{s}{e}", P.BASE_T + P.EAR_T, nut_fit="surface", later=[m])
    at = [sx * P.WHEEL_X, P.AXLE_Y, P.AXLE_Z]
    made(h, "pulley", "petg", "fdm", at=at, solid_fraction=1.0, print_orientation="-x" if sx > 0 else "+x", color=BLACK, rotates_with=h,
         joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(at), "min": 0, "max": 360, "default": 0}, label="printed hub, D bore")
    made(w, "wheel", "rubber", "molded", "tyre", color="#2b2a29", tyre_of=h, parent=h, rotates_with=h, label="fine-ribbed rubber tyre")
    join(h, m, "press_fit", "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
    join(w, h, "press_fit", "tyre stretched over the hub rim and bonded with contact glue", interference_mm=0.2, mechanical_key=True)
    overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                     "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"})

# ------------------------------------------------------------------------------------------------ weapon
SPIN = {"parent": "bar", "rotates_with": "bar"}
cots("weapon_motor_stator", "weapon_motor", P.WMOTOR_ID + "__fixed", [0, P.MOTOR_Y, P.WMOTOR_Z], [0, -90, 0], rotates_with="fixed", exposed=True,
     exposed_reason="the real robot's outrunner stands in the open front (all three photos)", label="22xx outrunner, 4 x M3 up through the carbon")
for i, (a, b) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
    screw(f"scr_wm_{i}", "M3", 4, [a * P.WMOTOR_HOLE, P.MOTOR_Y + b * P.WMOTOR_HOLE, P.BASE_Z0], UP, ["base"], "weapon_motor_stator", P.BASE_T)
made("bar", "weapon", "titanium", "laser", at=[0, P.MOTOR_Y, P.BAR_Z], color=STEEL, rotates_with="bar",
     joint={"kind": "revolute", "axis": [0.0, 0.0, 1.0], "pivot": r3([0, P.MOTOR_Y, P.BAR_Z]), "min": 0, "max": 360, "default": P.ANGLES["aws71"]},
     weapon={"kind": "bar", "motor": "weapon_motor_stator", "cells": 2, "reduction": 1.0, "spin_axis": [0, 0, 1], "spin_dir": "ccw",
             "supported_both_ends": False, "teeth": 1},
     label="2 mm grade 5 titanium bar: one long striking arm, short paddle as counterweight")
cots("weapon_motor_can", "other", P.WMOTOR_ID + "__bell", [0, 0, P.WMOTOR_Z - P.BAR_Z], [0, -90, 0], exposed=True, **SPIN, role="rotor",
     exposed_reason="the real robot's bell is in the open (all three photos)", label="outrunner bell, drilled and tapped 4 x M2 for the bar")
made("shim", "other", "brass", "laser", at=[0, 0, -P.SHIM_T], color=STEEL, **SPIN, label="0.3 mm brass shim: keeps the bar screws out of the windings")
made("shaft", "shaft", "steel", "turned", at=O, color=STEEL, **SPIN, shaft_of="weapon_motor_can", secondary_ops=["drilled"],
     label="the motor's own hollow 5 mm shaft, cut flush with the bar")
for i, (a, b) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
    screw(f"scr_bar_{i}", "M2", 4, on_bar(a * P.BAR_SCREW, b * P.BAR_SCREW, P.ANGLES["aws71"]), DOWN, ["bar", "shim"], "weapon_motor_can", P.BAR_T + P.SHIM_T, "cap")
join("bar", "weapon_motor_can", "screw", "four M2 cap screws through bar and shim into the tapped bell cap, as in the photos")
join("bar", "shaft", "shaft", "the bar's centre hole pilots on the motor shaft; the four screws carry the torque")
join("shaft", "weapon_motor_can", "press_fit", "the motor maker presses the shaft into the bell; it runs in the stator's two bearings", interference_mm=0.05, mechanical_key=True)
join("shaft", "weapon_motor_stator", "shaft", "motor shaft runs in the outrunner's own two bearings inside the stator")

# ------------------------------------------------------------------------------------------------ electronics
cots("battery", "battery", P.BATTERY_ID, [0, P.BAT_Y, P.BASE_Z1 + P.BAT[2] / 2], retained="pocket",
     retained_reason="posts on all four sides, carbon below, four pads of the screwed cradle above")
cots("rx_esc", "esc", P.RX_ID, [P.RX_X, P.RX_Y, P.BASE_Z1 + P.RX[2] / 2], retained="pocket",
     retained_reason="posts of the cradle on all four sides, pads above")
cots("weapon_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.BASE_Z1 + P.ESC[2] / 2], [0, 0, 180], retained="pocket",
     retained_reason="posts of the cradle on all four sides, pads above")
for a in ("battery", "rx_esc", "weapon_esc"):
    join(a, "cradle", "interlock", "posts locate it in X and Y, pads 0.15 mm above it stop it lifting", mechanical_key=True)
    join(a, "base", "interlock", "lies flat on the carbon plate, which carries its weight and every landing load", mechanical_key=True)
cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 90], tool_free=True, marked=True, label="POWER ON/OFF",
     off_dir=[0, -1, 0], retained="screws")
for i, sy in enumerate((1, -1)):
    y = P.SW_Y + sy * P.SW_HOLE
    nut(f"nut_sw_{i}", P.SW_X, y, P.BASE_Z1 + P.SW_FLANGE_T, "switch")
    screw(f"scr_sw_{i}", "M2", 4, [P.SW_X, y, P.BASE_Z0], UP, ["base", "switch"], f"nut_sw_{i}", P.BASE_T + P.SW_FLANGE_T, nut_fit="surface",
          later=["standoff_r", "wall", "cradle", "battery", "weapon_esc"])


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})


wire("w_bat_sw", "battery.jst_rcy", "switch.in", "power", 22)
wire("w_sw_wesc", "switch.out", "weapon_esc.bat", "power", 22)
wire("w_sw_rx", "switch.out", "rx_esc.bat", "power", 24)
wire("w_rx_r", "rx_esc.m1", "motor_r.terminals", "motor", 26)
wire("w_rx_l", "rx_esc.m2", "motor_l.terminals", "motor", 26, via=[[-P.LEAD_X, P.outer(P.RX, P.RX_Y, 1, 1), P.AXLE_Z], [-P.LEAD_X, P.CURTAIN_Y1 - 4 * P.POST_T, P.AXLE_Z]])
wire("w_rx_wesc", "rx_esc.wpn", "weapon_esc.rx", "signal", 28)
wire("w_wesc_m", "weapon_esc.motor", "weapon_motor_stator.phases", "power", 22,
     via=[[P.ESC_X - P.ESC[0] / 2 - 1.7, P.ESC_Y, P.LEAD_Z], [0, P.CURTAIN_Y1 - 2 * P.POST_T, P.LEAD_Z]])

REF = {k: {"image": f"reference/vampire.{k}.webp", "mask": f"reference/vampire.{k}_mask.png", "view": "iso", "approximate": True} for k in P.ANGLES}
spec = {
    "name": "Vampire", "profile": "aws2025", "robot_type": "horizontal_spinner", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Vampire", "source": "AWS fan wiki photos aws71, aws74, aws76"},
    "proven_design": {"robot": "Vampire", "source": "AWS fan wiki photos aws71, aws74, aws76"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "external_pin", "note": "3 mm pit pin through the bar's locating hole into a bell window; a pit tool, removed before the fight"},
    "can_run_inverted": False,
    "reference": list(REF.values()),
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
for name, deg in P.ANGLES.items():
    s = copy.deepcopy(spec)
    next(p for p in s["parts"] if p["id"] == "bar")["joint"]["default"] = deg
    for f in s["fasteners"]:
        if f["id"].startswith("scr_bar_"):
            i = int(f["id"][-1])
            f["at"] = on_bar((1, -1)[i // 2] * P.BAR_SCREW, (1, -1)[i % 2] * P.BAR_SCREW, deg)
    with open(os.path.join(HERE, "spec.json" if name == "aws71" else f"spec_{name}.json"), "w") as f:
        json.dump(s, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires; bar {math.dist((0, 0), (P.ARM_L, 0)) + P.PAD_L:.0f} mm")
