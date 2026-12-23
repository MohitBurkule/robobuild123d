"""Emit robots/valkyrie/spec.json from src/valkyrie/params.py. Run from the repo root: python robots/valkyrie/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..")), os.path.join(HERE, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from valkyrie import params as P  # noqa: E402
from valkyrie.screws import table, tool  # noqa: E402

GREEN, ALU, CLEAR, BLACK, WHITE, BLUE = "#2fa77a", "#b9bdc2", "#d6e4e0", "#1c1d20", "#f2f2ee", "#2146c7"
EXPIRES = " [expires 2027-12-23]"
parts, conns, overlaps = [], [], []


def r4(v):
    return [round(float(x), 4) for x in v]


def made(id, kind, material, process, color, label, **kw):
    parts.append({"id": id, "kind": kind, "material": material, "process": process, "color": color, "label": label,
                  "shape": {"type": "model", "file": "src/build_valkyrie.py", "params": {"part": id}},
                  "at": [0, 0, 0], "rot": [0, 0, 0], "rotates_with": "fixed", **kw})


def cots(id, kind, catalog, at, rot=(0, 0, 0), **kw):
    parts.append({"id": id, "kind": kind, "catalog": catalog, "at": r4(at), "rot": r4(rot), "rotates_with": "fixed", **kw})


def connect(a, b, method, reason, **kw):
    conns.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def overlap(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": reason + EXPIRES})


ROTOR = {"rotates_with": "drum", "parent": "drum"}   # rotor parts are drawn in the drum's own frame
axle = [0, P.AXIS_Y, P.AXIS_Z]

made("tray", "structure", "asa", "fdm", "#3a3d42", "printed tray: floor, wheel bulkheads, motor cradles, bays, ears for the cheek blocks",
     print_orientation="+z", solid_fraction=1.0)
made("shell", "structure", "aluminium", "sheet_bent", GREEN, "0.8 mm aluminium strip folded round the tray, open at the front")
made("lid", "armor", "pc", "sheet_bent", CLEAR, "1 mm frosted polycarbonate lid, front edge folded down, notched for the tyres")
made("clip", "structure", "aluminium", "sheet_bent", ALU, "bent strip on the tray front; two tabs lean over the lid's folded edge and hold it down")
for n in "rl":
    made(f"block_{n}", "structure", "pc", "cnc", CLEAR, "4 mm polycarbonate cheek block: carries the weapon motor base, catch bore for the rod")
    made(f"armour_{n}", "armor", "aluminium", "sheet_bent", "#1f7a58", "1 mm cheek armour, foot folded in under the motor")
made("drum", "weapon", "aluminium", "cnc", ALU, "square aluminium drum, four windows, M3 screw heads as teeth",
     weapon={"kind": "drum", "spin_axis": [1, 0, 0], "teeth": 2, "cells": 2, "reduction": 1.0, "motor": "wmotor_r_stator",
             "supported_both_ends": True},
     joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": axle, "min": 0, "max": 360, "default": 0})
parts[-1].update(rotates_with="drum", at=r4(axle), rot=[P.DRUM_POSE_DEG, 0, 0])
for n in "rl":
    made(f"cap_{n}", "other", "aluminium", "turned", ALU, "turned plug: screwed to the motor bell, pressed in the drum bore and pinned by the outer tooth screws",
         secondary_ops=["drilled", "cross_hole", "flat"], role="hub")
    parts[-1].update(ROTOR)
made("rod", "shaft", "steel", "cots", "#9aa3a8", "1.5 mm steel rod in place of both stock motor shafts, runs through the drum into both cheek blocks",
     stock="1.5 mm ground steel rod")
parts[-1].update(ROTOR)
for s, n in ((1, "r"), (-1, "l")):
    rot = (180, 0, 180) if s > 0 else (0, 0, 0)
    mid = (s * (P.BLOCK_X0 - 6.0), P.AXIS_Y, P.AXIS_Z)
    cots(f"wmotor_{n}_stator", "weapon_motor", "brotherhobby_tc1404_3800kv__fixed", mid, rot, color=BLUE, exposed=True,
         exposed_reason="replica: on the real Valkyrie both weapon motors sit open at the drum ends (reference/valkyrie.aws70.webp)")
    cots(f"wmotor_{n}_bell", "other", "brotherhobby_tc1404_3800kv__bell", (mid[0], 0, 0), (rot[0] + 45, 0, rot[2]), color=BLUE, role="rotor", exposed=True,
         exposed_reason="replica: on the real Valkyrie both weapon motors sit open at the drum ends (reference/valkyrie.aws70.webp)")
    parts[-1].update(ROTOR)
    connect("rod", f"block_{n}", "shaft", "1.5 mm rod turns free in a 2 mm catch bore: the motor bearings carry it, the cheek block takes the side load of a hit")
    connect(f"cap_{n}", "drum", "press_fit", "plug pressed in the drum bore with Loctite 638 and pinned by two M3 tooth screws tapped through both", interference_mm=0.05)
    for k in "01":
        overlap(f"s_tooth_{n}2{k}", f"cap_{n}", 0.3, "match-tapped: the M3 thread runs on from the drum wall into the plug")
    connect("rod", f"wmotor_{n}_bell", "press_fit", "rod pressed through the bell in place of the stock 1.5 mm motor shaft, retained with Loctite 638", interference_mm=0.05)
    overlap("rod", f"wmotor_{n}_bell", 0.8, "the catalogue bell is drawn with its stock 1.5 mm shaft stub; the rod replaces it")
    overlap("rod", f"wmotor_{n}_stator", 0.3, "the rod runs in the stator's own 1.5 mm bearings, drawn solid in the catalogue")

    cots(f"motor_{n}", "motor", "n10_2200rpm_6v", (s * (P.BULK_X - P.MOTOR_HALF_L - 2 * P.GAP), P.WHEEL_Y, 0), (90, 0, 0 if s > 0 else 180))
    connect(f"motor_{n}", "tray", "interlock", "gearmotor lies in the printed cradle between the bulkhead and the stop, held down by the white mount block under the lid")
    made(f"mount_{n}", "other", "petg", "fdm", WHITE, "white block straddling the gearmotor, clamped by the lid", print_orientation="-z", solid_fraction=0.5)
    connect(f"mount_{n}", "tray", "interlock", "legs drop between four printed locators on the tray and the screwed lid closes the top")
    cots(f"wheel_{n}", "wheel", "durahubs_25", (s * P.WHEEL_X, P.WHEEL_Y, 0), (0, 0, 0 if s > 0 else 180))
    parts[-1].update(rotates_with=f"wheel_{n}", joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, 0, 0], "min": 0, "max": 360, "default": 0})
    parts[-1]["joint"]["pivot"] = r4((s * P.WHEEL_X, P.WHEEL_Y, 0))
    connect(f"wheel_{n}", f"motor_{n}", "press_fit", "3 mm D-bore pushed on the gearbox D-shaft, the flat carries the torque, a drop of Loctite keeps it on",
            interference_mm=0.05, mechanical_key=True)
    overlap(f"motor_{n}", f"wheel_{n}", 0.4, "the catalogue N10 shaft is drawn round; the hub's D-flat sits on its flat")

W = P.WESC
for s, n in ((1, "r"), (-1, "l")):
    cots(f"wesc_{n}", "esc", "bbb_ant_esc", (s * W["at"][0], W["at"][1], P.FLOOR_Z + W["size"][2] / 2), (0, 0, 0 if s > 0 else 180), retained="adhesive",
         retained_reason="flat face bonded to the ASA floor with neutral-cure silicone between two printed locators" + EXPIRES)
    connect(f"wesc_{n}", "tray", "glue", "flat face bonded to the ASA floor with neutral-cure silicone between two printed locators; it carries only its own 3 g")
cots("battery", "battery", "tattu_2s_300_75c_hv", (*P.BAT["at"], P.FLOOR_Z + P.BAT["size"][2] / 2), retained="strap",
     retained_reason="snug printed bay on four sides, block under the screwed lid presses it down" + EXPIRES)
connect("battery", "tray", "interlock", "pack drops in a snug printed bay; the block under the screwed lid presses it to the floor")
made("battery_pad", "other", "tpu", "fdm", WHITE, "soft printed block between battery and lid", print_orientation="+z", solid_fraction=0.3)
connect("battery_pad", "tray", "interlock", "tongue drops in a notch of the bay wall and hooks both sides of it, the screwed lid holds it down")
cots("rx", "esc", "bbb_malenki_nano", (*P.RX["at"], P.FLOOR_Z + P.RX["size"][2] / 2), (0, 0, 90), color="#3f9b46", retained="adhesive",
     retained_reason="bonded flat to the ASA floor with neutral-cure silicone" + EXPIRES)
connect("rx", "tray", "glue", "receiver and drive ESC bonded flat to the ASA floor with neutral-cure silicone; it carries only its own 2.3 g")
cots("switch", "switch", "switch_bbb_ant_rvrn2", (*P.SWITCH_AT, P.SWITCH_SEAT_Z + 2.25), (180, 0, 0), retained="screws", marked=True, tool_free=True,
     off_dir=[1, 0, 0], label="ON / OFF slide switch, lever flush in a slot in the floor, marked underneath")

inserts = {}
fasteners = []
for fid, f in table().items():
    rec = tool(f)[1]
    kw = {"removable": True, **f["extra"]}
    fasteners.append(rec.to_spec(fid, through=f["through"], threads_into=f["thread"], tool=f["tool"], **kw))
    if str(f["thread"]).startswith("ins_"):
        L = rec.hole["insert_len"]
        d = f["axis"]
        at = [a + v * (f["grip"] + L / 2) for a, v in zip(f["at"], d)]
        import math
        ry = math.degrees(math.atan2(d[0], d[2])) if abs(d[1]) < 1e-9 else 90.0
        rz = 0.0 if abs(d[1]) < 1e-9 else math.degrees(math.atan2(d[1], d[0]))
        cots(f["thread"], "insert", "heatset_m2", at, (0, ry, rz), retained="press_fit")



def lead_path(s):
    """Through the middle of the printed tunnel, up to the height of the motor's lead exit."""
    x = s * (P.TUNNEL_X0 + P.WALL + P.EAR_X0 - P.PLAN_R) / 2
    return [r4((x, P.TRAY_WALL_Y, P.CLIP_SHELF_Z + 2.6)), r4((x, P.EAR_Y1 - 0.5, P.AXIS_Z - 1))]


PHASE_OK = ("the motor's own leads leave its 2 mm base flange 0.4 mm behind the bell skirt, as sold; they lie flat, bonded to the cheek block, "
            "and turn rearwards away from the bell" + EXPIRES)
wires = [
    dict(id="w_bat_sw", a="battery.jst_ph", b="switch.in", awg=22, kind="power"),
    dict(id="w_sw_rx", a="switch.out", b="rx.bat", awg=24, kind="power"),
    dict(id="w_sw_wr", a="switch.out", b="wesc_r.bat", awg=22, kind="power"),
    dict(id="w_sw_wl", a="switch.out", b="wesc_l.bat", awg=22, kind="power"),
    dict(id="w_sig_r", a="rx.wpn", b="wesc_r.rx", awg=30, kind="signal"),
    dict(id="w_sig_l", a="rx.wpn", b="wesc_l.rx", awg=30, kind="signal"),
    dict(id="w_m_r", a="rx.m1", b="motor_r.terminals", awg=28, kind="motor"),
    dict(id="w_m_l", a="rx.m2", b="motor_l.terminals", awg=28, kind="motor"),
    dict(id="w_ph_r", via=lead_path(1), a="wesc_r.motor", b="wmotor_r_stator.phases", awg=26, kind="motor", count=3, rotor_ok=PHASE_OK),
    dict(id="w_ph_l", via=lead_path(-1), a="wesc_l.motor", b="wmotor_l_stator.phases", awg=26, kind="motor", count=3, rotor_ok=PHASE_OK),
]
wires = [{"id": w.pop("id"), "from": w.pop("a"), "to": w.pop("b"), "slack_mm": 10, **w} for w in wires]

spec = {
    "name": "valkyrie", "profile": "aws2025", "robot_type": "drum", "locomotion": "roller", "generator": "make_spec.py",
    "can_run_inverted": False,
    "reference_copy": {"robot": "Valkyrie", "source": "AWS wiki photos aws70, aws71, aws74"},
    "reference": [{"image": f"reference/valkyrie.{p}.webp", "mask": f"reference/valkyrie.{p}_mask.png", "view": "iso", "approximate": True}
                  for p in ("aws71", "aws74")],
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2,
                    "indicator": "status LED of the Malenki Nano receiver, seen through the frosted lid"},
    "sim": {"forward": [0, 1], "strategy": "spinner", "drive": {"max_rad_s": 230, "torque_Nm": 0.015},
            "weapon": {"rpm": 24000, "torque_Nm": 0.03, "spin": 1}, "danger": [{"deg": 0, "half_deg": 60, "reach_mm": 70}],
            "battery": {"cells": 2, "mAh": 300, "r_int_ohm": 0.06}},
    "weapon_lock": {"type": "external_pin", "note": "pit lock bar dropped through a drum window, its ends bear on the two clip tabs; pulled before the fight"},
    "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": conns, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
    f.write("\n")
print(len(parts), "parts", len(fasteners), "screws")
