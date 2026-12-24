"""Regenerates spec.json from src/breakfast/params.py. Run from the repo root: python3 robots/look_what_you_ve_done_to_our_b/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from breakfast import params as P  # noqa: E402

ABS = {"material": "abs", "process": "fdm"}
SOLID = {**ABS, "solid_fraction": 1.0}   # small parts, printed solid
# CAT: seller's data for this motor (robot/catalog_data/components.json): 0.8 A stall at 2S, 600 rpm at 6 V; torque from the stock N20 of the same class
MOTOR = {"nominal_v": 6.0, "rpm_nominal": 600.0, "stall_current_a": 0.8, "no_load_current_a": 0.1, "stall_torque_gcm": 600.0}
O = [0.0, 0.0, 0.0]
UP, DOWN = [0, 0, 1], [0, 0, -1]


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    return {"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], **kw,
            "shape": {"type": "model", "file": "src/build_breakfast.py", "params": {"part": model or pid}}}


def cots(pid, kind, cid, at, rot=O, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw}


def link(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def screw(sid, length, at, direction, through, into, grip, head="button"):
    dk, k = {"button": (P.HEAD_D, P.HEAD_K), "countersunk": (P.CSK_D, P.CSK_K)}[head]
    fasteners.append({"id": sid, "designation": f"M2x{length:g}", "material": "steel", "at": r3(at), "dir": direction,
                      "through": through, "threads_into": into, "tool": "hex1.3", "removable": True, "head": head,
                      "hole": {"d": 2.0, "clearance_d": P.M2_CLEAR, "into": "through", "side": "head", "length": float(length),
                               "head": head, "head_std": "ISO 7380-1" if head == "button" else "ISO 10642", "head_dk": dk, "head_k": k,
                               "grip": round(grip, 3)}})
    if head == "button":
        fasteners[-1]["washer"] = False
        fasteners[-1]["reason"] = "proud pan head on the deck, as in aws74: the photo shows every deck screw standing on the surface"


def insert(pid, host, at):
    parts.append(cots(pid, "insert", "heatset_m2", at, retained="press_fit"))
    link(pid, host, "press_fit", "M2 brass heat-set insert melted into a 2.9 mm bore; the knurl holds it against pull-out", interference_mm=0.15)
    overlaps.append({"a": pid, "b": host, "max_depth_mm": 0.2, "reason": "3.2 mm insert melted into its 2.9 mm bore"})


fasteners, connections, wires, overlaps = [], [], [], []
parts = [
    made("body", "structure", **ABS, print_orientation="-z", color=P.BLUE, label="body in one print: deck, walls, both end wedges"),
    made("base", "structure", **ABS, print_orientation="+z", color=P.BLUE, serviceable=True, label="belly plate, 6 x M2 countersunk"),
    made("ramp_skin", "other", material="pc", process="laser", color=P.CLEAR, retained="adhesive",
         label="clear polycarbonate skin on the front ramp"),
]
link("ramp_skin", "body", "tape", "double-sided tape over the whole ramp face (about 25 cm2), as on the real robot, where no screw is visible; "
     "a hit only peels off a 3 g wear strip, the printed ramp below carries the load")

# ------------------------------------------------------------------------------------------------ drive
for s, sx in (("r", 1), ("l", -1)):
    for e, sy in (("f", 1), ("b", -1)):
        w, h, m, k = f"wheel_{s}{e}", f"hub_{s}{e}", f"motor_{s}{e}", f"bracket_{s}{e}"
        y = sy * P.AXLE_Y
        at = [sx * P.WHEEL_X, y, 0]
        parts.append(made(h, "pulley", f"hub_{s}", at, **SOLID, print_orientation="+x" if sx < 0 else "-x", color=P.RED, rotates_with=h,
                          joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(at), "min": 0, "max": 360, "default": 0},
                          label="red three-spoke hub, D bore"))
        parts.append(made(w, "wheel", "tyre", material="rubber", process="molded", color=P.BLACK, tyre_of=h, parent=h, rotates_with=h,
                          label="black rubber tyre"))
        parts.append(cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, y, 0], O if sx > 0 else [180, 0, 180], retained="clamp",
                          retained_reason="bracket with two M2 screws pulls the gearbox up against the deck ribs", rotates_with="fixed", ratings=MOTOR))
        parts.append(made(k, "other", "bracket", [sx * P.DECK_SCREW_X, y, 0], **SOLID, print_orientation="+x",
                          color=P.BLACK, label="motor bracket, 18 mm hole pitch"))
        for i, e2 in enumerate((1, -1)):
            x, ys = sx * P.DECK_SCREW_X, y + e2 * P.BRACKET_PITCH / 2
            insert(f"ins_{k}_{i}", k, [x, ys, P.LEG_TOP - P.INSERT_L / 2])
            screw(f"scr_{k}_{i}", P.DECK_SCREW_L, [x, ys, P.HALF_H], DOWN, ["body"], f"ins_{k}_{i}", P.HALF_H - P.LEG_TOP)
        link(m, k, "interlock", "the bracket's legs hold both flanks of the gearbox and its bar closes it from below", mechanical_key=True)
        link(m, "body", "interlock", "gearbox sits between the side wall, two deck ribs above it and a stop rib behind the can", mechanical_key=True)
        link(h, m, "press_fit", "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
        link(w, h, "press_fit", "tyre stretched over the hub rim and glued, so it cannot creep under drive torque", interference_mm=0.2, mechanical_key=True)
        overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                         "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"})

# ------------------------------------------------------------------------------------------------ belly plate, electronics
for i, (x, y) in enumerate(P.BASE_SCREWS):
    insert(f"ins_base_{i}", "body", [x, y, P.BASE_Z + P.INSERT_L / 2])
    screw(f"scr_base_{i}", P.BASE_SCREW_L, [x, y, -P.HALF_H], UP, ["base"], f"ins_base_{i}", P.BASE_T, "countersunk")
parts += [
    cots("battery", "battery", P.BATTERY_ID, [0, 0, P.BAT_Z], [0, 0, -90], retained="pocket",
         retained_reason="ribs on the belly plate on four sides, posts from the deck above it"),
    cots("rx_esc", "esc", P.ESC_ID, [0, 0, P.ESC_Z], [0, 0, -90], retained="pocket",
         retained_reason="posts and fences from the deck on four sides, lies on the battery"),
    cots("switch", "switch", P.SWITCH_ID, [P.SWITCH_X, P.SWITCH_Y, P.SW_Z], tool_free=True, marked=True, label="POWER ON/OFF",
         off_dir=[1, 0, 0], retained="screws"),
]
link("battery", "base", "interlock", "ribs on the belly plate locate the pack on all four sides with 0.15 mm clearance")
link("battery", "body", "interlock", "end posts from the deck stop 0.15 mm above the pack, the screwed belly plate closes it from below")
link("rx_esc", "body", "interlock", "deck posts and fences locate the board on four sides and from above")
link("rx_esc", "battery", "interlock", "the board lies on the pack with 0.15 mm clearance, so it cannot drop out of its posts")
for i, s in enumerate((1, -1)):
    x, z = P.SWITCH_X + s * P.SW_PITCH / 2, P.SW_SEAT - P.SW_FLANGE_T
    parts.append(cots(f"nut_switch_{i}", "nut", "nut_m2", [x, P.SWITCH_Y, z - P.NUT_H / 2], [0, 0, 30]))
    screw(f"scr_switch_{i}", P.SWITCH_SCREW_L, [x, P.SWITCH_Y, P.HALF_H], DOWN, ["body", "switch"], f"nut_switch_{i}", P.HALF_H - z)


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})


wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22)
for s, ch in (("r", "m2"), ("l", "m1")):
    for e in "fb":
        wire(f"w_m_{s}{e}", f"rx_esc.{ch}", f"motor_{s}{e}.terminals", "motor", 26)

PHOTOS = json.load(open(os.path.join(HERE, "REFERENCE.json")))["photos"]
spec = {
    "name": "Look What You've Done To Our Breakfast", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller",
    "generator": "make_spec.py",
    "reference_copy": {"robot": "Look What You've Done To Our Breakfast", "source": "AWS fan wiki photos aws68, aws71, aws74"},
    "proven_design": {"robot": "Look What You've Done To Our Breakfast", "source": "AWS fan wiki photo aws74"},
    "electronics": {"failsafe": True, "weapon_remote_disable": False, "radio": "2.4 GHz", "cells": 2},
    "can_run_inverted": True,
    "reference": [{"image": f"reference/{p}", "mask": f"reference/{p[:-5]}_mask.png", "view": "iso", "approximate": True} for p in PHOTOS],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
