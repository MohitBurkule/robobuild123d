"""Emit robots/beater_griffin/spec.json from src/griffin/params.py. Run from the repo root: python robots/beater_griffin/make_spec.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..")), os.path.join(HERE, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from griffin import params as P  # noqa: E402
from griffin.parts import host  # noqa: E402
from griffin.screws import SIDES, table, tool  # noqa: E402

WHITE, FROST, ORANGE, BLACK, STEEL, PURPLE, RED = "#ece6ee", "#f4f4ee", "#f58220", "#1c1d20", "#a9b0b2", "#b0309c", "#c22536"
EXPIRES = " [expires 2027-12-23]"
SEEN = "replica: the real Beater Griffin's weapon motor sits open between the cheeks (reference/beater_griffin.aws67.webp)"
parts, conns, overlaps = [], [], []


def r4(v):
    return [round(float(x), 4) for x in v]


def made(id, kind, material, process, color, label, **kw):
    parts.append({"id": id, "kind": kind, "material": material, "process": process, "color": color, "label": label,
                  "shape": {"type": "model", "file": "src/build_griffin.py", "params": {"part": id}},
                  "at": [0, 0, 0], "rot": [0, 0, 0], "rotates_with": "fixed", **kw})


def cots(id, kind, catalog, at, rot=(0, 0, 0), **kw):
    parts.append({"id": id, "kind": kind, "catalog": catalog, "at": r4(at), "rot": r4(rot), "rotates_with": "fixed", **kw})


def connect(a, b, method, reason, **kw):
    conns.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def overlap(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": reason + EXPIRES})


def spin(id, at):
    return {"kind": "revolute", "axis": [1, 0, 0], "pivot": r4(at), "min": 0, "max": 360, "default": 0}


AXLE = (0, P.AXIS_Y, P.AXIS_Z)
ROTOR = {"rotates_with": "beater", "parent": "beater"}      # rotor parts are drawn in the beater's own frame

# ---- body and pods
made("body", "structure", "asa", "fdm", WHITE, "white tub: floor and walls, open slots for the gearmotors", print_orientation="+z")
for s, n in SIDES:
    made(f"cheek_{n}", "structure", "asa", "fdm", WHITE, "white weapon cheek, printed flat; its tongue runs through the front wall and bolts inside the tub",
         print_orientation="+x" if s > 0 else "-x", solid_fraction=1.0)
    connect(f"cheek_{n}", "body", "interlock", "tongue slides through a slot in the front wall and lies flat on the tub's side wall, three screws clamp it")
made("lid", "structure", "asa", "fdm", FROST, "white lid with a sloped tail over the back, four socket screws, hole for the red power link, two shutter tabs over the motor slots", print_orientation="-z", solid_fraction=1.0)
for s, n in SIDES:
    made(f"pod_{n}", "armor", "asa", "fdm", ORANGE, "orange wheel guard and cheek armour, hollow from below, skid leg at the nose", print_orientation="+y")

# ---- weapon
made("beater", "weapon", "steel", "cnc", STEEL, "two-bar beater milled from one steel block: two striking bars, two cross webs, one window",
     at=r4(AXLE), rot=[P.BEATER_POSE, 0, 0], rotates_with="beater",
     weapon={"kind": "drum", "spin_axis": [1, 0, 0], "teeth": 2, "cells": 2, "reduction": 1.0, "motor": "wmotor_stator",
             "supported_both_ends": True},
     joint=spin("beater", AXLE))
for id, kind, color, label, stock in (
        ("axle", "shaft", STEEL, "turned stub axle: 4 mm journal, end screwed and locked into the beater's web", None),
        ("spacer", "other", BLACK, "black collar between the beater and the bearing's inner race", None)):
    made(id, kind, "steel" if kind == "shaft" else "aluminium", "turned", color, label)
    parts[-1].update(ROTOR)
parts[-1]["volume_mm3"] = round(math.pi * (P.SPACER_R ** 2 - (P.AXLE_R + P.GAP) ** 2) * (P.BEATER_X0 + P.CHEEK_IN - 2 * P.GAP), 1)
made("bearing", "bearing", "steel", "cots", STEEL, "MR84 ball bearing pressed in the left cheek", stock="MR84 4 x 8 x 3", designation="MR84")
cots("wmotor_stator", "weapon_motor", "bbb_be1806_2300kv__fixed", (P.WMOTOR_X, *AXLE[1:]), (0, 180, 0), color=PURPLE, exposed=True, exposed_reason=SEEN)
cots("wmotor_bell", "other", "bbb_be1806_2300kv__bell", (P.WMOTOR_X, 0, 0), (45, 180, 0), color=PURPLE, role="rotor", exposed=True, exposed_reason=SEEN)
parts[-1].update(ROTOR)
connect("beater", "wmotor_bell", "screw", "two M2 screws clamp the near web flat on the bell's end face")
connect("axle", "beater", "press_fit", "stub's end is threaded into the web and locked with Loctite 638", interference_mm=0.05)
connect("axle", "spacer", "press_fit", "collar clamped between the web and the bearing's inner race by the stub", interference_mm=0.05)
connect("axle", "bearing", "shaft", "4 mm journal in the inner race, held by the stub's head outside and the collar inside")
connect("bearing", "cheek_l", "press_fit", "outer race pressed into the left cheek from the weapon side against a lip; the collar on the stub keeps it in", interference_mm=0.05)

# ---- drive
for s, n in SIDES:
    turn = (0, 0, 0 if s > 0 else 180)
    cots(f"drive_{n}", "motor", "bbb_n10_1000rpm", (s * P.MOTOR_X, P.WHEEL_Y, P.WHEEL_R), turn)
    made(f"hub_{n}", "other", "asa", "fdm", ORANGE, "printed wheel hub, D-bore", print_orientation="+x", rotates_with=f"hub_{n}", role="hub",
         joint=spin(f"hub_{n}", (0, P.WHEEL_Y, P.WHEEL_R)))
    made(f"wheel_{n}", "wheel", "tpu", "fdm", BLACK, "ribbed soft tyre stretched over the hub", print_orientation="+x", tyre_of=f"hub_{n}",
         parent=f"hub_{n}", solid_fraction=1.0)
    parts[-1]["rotates_with"] = f"hub_{n}"
    connect(f"hub_{n}", f"drive_{n}", "press_fit", "D-bore pushed on the gearbox D-shaft, the flat carries the torque, a drop of Loctite keeps it on",
            interference_mm=0.05, mechanical_key=True)
    connect(f"wheel_{n}", f"hub_{n}", "press_fit", "tyre printed 1 mm undersize and stretched over the rim, bonded with contact adhesive", interference_mm=0.3)
    overlap(f"drive_{n}", f"hub_{n}", 0.6, "the catalogue draws the motor's D-shaft fixed; it turns with the hub")

# ---- electronics
cots("battery", "battery", "tattu_2s_300_75c_hv", (*P.BAT["at"], P.IN_Z + P.PAD + P.BAT["size"][2] / 2), retained="strap",
     retained_reason="hook-and-loop strap round the pack through the floor ribs" + EXPIRES)
connect("battery", "body", "velcro", "hook-and-loop patch under the pack, printed ribs on all sides take the side loads", mechanical_key=True)
cots("rx", "esc", "bbb_malenki_nano", (*P.RX["at"], P.IN_Z + P.PAD + P.RX["size"][2] / 2), retained="adhesive",
     retained_reason="bonded flat to the floor with neutral-cure silicone" + EXPIRES)
connect("rx", "body", "tape", "foam pad on the floor between printed ribs; the board weighs 2.3 g", mechanical_key=True)
cots("wesc", "esc", "bbb_ant_esc", (*P.WESC["at"], P.IN_Z + P.PAD + P.WESC["size"][2] / 2), retained="adhesive",
     retained_reason="bonded flat to the floor with neutral-cure silicone" + EXPIRES)
connect("wesc", "body", "tape", "foam pad on the floor between printed ribs; the board weighs 3 g", mechanical_key=True)
cots("link", "switch", "link_jst_rcy", (*P.LINK["at"], P.LINK["z"]), tool_free=True, marked=True, off_dir=[0, 0, 1], retained="press_fit",
     label="ON / OFF removable power link in the lid, pull the red plug to switch off")
connect("link", "lid", "press_fit", "socket half pushed into the lid's hole and sealed with hot glue; only the plug half pulls out", interference_mm=0.05)

fasteners = []
for fid, f in table().items():
    rec = tool(f)[1]
    fasteners.append(rec.to_spec(fid, through=f["through"], threads_into=f["thread"], tool=f["tool"], removable=True, **f["extra"]))
    if f["into"] == "insert":
        d = f["axis"]
        at = [a + v * (f["grip"] + rec.hole["insert_len"] / 2) for a, v in zip(f["at"], d)]
        cots(f["thread"], "insert", "heatset_m2", at, (0, math.degrees(math.atan2(d[0], d[2])), 0), retained="press_fit")
        connect(f["thread"], host(f["thread"]), "press_fit", "brass insert melted into its bore with a soldering iron, knurls bite the plastic", interference_mm=0.1)

yb = P.AXIS_Y - P.WMOTOR_LEAD
zl = P.LEAD_Z
xo = (P.CHEEK_IN + P.LEAD_SKIN + P.TONGUE_X1) / 2
yw = sum(P.LEAD_IN_Y) / 2
PHASE_OK = "the motor's own leads leave its base behind the bell skirt, as sold, and turn at once into the slot through the cheek" + EXPIRES
wires = [
    ("w_bat_link", "battery.jst_ph", "link.in", 22, "power", {}),
    ("w_link_rx", "link.out", "rx.bat", 24, "power", {}),
    ("w_link_wesc", "link.out", "wesc.bat", 22, "power", {}),
    ("w_sig", "rx.wpn", "wesc.rx", 30, "signal", {}),
    ("w_m_r", "rx.m1", "drive_r.terminals", 28, "motor", {}),
    ("w_m_l", "rx.m2", "drive_l.terminals", 28, "motor", {}),
    ("w_phase", "wesc.motor", "wmotor_stator.phases", 24, "motor",
     {"count": 3, "rotor_ok": PHASE_OK, "via": [r4((P.CHEEK_IN - 2, yw, zl)), r4((xo, yw, zl)), r4((xo, yb - P.LEAD_H / 2, zl))]}),
]
wires = [{"id": i, "from": a, "to": b, "awg": g, "kind": k, "slack_mm": 10, **kw} for i, a, b, g, k, kw in wires]

spec = {
    "name": "beater griffin", "profile": "aws2025", "robot_type": "drum", "locomotion": "roller", "generator": "make_spec.py",
    "can_run_inverted": False,
    "proven_design": {"robot": "Beater Griffin (AWS 67, AWS 70)", "source": "AWS wiki photos, reference/"},
    "reference_copy": {"robot": "Beater Griffin", "source": "AWS wiki photos aws67 and aws70"},
    "reference": [{"image": "reference/beater_griffin.aws67.webp", "mask": "reference/beater_griffin.aws67_mask.png", "view": "iso", "approximate": True}],
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2,
                    "indicator": "status LED of the Malenki Nano receiver, seen through the translucent lid"},
    "sim": {"forward": [0, 1], "strategy": "spinner", "drive": {"max_rad_s": 105, "torque_Nm": 0.03},
            "weapon": {"rpm": 14000, "torque_Nm": 0.03, "spin": 1}, "danger": [{"deg": 0, "half_deg": 50, "reach_mm": 55}],
            "battery": {"cells": 2, "mAh": 300, "r_int_ohm": 0.06}},
    "weapon_lock": {"type": "external_pin", "note": "pit lock bar pushed through the beater's window across both cheeks' lower edges; pulled before the fight"},
    "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": conns, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
    f.write("\n")
print(len(parts), "parts", len(fasteners), "screws")
