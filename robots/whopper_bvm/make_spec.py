"""Regenerates spec.json from src/whopper_bvm/params.py. Run from the repo root: python3 robots/whopper_bvm/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from whopper_bvm import params as P  # noqa: E402
from whopper_bvm import parts as G  # noqa: E402

PRINT = {"material": "petg", "process": "fdm", "solid_fraction": 1.0}   # thin shells, printed solid
CHUNK = {**PRINT, "solid_fraction": 0.6}                                 # thick pieces: 3 walls and 40 % infill
STEEL = {"material": "steel"}
O = [0.0, 0.0, 0.0]


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    return {"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], **kw,
            "shape": {"type": "model", "file": "src/build_whopper_bvm.py", "params": {"part": model or pid}}}


def cots(pid, kind, cid, at, rot, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw}


def turn(pivot, lo, hi):
    return {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(pivot), "min": lo, "max": hi, "default": 0.0}


parts, fasteners, connections, wires, overlaps = [], [], [], [], []
SIDES = (("r", 1), ("l", -1))


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def screw(sid, length, at, direction, through, into, grip, head="button", reason=None):
    dk, k, std, tool = {"button": (3.5, 1.3, "ISO 7380-1", "hex1.3"), "pan": (4.0, 1.6, "ISO 7045", "ph1")}[head]
    fasteners.append({
        "id": sid, "designation": f"M2x{length:g}", "material": "steel", "at": r3(at), "dir": r3(direction), "through": through,
        "threads_into": into, "tool": tool, "removable": True, "head": head,
        "reason": reason or "thread-forming screw into the print, as on the real robot; engagement is over 2 diameters",
        "hole": {"d": 2.0, "clearance_d": P.M2_CLEAR, "into": "through", "side": "head", "length": float(length), "head": head,
                 "head_std": std, "head_dk": dk, "head_k": k, "grip": round(grip, 3), "pilot_d": P.M2_TAP}})


# ------------------------------------------------------------------------------------------------ body, arm, servo
DOWN = [0, 0, -1]
parts += [
    made("tub", "structure", **PRINT, print_orientation="+z", color=P.BLACK, label="printed bar: floor, walls, hinge towers"),
    made("lid_r", "structure", **PRINT, print_orientation="+z", color=P.BLACK, serviceable=True, label="right lid with switch housing"),
    made("lid_l", "structure", **PRINT, print_orientation="+z", color=P.BLACK, serviceable=True, label="left lid"),
    made("tail", "structure", **PRINT, print_orientation="-z", color=P.BLACK, serviceable=True, label="cover behind the arm"),
    made("arm", "weapon", **PRINT, print_orientation="+z", color=P.GREY, rotates_with="arm",
         joint=turn([0, P.HINGE_Y, P.HINGE_Z], 0.0, P.ARM_TRAVEL), weapon={"kind": "lifter", "motor": "servo"}, actuated_by="servo",
         label="lifter arm: servo cover, tines and scoop, one print"),
    made("plate", "armor", **PRINT, print_orientation="+y", color=P.SMOKE, parent="arm", rotates_with="arm", label="chevron plate"),
    made("hinge_pin", "pin", **STEEL, process="cots", stock="2 mm steel rod", color=P.STEEL, label="arm hinge pin"),
    made("horn", "other", **PRINT, print_orientation="+x", color=P.BLACK, rotates_with="horn",
         joint=turn([P.HORN_X0, P.SERVO_OUT_Y, P.SERVO_Z], 0.0, P.HORN_TRAVEL), label="servo horn, its round end slides under the arm's leg"),
    cots("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.SERVO_Z], [90, 0, 90], retained="clamp",
         retained_reason="ears sit in slotted posts and are strapped down"),
    cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], [0, 0, 0], retained="pocket",
         retained_reason="walled bay, the screwed lid closes it from above"),
    cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [0, 0, 0], retained="pocket",
         retained_reason="sits on two end posts with lips, the lid closes it from above"),
    cots("switch", "switch", P.SWITCH_ID, [P.SWITCH_X, P.SWITCH_Y, P.SW_Z], [0, 0, 0], tool_free=True, marked=True,
         label="POWER ON/OFF", off_dir=[1, 0, 0], retained="screws"),
]
for i, s in enumerate((1, -1)):
    screw(f"scr_tail_{i}", 8, [s * P.TAIL_SCREW[0], P.TAIL_SCREW[1], P.TAIL_Z0 + P.TAIL_T], DOWN, ["tail"], "tub", P.TAIL_Z0 + P.TAIL_T - P.LID_Z0)
    screw(f"scr_plate_{i}", 8, G.on_plate(s * P.PLATE_SCREW_X, P.PLATE_SCREW_V), [0, -P.PLATE_OUT[0], -P.PLATE_OUT[1]], ["plate"], "arm", P.PLATE_T, "pan")
    screw(f"scr_switch_{i}", 6, [P.SWITCH_X + s * P.SW_HOLE, P.SWITCH_Y, P.SW_SEAT + P.SW_FLANGE_T], DOWN, ["switch"], "lid_r", P.SW_FLANGE_T,
          reason="the screws pull the switch flange flat onto its seat; the pocket round the case is clearance only")
join("hinge_pin", "tub", "press_fit", "2 mm pin pressed through both hinge towers, which carry the lifting load on two sides", interference_mm=0.06, mechanical_key=True)
join("arm", "hinge_pin", "shaft", "the arm's two ears turn on the pin with 0.12 mm clearance per side", clearance_mm=0.12)
join("horn", "servo", "shaft", "horn hub on the servo's splined output with its centre screw; the spline carries the torque", mechanical_key=True, fit="press")
join("servo", "tub", "interlock", "both servo ears drop into slotted posts that take the push along X and Y", mechanical_key=True)
join("battery", "tub", "interlock", "pack sits between the centre wall, the front wall bosses, the gearbox and the stop wall")
join("battery", "lid_r", "interlock", "the screwed lid sits 0.2 mm above the pack and keeps it down")
join("rx_esc", "tub", "interlock", "board rests on two end posts whose lips locate it in X and Y")
join("rx_esc", "lid_l", "interlock", "the screwed lid sits 0.15 mm above the board and keeps it on its posts")
overlaps.append({"a": "horn", "b": "arm", "max_depth_mm": 14.0,
                 "reason": "the horn pushes the arm's leg: it only turns while it lifts the arm, but the sweep turns the horn with the arm held down"})

# ------------------------------------------------------------------------------------------------ both sides
for s, sx in SIDES:
    lid, ramp, hook, fork, car = (f"{n}_{s}" for n in ("lid", "ramp", "hook", "fork", "carrier"))
    parts += [
        made(ramp, "wedge", **CHUNK, print_orientation="+z", color=P.BLACK, fused_with="tub", label="side ramp, same print as the tub"),
        made(hook, "armor", **PRINT, print_orientation="+z", color=P.BLACK, label="hook bracket on the front corner"),
        made(fork, "fork", **STEEL, process="laser", secondary_ops=["drilled"], color=P.STEEL, label="3 mm steel fork"),
        made(car, "structure", **CHUNK, print_orientation="+z", color=P.BLACK, label="fork carrier"),
    ]
    for n, (x, y) in (("ri", P.SCREW_REAR_IN), ("ro", P.SCREW_REAR_OUT), ("f", P.SCREW_FRONT)):
        screw(f"scr_lid_{s}{n}", P.LID_SCREW_L, [sx * x, y, P.TOP_Z], DOWN, [lid], "tub", P.LID_T)
    x, y = P.HOOK_SCREW_IN
    screw(f"scr_hook_{s}i", P.LID_SCREW_L + 2, [sx * x, y, P.TOP_Z + P.HOOK_T], DOWN, [hook, lid], "tub", P.LID_T + P.HOOK_T)
    x, y = P.HOOK_SCREW_OUT
    screw(f"scr_hook_{s}o", P.LID_SCREW_L, [sx * x, y, P.ARCH_TOP + P.HOOK_T], DOWN, [hook], ramp, P.HOOK_T)
    x, z = P.LUG_SCREW
    screw(f"scr_lug_{s}", 10, [sx * x, P.LUG_FACE, z], [0, -1, 0], [car], "tub", P.LUG_FACE - P.FRONT_Y, "pan")
    fx = P.FORK_X - P.FORK_T / 2 - P.CHEEK_T
    for i, (y, z) in enumerate(P.FORK_SCREWS):
        screw(f"scr_fork_{s}{i}", 10, [sx * fx, y, z], [sx, 0, 0], [car, fork], car, P.CHEEK_T + P.FORK_T, "pan")
        fasteners[-1]["access_before"] = ["arm"]   # the forks go on before the arm is pinned; later the arm is lifted out of the way
    join(car, "tub", "interlock", "a key on the carrier's back sits in a slot of the bar's front face, so the single screw only clamps", mechanical_key=True)
    join(fork, car, "interlock", "fork is clamped between the carrier's two cheeks by two cross screws through its own holes", mechanical_key=True)
    w, h, m = f"wheel_{s}", f"hub_{s}", f"motor_{s}"
    at = [sx * P.WHEEL_X, P.AXLE_Y, P.AXLE_Z]
    parts += [
        made(h, "pulley", h, at, **PRINT, print_orientation="+x", color=P.BLACK, rotates_with=h,
             joint={**turn(at, 0, 360), "default": 0}, label="printed 3-spoke hub, D bore"),
        made(w, "wheel", "tyre", material="rubber", process="molded", color=P.TYRE, tyre_of=h, parent=h, rotates_with=h, label="ribbed grey tyre"),
        cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z], [0, 0, 0 if sx > 0 else 180], retained="clamp",
             retained_reason="drops between the tub's ribs; the screwed lid presses on it from above", rotates_with="fixed"),
    ]
    join(m, "tub", "interlock", "gearbox sits between the wheel-well wall, a rear post, a front wall and an end stop", mechanical_key=True)
    join(m, lid, "interlock", "the lid sits 0.15 mm above the gearbox and is held by four M2 screws, so the motor cannot lift out", mechanical_key=True)
    join(h, m, "press_fit", "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
    join(w, h, "press_fit", "rubber tyre stretched over the hub rim and glued", interference_mm=0.2, mechanical_key=True)
    overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                     "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"})
overlaps.append({"a": "hinge_pin", "b": "tub", "max_depth_mm": 0.1, "reason": "pin pressed into the towers"})


# ------------------------------------------------------------------------------------------------ wires
def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})


wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22)
wire("w_m_l", "rx_esc.m2", "motor_l.terminals", "motor", 26)
wire("w_m_r", "rx_esc.m1", "motor_r.terminals", "motor", 26)
wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 26)

spec = {
    "name": "Whopper BVM", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Whopper BVM", "source": "AWS fan wiki photo aws76"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "modules": [{"id": f"drive_{s}", "root": f"motor_{s}", "parts": [f"hub_{s}", f"wheel_{s}"],
                 "note": "gearmotor with its wheel already pressed on drops into the open tub as one unit"} for s in "rl"],
    "weapon_lock": {"type": "external_pin", "note": "arm rests down under gravity and stores no energy; the switch isolates the servo"},
    "can_run_inverted": False,
    "reference": [{"image": "reference/whopper.aws76.webp", "mask": "reference/whopper.aws76_mask.png", "view": "iso", "approximate": True}],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
