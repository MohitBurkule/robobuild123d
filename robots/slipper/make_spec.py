"""Regenerates spec.json from src/slipper/params.py. Run from the repo root: python3 robots/slipper/make_spec.py"""
import json
import os
import sys

from scipy.spatial.transform import Rotation

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from slipper import params as P  # noqa: E402
from slipper import parts as G  # noqa: E402

PRINT = {"material": "petg", "process": "fdm", "solid_fraction": 1.0}
SHEET = {"material": "aluminium", "process": "laser", "secondary_ops": ["countersink"]}
O = [0.0, 0.0, 0.0]
AXIS_X = [1.0, 0.0, 0.0]
FLAP_DOWN = [0.0, *(P.on_flap(0, -1)[i] - P.on_flap(0, 0)[i] for i in (0, 1))]
# a corner of the nut points up the flap, so its flats stand beside the walls of its seat
NUT_ROT = Rotation.from_euler("zx", [30.0, -P.SLOPE], degrees=True).as_euler("xyz", degrees=True)
FLAP = {"parent": "flap", "rotates_with": "flap"}


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    return {"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], **kw,
            "shape": {"type": "model", "file": "src/build_slipper.py", "params": {"part": model or pid}}}


def cots(pid, kind, cid, at, rot, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw}


def hinge(at, top, **kw):
    return {"kind": "revolute", "axis": AXIS_X, "pivot": r3(at), "min": 0.0, "max": top, "default": 0.0, **kw}


parts, fasteners, connections, wires, overlaps = [], [], [], [], []


def hold(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def screw(sid, size, length, at, direction, through, into, grip, head="csk", pilot=None, tool="hex1.3", **kw):
    d = float(size[1:])
    std, dk, k = {("M2", "csk"): ("ISO 14582", 3.8, 1.2), ("M3", "csk"): ("DIN 7991", 6.0, 1.7),
                  ("M2", "button"): ("ISO 7380-1", 3.5, 1.3)}[size, head]
    fasteners.append({"id": sid, "designation": f"{size}x{length:g}", "material": "steel", "at": r3(at), "dir": r3(direction),
                      "through": through, "threads_into": into, "tool": tool, "removable": True, "head": HEAD[head],
                      "hole": {"d": d, "clearance_d": P.M3_CLEAR if size == "M3" else P.M2_CLEAR, "into": "through", "side": "head",
                               "length": float(length), "head": head, "head_std": std, "head_dk": dk, "head_k": k,
                               "grip": round(grip, 3),
                               **({"csk_angle": 90.0, "csk_d": 2 * (P.M3_CSK_R if size == "M3" else P.CSK_R), "sink": 0.0} if head == "csk" else {}),
                               **({"pilot_d": pilot} if pilot else {})}, **kw})
    if pilot and "reason" not in kw:
        fasteners[-1]["reason"] = "thread-forming screw into a solid printed column, engagement at least 2.5 diameters"


HEAD = {"csk": "countersunk", "button": "button"}
UP, DOWN = [0, 0, 1], [0, 0, -1]

# ------------------------------------------------------------------------------------------------ body
parts += [
    made("tray", "structure", **PRINT, print_orientation="+z", color=P.WHITE, label="white block inside: motors, battery, ESC, servo, switch"),
    made("shell", "structure", **PRINT, print_orientation="+y", color=P.SILVER,
         label="silver body, rounded cone sides and rolled heel, printed standing on the heel"),
    made("floor", "structure", "floor_plate", **SHEET, color=P.ALU, label="1.5 mm perforated aluminium floor"),
    made("toe", "wedge", **PRINT, print_orientation="+z", color=P.SILVER, label="toe: front edge that slides on the arena floor"),
    made("strap", "structure", **PRINT, print_orientation="-x", color=P.WHITE, serviceable=True, label="white cover over motors, battery, ESC and switch"),
    made("foam", "other", material="rubber", process="molded", color=P.BLACK, label="black foam rubber bar on the heel"),
    made("hinge_pin", "pin", "pin", material="steel", process="cots", stock="2 mm steel rod", color=P.STEEL, retained="press_fit", label="hinge pin"),
    made("flap", "weapon", **SHEET, color=P.GREY, joint=hinge([0, P.PIN_Y, P.PIN_Z], P.FLAP_TRAVEL), rotates_with="flap",
         weapon={"kind": "flipper", "motor": "servo"}, actuated_by="servo", label="1 mm aluminium flap, 4 x 5 windows"),
    made("hinge_bar", "other", **PRINT, print_orientation="+x", color=P.WHITE, **FLAP, label="white hinge bar under the flap"),
    made("strip", "other", **PRINT, print_orientation="+z", color=P.WHITE, **FLAP, label="white strip under the front of the flap"),
    made("horn", "other", **PRINT, print_orientation="+x", color=P.BLACK, joint=hinge([0, P.OUT_Y, P.OUT_Z], P.HORN_TRAVEL),
         rotates_with="horn", label="servo horn, its round end rolls along the flap's solid centre strip"),
]
right = dict(zip(("rear", "mid", "arm"), G.shell_columns()))
for s, sx in (("r", 1), ("l", -1)):
    for n, (x, y) in right.items():
        screw(f"scr_shell_{n}_{s}", "M2", P.FLOOR_SCREW_L, [sx * x, y, P.FLOOR_Z0], UP, ["floor"], "shell", P.FLOOR_T, pilot=P.M2_TAP)
    x, y = P.TOE_SCREWS
    screw(f"scr_toe_{s}", "M2", P.TOE_SCREW_L, [sx * x, y, P.FLOOR_Z0], UP, ["floor"], "toe", P.FLOOR_T, pilot=P.M2_TAP)
for i, (x, y) in enumerate(P.TRAY_SCREWS):
    screw(f"scr_tray_{i}", "M2", P.FLOOR_SCREW_L, [x, y, P.FLOOR_Z0], UP, ["floor"], "tray", P.FLOOR_T, pilot=P.M2_TAP)
for i, (x, y) in enumerate(P.STRAP_SCREWS):
    screw(f"scr_strap_{i}", "M2", P.STRAP_SCREW_L, [x, y, P.STRAP_Z + P.STRAP_T], DOWN, ["strap"], "tray", P.STRAP_T, "button", P.M2_TAP,
          access_before=["shell", "flap", "hinge_bar", "foam", "servo"],
          reason="thread-forming screw into a solid printed post; the strap goes on before the servo and before the shell with the flap")

# ------------------------------------------------------------------------------------------------ flap
for x, u, _, clear in G.flap_screws():
    s = "r" if x > 0 else "l"
    at = [x, *P.on_flap(u)]
    if clear == P.M2_CLEAR / 2:
        n, host, length = ("hinge", "hinge_bar", P.HINGE_SCREW_L) if u == P.HINGE_SCREW_U else ("small", "strip", P.SMALL_L)
        screw(f"scr_{n}_{s}", "M2", length, at, FLAP_DOWN, ["flap"], host, P.FLAP_T, pilot=P.M2_TAP)
        continue
    size, n, cid, length = "M3", "big", "nut_m3_thin", P.BIG_L
    af, m = G.NUT[clear]
    nut_n = -P.FLAP_T - P.STRIP_T + m / 2
    parts.append(cots(f"nut_{n}_{s}", "nut", cid, [x, *P.on_flap(u, nut_n)], NUT_ROT, retained="adhesive", **FLAP))
    hold(f"nut_{n}_{s}", "strip", "glue", "nut tacked to its flat seat with epoxy and clamped by the screw, thread locked")
    screw(f"scr_{n}_{s}", size, length, at, FLAP_DOWN, ["flap", "strip"], f"nut_{n}_{s}", P.FLAP_T + P.STRIP_T - m,
          tool="hex2", thread_lock="loctite 243",
          access_before=["shell", "toe", "floor", "tray", "strap"])
hold("hinge_pin", "shell", "press_fit", "2 mm rod pushed in through the side wall and pressed into the two ribs beside the flap",
     interference_mm=0.05, mechanical_key=True)
hold("hinge_bar", "hinge_pin", "shaft", "the bar turns on the pin with 0.15 mm of running clearance", clearance_mm=0.15)
hold("flap", "hinge_pin", "shaft", "the flap is screwed to the hinge bar, which turns on the pin", clearance_mm=0.15)
hold("foam", "shell", "glue", "foam rubber bar glued over the full width of the heel; soft bumper, carries no drive or weapon load",
     mechanical_key=True)

# ------------------------------------------------------------------------------------------------ drive
for s, sx in (("r", 1), ("l", -1)):
    w, h, m = f"wheel_{s}", f"hub_{s}", f"motor_{s}"
    at = [sx * P.WHEEL_X, P.AXLE_Y, P.AXLE_Z]
    parts.append(made(h, "pulley", "hub", at, **PRINT, print_orientation="+x", color=P.WHITE, rotates_with=h,
                      joint=hinge(at, 360.0), label="white printed hub, D bore"))
    parts.append(made(w, "wheel", "tyre", material="rubber", process="molded", color=P.BLACK, tyre_of=h, parent=h, rotates_with=h,
                      label="rubber tyre"))
    parts.append(cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z], [90, 0, 0] if sx > 0 else [90, 0, 180],
                      retained="clamp", retained_reason="drops into the cradle; the screwed strap closes it from above", rotates_with="fixed"))
    hold(m, "tray", "interlock", "gearbox sits between two ribs, the end wall and the middle divider, so the tray takes the drive torque", mechanical_key=True)
    hold(m, "strap", "interlock", "a rib of the screwed strap sits 0.15 mm above the gearbox, so the motor cannot lift out", mechanical_key=True)
    hold(h, m, "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
    hold(w, h, "press_fit", "rubber tyre stretched over the hub rim and glued", interference_mm=0.2, mechanical_key=True)
    overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                     "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"})

# ------------------------------------------------------------------------------------------------ electronics
parts += [
    cots("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.SERVO_Z], P.SERVO_ROT, retained="screws"),
    cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], [0, 0, 90], retained="pocket",
         retained_reason="walled bay, a rib of the strap holds it down"),
    cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], P.ESC_ROT, retained="pocket",
         retained_reason="stands on edge between battery and wall, the strap closes the bay"),
    cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 0], tool_free=True, marked=True,
         label="POWER ON/OFF", off_dir=[1, 0, 0], retained="screws"),
]
for i, (y, z) in enumerate(G.servo_screws()):
    screw(f"scr_servo_{i}", "M2", P.SERVO_SCREW_L, [P.EAR_X0 + P.SERVO_EAR_T, y, z], [-1, 0, 0], ["servo"], "tray", P.SERVO_EAR_T, "button", P.M2_TAP)
for i, sx in enumerate((1, -1)):
    screw(f"scr_switch_{i}", "M2", P.SWITCH_SCREW_L, [P.SW_X + sx * P.SW_HOLE, P.SW_Y, P.SW_SEAT - P.SW_FLANGE_T], UP, ["switch"], "tray",
          P.SW_FLANGE_T, "button", P.M2_TAP)
hold("horn", "servo", "shaft", "horn on the servo's splined output with its centre screw; the spline carries the torque", mechanical_key=True, interference_mm=0.05)
hold("battery", "tray", "interlock", "bay walls on all four sides take the pack's weight in a hit along X and Y; it drops in from above")
hold("battery", "strap", "interlock", "a rib of the screwed strap sits 0.15 mm above the pack")
hold("rx_esc", "tray", "interlock", "slot between the battery and the bay wall locates the board in X and Y")
hold("rx_esc", "strap", "interlock", "the screwed strap sits 0.15 mm above the board")
for b in ("flap",):
    overlaps.append({"a": "horn", "b": b, "max_depth_mm": 24.0,
                     "reason": "the horn pushes the flap: it only turns while it lifts the flap, but the sweep turns the horn with the flap held shut"})


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})


OVER = P.BAT_TOP + 3.0                       # wire lane between the battery and the strap
BACK = P.BAT_Y0 + 1.5
MID = P.HORN_X0 + P.HORN_T + 3.0             # lane between horn and battery wall
wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22)
to_motors = [[P.BAT_X + P.BAT_W / 3, BACK, OVER], [P.BAT_X0 + 2.0, BACK, OVER], [2.0, P.MOTOR_FRONT + 1.0, OVER - 1.0]]
wire("w_m_r", "rx_esc.m1", "motor_r.terminals", "motor", 26, to_motors)
wire("w_m_l", "rx_esc.m2", "motor_l.terminals", "motor", 26,
     [[P.BAT_X + P.BAT_W / 3, P.BAT_Y + P.BAT_L / 2, OVER], [MID, P.BAT_Y + P.BAT_L / 2, OVER], [MID, BACK, OVER - 1.0], [0.0, P.MOTOR_FRONT + 1.0, OVER - 1.0]])
wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 26, [to_motors[0], [MID, P.WHEEL_CLEAR_Y - 1.0, OVER + 1.0], [0.0, P.MOTOR_FRONT + 1.2, P.STRAP_Z + 2.5]])

old = json.load(open(os.path.join(HERE, "spec.json")))
spec = {
    "name": "Slipper", "profile": "aws2025", "robot_type": "flipper", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Slipper", "source": "AWS fan wiki photos aws62, aws63, aws64"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "external_pin", "note": "flap rests shut under gravity and stores no energy; the switch isolates the servo"},
    "can_run_inverted": False,
    "reference": old["reference"],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
