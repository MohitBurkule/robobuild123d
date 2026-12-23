"""Regenerates spec.json from src/tip_and_pit/params.py. Run from the repo root: python3 robots/tip_and_pit/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from tip_and_pit import params as P  # noqa: E402
from tip_and_pit import parts as Q  # noqa: E402

PRINT = {"material": "petg", "process": "fdm", "solid_fraction": 1.0}   # thin walls, printed solid
O = [0.0, 0.0, 0.0]


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, **kw):
    return {"id": pid, "kind": kind, "at": O, "rot": O, **kw,
            "shape": {"type": "model", "file": "src/build_tip_and_pit.py", "params": {"part": pid}}}


def cots(pid, kind, cid, at, rot=O, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw}


def turning(pid, x=0.0, y=0.0, z=0.0, lo=0.0, hi=360.0):
    return {"rotates_with": pid, "joint": {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3([x, y, z]),
                                           "min": lo, "max": hi, "default": 0.0}}


fasteners, connections, wires, overlaps = [], [], [], []


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


# ------------------------------------------------------------------------------------------------ body and flap
parts = [
    made("tub", "structure", **PRINT, print_orientation="+z", color=P.WHITE, label="printed tub with hinge lugs"),
    made("lid", "structure", **PRINT, print_orientation="-y", color=P.WHITE, serviceable=True,
         label="lid and upper back in one print, 4 x M2 countersunk"),
    made("flap", "other", material="aluminium", process="sheet_bent", color=P.ALU,
         **turning("flap", 0, P.HINGE_Y, P.HINGE_Z, 0.0, P.FLAP_UP),
         label="0.8 mm aluminium flap rolled round the hinge pin; falls to the floor either way up"),
    made("hinge_pin", "pin", material="steel", process="cots", stock="1.5 mm steel rod", retained="press_fit", color=P.STEEL, label="hinge pin"),
]
for pid in ("ink_field", "ink_p", "ink_i", "ink_t"):
    parts.append(made(pid, "other", **PRINT, print_orientation="-y", color=P.INK, fused_with="lid",
                      label="black marker pattern, second colour of the lid print"))
join("hinge_pin", "tub", "press_fit", "1.5 mm steel pin pressed through the three printed lugs; the wheels stop it walking out",
     interference_mm=0.05, mechanical_key=True)
join("flap", "hinge_pin", "shaft", "the flap's rolled eyes turn freely on the pin between the lugs", clearance_mm=0.15)

for s, sx in (("r", 1), ("l", -1)):
    for e, y in (("f", P.SCREW_YF), ("b", P.SCREW_YR)):
        iid = f"ins_{s}{e}"
        parts.append(cots(iid, "insert", "heatset_m2", [sx * P.SCREW_X, y, P.INSERT_Z], retained="press_fit"))
        join("lid", iid, "screw", "M2 countersunk screw through the lid into the insert clamps the lid on the tub walls")
        join(iid, "tub", "press_fit", "M2 brass heat-set insert melted into its bore; the knurl holds it against pull-out",
             interference_mm=0.15)
        overlaps.append({"a": iid, "b": "tub", "max_depth_mm": 0.2, "reason": "3.2 mm insert melted into its 2.9 mm bore"})
        fasteners.append({"id": f"scr_{s}{e}", "designation": f"M2x{P.M2_LEN:g}", "material": "steel",
                          "at": r3([sx * P.SCREW_X, y, P.HALF_H]), "dir": [0.0, 0.0, -1.0], "through": ["lid"],
                          "threads_into": iid, "tool": "hex1.3", "removable": True, "head": "countersunk",
                          "hole": {"d": 2.0, "clearance_d": P.M2_CLEAR, "into": "through", "side": "head", "length": P.M2_LEN,
                                   "head": "csk", "head_std": "ISO 10642", "head_dk": P.CSK_DK, "head_k": P.CSK_K, "grip": P.LID_T}})

# ------------------------------------------------------------------------------------------------ drive
for s, sx in (("r", 1), ("l", -1)):
    m, h, w = f"motor_{s}", f"hub_{s}", f"tyre_{s}"
    parts.append(cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, 0, 0], [0, 0, 0 if sx > 0 else 180], retained="clamp", exposed=True,
                      exposed_reason="only the shaft leaves the body, inside the hub that is pressed on it",
                      retained_reason="lies on two saddles between ribs; the screwed lid presses on it from above", rotates_with="fixed"))
    parts.append(made(h, "other", **PRINT, print_orientation="+x" if sx > 0 else "-x", color=P.INK,
                      label="printed 3-spoke hub, D bore, boss reaching through the end wall"))
    parts.append(made(w, "wheel", material="tpu", process="fdm", solid_fraction=0.9, print_orientation="+x", color=P.WHEEL_WHITE,
                      tyre_of=h, label="white 29 mm drum tyre"))
    join(m, "tub", "interlock", "gearbox bears on the end plate and sits between ribs, so the tub takes the drive torque", mechanical_key=True)
    join(m, "lid", "interlock", "two lid ribs sit 0.15 mm above the gearbox, so the motor cannot lift out", mechanical_key=True)
    join(h, m, "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.08, mechanical_key=True)
    join(w, h, "press_fit", "TPU tyre stretched over the hub rim and glued", interference_mm=P.TYRE_FIT, mechanical_key=True)

# ------------------------------------------------------------------------------------------------ electronics
parts += [
    cots("battery", "battery", P.BATTERY_ID, [0, P.BAT_Y, P.BAT_Z], [0, 0, 180], retained="pocket",
         retained_reason="ribbed on four sides, the board above it is held down by the lid"),
    cots("rx_esc", "esc", P.ESC_ID, [0, P.ESC_Y, P.ESC_Z], retained="pocket",
         retained_reason="lies on the pack's end ribs between four stops; the lid ribs close it from above"),
    cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 90], tool_free=True, marked=True, label="POWER ON/OFF",
         off_dir=[0, -1, 0], retained="pocket", retained_reason="boxed on the floor, a post under the lid holds it down"),
]
join("battery", "tub", "interlock", "pack sits between printed ribs on the tub floor", mechanical_key=True)
join("rx_esc", "tub", "interlock", "board rests on the end ribs of the pack bay between printed stops", mechanical_key=True)
join("rx_esc", "lid", "interlock", "lid ribs sit 0.15 mm above the board and keep it on its ribs", mechanical_key=True)
join("switch", "tub", "interlock", "slide switch boxed on four sides on the tub floor, its slider reached through the belly slot", mechanical_key=True)
join("switch", "lid", "interlock", "post under the lid sits 0.15 mm above the switch case", mechanical_key=True)


def wire(wid, a, b, kind, awg, via=None):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})


wire("w_bat_sw", "battery.xt30", "switch.in", "power", 24)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 24)
wire("w_m_r", "rx_esc.m1", "motor_r.terminals", "motor", 26)
wire("w_m_l", "rx_esc.m2", "motor_l.terminals", "motor", 26)

# A motor slides towards the middle until its shaft is clear of the lid-screw column, then lifts out.
teardown = [{"parts": [f"motor_{s}"], "path": [[-sx * (P.MOTOR_GAP - P.FIT), 0, 0], [0, 0, 1]]} for s, sx in (("r", 1), ("l", -1))]

# The lid and its black pattern are one two-colour print: the ink fills the pocket, so the printed lid has no corner there.
sharp_ok = [{"part": "lid", "near": r3(p), "r_mm": P.INK_NOTE / 2 + P.FIT,
             "reason": f"corner {k} of the colour pocket: filled by ink_field in the same print, so the finished lid is solid here"}
            for k, p in enumerate(Q.ink_corner_points())]

spec = {
    "name": "Tip and Pit", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller", "cluster": 2,
    "generator": "make_spec.py",
    "reference_copy": {"robot": "Tip and Pit", "source": "AWS fan wiki photos aws62, aws63"},
    "proven_design": {"robot": "Tip and Pit", "source": "AWS 62 to AWS 64, https://aws.fandom.com/wiki/Tip_and_Pit"},
    "electronics": {"failsafe": True, "radio": "2.4 GHz", "cells": 2},
    "can_run_inverted": True,
    "reference": [{"image": "reference/tip_pit.aws63.webp", "mask": "reference/tip_pit.aws63_mask.png", "view": "iso", "approximate": True}],
    "claims": [{"id": "c_mass", "text": "75 g or less: half of the 150 g cluster", "metric": "mass_total_g", "op": "<=", "value": 75.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps, "teardown": teardown, "sharp_ok": sharp_ok,
}


def write(name, data):
    with open(os.path.join(HERE, name), "w") as f:
        json.dump(data, f, indent=1)


write("spec.json", spec)
# AWS63 shows the same robot with its flap swung up on the hinge
write("spec_flap_up.json", {**spec, "start_pose": {"flap": P.FLAP_AWS63}})
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
