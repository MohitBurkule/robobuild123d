"""Writes robots/rammstein/spec.json from src/build_rammstein.py: python3 robots/rammstein/make_spec.py"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))
import build_rammstein as R  # noqa: E402

BLACK, CARBON, TI, TYRE = "#1b1b1d", "#2a2b2e", "#8d8880", "#4a4844"
PRINT = {"material": "nylon", "process": "fdm"}
CUT = {"material": "cf_plate", "process": "waterjet"}


def r3(p):
    return [round(float(v), 4) for v in p]


def made(pid, kind, label, model=None, at=(0, 0, 0), rot=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "shape": {"type": "model", "file": "src/build_rammstein.py",
            "params": {"part": model or pid}}, "at": r3(at), "rot": list(rot), "label": label, **kw}


def cots(pid, kind, catalog, label, at, rot=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "catalog": catalog, "at": r3(at), "rot": list(rot), "label": label, **kw}


parts = [
    made("core", "structure", "printed core between the carbon plates: motor pockets, bolt columns, battery and ESC shelves",
         **PRINT, print_orientation="+z", color=BLACK),
    made("bumper", "armor", "one-piece rear bumper: both rear wheel guards and the leaning, notched tail",
         **PRINT, print_orientation="+z", color=BLACK),
    made("pod_r", "armor", "right front wheel guard, carries the ramp", **PRINT, print_orientation="-x", color=BLACK),
    made("pod_l", "armor", "left front wheel guard, carries the ramp", **PRINT, print_orientation="+x", color=BLACK),
    made("top_plate", "plate", "1 mm carbon top plate", **CUT, color=CARBON),
    made("bottom_plate", "plate", "1 mm carbon bottom plate", **CUT, color=CARBON),
    made("ramp", "wedge", "front ramp, 0.8 mm titanium sheet with both edges folded back", material="titanium",
         process="sheet_bent", color=TI),
    cots("battery", "battery", "lipo_2s_180", "2S 180 mAh pack", R.BATTERY_AT, retained="pocket"),
    cots("esc", "esc", "malenki_nano", "receiver + dual drive ESC, one channel per side", R.ESC_AT, (0, 0, 180), retained="pocket",
         unused_ports={"wpn": "third ESC channel; this robot has no weapon"}),
    cots("switch", "switch", "switch_bbb_ant_rvrn2", "power switch, lever through the top plate slot",
         (0, R.SWITCH_Y, R.SWITCH_Z), (0, 0, 90), tool_free=True, marked=True, off_dir=[0, -1, 0]),
]
connections, overlap, fasteners, wires = [], [], [], []


def connect(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


for end, y in R.MOTOR_YS.items():
    for side, s in (("r", 1), ("l", -1)):
        m, w, pad = f"motor_{end}{side}", f"wheel_{end}{side}", f"pad_{end}{side}"
        turn = (90, 0, 0) if s > 0 else (90, 0, 180)   # gearbox lies flat
        parts.append(cots(m, "motor", "n10_2200rpm_6v", "N10 gearmotor, one per wheel", (s * R.MOTOR_X, y, 0), turn,
                          retained="clamp", retained_reason="dropped into a core pocket and clamped between the "
                          "bolted plates by two TPU pads"))
        parts.append(made(w, "wheel", "ribbed TPU wheel, D-bore on the motor shaft", "wheel", (s * R.WHEEL_X, y, 0), turn,
                          material="tpu", process="fdm", print_orientation="+x", color=TYRE))
        for k, name in ((1, pad), (-1, pad + "_low")):
            parts.append(made(name, "other", "TPU pad between the motor and a carbon plate", "pad",
                              (s * R.MOTOR_X, y, k * (R.CORE_Z - R.PAD_T / 2)), material="tpu", process="fdm",
                              print_orientation="+z", color=BLACK, retained="clamp"))
        connect(m, w, "press_fit", "D-bore pressed on the 3 mm D-shaft; the flat carries the drive torque",
                interference_mm=0.1, mechanical_key=True)
        connect(m, "core", "interlock", "gearbox and can sit in a close core pocket with a heel stop behind and the well "
                "wall in front; the bolted plate clamps it from above", mechanical_key=True)
        for name in (pad, pad + "_low"):
            connect(name, m, "interlock", "pad is squeezed between the motor and the plate by the four bolts round the motor")
        overlap.append({"a": m, "b": w, "max_depth_mm": 0.6, "reason": "press fit of the D-bore on the shaft"})


def bolt(fid, designation, at, direction, through, into, grip, head="button", **kw):
    length = float(designation.split("x")[1])
    fasteners.append({"id": fid, "designation": designation, "material": "steel", "at": r3(at), "dir": list(direction),
                      "through": through, "threads_into": into, "tool": "hex1.3", "removable": True, "head": head,
                      "hole": {"d": 2.0, "clearance_d": 2 * R.M2_CLEAR, "into": "through", "side": "head", "length": length,
                               "head": head, "head_std": "ISO 7380-1", "head_dk": 3.5, "head_k": 1.3, "grip": grip}, **kw})


def insert(iid, host, at, rot, reason):
    parts.append(cots(iid, "insert", "heatset_m2", f"M2 heat-set in {host}", at, rot))
    connect(iid, host, "press_fit", reason, interference_mm=0.1)
    overlap.append({"a": iid, "b": host, "max_depth_mm": 0.15, "reason": f"3.2 mm insert melted into a 3.0 mm bore in {host}"})


def nut(nid, at):
    parts.append(cots(nid, "nut", "nut_m2", "M2 nut", at))


PLATE_TOP = R.CORE_Z + R.PLATE_T
NUT_H = 1.6
STACK = 2 * PLATE_TOP
# photos: the two bolts in front of and behind the switch side of the front motors show their nuts on top
for i, (x, y) in enumerate(R.MOTOR_BOLTS + R.BAND_BOLTS):
    up = i < 4
    s = -1 if up else 1
    band = i >= len(R.MOTOR_BOLTS)
    lug = ("pod_" if y > 0 else "bumper") + (("r" if x > 0 else "l") if y > 0 else "")
    mid = [lug] if band else ["core"]
    order = ["top_plate", *mid, "bottom_plate"]
    nut(f"nut_s{i}", (x, y, -s * (PLATE_TOP + NUT_H / 2)))
    bolt(f"bolt_s{i}", "M2x16", (x, y, s * PLATE_TOP), (0, 0, -s), order[::s], f"nut_s{i}", STACK)
for e in (1, -1):
    y = R.SWITCH_Y + e * R.SWITCH_EARS / 2
    tag = "f" if e > 0 else "r"
    insert(f"insert_sw{tag}", "core", (0, y, R.SWITCH_INSERT_Z - R.INSERT_L / 2), (0, 0, 0),
           "brass M2 insert pressed hot into the switch post; holds the switch ears and the plate centre down")
    bolt(f"bolt_sw{tag}", "M2x10", (0, y, PLATE_TOP), (0, 0, -1), ["top_plate", "switch"], f"insert_sw{tag}",
         round(PLATE_TOP - R.SWITCH_INSERT_Z, 4))
for side, s in (("r", 1), ("l", -1)):
    for i, (y, z) in enumerate(R.RAMP_BOLTS):
        ins = f"insert_{side}{i}"
        insert(ins, f"pod_{side}", (s * (R.HALF_W - R.INSERT_L / 2), y, z), (0, 90, 0), "brass M2 insert pressed hot into the nylon; its knurl takes the "
                "screw tension from ramp hits, which mostly load the pod in shear")
        bolt(f"bolt_ramp_{side}{i}", "M2x4", (s * (R.HALF_W + R.RAMP_FIT + R.SHEET_T), y, z), (-s, 0, 0), ["ramp"], ins, R.SHEET_T,
             reason="side screws through the folded flanges, as on the real robot: a hit on the ramp pushes it onto the pod's "
                    "slope and loads the screws in shear only")

    tab = f"insert_tab_{side}"
    insert(tab, "core", (s * R.TAB_X, R.FRONT_Y - R.INSERT_L / 2, R.TAB_Z), (90, 0, 0),
           "brass M2 insert pressed hot into the core's front wall; ties the front pod to the core behind the ramp")
    face = R.TAB_Y + R.TAB_T
    bolt(f"bolt_tab_{side}", "M2x8", (s * R.TAB_X, face, R.TAB_Z), (0, -1, 0), [f"pod_{side}"], tab, round(face - R.FRONT_Y, 4),
         access_before=["ramp"],
         reason="the vertical band bolt through both plates carries the pod; its side face only locates it, and this screw stops "
                "the front end swinging out")

connect("battery", "core", "interlock", "pack stands on two core shelves between the motor pockets, held up against the top plate")
connect("esc", "core", "interlock", "board stands on two core shelves, held up against the top plate")

vinyl = {"material": "tape", "process": "laser", "retained": "adhesive"}
for name, label in (("logo", "band logo sticker"), ("title", "RAMMSTEIN sticker")):
    parts.append(made(name, "other", label, **vinyl, color="#141416"))
    parts.append(made(f"{name}_ink", "other", f"white print of the {label}", **vinyl, color="#f2f2f0", solids=len(R.build(f"{name}_ink").solids()),
                      solids_reason="separate printed letters and bars of one sticker, carried by its backing"))
    connect(name, "top_plate", "tape", "adhesive vinyl on the carbon plate; decoration, carries no load")
    connect(f"{name}_ink", name, "tape", "ink layer of the vinyl sticker; decoration, carries no load")


def wire(wid, a, b, awg, kind, slack=6.0, **kw):
    wires.append({"id": wid, "from": a, "to": b, "awg": awg, "kind": kind, "slack_mm": slack, **kw})


wire("w_bat_sw", "battery.xt30", "switch.in", 22, "power")
wire("w_sw_esc", "switch.out", "esc.bat", 22, "power")
for m, ch in (("fr", "m1"), ("rr", "m1"), ("fl", "m2"), ("rl", "m2")):
    wire(f"w_{m}", f"esc.{ch}", f"motor_{m}.terminals", 26, "motor")

PHOTO = "reference/rammstein.aws{}.png"
MASK = "reference/rammstein.aws{}_mask.png"
spec = {
    "name": "Rammstein", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller",
    "proven_design": {"robot": "Rammstein", "source": "https://aws.fandom.com/wiki/Rammstein"},
    "electronics": {"failsafe": True, "weapon_remote_disable": False, "radio": "2.4 GHz", "cells": 2},
    "can_run_inverted": True,
    "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "reference": [{"image": PHOTO.format(n), "mask": MASK.format(n), "view": "iso", "approximate": True} for n in (71, 72)],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlap,
    "generator": "make_spec.py",
}
(HERE / "spec.json").write_text(json.dumps(spec, indent=1) + "\n")
print(f"{len(parts)} parts, {len(fasteners)} fasteners")
