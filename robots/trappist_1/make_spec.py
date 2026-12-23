"""Regenerates spec.json from src/trappist_1/params.py. Run from the repo root: python3 robots/trappist_1/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from trappist_1 import params as P  # noqa: E402

PRINT = {"material": "abs", "process": "fdm", "solid_fraction": 1.0}   # thin walls, printed solid
CARBON = {"material": "cf_plate", "process": "waterjet", "color": P.CARBON}
ALU = {"material": "aluminium", "process": "waterjet", "color": "#232326"}
O = [0.0, 0.0, 0.0]
ARM = {"parent": "arm_l", "rotates_with": "arm_l"}


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    return {"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], **kw,
            "shape": {"type": "model", "file": "src/build_trappist_1.py", "params": {"part": model or pid}}}


def cots(pid, kind, cid, at, rot, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw}


def leaned(x, s, off=0.0):
    """World point at height s along the strips and `off` ahead of their centre line, in the photo pose."""
    import math
    a = math.radians(P.ARM_LEAN)
    return [x, P.PIVOT_Y + s * math.sin(a) + off * math.cos(a), P.SERVO_Z + s * math.cos(a) - off * math.sin(a)]


# ------------------------------------------------------------------------------------------------ parts
arm_joint = {"kind": "revolute", "axis": [-1.0, 0.0, 0.0], "pivot": r3([0, P.PIVOT_Y, P.SERVO_Z]),
             "min": P.ARM_BACK, "max": P.ARM_FWD, "default": 0.0}
parts = [
    made("tub", "structure", **PRINT, print_orientation="+z", color=P.RED, label="red tub with the wheel guards, one print"),
    made("top_plate", "structure", **CARBON, serviceable=True, label="1.5 mm carbon top plate, 6 x M3 button screws"),
    made("deck", "structure", **PRINT, print_orientation="+z", color=P.BLACK,
         label="black front bar, infill round the servo and strap over it"),
    made("rear_panel", "armor", **CARBON, secondary_ops=["countersink"], label="2 mm carbon rear panel, 2 x M3 countersunk"),
    made("corner_pad", "other", material="tpu", process="fdm", solid_fraction=1.0, print_orientation="+x", color=P.BLACK, serviceable=True,
         label="soft pad over the battery's front corner"),
    made("wedge", "wedge", material="steel", process="sheet_bent", color=P.STEEL, label="0.8 mm stainless wedge with folded corners"),
    made("arm_l", "weapon", **ALU, secondary_ops=["countersink"], joint=arm_joint, rotates_with="arm_l",
         weapon={"kind": "lifter", "motor": "servo"}, actuated_by="servo", label="left black strip, on the servo horn"),
    made("arm_r", "other", **ALU, **ARM, label="right black strip, turns on the idler pin"),
    made("horn", "other", material="nylon", process="fdm", solid_fraction=1.0, print_orientation="-x", color=P.WHITE, **ARM,
         label="white servo horn"),
    made("cross_bar", "other", material="aluminium", process="sheet_bent", color="#55524e", **ARM, label="1 mm bent cross-bar"),
    made("idler_pin", "pin", material="steel", process="cots", stock="3 mm steel rod", color=P.STEEL, label="idler pin, coaxial with the servo"),
]
fasteners, connections, wires, overlaps = [], [], [], []
HEADS = {("M3", "button"): (5.7, 1.65, "ISO 7380-1"), ("M3", "csk"): (6.0, 1.7, "ISO 10642"), ("M2", "csk"): (4.0, 1.2, "ISO 14581"),
         ("M2.5", "button"): (4.7, 1.5, "ISO 7380-1")}
CLEARANCE = {"M2": P.M2_CLEAR, "M2.5": P.M25_CLEAR, "M3": P.M3_CLEAR}
FORMING = "thread-forming screw into the print, as on the real robot; engagement is over 2 diameters"


def screw(sid, dia, length, at, direction, through, into, grip, tool, head="button", pilot=None, **kw):
    dk, k, std = HEADS[dia, head]
    hole = {"d": float(dia[1:]), "clearance_d": CLEARANCE[dia], "into": "through", "side": "head", "length": float(length),
            "head": head, "head_std": std, "head_dk": dk, "head_k": k, "grip": round(grip, 3), **({"pilot_d": pilot} if pilot else {})}
    fasteners.append({"id": sid, "designation": f"{dia}x{length:g}", "material": "steel", "at": r3(at), "dir": r3(direction),
                      "through": through, "threads_into": into, "tool": tool, "removable": True, "head": "countersunk" if head == "csk" else head, "hole": hole,
                      **({"reason": FORMING} if pilot else {}), **kw})


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


KEYED = {"mechanical_key": True}
UP, DOWN = [0, 0, 1], [0, 0, -1]
for s, sx in (("r", 1), ("l", -1)):
    for e, (x, y) in (("in", P.SCREW_IN), ("f", P.SCREW_F), ("b", P.SCREW_R)):
        screw(f"scr_plate_{s}_{e}", "M3", P.PLATE_SCREW_L, [sx * x, y, P.TOP_Z], DOWN, ["top_plate"], "tub", P.PLATE_T, "hex2", pilot=P.M3_TAP)
    screw(f"scr_panel_{s}", "M3", P.PANEL_SCREW_L, [sx * P.PANEL_SCREW_X, P.PANEL_Y, P.PANEL_SCREW_Z], [0, 1, 0], ["rear_panel"], "tub",
          P.PANEL_T, "hex2", head="csk", pilot=P.M3_TAP)
    screw(f"scr_floor_{s}", "M2.5", P.FLOOR_SCREW_L, [sx * P.FLOOR_SCREW[0], P.FLOOR_SCREW[1], P.FLOOR_SEAT], UP, ["tub"], "deck",
          P.LIP_TOP - P.FLOOR_SEAT, "hex1.5", pilot=P.M25_TAP)
for i, x in enumerate((-P.WEDGE_SCREW_X, 0.0, P.WEDGE_SCREW_X)):
    y = P.SLOPE_Y + P.WEDGE_SCREW_S * P.C + P.WEDGE_T * P.S
    z = P.TOP_Z - P.WEDGE_SCREW_S * P.S + P.WEDGE_T * P.C
    screw(f"scr_wedge_{i}", "M3", P.WEDGE_SCREW_L, [x, y, z], [0, -P.S, -P.C], ["wedge"], "deck", P.WEDGE_T, "hex2", pilot=P.M3_TAP)

# wheels and motors
for s, sx in (("r", 1), ("l", -1)):
    for e, y in (("f", P.AXLE_Y), ("b", -P.AXLE_Y)):
        w, h, m = f"wheel_{s}{e}", f"hub_{s}{e}", f"motor_{s}{e}"
        at = [sx * P.WHEEL_X, y, P.AXLE_Z]
        parts.append(made(h, "pulley", f"hub_{s}", at, **PRINT, print_orientation="+x", color=P.BLACK, rotates_with=h,
                          joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(at), "min": 0, "max": 360, "default": 0},
                          label="printed hub, D bore"))
        parts.append(made(w, "wheel", "tyre", material="silicone", process="molded", color=P.TYRE, tyre_of=h, parent=h, rotates_with=h,
                          label="black rubber sleeve"))
        parts.append(cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, y, P.AXLE_Z], [0, 0, 0] if sx > 0 else [0, 0, 180],
                          retained="clamp", retained_reason="lies in a printed pocket; the screwed carbon plate closes it from above",
                          rotates_with="fixed"))
        join(m, "tub", "interlock", "gearbox sits between rib, bulkhead and end wall of its pocket, so the tub takes the drive torque", **KEYED)
        join(m, "top_plate", "interlock", "the carbon plate sits 0.15 mm above the gearbox and is held by six M3 screws, so the motor cannot lift out", **KEYED)
        join(h, m, "press_fit", "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, **KEYED)
        join(w, h, "press_fit", "rubber sleeve stretched over the hub and glued, as on the real wheels", interference_mm=0.2, **KEYED)
        overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                         "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"})

parts += [
    cots("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.SERVO_Z], [-90, 0, 90], retained="clamp",
         retained_reason="ears sit in slotted posts, the strap of the black deck holds the case down", exposed=True,
         exposed_reason="copy of a real robot: photo aws63 shows the front half of the servo open to the top"),
    cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], [0, 0, -90], retained="pocket",
         retained_reason="ribs on four sides, the carbon plate closes the bay"),
    cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [0, 0, 90], retained="tape",
         retained_reason="foam tape under the board, ribs on four sides"),
    cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 0], tool_free=True, marked=True,
         label="POWER ON/OFF", off_dir=[1, 0, 0], retained="adhesive"),
]
for s, x in (("l", P.ARM_L_X), ("r", P.ARM_R_X)):
    sx = -1 if s == "l" else 1
    parts.append(made(f"tip_{s}", "other", material="silicone", process="molded", color=P.CLEAR, **ARM, label="clear grip blob on the strip's end"))
    join(f"tip_{s}", f"arm_{s}", "press_fit", "blob cast right round the strip's end and through its key hole, so it cannot slide off", interference_mm=0.1, **KEYED)

join("servo", "tub", "interlock", "both servo ears drop into slotted posts that take the push along X and Y", **KEYED)
join("servo", "deck", "interlock", "the strap of the screwed deck sits 0.15 mm over the servo case and stops it lifting", **KEYED)
join("horn", "servo", "shaft", "horn hub on the servo's splined output with its centre screw; the spline carries the torque", **KEYED)
join("idler_pin", "tub", "press_fit", "3 mm pin pressed into the printed post beside the right strip", interference_mm=0.05, **KEYED)
join("arm_r", "idler_pin", "shaft", "right strip turns on the idler pin, which is coaxial with the servo output")
join("deck", "top_plate", "interlock", "the deck's tongue sits under the screwed carbon plate, so its rear end cannot lift", **KEYED)
join("rear_panel", "tub", "interlock", "panel lies flat on the full width of the tub's rear wall, under the overhang of the carbon top plate", **KEYED)
join("battery", "tub", "interlock", "ribs on all four sides, 0.35 mm clearance")
join("battery", "top_plate", "interlock", "the screwed carbon plate sits just above the pack")
join("corner_pad", "battery", "tape", "double sided tape: the soft pad caps the pack's corner beside the wheel and lifts off with it")
join("rx_esc", "tub", "tape", "double sided foam tape on the pad under the board, ribs locate it on all four sides")
join("switch", "tub", "glue", "switch glued into a ribbed cradle on the floor; the ribs take the push of the finger", **KEYED)


WINDOW = "aws63 shows the leads and their white JST plug lying open in the deck's window ahead of the servo; this lead crosses that window"


def wire(wid, a, b, kind, awg, via=(), window=True):
    seen = {"external": True, "exposed_reason": WINDOW} if window else {}
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **seen, **({"via": [r3(v) for v in via]} if via else {})})


wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22, [[-18.1, 3, 3.6], [-18.1, 12, 3.6]])
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22, [[13, 17.4, 6], [21, 14.5, 8.8], [28, 9, 10.4], [31, -9, 10.4]])
wire("w_m_lf", "rx_esc.m1", "motor_lf.terminals", "motor", 26)
wire("w_m_lb", "rx_esc.m1", "motor_lb.terminals", "motor", 26, [[20, -13, 8.3], [10, -18.3, 8.3]], window=False)
wire("w_m_rf", "rx_esc.m2", "motor_rf.terminals", "motor", 26, [[24.5, -8, 10.2], [23, 12, 10.2], [18.5, 16.8, 9], [13, 18.4, 7]])
wire("w_m_rb", "rx_esc.m2", "motor_rb.terminals", "motor", 26, window=False)
wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 26)

# cross-bar bolts (nylon, heads inside, nuts outside) and horn screws (flush in the strip, nuts inside)
def nut(nid, cid, at, holder, why, **kw):
    parts.append(cots(nid, "nut", cid, at, [0, 90, 0], **ARM, **kw))
    join(nid, holder, "pin", why)


for s, x, sx in (("l", P.ARM_L_X, -1), ("r", P.ARM_R_X, 1)):
    n = f"nut_bar_{s}"
    nut(n, "nut_m3_alu", leaned(x + sx * (P.STRIP_T / 2 + P.NUT_M3 / 2), P.BOLT_S), f"arm_{s}", "nut run up on the cross-bar bolt against the outside of the strip", color=P.BLACK)
    screw(f"scr_bar_{s}", "M3", P.BAR_SCREW_L, leaned(x - sx * (P.STRIP_T / 2 + P.BAR_T), P.BOLT_S), [sx, 0, 0], ["cross_bar", f"arm_{s}"], n,
          P.STRIP_T + P.BAR_T, "hex2", rotates_with="arm_l", parent="arm_l")
    fasteners[-1]["material"] = "nylon"
for i, along in enumerate(P.HORN_BOLTS):
    n = f"nut_horn_{i}"
    nut(n, "nut_m2", leaned(P.HORN_X0 + P.HORN_ARM_T + P.NUT_M2 / 2, along), "horn", "nut run up on the horn screw against the inside of the horn")
    screw(f"scr_horn_{i}", "M2", P.HORN_SCREW_L, leaned(P.ARM_L_X - P.STRIP_T / 2, along), [1, 0, 0], ["arm_l", "horn"], n,
          P.STRIP_T + P.HORN_ARM_T, "hex1.3", head="csk", rotates_with="arm_l", parent="arm_l")
teardown = [{"parts": [f"motor_{c}", f"hub_{c}"], "dir": UP, "reason": "wheel pressed on the shaft on the bench, then the pair drops into the open slot"}
            for c in ("rf", "rb", "lf", "lb")]
teardown += [{"parts": ["idler_pin"], "path": [[P.POST_X1 - P.PIN_X0 + P.RUN, 0, 0], UP], "reason": "the pin is pushed outboard through its post"}]
for f in fasteners[-4:]:
    f["hole"]["nut_fit"] = "surface"

spec = {
    "name": "Trappist 1", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Trappist 1", "source": "AWS fan wiki photo aws63"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "external_pin", "note": "servo arm: stores no energy, the switch isolates the servo"},
    "can_run_inverted": False,
    "reference": [{"image": "reference/trappist_1.aws63.webp", "mask": "reference/trappist_1.aws63_mask.png", "view": "rear",
                   "approximate": True}],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps, "teardown": teardown,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
