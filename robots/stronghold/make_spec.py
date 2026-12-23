"""Writes spec.json from src/sh_params.py and src/build_stronghold.py (run from the repo root)."""
import copy
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))
import sh_params as P  # noqa: E402

BLACK, SILVER, BLUE, GREY = "#1b1c1e", "#b9bcc0", "#1f6fb5", "#3a3c40"
parts, fasteners, connections, wires, overlaps = [], [], [], [], []


def r3(v):
    return [round(float(c), 4) for c in v]


def made(pid, kind, part, material, process, label, side=None, **kw):
    prm = {"part": part} | ({"side": side} if side else {})
    d = {"id": pid, "kind": kind, "material": material, "process": process, "label": label, "at": [0, 0, 0], "rot": [0, 0, 0],
         "shape": {"type": "model", "file": "src/build_stronghold.py", "params": prm}}
    parts.append(d | kw)


def bought(pid, kind, cat, at, rot, label, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cat, "at": r3(at), "rot": r3(rot), "label": label} | kw)


def join(a, c, method, reason, **kw):
    connections.append({"a": a, "b": c, "method": method, "reason": reason} | kw)


def overlap(a, c, depth, reason):
    overlaps.append({"a": a, "b": c, "max_depth_mm": depth, "reason": reason})


# ---- made parts ----
made("chassis", "structure", "chassis", "nylon", "fdm", "printed tub, open below", volume_mm3=30500, print_orientation="-z", color=BLACK)
made("baseplate", "structure", "baseplate", "nylon", "fdm", "belly plate with the battery, ESC and motor posts", print_orientation="+z", color=BLACK)
made("lid", "armor", "lid", "nylon", "fdm", "rear top housing over the switch", print_orientation="-z", color=BLACK)
made("front_plate", "armor", "plate", "aluminium", "laser", "1.5 mm aluminium front plate with two fork slots", color=SILVER)
made("arms", "weapon", "arms", "nylon", "fdm", "two hook arms and their crossbar, one print", print_orientation="+z", color=BLACK,
     weapon={"kind": "clamp", "motor": "arm_motor", "reduction": P.GEAR_N / P.PINION_N}, actuated_by="arm_motor", rotates_with="arms",
     joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, P.SHAFT_Y, P.SHAFT_Z], "min": 0, "max": P.ARM_OPEN, "default": 0})
made("arm_shaft", "shaft", "shaft", "steel", "cots", "3 mm ground steel rod", stock="3 mm rod", rotates_with="arms", color="#d8dade")
made("arm_gear", "other", "gear", "aluminium", "wire_edm", "28 tooth 0.5 module gear on the arm shaft", rotates_with="arms", color="#d8dade")
made("pinion", "other", "pinion", "steel", "wire_edm", "20 tooth 0.5 module pinion on the arm motor", rotates_with="pinion", color="#d8dade",
     joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": r3([0, P.ARM_MOTOR_Y, P.ARM_MOTOR_Z]), "min": -P.ARM_OPEN * P.GEAR_N / P.PINION_N, "max": 0, "default": 0})
for s, tag in ((1, "r"), (-1, "l")):
    made(f"fork_{tag}", "fork", "fork", "titanium", "laser", "3 mm titanium barbed fork through the plate slot", side=s, color="#c9ccd0", secondary_ops=["drilled"])
    made(f"foot_{tag}", "wedge", "foot", "nylon", "fdm", "corner foot on the plate's lower corner", side=s, print_orientation="+x", color=BLACK)
    spin = dict(rotates_with=f"wheel_{tag}")
    made(f"wheel_{tag}", "wheel", "tyre", "tpu", "fdm", "TPU tyre", side=s, print_orientation="+x", color=GREY, tyre_of=f"hub_{tag}", **spin,
         joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": r3([0, P.WHEEL_Y, P.AXLE_Z]), "min": 0, "max": 360, "default": 0})
    made(f"hub_{tag}", "other", "hub", "nylon", "fdm", "blue printed hub", side=s, print_orientation="+x", color=BLUE, **spin)

# ---- bought parts ----
for s, tag in ((1, "r"), (-1, "l")):
    bought(f"drive_{tag}", "motor", "bbb_n10_1000rpm", (s * P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z), (0, 0, 0 if s > 0 else 180), "drive gearmotor")
bought("arm_motor", "motor", "bbb_n10_600rpm", (P.ARM_MOTOR_X, P.ARM_MOTOR_Y, P.ARM_MOTOR_Z), (0, 0, 0), "arm gearmotor")
bought("battery", "battery", "lipo_2s_180", P.BAT_AT, (0, 0, 90), "2S 180 mAh pack", retained="pocket",
       retained_reason="base plate posts on four sides, belly plate below and the ESC board directly on top")
bought("esc", "esc", "bbb_malenki_nano", P.ESC_AT, (0, 0, 0), "Malenki Nano: receiver and three brushed ESC channels")
bought("switch", "switch", "switch_slide_12x4", P.SWITCH_AT, (0, 0, 0), "POWER ON/OFF", tool_free=True, marked=True, off_dir=[1, 0, 0])


# ---- screws ----
def heatset(pid, face, d, host):
    """Insert whose mouth is at `face`, pressed along `d`; returns its id."""
    c = [f + a * P.M2_INSERT_L / 2 for f, a in zip(face, d)]
    x, y, z = d
    rot = (0, 90, 0) if abs(x) > 0.9 else (math.degrees(math.atan2(-y, z)), 0, 0)
    bought(pid, "insert", "heatset_m2", c, rot, "M2 heat-set insert")
    join(pid, host, "press_fit", "brass heat-set insert melted into the printed boss; the knurl carries the screw pull", interference_mm=0.15)
    overlap(pid, host, 0.2, "heat-set insert knurl melted into its 2.9 mm bore")
    return pid


CSK = {"csk_angle": 90.0, "csk_d": P.CSK_D, "csk_depth": P.CSK_K, "sink": 0.0}
HEADS = {"button": ("ISO 7380-1", 3.5, 1.3), "countersunk": ("ISO 14581", 3.8, 1.2)}


def screw(fid, length, at, d, through, insert, grip, head="button", sink=0.0):
    std, dk, k = HEADS[head]
    fasteners.append({"id": fid, "designation": f"M2x{length}", "material": "steel", "at": r3(at), "dir": r3(d), "through": through,
                      "threads_into": insert, "tool": "hex1.3", "removable": True, "head": head,
                      "hole": {"d": 2.0, "clearance_d": P.M2_CLEAR, "into": "through", "side": "head", "length": float(length),
                               "head": "csk" if head == "countersunk" else head, "head_std": std, "head_dk": dk, "head_k": k, **(CSK | {"sink": round(sink, 3)} if head == "countersunk" else {}), "grip": round(grip + sink, 3)}})


IN = [-c for c in P.PLATE_N]


def on_plate(x, s, out=0.0):
    return (x, *P.on_plate(s, out))


for x, s in P.plate_holes():
    tag = "r" if x > 0 else "l"
    foot = (abs(x), s) in P.FOOT_SCREWS
    n = (f"foot{P.FOOT_SCREWS.index((abs(x), s))}_" if foot else "plate_") + tag
    heatset(f"ins_{n}", on_plate(x, s, -P.PLATE_T), IN, "chassis")
    if foot:
        deep = abs(x) > P.FOOT_X0       # this one sits in a well through the wedge
        screw(f"scr_{n}", 8, on_plate(x, s, P.FOOT_PAD_T), IN, [f"foot_{tag}", "front_plate"], f"ins_{n}", P.FOOT_PAD_T + P.PLATE_T,
              "countersunk" if deep else "button", P.foot_height(s) - P.FOOT_PAD_T if deep else 0.0)
    else:
        screw(f"scr_{n}", 6, on_plate(x, s), IN, ["front_plate"], f"ins_{n}", P.PLATE_T)
for i, (x, y) in enumerate(P.base_screws()):
    heatset(f"ins_base{i}", (x, y, P.BASE_Z1), (0, 0, 1), "chassis")
    screw(f"scr_base{i}", 6, (x, y, P.BASE_Z0), (0, 0, 1), ["baseplate"], f"ins_base{i}", P.BASE_T, "countersunk")
for i, (x, y) in enumerate(P.lid_screws()):
    heatset(f"ins_lid{i}", (x, y, P.DECK_Z), (0, 0, -1), "chassis")
    screw(f"scr_lid{i}", 6, (x, y, P.DECK_Z + P.LID_SEAT + P.CSK_K), (0, 0, -1), ["lid"], f"ins_lid{i}", P.LID_SEAT + P.CSK_K, "countersunk", P.LID_TOP - P.DECK_Z - P.LID_SEAT - P.CSK_K)
for s, tag in ((1, "r"), (-1, "l")):
    face = s * (P.FORK_X - P.FORK_T / 2 - P.EASE)
    heatset(f"ins_fork_{tag}", (face, *P.FORK_BOLT), (-s, 0, 0), "chassis")
    screw(f"scr_fork_{tag}", 8, (s * (P.FORK_X + P.FORK_T / 2), *P.FORK_BOLT), (-s, 0, 0), [f"fork_{tag}"], f"ins_fork_{tag}", P.FORK_T)

# ---- other joints ----
for s, tag in ((1, "r"), (-1, "l")):
    join(f"drive_{tag}", f"hub_{tag}", "press_fit", "D bore pressed on the 3 mm D shaft: the flat carries the drive torque", interference_mm=0.05, mechanical_key=True)
    join(f"wheel_{tag}", f"hub_{tag}", "press_fit", "TPU tyre stretched over the hub rim and bonded all round", interference_mm=0.1)
    join(f"drive_{tag}", "chassis", "interlock", "gearbox and can sit in a snug printed pocket; the base plate posts close it from below", mechanical_key=True)
    join(f"fork_{tag}", "front_plate", "interlock", "the 3 mm blade is keyed in the plate slot and its heel sits between the belly plate and the "
         "chassis, so bending bears on them and the M2 only pins it", mechanical_key=True)
join("arm_motor", "chassis", "interlock", "gearmotor sits in a snug pocket under the deck; the base plate post closes it from below", mechanical_key=True)
join("arm_motor", "pinion", "press_fit", "D bore pinion pressed on the 3 mm motor shaft, the flat carries the arm torque", interference_mm=0.05, mechanical_key=True)
overlap("arm_motor", "pinion", 0.3, "the D shaft turns with the pinion; the catalogue motor is one rigid body, so its flat stays still when the joint moves")
join("arm_gear", "arm_shaft", "press_fit", "gear pressed and retained on the 3 mm rod; it carries the arm torque", interference_mm=0.05)
join("arms", "arm_shaft", "press_fit", "arm roots pressed on the rod so gear, rod and both hooks turn as one", interference_mm=0.05)
join("arm_shaft", "chassis", "shaft", "3 mm steel rod turns in the two printed deck bosses, 0.15 mm clearance per side", clearance_mm=0.15)
join("battery", "baseplate", "interlock", "pack stands between the base plate posts with the ESC directly above it", mechanical_key=True)
join("esc", "baseplate", "interlock", "board rests on four base plate posts and is held down by the arm motor pocket walls", mechanical_key=True)
join("switch", "lid", "interlock", "switch body sits in a printed lid pocket, the chassis deck closes it from below", mechanical_key=True)

# ---- wires ----
for wid, a, c, awg, kind in (("w_bat_sw", "battery.xt30", "switch.in", 22, "power"), ("w_sw_esc", "switch.out", "esc.bat", 22, "power"),
                             ("w_drive_r", "esc.m1", "drive_r.terminals", 26, "motor"), ("w_drive_l", "esc.m2", "drive_l.terminals", 26, "motor"),
                             ("w_arm", "esc.wpn", "arm_motor.terminals", 26, "motor")):
    wires.append({"id": wid, "from": a, "to": c, "awg": awg, "kind": kind, "slack_mm": 10})

photos = [{"image": f"reference/stronghold.aws{n}.webp", "mask": f"reference/stronghold.aws{n}_mask.png", "view": "iso", "approximate": True}
          for n in (72, 74, 76)]
spec = {"name": "stronghold", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller", "generator": "make_spec.py",
        "proven_design": {"robot": "Stronghold (AWS 72, 74, 76)", "source": "https://aws.fandom.com/wiki/Stronghold"},
        "reference_copy": {"robot": "Stronghold", "source": "AWS wiki photos aws72, aws74, aws76"},
        "gears": [{"a": "pinion", "b": "arm_gear", "teeth_a": P.PINION_N, "teeth_b": P.GEAR_N, "module": P.GEAR_M}],
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150}],
        "reference": photos, "teardown": [{"parts": [f"drive_{t}", f"hub_{t}", f"wheel_{t}"], "dir": [0, 0, -1], "reason": "motor with its wheel drops out of the open belly"}
                     for t in "rl"] + [{"parts": ["arm_motor", "pinion"], "dir": [0, 0, -1], "reason": "arm motor with its pinion drops out of the open belly"}], "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps}
(HERE / "spec.json").write_text(json.dumps(spec, indent=1))


# ---- the build in photo aws72: nose bar under the plate, arms lifted ----
def aws72(base):
    v = copy.deepcopy(base)
    for p in v["parts"]:
        prm = p.get("shape", {}).get("params", {})
        if prm.get("part") in ("arms", "gear", "pinion"):
            prm["swing_deg"] = P.AWS72_SWING
        if prm.get("part") == "baseplate":
            prm["nose"] = True
        if p["id"] == "arms":
            p["joint"]["max"] -= P.AWS72_SWING
        if p["id"] == "pinion":
            p["joint"]["min"] += P.AWS72_SWING * P.GEAR_N / P.PINION_N
    return v


(HERE / "spec_aws72.json").write_text(json.dumps(aws72(spec), indent=1))
print(len(parts), "parts", len(fasteners), "screws")
