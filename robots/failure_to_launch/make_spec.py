"""Regenerates spec.json from src/ftl/params.py. Run from the repo root: python3 robots/failure_to_launch/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from ftl import params as P, parts as G  # noqa: E402

FILE = "src/build_failure_to_launch.py"
SKIN, INFILL = 1.0, 0.15                    # print settings of the big parts: mm of solid skin, share of infill inside
O = [0.0, 0.0, 0.0]
OPEN = "the photo shows an open bay: servo leads, boards and wires lie in plain view under the raised flipper"


def r3(v):
    return [round(float(x), 4) for x in v]


def fill(name):
    """Printed share of a part's volume for the skin and infill above."""
    s = G.PARTS[name]()
    skin = min(1.0, s.area * SKIN / s.volume)
    return round(skin + (1 - skin) * INFILL, 2)


def printed(up="+z", solid=1.0, material="petg"):
    return {"material": material, "process": "fdm", "solid_fraction": solid, "print_orientation": up}


def made(pid, kind, model=None, at=O, rot=O, **kw):
    return {"id": pid, "kind": kind, "at": r3(at), "rot": r3(rot), **kw,
            "shape": {"type": "model", "file": FILE, "params": {"part": model or pid}}}


def cots(pid, kind, cid, at, rot=O, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": r3(rot), **kw}


def turn(pivot, lo, hi, at=0.0):
    return {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(pivot), "min": lo, "max": round(hi, 2), "default": round(at, 2)}


parts, fasteners, connections, wires, overlaps = [], [], [], [], []


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def overlap(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": reason})


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, "external": True, "exposed_reason": OPEN, **({"via": [r3(v) for v in via]} if via else {})})


# ------------------------------------------------------------------------------------------------ chassis and flipper
HINGE = [0, P.HINGE_Y, P.HINGE_Z]
FLIP = {"parent": "flipper", "rotates_with": "flipper"}
parts += [
    made("chassis", "structure", **printed(solid=fill("chassis")), color=P.YELLOW,
         label="yellow print: motor block, hinge wall, front plate, two wedge prongs"),
    made("horn", "other", **printed("+x"), color=P.BLACK, rotates_with="horn",
         joint=turn([P.HORN_X0, P.SERVO_OUT_Y, P.SERVO_Z], 0.0, P.HORN_TRAVEL, P.HORN_TRAVEL),
         label="servo horn, its round nose slides on the flipper's fin"),
    made("flipper", "weapon", at=HINGE, rot=[P.REST, 0, 0], **printed("-z"), color=P.BLACK,
         joint=turn(HINGE, 0.0, P.FLIP_TRAVEL, P.FLIP_TRAVEL), rotates_with="flipper", weapon={"kind": "flipper", "motor": "servo"},
         actuated_by="servo", label="black T-shaped flipper; the pose is the one in the photo, rest is 0 deg"),
    made("flip_tip", "other", **printed("-z"), color=P.GREY, fused_with="flipper", **FLIP,
         label="end of the stem, same print, wrapped in grey cloth tape"),
    made("plug", "other", at=P.PLUG_AT, material="abs", process="molded", color=P.RED, label="red battery plug beside the right wheel"),
]
join("plug", "chassis", "glue", "battery plug housing bonded to the pod top so it cannot flap about; carries only its own weight")
for s, sx in (("r", 1), ("l", -1)):
    parts.append(made(f"eye_{s}", "other", "eye", at=[sx * P.EYE_X, P.EYE_U, P.FLIP_TOP], material="abs", process="molded",
                      color=P.WHITE, **FLIP, label="googly eye"))
    join(f"eye_{s}", "flipper", "press_fit", "4 mm peg on the back of the eye pressed through the plate; decoration, carries only its own weight",
         interference_mm=2 * P.EYE_PEG_FIT, mechanical_key=True)
    overlap(f"eye_{s}", "flipper", 0.15, "peg pressed into its hole")

# hinge bolt
nut_h = P.size(P.NUT_ID)[2]
x_out = max(P.KNUCKLES) + P.KNUCKLE_W / 2
parts.append(cots("hinge_nut", "nut", P.NUT_ID, [x_out + nut_h / 2, P.HINGE_Y, P.HINGE_Z], [0, 90, 0]))
fasteners.append({"id": "hinge_bolt", "designation": f"M3x{P.BOLT_L:g}", "material": "steel", "at": r3([-x_out, P.HINGE_Y, P.HINGE_Z]),
                  "dir": [1.0, 0.0, 0.0], "through": ["chassis"], "threads_into": "hinge_nut", "tool": "hex2", "removable": True,
                  "head": "button", "reason": "hinge axle: the flipper's knuckle turns on it, the nut only stops it sliding out",
                  "hole": {"d": 3.0, "clearance_d": 2 * P.BORE_R, "into": "nut", "nut_fit": "surface", "side": "head",
                           "length": P.BOLT_L, "head": "button", "head_std": "ISO 7380-1", "head_dk": 5.7, "head_k": 1.65,
                           "grip": 2 * x_out, "nut_z": 2 * x_out}})
join("flipper", "hinge_nut", "shaft", "flipper knuckle turns on the hinge bolt that this nut holds")

# ------------------------------------------------------------------------------------------------ drive
for s, sx in (("r", 1), ("l", -1)):
    w, h, m = f"wheel_{s}", f"hub_{s}", f"motor_{s}"
    at = [sx * P.WHEEL_X, P.AXLE_Y, P.AXLE_Z]
    parts += [
        cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z], [0, 0, 0 if sx > 0 else 180], retained="clamp",
             retained_reason="lies in the pod tunnel, the screwed belly cover presses on it from below", rotates_with="fixed", exposed=True),
        made(h, "pulley", "hub", at, **printed("+x"), color=P.BLACK, rotates_with=h, joint=turn(at, 0, 360), label="wheel disc, D bore"),
        made(w, "wheel", "tyre", material="rubber", process="molded", color=P.BLACK, tyre_of=h, parent=h, rotates_with=h, label="ribbed tyre")]
    join(m, "chassis", "interlock", "gearbox sits in the pod tunnel, whose walls and roof take the drive torque", mechanical_key=True)
    join(m, "hatch", "press_fit", "block on the belly cover squeezes the gearbox against the tunnel roof when its four M2 screws close", interference_mm=P.SQUEEZE, mechanical_key=True)
    overlap(m, "hatch", 0.1, "the cover squeezes the gearbox by 0.05 mm")
    join(h, m, "press_fit", "wheel disc's D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
    join(w, h, "press_fit", "tyre stretched over the wheel disc and glued", interference_mm=0.2, mechanical_key=True)
    overlap(h, m, 2.0, "D bore pressed on the D shaft: the turning disc's flat passes the round side of the shaft in the sweep")

# ------------------------------------------------------------------------------------------------ servo and electronics
parts += [
    cots("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.SERVO_Z], [90, 0, -90], retained="clamp",
         retained_reason="both ears stand in slots, case bonded to the deck", exposed=True),
    cots("battery", "battery", P.BATTERY_ID, [0, P.BAT_Y, P.BAT_Z], [90, 0, 0], retained="pocket",
         retained_reason="walled bay behind the motors, closed from below by the screwed hatch"),
    made("hatch", "structure", **printed("+z"), color=P.YELLOW, serviceable=True, label="belly cover under motors and battery, 4 x M2"),
    cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [0, 0, 180], retained="adhesive",
         retained_reason="lies on the pod against a rib, bonded to it", exposed=True, exposed_reason=OPEN),
    cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 90], tool_free=True, marked=True, label="POWER ON/OFF",
         off_dir=[0, 1, 0], retained="screws"),
]


HEADS = {"button": {"head_std": "ISO 7380-1", "head_dk": 3.5, "head_k": 1.3},
         "countersunk": {"head_std": "ISO 10642", "head_dk": 2 * P.M2_CSK_R, "head_k": P.M2_CSK, "csk_angle": 90}}


def m2(sid, length, at, through, reason, grip, head="button"):
    """M2 screw driven upwards from the belly into a pilot in the chassis."""
    fasteners.append({"id": sid, "designation": f"M2x{length:g}", "material": "steel", "at": r3(at), "dir": [0, 0, 1], "through": [through],
                      "threads_into": "chassis", "tool": "hex1.3", "removable": True, "head": head, "reason": reason,
                      "hole": {"d": 2.0, "clearance_d": P.M2_CLEAR, "into": "through", "side": "head", "length": length, "head": head,
                               **HEADS[head], "grip": grip, "pilot_d": P.M2_TAP}})


for i, sy in enumerate((1, -1)):
    m2(f"scr_switch_{i}", P.SW_SCREW_L, [P.SW_X, P.SW_Y + sy * P.SW_HOLE, P.SW_SEAT - P.SW_FLANGE_T], "switch",
       "the screws pull the switch flange flat onto its seat; the pocket round the case is clearance only", P.SW_FLANGE_T)
for k, (x, y) in enumerate(P.HATCH_SCREWS):
    for s, sx in (("r", 1), ("l", -1)):
        m2(f"scr_hatch_{s}{k}", P.HATCH_SCREW_L, [sx * x, y, P.BELLY_Z], "hatch",
           "thread-forming screw into the print; engagement is over 2.5 diameters", P.HATCH_T, "countersunk")
join("servo", "chassis", "glue", "case bonded to the deck; its ears sit in two slots that take the push along X and Y", mechanical_key=True)
join("horn", "servo", "shaft", "horn on the servo's splined output with its centre screw; the spline carries the torque", mechanical_key=True)
join("battery", "chassis", "interlock", "walled bay on four sides and a roof, 0.15 mm clearance")
join("battery", "hatch", "interlock", "the screwed hatch closes the bay 0.15 mm under the pack")
join("rx_esc", "chassis", "glue", "board lies between a rib and the bay wall and is bonded to the pod top; carries only its own weight", mechanical_key=True)
overlap("horn", "flipper", 25.0, "the horn pushes the fin: it only turns while it lifts the flipper, but the sweep turns each of them alone")

TOP = P.POD_TOP + 1.8                                         # wire lane on the right half of the pod top
BACK = [P.ESC_X - P.ESC_L / 4, P.BAT_Y, P.BAT_ROOF + 1.6]      # lane over the battery bay, under the hinge
SIDE = P.SERVO_X + P.SERVO_H / 2 + 2.0                         # lane between servo and switch housing
FRONT = P.SERVO_Y + P.SERVO_CASE / 2 + 2.2
wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22, [[8, P.BAT_Y1, P.BAT_ROOF + 1.6], [12, P.AXLE_Y, TOP], [SIDE + 1, P.POD_Y1 + 1.5, TOP]])
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22, [[SIDE + 2, P.POD_Y1 + 1.5, TOP], [6, P.POD_Y1 - 2, TOP]])
wire("w_m_r", "rx_esc.m2", "motor_r.terminals", "motor", 26, [[0, P.AXLE_Y, P.POD_TOP]])
wire("w_m_l", "rx_esc.m1", "motor_l.terminals", "motor", 26, [BACK, [-P.LEAD_HX, P.BAT_Y1, BACK[2]], [0, P.AXLE_Y, P.POD_TOP]])
wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 26, [BACK, [P.LEAD_HX, P.BAT_Y, BACK[2]], [9, P.AXLE_Y, TOP], [SIDE, P.POD_Y1 + 2, P.POD_TOP],
                                                            [SIDE, P.SERVO_Y, P.SW_TOP + 1.5], [SIDE, P.PRONG_Y0 - 1, P.SW_TOP],
                                                            [SIDE, P.PRONG_Y0 + 3, P.SERVO_Z + 3], [SIDE, FRONT, P.SERVO_Z + 2]])

SOURCE = "AWS fan wiki photos Ftl.jpg and aws63"
spec = {
    "name": "Failure to Launch", "profile": "aws2025", "robot_type": "flipper", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Failure to Launch", "source": SOURCE},
    "proven_design": {"robot": "Failure to Launch", "source": SOURCE},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "external_pin", "note": "flipper rests shut under gravity and stores no energy; the switch isolates the servo"},
    "can_run_inverted": False,
    "reference": [{"image": "reference/ftl.webp", "mask": "reference/ftl_mask.png", "view": "iso", "approximate": True}],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires, chassis fill {parts[0]['solid_fraction']}")
