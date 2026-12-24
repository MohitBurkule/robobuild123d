"""Writes robots/rammstein/spec.json from src/rammstein: python3 robots/rammstein/make_spec.py"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from rammstein import params as P  # noqa: E402
from rammstein.parts import PARTS  # noqa: E402
from robot.specgen import buyer, connector, maker, rounded, tidy, wirer, write_spec  # noqa: E402

BLACK, CARBON, TI, TYRE = "#1b1b1d", "#2a2b2e", "#8d8880", "#4a4844"
PRINT = {"material": "nylon", "process": "fdm"}
CUT = {"material": "cf_plate", "process": "waterjet"}


made = maker("src/build_rammstein.py", "label", "model", "at", "rot", order="id kind shape at rot label *", rot_as=tidy)
cots = buyer("label", "at", "rot", rot_as=tidy)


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
    cots("battery", "battery", P.BATTERY, "2S 180 mAh pack", P.BATTERY_BOX.center, retained="pocket"),
    cots("esc", "esc", P.ESC, "receiver + dual drive ESC, one channel per side", P.ESC_BOX.center, P.ESC_PACK.spec_rot, retained="pocket",
         unused_ports={"wpn": "third ESC channel; this robot has no weapon"}),
    cots("switch", "switch", P.SWITCH, "power switch, lever through the top plate slot",
         (0, P.SWITCH_Y, P.SWITCH_Z), (0, 0, 90), tool_free=True, marked=True, off_dir=[0, -1, 0]),
]
connections, overlap, fasteners, wires = [], [], [], []


connect = connector(into=connections)


for end, y in P.MOTOR_YS.items():
    for side, s in (("r", 1), ("l", -1)):
        m, w, pad = f"motor_{end}{side}", f"wheel_{end}{side}", f"pad_{end}{side}"
        turn = (P.MOT.roll, 0, 0 if s > 0 else 180)      # gearbox lies flat
        parts.append(cots(m, "motor", P.MOTOR, "N10 gearmotor, one per wheel", (s * P.MOTOR_X, y, 0), turn,
                          retained="clamp", retained_reason="dropped into a core pocket and clamped between the "
                          "bolted plates by two TPU pads"))
        parts.append(made(w, "wheel", "ribbed TPU wheel, D-bore on the motor shaft", "wheel", (s * P.WHEEL_X, y, 0), turn,
                          material="tpu", process="fdm", print_orientation="+x", color=TYRE))
        for k, name in ((1, pad), (-1, pad + "_low")):
            parts.append(made(name, "other", "TPU pad between the motor and a carbon plate", "pad",
                              (s * P.MOTOR_X, y, k * (P.CORE_Z - P.PAD_T / 2)), material="tpu", process="fdm",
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
    fasteners.append({"id": fid, "designation": designation, "material": "steel", "at": rounded(at), "dir": list(direction),
                      "through": through, "threads_into": into, "tool": "hex1.3", "removable": True, "head": head,
                      "hole": {"d": 2.0, "clearance_d": 2 * P.M2_CLEAR, "into": "through", "side": "head", "length": length,
                               "head": head, "head_std": "ISO 7380-1", "head_dk": 3.5, "head_k": 1.3, "grip": grip}, **kw})


def insert(iid, host, at, rot, reason):
    parts.append(cots(iid, "insert", "heatset_m2", f"M2 heat-set in {host}", at, rot))
    connect(iid, host, "press_fit", reason, interference_mm=0.1)
    overlap.append({"a": iid, "b": host, "max_depth_mm": 0.15, "reason": f"3.2 mm insert melted into a 3.0 mm bore in {host}"})


def nut(nid, at):
    parts.append(cots(nid, "nut", "nut_m2", "M2 nut", at))


NUT_H = 1.6
STACK = 2 * P.PLATE_TOP
LONG_BOLT = f"M2x{2 * math.ceil(round((STACK + NUT_H) / 2, 4))}"      # through both plates and the nut
# photos: the two bolts in front of and behind the switch side of the front motors show their nuts on top
for i, (x, y) in enumerate(P.MOTOR_BOLTS + P.BAND_BOLTS):
    up = i < 4
    s = -1 if up else 1
    band = i >= len(P.MOTOR_BOLTS)
    lug = ("pod_" if y > 0 else "bumper") + (("r" if x > 0 else "l") if y > 0 else "")
    mid = [lug] if band else ["core"]
    order = ["top_plate", *mid, "bottom_plate"]
    nut(f"nut_s{i}", (x, y, -s * (P.PLATE_TOP + NUT_H / 2)))
    bolt(f"bolt_s{i}", LONG_BOLT, (x, y, s * P.PLATE_TOP), (0, 0, -s), order[::s], f"nut_s{i}", STACK)
for e in (1, -1):
    y = P.SWITCH_Y + e * P.SWITCH_EARS / 2
    tag = "f" if e > 0 else "r"
    insert(f"insert_sw{tag}", "core", (0, y, P.SWITCH_INSERT_Z - P.INSERT_L / 2), (0, 0, 0),
           "brass M2 insert pressed hot into the switch post; holds the switch ears and the plate centre down")
    bolt(f"bolt_sw{tag}", "M2x10", (0, y, P.PLATE_TOP), (0, 0, -1), ["top_plate", "switch"], f"insert_sw{tag}",
         round(P.PLATE_TOP - P.SWITCH_INSERT_Z, 4))
for side, s in (("r", 1), ("l", -1)):
    for i, (y, z) in enumerate(P.RAMP_BOLTS):
        ins = f"insert_{side}{i}"
        insert(ins, f"pod_{side}", (s * (P.HALF_W - P.INSERT_L / 2), y, z), (0, 90, 0), "brass M2 insert pressed hot into the nylon; its knurl takes the "
                "screw tension from ramp hits, which mostly load the pod in shear")
        bolt(f"bolt_ramp_{side}{i}", "M2x4", (s * (P.HALF_W + P.RAMP_FIT + P.SHEET_T), y, z), (-s, 0, 0), ["ramp"], ins, P.SHEET_T,
             reason="side screws through the folded flanges, as on the real robot: a hit on the ramp pushes it onto the pod's "
                    "slope and loads the screws in shear only")

    tab = f"insert_tab_{side}"
    insert(tab, "core", (s * P.TAB_X, P.FRONT_Y - P.INSERT_L / 2, P.TAB_Z), (90, 0, 0),
           "brass M2 insert pressed hot into the core's front wall; ties the front pod to the core behind the ramp")
    face = P.TAB_Y + P.TAB_T
    bolt(f"bolt_tab_{side}", "M2x8", (s * P.TAB_X, face, P.TAB_Z), (0, -1, 0), [f"pod_{side}"], tab, round(face - P.FRONT_Y, 4),
         access_before=["ramp"],
         reason="the vertical band bolt through both plates carries the pod; its side face only locates it, and this screw stops "
                "the front end swinging out")

connect("battery", "core", "interlock", "pack stands on two core shelves between the motor pockets, held up against the top plate")
connect("esc", "core", "interlock", "board stands on two core shelves, held up against the top plate")

vinyl = {"material": "tape", "process": "laser", "retained": "adhesive"}
for name, label in (("logo", "band logo sticker"), ("title", "RAMMSTEIN sticker")):
    parts.append(made(name, "other", label, **vinyl, color="#141416"))
    parts.append(made(f"{name}_ink", "other", f"white print of the {label}", **vinyl, color="#f2f2f0", solids=len(PARTS[f"{name}_ink"]().solids()),
                      solids_reason="separate printed letters and bars of one sticker, carried by its backing"))
    connect(name, "top_plate", "tape", "adhesive vinyl on the carbon plate; decoration, carries no load")
    connect(f"{name}_ink", name, "tape", "ink layer of the vinyl sticker; decoration, carries no load")


wire = wirer("awg", "kind", "slack", order="id from to awg kind slack_mm *", into=wires, slack=6.0)


wire("w_bat_sw", f"battery.{P.BATTERY_PACK.port}", "switch.in", 22, "power")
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
if __name__ == "__main__":
    write_spec(HERE, spec, end="\n")
