"""Write robots/pantherk/spec.json from src/pantherk/params.py.  Run: python3 robots/pantherk/make_spec.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..")), os.path.join(HERE, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from pantherk import params as P  # noqa: E402
from pantherk import parts as PP  # noqa: E402

PHOTOS = ("aws66", "aws67", "aws68")
ORIGIN = [0.0, 0.0, 0.0]
BLUE, BLACK, TYRE = "#1f78d8", "#1c1d20", "#26272a"


def r3(p):
    return [round(float(v), 4) for v in p]


def made(id, kind, material, up, color, label, part=None, at=ORIGIN, process="fdm", **kw):
    p = {"id": id, "kind": kind, "material": material, "process": process,
         "shape": {"type": "model", "file": "src/build_pantherk.py", "params": {"part": part or id}},
         "at": r3(at), "rot": ORIGIN, "color": color, "label": label, **kw}
    if up:
        p["print_orientation"] = up
    return p


def bought(id, kind, cat, at, rot, label, **kw):
    return {"id": id, "kind": kind, "catalog": cat, "at": r3(at), "rot": rot, "label": label, **kw}


def screw(id, at, d, through, insert, length, grip):
    return {"id": id, "designation": f"M2x{length}", "material": "steel", "at": r3(at), "dir": d, "through": [through],
            "threads_into": insert, "tool": "hex1.3", "removable": True, "head": "button",
            "hole": {"d": 2.0, "clearance_d": 2 * P.SCREW_R, "into": "insert", "side": "head", "length": float(length),
                     "head": "button", "head_std": "ISO 7380-1", "head_dk": 2 * P.HEAD_R, "head_k": P.HEAD_H, "grip": grip,
                     "insert_d": 2 * P.BORE_R, "insert_len": P.INSERT_L}}


def make(front="wedgelets", spec_name="Pantherk II"):
    """The whole spec for one build: `front` is the bolted-on front block; the photos of each build are in REFERENCE.json."""
    prongs = front == "wedgelets"
    blue = BLUE if prongs else "#ece6d6"
    parts = [
        made("tub", "structure", "petg", "+z", blue, "blue PETG tub: motor cradles, side pods, screw bosses, switch tray"),
        made("lid", "armor", "petg", "-z", BLACK, "black lid: motor / battery / ESC hold-down pads, switch slot, two front tabs"),
        made("picture", "other", "petg", "-z", "#7d5650", "panther-man picture panel, colour change in the lid print",
             fused_with="lid"),
        made(front, "wedge", "petg", "+y", blue,
             "screw-on front block with two hollow ramp prongs" if prongs else "screw-on full-width name-plate wedge"),
        made("side_guard", "armor", "petg", "+x", blue, "side guard outside the right wheels, bolted to the side pod and the prong lug"),
    ]
    fasteners, connections, allow = [], [], []


    def insert(id, at, rot, where, host="tub"):
        parts.append(bought(id, "insert", P.INSERT_ID, at, rot, f"M2 heat-set in the {where}", retained="press_fit"))
        connections.append({"a": id, "b": host, "method": "press_fit", "interference_mm": P.PRESS,
                            "reason": f"brass heat-set melted into its {where} boss; knurls key it against pull-out and spin"})
        allow.append({"a": id, "b": host, "max_depth_mm": 0.2, "reason": f"knurls of {id} sink into its undersize {where} bore"})


    for i, (x, y) in enumerate(P.LID_SCREWS):
        insert(f"ins_lid{i}", (x, y, P.LID_Z0 - P.INSERT_L / 2), ORIGIN, "lid screw")
        fasteners.append(screw(f"s_lid{i}", (x, y, P.TUB_Z1), [0, 0, -1], "lid", f"ins_lid{i}", 5, P.LID_T))
    for i, x in enumerate(P.FRONT_SCREW_X):
        insert(f"ins_front{i}", (x, P.FRONT_Y0 - P.INSERT_L / 2, P.FRONT_SCREW_Z), [90, 0, 0], "front wall")
        grip = P.BLOCK_T
        fasteners.append(screw(f"s_front{i}", (x, P.FRONT_Y0 + grip, P.FRONT_SCREW_Z), [0, -1, 0], front, f"ins_front{i}",
                               8, grip))
    for i, (y, z) in enumerate(P.GUARD_SCREWS):
        host, where = (front, "front block lug") if y else ("tub", "side pod")
        insert(f"ins_guard{i}", (P.GUARD_X0 - P.INSERT_L / 2, y, z), [0, 90, 0], where, host)
        grip = P.GUARD_T - P.HEAD_H
        fasteners.append(screw(f"s_guard{i}", (P.GUARD_X0 + grip, y, z), [-1, 0, 0], "side_guard", f"ins_guard{i}", 5, grip))

    for end, y in (("f", P.AXLE_Y), ("r", -P.AXLE_Y)):
        for tag, s in (("r", 1), ("l", -1)):
            m, w = f"motor_{end}{tag}", f"wheel_{end}{tag}"
            parts.append(bought(m, "motor", P.MOTOR_ID, (s * P.MOTOR_X, y, 0), [0, 0, 0 if s > 0 else 180],
                                "N10 gearmotor in its printed cradle, clamped by the lid pad", retained="press_fit"))
            parts.append(made(w, "wheel", "tpu", "-x" if s > 0 else "+x", TYRE, "one-piece TPU gear-tread wheel, D bore",
                              part=f"wheel_{tag}", at=(s * P.WHEEL_X, y, 0)))
            connections.append({"a": m, "b": w, "method": "press_fit", "interference_mm": 0.1, "mechanical_key": True,
                                "reason": "TPU D bore stretched over the 3 mm D shaft: the flat carries the drive torque and "
                                          "the grip keeps the wheel on"})
            allow.append({"a": m, "b": w, "max_depth_mm": 0.6, "reason": f"{w} turns with the shaft of {m}: a full-turn sweep of the D bore crosses the "
                                                                        "standing D shaft model"})
            connections.append({"a": m, "b": "tub", "method": "interlock", "mechanical_key": True,
                                "reason": "cradle ribs, rails and rear stop hold the motor on five sides, the screwed lid's pad "
                                          "closes the top"})

    floor = P.IN_Z
    parts += [
        bought("battery", "battery", P.BATTERY_ID, (P.BAT_X, 0, floor + P.BAT_H / 2), [0, 0, 90],
               "2S 180 mAh LiPo between the axles, under the lid pad", retained="pocket"),
        bought("esc", "esc", P.ESC_ID, (P.ESC_X, 0, floor + P.ESC_H / 2), [0, 0, 90],
               "Malenki Nano receiver + dual ESC, under the lid pad", retained="pocket"),
        bought("switch", "switch", P.SWITCH_ID, (P.SW_X, P.SW_Y, P.SW_Z), [0, 0, 90],
               "slide switch in its tray under the lid slot, marked ON / OFF", retained="press_fit", tool_free=True,
               marked=True, off_dir=[0, -1, 0]),
    ]
    connections += [
        {"a": "battery", "b": "tub", "method": "interlock", "mechanical_key": True,
         "reason": "drops into a printed ring on the floor; the pad under the screwed lid closes it from above"},
        {"a": "esc", "b": "tub", "method": "interlock", "mechanical_key": True,
         "reason": "drops into a printed ring on the floor; the pad under the screwed lid closes it from above"},
        {"a": "switch", "b": "tub", "method": "press_fit", "interference_mm": 0.05,
         "reason": "switch body pushed into its snug printed tray and shut in by the screwed lid"},
    ]
    (ly, lz), (dy, dz) = PP.lip_screw()
    tilt = math.degrees(math.atan2(dy, -dz))            # screw axis leans back from straight down, about X
    for tag, s in (("r", 1), ("l", -1)) if prongs else ():
        parts.append(made(f"lip_{tag}", "wedge", "pc", None, "#dfe8f5", "clear 0.5 mm lip where the photo has clear tape",
                          process="sheet_bent"))
        for i, dx in enumerate((-P.LIP_SCREW_DX, P.LIP_SCREW_DX)):
            x = s * (P.PRONG_IN + (P.PRONG_W - P.NOSE_IN) / 2 + dx)
            host = f"ins_lip_{tag}{i}"
            mid = P.INSERT_L / 2
            insert(host, (x, ly + mid * dy, lz + mid * dz), [tilt, 0, 0], "prong", front)
            fasteners.append(screw(f"s_lip_{tag}{i}", (x, ly - P.LIP_T * dy, lz - P.LIP_T * dz), r3([0, dy, dz]),
                                   f"lip_{tag}", host, 4, P.LIP_T))

    wires = [
        {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 22, "kind": "power", "slack_mm": 8.0},
        {"id": "w_sw_esc", "from": "switch.out", "to": "esc.bat", "awg": 22, "kind": "power", "slack_mm": 8.0},
    ]
    for end, port in (("r", "m2"), ("l", "m1")):
        for e in ("f", "r"):
            wires.append({"id": f"w_m_{e}{end}", "from": f"esc.{port}", "to": f"motor_{e}{end}.terminals", "awg": 26,
                          "kind": "motor", "slack_mm": 6.0})

    spec = {
        "name": spec_name,
        "profile": "aws2025",
        "robot_type": "wedge",
        "locomotion": "wheeled",
        "can_run_inverted": True,
        "proven_design": {"robot": "Pantherk II", "source": "AWS 66-68 photos, https://aws.fandom.com/wiki/Pantherk"},
        "sim": {"forward": [0, 1], "strategy": "pusher"},
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "claims": [
            {"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
            {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0},
        ],
        "reference": [{"image": f"reference/pantherk_ii.{n}.webp", "mask": f"reference/pantherk_ii.{n}_mask.png",
                       "view": "iso", "approximate": True} for n in PHOTOS],
        "parts": parts,
        "fasteners": fasteners,
        "wires": wires,
        "connections": connections,
        "allow_overlap": allow,
        "notes": "Generated by make_spec.py from src/pantherk/params.py; edit those, not this file.",
    }
    return spec


BUILDS = {"spec.json": {}, "spec_nameplate.json": {"front": "nameplate_wedgelet", "spec_name": "Pantherk II (AWS 66 build)"}}


if __name__ == "__main__":
    for file, build in BUILDS.items():
        spec = make(**build)
        with open(os.path.join(HERE, file), "w", encoding="utf-8") as f:
            json.dump(spec, f, indent=1)
        print(f"{file}: {len(spec['parts'])} parts, {len(spec['fasteners'])} screws, {len(spec['wires'])} wires")
