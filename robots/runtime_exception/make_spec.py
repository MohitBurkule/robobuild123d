"""Writes spec.json (plough + top sheet, AWS 69 / 70 / 74) and forks/spec.json (clear forks, AWS 72) from params.py.
Run from the repo root: python3 robots/runtime_exception/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from runtime_exception import params as P  # noqa: E402
from runtime_exception.parts import slope_point  # noqa: E402

PRINT = {"material": "petg", "process": "fdm", "solid_fraction": 1.0}
PC = {"material": "pc"}
O = [0.0, 0.0, 0.0]
UP, DOWN = [0, 0, 1], [0, 0, -1]
INTO_SLOPE = [0.0, -P.NY, -P.NZ]


def r3(v):
    return [round(float(x), 4) for x in v]


def build(setup):
    forks = setup == "forks"
    up = "../" if forks else ""
    parts, fasteners, connections, wires, overlaps = [], [], [], [], []
    later = {} if forks else {"access_before": ["top_sheet"]}      # the sheet goes on last: six screws from outside

    def made(pid, kind, model=None, at=O, **kw):
        parts.append({"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], **kw,
                      "shape": {"type": "model", "file": f"{up}src/build_runtime_exception.py", "params": {"part": model or pid}}})

    def cots(pid, kind, cid, at, rot, **kw):
        parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [round(float(a), 4) for a in rot], **kw})

    def join(a, b, method, reason, **kw):
        connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})

    def screw(sid, length, at, direction, through, into, grip, **kw):
        fasteners.append({"id": sid, "designation": f"M2x{length:g}", "material": "steel", "at": r3(at), "dir": r3(direction),
                          "through": through, "threads_into": into, "tool": "hex1.3", "removable": True, "head": "button",
                          "hole": {"d": 2.0, "clearance_d": P.M2_CLEAR, "into": "through", "side": "head", "length": float(length),
                                   "head": "button", "head_std": "ISO 7380-1", "head_dk": P.M2_HEAD, "head_k": 1.3, "grip": round(grip, 3)}, **kw})

    def insert(pid, host, at, rot=(0, 0, 0), **kw):
        cots(pid, "insert", P.INSERT_ID, at, rot, retained="press_fit", **kw)
        join(pid, host, "press_fit", "M2 brass heat-set insert melted into a 2.9 mm bore; the knurl holds it against pull-out",
             interference_mm=0.15)
        overlaps.append({"a": pid, "b": host, "max_depth_mm": 0.2, "reason": "3.2 mm insert melted into its 2.9 mm bore"})

    # -------------------------------------------------------------------------------------------- body
    made("tub", "structure", **PRINT, print_orientation="+z", color=P.BLACK, label="printed tub, one piece")
    made("plate", "structure", **PC, process="laser", color=P.CLEAR, serviceable=True, label="clear polycarbonate cover, 8 screws")
    made("guard", "armor", **PC, process="sheet_bent", color=P.CLEAR, label="clear strip bent round the wheels and the rear")
    for s, sx in (("r", 1), ("l", -1)):
        made(f"cap_{s}", "structure", **PRINT, print_orientation="+x" if sx > 0 else "-x", color=P.BLACK, serviceable=True,
             label="motor strap, also clamps the plate")
        for i, (x, y) in enumerate(P.PLATE_SCREWS):
            insert(f"ins_plate_{s}{i}", "tub", [sx * x, y, P.PLATE_Z0 - P.INSERT_L / 2])
            screw(f"scr_plate_{s}{i}", P.SCREW_L, [sx * x, y, P.PLATE_Z1], DOWN, ["plate"], f"ins_plate_{s}{i}", P.PLATE_T, **later)
        for i, (x, y) in enumerate(P.CAP_SCREWS):
            insert(f"ins_cap_{s}{i}", "tub", [sx * x, y, P.PLATE_Z0 - P.INSERT_L / 2])
            screw(f"scr_cap_{s}{i}", P.SCREW_CAP, [sx * x, y, P.PLATE_Z1 + P.CAP_T], DOWN, [f"cap_{s}", "plate"], f"ins_cap_{s}{i}",
                  P.PLATE_T + P.CAP_T, **later)
        gy, gz = P.GUARD_SIDE
        insert(f"ins_side_{s}", "tub", [sx * (P.TUB_HW - P.INSERT_L / 2), gy, gz], [0, 90, 0])
        screw(f"scr_side_{s}", P.SCREW_L, [sx * P.BODY_HW, gy, gz], [-sx, 0, 0], ["guard"], f"ins_side_{s}", P.GUARD_T,
              reason="the strip wraps round three sides: these screws clamp its side faces, the rear pair clamps the rear face")
        gx, gz = P.GUARD_REAR
        insert(f"ins_rear_{s}", "tub", [sx * gx, P.TUB_REAR + P.INSERT_L / 2, gz], [90, 0, 0])
        screw(f"scr_rear_{s}", P.SCREW_L, [sx * gx, P.REAR_Y, gz], [0, 1, 0], ["guard"], f"ins_rear_{s}", P.GUARD_T)

        # ---------------------------------------------------------------------------------------- drive
        at = [sx * P.WHEEL_X, P.AXLE_Y, P.AXLE_Z]
        h, w, m = f"hub_{s}", f"wheel_{s}", f"motor_{s}"
        made(h, "pulley", h, at, **PRINT, print_orientation="+x" if sx > 0 else "-x", color=P.BLACK, rotates_with=h,
             joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(at), "min": 0, "max": 360, "default": 0},
             label="printed ring hub, D bore")
        made(w, "wheel", "tyre", material="rubber", process="molded", color=P.FOAM, tyre_of=h, parent=h, rotates_with=h,
             label="foam rubber tyre")
        cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z], [0, 0, 0 if sx > 0 else 180], retained="clamp",
             retained_reason="gearbox drops into a cradle on four sides; the screwed strap closes it from above", rotates_with="fixed")
        join(m, "tub", "interlock", "gearbox sits in a close cradle of the tub, which takes the drive torque and side loads", mechanical_key=True)
        join(m, f"cap_{s}", "interlock", "strap 0.1 mm above the gearbox, held by two M2 screws, stops it lifting out", mechanical_key=True)
        join(h, m, "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
        join(w, h, "press_fit", "foam rubber ring stretched over the hub rim and glued, as on the real wheels", interference_mm=0.2,
             mechanical_key=True)
        overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                         "reason": "D bore pressed on the D shaft: the turning flat passes the round side of the shaft in the sweep"})

    # -------------------------------------------------------------------------------------------- flipper
    moves = {"parent": "arm", "rotates_with": "arm"}
    made("arm", "weapon", **PRINT, print_orientation="+x", color=P.BLACK, rotates_with="arm",
         weapon={"kind": "flipper", "motor": "servo"}, actuated_by="servo", label="front-hinged flipper arm: two rails with tails",
         joint={"kind": "revolute", "axis": [-1.0, 0.0, 0.0], "pivot": [0.0, P.PIVOT_Y, P.PIVOT_Z], "min": 0.0, "max": P.ARM_TRAVEL,
                "default": 0.0})
    made("hinge_pin", "pin", material="steel", process="cots", stock="2 mm steel rod", color=P.STEEL_C, label="hinge pin, 2 mm rod", retained="press_fit")
    join("hinge_pin", "tub", "press_fit", "2 mm rod pressed through both hinge lugs, carries the whole flipping load in shear",
         interference_mm=0.05, mechanical_key=True)
    join("arm", "hinge_pin", "shaft", "full-width barrel of the arm turns on the pin between the two lugs")
    made("horn", "other", **PRINT, print_orientation="+x", color=P.BLACK, rotates_with="horn",
         label="servo horn, its round end slides under the lever fin of the arm",
         joint={"kind": "revolute", "axis": [-1.0, 0.0, 0.0], "pivot": r3([P.HORN_X0, P.SHAFT_Y, P.SERVO_Z]), "min": 0.0,
                "max": float(P.HORN_TRAVEL), "default": 0.0})
    join("horn", "servo", "shaft", "horn hub on the servo's splined output with its centre screw; the spline carries the torque",
         mechanical_key=True)
    overlaps.append({"a": "horn", "b": "arm", "max_depth_mm": 14.0,
                     "reason": "the horn lifts the arm: it only turns while the arm rises, but the sweep turns the horn with the arm held shut"})
    if not forks:
        overlaps.append({"a": "horn", "b": "top_sheet", "max_depth_mm": 14.0,
                         "reason": "same coupled motion: the arm and the sheet on it are always lifted by the horn before it reaches this height"})
    for s, sx in (("r", 1), ("l", -1)):
        for i, x in enumerate(P.FRONT_SCREW_X):
            cy, cz = slope_point(P.FRONT_SCREW_S, P.PLOUGH_T + P.INSERT_L / 2)
            insert(f"ins_front_{s}{i}", "arm", [sx * x, cy, cz], [-P.math.degrees(P.SLOPE), 0, 0], **moves)
            hy, hz = slope_point(P.FRONT_SCREW_S, P.PLOUGH_T - (P.FORK_T if forks else P.PLOUGH_T))
            screw(f"scr_front_{s}{i}", P.SCREW_LONG if forks else P.SCREW_L, [sx * x, hy, hz], INTO_SLOPE,
                  [f"fork_{s}" if forks else "plough"], f"ins_front_{s}{i}", P.FORK_T if forks else P.PLOUGH_T)
        for i, y in enumerate(P.SHEET_ROW_Y):
            insert(f"ins_sheet_{s}{i}", "arm", [sx * P.SHEET_ROW_X, y, P.RAIL_TOP - P.INSERT_L / 2], **moves)
            if not forks:
                screw(f"scr_sheet_{s}{i}", P.SCREW_L, [sx * P.SHEET_ROW_X, y, P.RAIL_TOP + P.SHEET_T], DOWN, ["top_sheet"],
                      f"ins_sheet_{s}{i}", P.SHEET_T)
        if forks:
            made(f"fork_{s}", "other", **PC, process="laser", color=P.CLEAR, **moves, label="clear polycarbonate fork")
    if not forks:
        made("plough", "other", material="titanium", process="sheet_bent", color=P.METAL, **moves,
             label="1 mm titanium plough, two folds, 4 screws")
        made("top_sheet", "other", material="titanium", process="laser", color=P.METAL, **moves,
             label="0.8 mm titanium sheet on the rails, 6 screws")

    # -------------------------------------------------------------------------------------------- bought parts
    cots("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.SERVO_Z], [90, 0, 90], retained="clamp",
         retained_reason="both ears sit in slotted posts, the screwed plate holds the case down")
    cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], [0, 0, 0], retained="pocket",
         retained_reason="ribs on four sides, soft TPU block under the screwed plate presses on it")
    cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [0, 0, 0], retained="pocket",
         retained_reason="posts on four sides, soft block under the screwed plate presses on it")
    cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 180], tool_free=True, marked=True, label="POWER ON/OFF",
         off_dir=[-1, 0, 0], retained="screws")
    for i, sx in enumerate((1, -1)):
        x = P.SW_X + sx * P.SW_HOLE
        insert(f"ins_switch_{i}", "tub", [x, P.SW_Y, P.SW_SEAT + P.INSERT_L / 2])
        screw(f"scr_switch_{i}", P.SCREW_L, [x, P.SW_Y, P.SW_SEAT - 0.5], UP, ["switch"], f"ins_switch_{i}", 0.5,
              reason="the screws pull the switch flange flat onto its seat; the pocket round the case is clearance only")
    made("bat_pad", "other", material="tpu", process="fdm", print_orientation="+z", solid_fraction=0.4, color=P.FOAM, retained="adhesive",
         label="soft TPU block under the plate, presses on the pack")
    join("bat_pad", "plate", "glue", "self-adhesive soft TPU block on the underside of the clear plate, only pressed, never pulled")
    made("esc_pad", "other", material="tpu", process="fdm", print_orientation="+z", solid_fraction=0.4, color=P.FOAM, retained="adhesive",
         label="soft TPU block under the plate, presses on the board")
    join("esc_pad", "plate", "glue", "self-adhesive soft TPU block on the underside of the clear plate, only pressed, never pulled")
    join("rx_esc", "plate", "interlock", "the soft block under the screwed plate presses the board down between its posts")
    join("servo", "tub", "interlock", "both servo ears drop into slotted posts that take the push along X and Y", mechanical_key=True)
    join("servo", "plate", "interlock", "the screwed plate sits 0.2 mm over the servo case and stops it lifting", mechanical_key=True)
    join("battery", "tub", "interlock", "ribs on all four sides with 0.2 mm clearance hold the pack in X and Y")
    join("battery", "plate", "interlock", "the soft TPU block under the screwed plate presses on the pack and keeps it in its ribs")
    join("rx_esc", "tub", "interlock", "board sits between four corner posts with 0.2 mm clearance on each side")

    LANE, LANE_X = P.BAT_Z, P.BAT_X - P.BAT_L / 2 - 4.5            # lane between the battery wall and the horn

    def wire(wid, a, b, kind, awg, via=()):
        wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {})})

    wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22, [[P.BAT_X - P.BAT_L / 2 - 4, P.BAT_Y + P.BAT_W / 2 + 2, LANE], [LANE_X, P.BAT_Y, LANE], [LANE_X, P.SW_Y + 2, LANE]])
    wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22)
    wire("w_m_r", "rx_esc.m1", "motor_r.terminals", "motor", 26)
    wire("w_m_l", "rx_esc.m2", "motor_l.terminals", "motor", 26)
    wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 26)

    photos = ["runtime_exception.aws72.webp"] if forks else ["runtime_exception.aws74.webp"]
    spec = {
        "name": "Runtime Exception" + (" (forks)" if forks else ""), "profile": "aws2025", "robot_type": "flipper", "locomotion": "roller",
        "generator": f"{up}make_spec.py",
        "reference_copy": {"robot": "Runtime Exception", "source": "AWS fan wiki photos aws69, aws70, aws72, aws74"},
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "weapon_lock": {"type": "external_pin", "note": "the arm rests shut under gravity and stores no energy; the switch isolates the servo"},
        "can_run_inverted": True,
        "reference": [{"image": f"{up}reference/{p}", "mask": f"{up}reference/{p.replace('.webp', '_mask.png')}", "view": "iso", "approximate": True}
                      for p in photos],
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
                   {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
        "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
    }
    out = os.path.join(HERE, "forks", "spec.json") if forks else os.path.join(HERE, "spec.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(spec, f, indent=1)
    print(f"{setup}: {len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")


for name in ("plough", "forks"):
    build(name)
