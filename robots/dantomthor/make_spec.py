"""Regenerates spec.json from src/dantomthor/params.py. Run from the repo root: python3 robots/dantomthor/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from dantomthor import params as P  # noqa: E402

PRINT = {"material": "petg", "process": "fdm", "solid_fraction": 1.0}
STEEL = {"material": "steel"}
O = [0.0, 0.0, 0.0]
UP = [0, 0, 1]


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    return {"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], **kw,
            "shape": {"type": "model", "file": "src/build_dantomthor.py", "params": {"part": model or pid}}}


def cots(pid, kind, cid, at, rot, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw}


def hinge(axis, y, z, travel):
    return {"kind": "revolute", "axis": [float(axis), 0.0, 0.0], "pivot": r3([0, y, z]), "min": 0.0, "max": travel, "default": 0.0}


ON_ARM = {"parent": "arm", "rotates_with": "arm"}
parts = [
    made("base", "structure", **PRINT, print_orientation="+z", color=P.BLACK, label="black printed tub"),
    made("mount", "structure", **PRINT, print_orientation="+z", color=P.GREY, label="grey hammer mount: pin posts and servo plate"),
    made("shell", "structure", **PRINT, print_orientation="+z", color=P.RED, serviceable=True, label="red faceted shell"),
    *(made(f"skirt_{s}", "structure", **PRINT, print_orientation="+z", color=P.BLACK, fused_with="shell", label="black panel beside the wheel, same print as the shell")
      for s in "rl"),
    made("scoop", "wedge", **PRINT, print_orientation="+z", color=P.RED, label="removable front scoop"),
    made("scoop_lip", "wedge", **PRINT, print_orientation="+z", color=P.PINK, fused_with="scoop", label="pale front band of the scoop"),
    made("arm", "weapon", **PRINT, print_orientation="+x", color=P.GREY, joint=hinge(-1, P.PIVOT_Y, P.PIVOT_Z, P.TRAVEL), rotates_with="arm",
         weapon={"kind": "axe", "motor": "servo", "reduction": P.ARM_TEETH / P.SERVO_TEETH}, actuated_by="servo", label="hammer arm with its gear"),
    made("blade", "other", material="fr4", process="waterjet", color=P.GREEN, **ON_ARM, label="green fibreglass axe blade"),
    made("servo_gear", "other", **PRINT, print_orientation="+x", color=P.GREY, rotates_with="servo_gear",
         joint=hinge(1, P.PIVOT_Y, P.SERVO_AXIS_Z, P.TRAVEL * P.ARM_TEETH / P.SERVO_TEETH), label="gear on the servo spline"),
    made("pin", "pin", **STEEL, process="cots", stock="3 mm steel rod", color=P.STEEL, label="hammer pin"),
    cots("nut_blade", "nut", "nut_m2", [-P.ARM_HW - 0.8, *P.arm_point(P.BLADE_U)], [0, 90, 0], **ON_ARM),
]
fasteners, connections, wires, overlaps = [], [], [], []


def screw(sid, size, length, at, direction, through, into, grip, tool, head, pilot=None, reason=None):
    d = float(size[1:])
    clear = {"M1.6": P.M16_CLEAR, "M2": P.M2_CLEAR, "M2.5": P.M25_CLEAR}[size]
    dk, k, std = {("M1.6", "csk"): (3.0, 0.96, "ISO 10642"), ("M2", "button"): (3.5, 1.3, "ISO 7380-1"),
                  ("M2.5", "csk"): (4.7, 1.5, "ISO 14582"), ("M2.5", "button"): (4.7, 1.5, "ISO 7380-1")}[size, head]
    f = {"id": sid, "designation": f"{size}x{length:g}", "material": "steel", "at": r3(at), "dir": r3(direction), "through": through,
         "threads_into": into, "tool": tool, "removable": True, "head": "countersunk" if head == "csk" else head,
         "hole": {"d": d, "clearance_d": clear, "into": "through", "side": "head", "length": float(length), "head": head,
                  "head_std": std, "head_dk": dk, "head_k": k, "grip": round(grip, 3), **({"pilot_d": pilot} if pilot else {})}}
    if pilot:
        f["reason"] = reason or "thread-forming screw into the print, at least two diameters deep"
    fasteners.append(f)


for s, sx in (("r", 1), ("l", -1)):
    (fx, fy), (rx, ry) = P.SHELL_SCREWS
    screw(f"scr_shell_{s}f", "M2.5", P.SHELL_SCREW_LS[0], [sx * fx, fy, P.BELLY_Z], UP, ["base"], "shell", P.BED_T, "hex1.5", "csk", P.M25_TAP)
    screw(f"scr_shell_{s}b", "M2.5", P.SHELL_SCREW_LS[1], [sx * rx, ry, P.BELLY_Z], UP, ["base"], "shell", P.SEAM_Z - P.BELLY_Z, "hex1.5", "csk", P.M25_TAP)
    for i, (x, y) in enumerate(P.SCOOP_SCREWS):
        screw(f"scr_scoop_{s}{i}", "M2.5", P.SCOOP_SCREW_L, [sx * x, y, P.BELLY_Z], UP, ["base"], "scoop", P.BED_T, "hex1.5", "csk", P.M25_TAP)
    w, h, m = f"wheel_{s}", f"hub_{s}", f"motor_{s}"
    at = [sx * P.WHEEL_X, P.AXLE_Y, P.AXLE_Z]
    parts.append(made(h, "pulley", h, at, **PRINT, print_orientation="+x", color=P.GREY, rotates_with=h, label="printed hub, D bore",
                      joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(at), "min": 0, "max": 360, "default": 0}))
    parts.append(made(w, "wheel", "tyre", material="rubber", process="molded", color=P.TYRE, tyre_of=h, parent=h, rotates_with=h, label="ribbed rubber tyre"))
    parts.append(cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z], [0, 0, 0] if sx > 0 else [0, 0, 180], retained="screws",
                      retained_reason="gearbox face bolted to the bulkhead with its two M1.6 screws", rotates_with="fixed"))
    for i, dy in enumerate((P.FACE_SCREW, -P.FACE_SCREW)):
        screw(f"scr_motor_{s}{i}", "M1.6", P.FACE_SCREW_L, [sx * (P.BULK_X + P.BULK_T), P.AXLE_Y + dy, P.AXLE_Z], [-sx, 0, 0], ["base"], m, P.BULK_T, "hex0.9", "csk")
        fasteners[-1]["reason"] = "the gearbox face on the bulkhead is the joint; the floor 2.5 mm under the motor does not touch it"
        fasteners[-1]["access_before"] = [h, w, "shell", f"skirt_{s}"]   # wheel and shell go on after the motor is bolted in
    connections += [
        {"a": h, "b": m, "method": "press_fit", "interference_mm": 0.1, "mechanical_key": True,
         "reason": "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque"},
        {"a": w, "b": h, "method": "press_fit", "interference_mm": 0.2, "mechanical_key": True,
         "reason": "rubber band tyre stretched over the hub rim and glued"}]
    overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0, "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"})

parts += [
    cots("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.SERVO_AXIS_Z], [90, 0, 90], retained="screws", retained_reason="both ears screwed to the hammer mount"),
    cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], O, retained="pocket", retained_reason="walled on four sides, a rib under the shell holds it down"),
    cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [0, 0, -90], retained="pocket", retained_reason="walled on four sides, a rib under the shell holds it down"),
    cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 0], tool_free=True, marked=True, label="POWER ON/OFF", off_dir=[1, 0, 0], retained="screws"),
]
for i, s in enumerate((1, -1)):
    screw(f"scr_servo_{i}", "M2", P.SERVO_SCREW_L, [-P.CHEEK_OUT - P.SERVO_EAR_T, P.SERVO_Y + s * P.SERVO_HOLE, P.SERVO_AXIS_Z], [1, 0, 0], ["servo"], "mount", P.SERVO_EAR_T, "hex1.3", "button", P.M2_TAP)
    fasteners[-1]["access_before"] = ["shell"]   # the servo is only reached with the shell off
    screw(f"scr_switch_{i}", "M2", P.SWITCH_SCREW_L, [P.SW_X + s * P.SW_HOLE, P.SW_Y, P.SW_SEAT - P.SW_FLANGE_T], UP, ["switch"], "base", P.SW_FLANGE_T, "hex1.3", "button", P.M2_TAP,
          "the screws pull the switch flange flat onto its seat; the pocket round the case is clearance only")
for i, (x, y) in enumerate(P.MOUNT_SCREWS):
    screw(f"scr_mount_{i}", "M2.5", P.MOUNT_SCREW_L, [x, y, P.BELLY_Z], UP, ["base"], "mount", P.BED_T, "hex1.5", "csk", P.M25_TAP)
screw("scr_blade", "M2", P.BLADE_SCREW_L, [P.ARM_HW, *P.arm_point(P.BLADE_U)], [-1, 0, 0], ["arm", "blade"], "nut_blade", 2 * P.ARM_HW, "hex1.3", "button")
fasteners[-1]["hole"].update({"into": "nut", "nut_fit": "surface", "nut_z": 2 * P.ARM_HW})
fasteners[-1].update(ON_ARM)

connections += [
    {"a": "pin", "b": "mount", "method": "press_fit", "interference_mm": 0.05, "mechanical_key": True, "reason": "3 mm steel pin pressed through the right post into the blind hole of the servo plate"},
    {"a": "arm", "b": "pin", "method": "shaft", "clearance_mm": 0.15, "reason": "arm turns on the 3 mm steel pin between the two uprights"},
    {"a": "servo_gear", "b": "servo", "method": "shaft", "mechanical_key": True, "reason": "gear hub pressed on the servo's splined output and held by its centre screw"},
    {"a": "battery", "b": "base", "method": "interlock", "reason": "walled bay on all four sides, 0.3 mm clearance"},
    {"a": "battery", "b": "shell", "method": "interlock", "reason": "rib under the screwed shell sits 0.15 mm above the pack"},
    {"a": "rx_esc", "b": "base", "method": "interlock", "reason": "walled bay on all four sides, 0.3 mm clearance"},
    {"a": "rx_esc", "b": "shell", "method": "interlock", "reason": "rib under the screwed shell sits 0.15 mm above the board"},
]


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})


over_motor = P.AXLE_Z + P.GEARBOX_H / 2 + 2 * P.RUN
behind = P.AXLE_Y - P.MOTOR_ROOM - P.RUN
wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22, [(P.SW_X, P.AXLE_Y + P.MOTOR_ROOM, over_motor), (P.SW_X, P.AXLE_Y - P.MOTOR_ROOM, over_motor)])
wire("w_m_l", "rx_esc.m1", "motor_l.terminals", "motor", 26, [(0, P.CHEEK_Y0, P.ESC_Z + P.RUN), (0, behind, P.ESC_Z + P.RUN)])
wire("w_m_r", "rx_esc.m2", "motor_r.terminals", "motor", 26)
wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 26)
# arm swung upright by hand: the blade comes out, then the shell lifts off over the bare arm
UPRIGHT = 90 - P.REST
service = [{"parts": ["arm", "blade", "nut_blade", "scr_blade"], "axis_at": r3([0, P.PIVOT_Y, P.PIVOT_Z]), "axis_dir": [-1, 0, 0], "deg": UPRIGHT,
            "reason": "the hammer is swung upright by hand before the shell comes off"},
           {"parts": ["servo_gear"], "axis_at": r3([0, P.PIVOT_Y, P.SERVO_AXIS_Z]), "axis_dir": [1, 0, 0], "deg": UPRIGHT * P.ARM_TEETH / P.SERVO_TEETH,
            "reason": "turns with the arm"}]

spec = {
    "name": "DanTomThor", "profile": "aws2025", "robot_type": "other", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "DanTomThor", "source": "AWS fan wiki photos aws65, aws70, aws72"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "external_pin", "note": "the hammer stores no energy at rest; the switch isolates the servo"},
    "gears": [{"a": "arm", "b": "servo_gear", "teeth_a": P.ARM_TEETH, "teeth_b": P.SERVO_TEETH, "module": P.MODULE}],
    "reference": [{"image": "reference/dantomthor.aws72.webp", "mask": "reference/dantomthor.aws72_mask.png", "view": "iso", "approximate": True}],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "service_pose": service, "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
