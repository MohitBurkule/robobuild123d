"""Emit robots/baphomet/spec.json from src/baphomet/params.py. Run from the repo root: python robots/baphomet/make_spec.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..")), os.path.join(HERE, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from robot.cad.holes import hole_plan  # noqa: E402

from baphomet import params as P  # noqa: E402
from baphomet.parts import host  # noqa: E402
from baphomet.screws import SIDES, table, tool  # noqa: E402

BLACK, SOOT, STEEL, SILVER, WEAVE, GREY = "#1c1d20", "#26272b", "#b9bec2", "#d3d6d8", "#8c1d2c", "#6d7173"
SEEN = "replica: the real Baphomet's weapon motor sits open between the arms (reference/baphomet.aws77.webp)"
RIGHT, LEFT = SIDES[0][1], SIDES[1][1]
parts, conns, overlaps = [], [], []


def r4(v):
    return [round(float(x), 4) for x in v]


def made(id, kind, material, process, color, label, **kw):
    parts.append({"id": id, "kind": kind, "material": material, "process": process, "color": color, "label": label,
                  "shape": {"type": "model", "file": "src/build_baphomet.py", "params": {"part": id}},
                  "at": [0, 0, 0], "rot": [0, 0, 0], "rotates_with": "fixed", **kw})


def cots(id, kind, catalog, at, rot=(0, 0, 0), **kw):
    parts.append({"id": id, "kind": kind, "catalog": catalog, "at": r4(at), "rot": r4(rot), "rotates_with": "fixed", **kw})


def connect(a, b, method, reason, **kw):
    conns.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def spin(id, at):
    return {"kind": "revolute", "axis": [1, 0, 0], "pivot": r4(at), "min": 0, "max": 360, "default": 0}


AXLE = (0, P.AXIS_Y, P.AXIS_Z)
ROTOR = {"rotates_with": "ring_r", "parent": "ring_r"}      # rotor parts are drawn in the weapon's own frame

# ---- chassis
made("tub", "structure", "asa", "fdm", SOOT, "black tub: box for the electronics, front rail, four webs with the guard's screw lugs", print_orientation="+z", solid_fraction=1.0)
made("plate", "plate", "cf_plate", "laser", WEAVE, "red and black carbon top plate with the Sigil of Baphomet, window over the power switch")
made("guard", "armor", "asa", "fdm", BLACK, "black skirt round the tub in five flat panels, leaning out towards the floor, open at the drum", print_orientation="+z", solid_fraction=1.0)
connect("plate", "tub", "screw", "four M2 screws come up through the tub's posts, nuts on top clamp the plate on the posts and walls")
connect("guard", "tub", "screw", "eight M2 screws through the skirt's sides into the lugs of the four webs")
for s, n in SIDES:
    made(f"arm_{n}", "structure", "asa", "fdm", BLACK, "black horn-shaped weapon arm, printed flat; its tongue lies inside the tub's side wall", solid_fraction=1.0,
         print_orientation="-x" if s > 0 else "+x")
    connect(f"arm_{n}", "tub", "screw", "two M2 screws into the end of the front wall and two through the side wall into the tongue")
    connect("guard", f"arm_{n}", "screw", "one M2 screw through the front lip into the lug on the arm")
    made(f"spike_{n}", "fork", "titanium", "waterjet", SILVER, "thin needle spike, 1.5 mm grade 5 titanium")
    connect(f"spike_{n}", f"arm_{n}", "screw", "two M2 screws with nuts clamp the spike's root flat on the arm's inner face")

# ---- weapon
made("ring_r", "weapon", "titanium", "waterjet", SILVER, "one-tooth ring cut from 2 mm grade 5 titanium, a hump opposite the tooth balances it", hardened=True,
     at=r4(AXLE), rotates_with="ring_r", joint=spin("ring_r", AXLE),
     weapon={"kind": "drum", "spin_axis": [1, 0, 0], "teeth": 2, "cells": 2, "reduction": 1.0, "motor": "wmotor_stator", "supported_both_ends": True})
made("ring_l", "weapon", "titanium", "waterjet", SILVER, "second one-tooth ring, same cut part", hardened=True, **ROTOR)
made("drum", "other", "asa", "fdm", BLACK, "black drum body between the rings: shell, four ribbed tubes round the tie screws", print_orientation="-x", solid_fraction=1.0, **ROTOR)
made("cup", "other", "asa", "fdm", BLACK, "black end cup that carries the drum's outline up to the left arm", print_orientation="-x", solid_fraction=1.0, **ROTOR)
made("axle", "shaft", "titanium", "turned", STEEL, "turned stub axle: 4 mm journal and a flange under the heads of the four tie screws", secondary_ops=["drilled"], **ROTOR)
made("bearing", "bearing", "steel", "cots", STEEL, "MF84 flanged ball bearing in the left arm", stock="MF84 4 x 8 x 3, 9.2 flange", designation="MF84")
cots("wmotor_stator", "weapon_motor", "dys_be1806_2300kv__fixed", (P.WMOTOR_X, *AXLE[1:]), (P.WMOTOR_TURN, 180, 0), color=SILVER, exposed=True, exposed_reason=SEEN)
cots("wmotor_bell", "other", "dys_be1806_2300kv__bell", (P.WMOTOR_X, 0, 0), (0, 180, 0), color=SILVER, role="rotor", exposed=True, exposed_reason=SEEN, **{**ROTOR})
connect("ring_r", "wmotor_bell", "screw", "four M2 tie screws clamp ring, drum, ring, cup and axle flange on the bell's end face")
connect("ring_l", "ring_r", "screw", "same four tie screws run through both rings, the drum body between them takes the clamp load")
connect("drum", "ring_r", "screw", "clamped between the two rings by the four tie screws in its tubes")
connect("cup", "ring_l", "screw", "its floor is clamped between ring and axle flange by the four tie screws")
connect("axle", "ring_l", "screw", "flange clamped under the four tie screw heads, square to the axis")
connect("axle", "bearing", "shaft", "4 mm journal runs in the inner race, its shoulder stops against the race")
connect("bearing", "arm_l", "press_fit", "outer race pressed into the left arm from outside, the flange seats on the arm's face", interference_mm=0.05)

# ---- drive
for s, n in SIDES:
    cots(f"drive_{n}", "motor", "bbb_n10_1000rpm", (s * P.MOTOR_X, P.WHEEL_Y, P.WHEEL_R), (0, 0, 0 if s > 0 else 180))
    made(f"hub_{n}", "other", "asa", "fdm", BLACK, "black printed hub, windowed web, D-bore", print_orientation="+x", rotates_with=f"hub_{n}", role="hub",
         joint=spin(f"hub_{n}", (0, P.WHEEL_Y, P.WHEEL_R)))
    made(f"wheel_{n}", "wheel", "tpu", "fdm", GREY, "grey ribbed soft tyre stretched over the hub", print_orientation="+x", tyre_of=f"hub_{n}", parent=f"hub_{n}",
         solid_fraction=1.0)
    parts[-1]["rotates_with"] = f"hub_{n}"
    connect(f"drive_{n}", "tub", "screw", "two M1.6 screws through the side wall into the gearbox face")
    connect(f"hub_{n}", f"drive_{n}", "press_fit", "D-bore pushed on the gearbox D-shaft, the flat carries the torque, a drop of Loctite keeps it on", interference_mm=0.05,
            mechanical_key=True)
    connect(f"wheel_{n}", f"hub_{n}", "press_fit", "tyre printed 1 mm undersize and stretched over the rim, bonded with contact adhesive", interference_mm=0.3)
    overlaps.append({"a": f"drive_{n}", "b": f"hub_{n}", "max_depth_mm": 0.6, "reason": "the catalogue draws the motor's D-shaft fixed; it turns with the hub"})

# ---- electronics
FLOOR = P.IN_Z + P.PAD
cots("battery", "battery", "palmpower_2s_180_45c", (*P.BAT["at"], FLOOR + P.BAT["size"][2] / 2), (0, 0, 180), retained="strap",
     retained_reason="hook-and-loop strap round the pack through the floor ribs")
connect("battery", "tub", "velcro", "hook-and-loop patch under the pack, printed ribs on all sides take the side loads", mechanical_key=True)
cots("rx", "esc", "bbb_malenki_nano", (*P.RX["at"], FLOOR + P.RX["size"][2] / 2), retained="adhesive", retained_reason="bonded flat to the floor with neutral-cure silicone")
connect("rx", "tub", "tape", "foam pad on the floor between printed ribs; the board weighs 2.3 g", mechanical_key=True)
cots("wesc", "esc", "bbb_ant_esc", (*P.WESC["at"], FLOOR + P.WESC["size"][2] / 2), (0, 0, 0), retained="adhesive", retained_reason="bonded flat to the floor with neutral-cure silicone")
connect("wesc", "tub", "tape", "foam pad on the floor between printed ribs; the board weighs 3 g", mechanical_key=True)
sz = P.PLATE_Z - P.SWITCH_LEVER - P.SWITCH_SIZE[2] / 2
cots("switch", "switch", "switch_slide_12x4", (*P.SWITCH_AT, sz), tool_free=True, marked=True, off_dir=[-1, 0, 0], retained="adhesive", label="ON | OFF slide switch under the window in the plate",
     retained_reason="bonded in its printed cradle; the plate closes the cradle from above")
connect("switch", "tub", "glue", "body bonded between the two posts of its cradle, the bolted plate keeps it from lifting", mechanical_key=True)

fasteners = []
for fid, f in table().items():
    rec, nut = tool(f)[1], f["thread"]
    if f["into"] == "nut":
        rec = hole_plan(f["at"], f["axis"], f["size"], f["head"], "nut", grip=f["grip"], cbore=f["cbore"])[1]
        rec.hole["nut_fit"] = "surface"
    fasteners.append(rec.to_spec(fid, through=f["through"], threads_into=nut, tool=f["tool"], removable=True, **f["extra"]))
    d = f["axis"]
    turn = (0, math.degrees(math.atan2(d[0], d[2])), 0)
    if f["into"] == "insert":
        cots(nut, "insert", "heatset_m2", [a + v * (f["grip"] + rec.hole["insert_len"] / 2) for a, v in zip(f["at"], d)], turn, retained="press_fit")
        connect(nut, host(nut), "press_fit", "brass insert melted into its bore with a soldering iron, knurls bite the plastic", interference_mm=0.1)
    if f["into"] == "nut":
        cots(nut, "nut", "nut_m2", [a + v * (f["grip"] + P.GAP + P.NUT_H / 2) for a, v in zip(f["at"], d)], turn)
        connect(nut, f["through"][-1], "screw", "M2 nut on the end of its screw, threadlocked, clamps the stack against the part under it")

HOT = "the motor's own leads leave its base behind the bell skirt, as sold, and run back along the arm"
SKIP, OVER, REAR = 10, P.BAT["at"][1], -20.0
high = FLOOR + P.BAT["size"][2] + 3.5
wx, wz = (sum(v) / 2 for v in P.LEAD_WINDOW)
wires = [
    ("w_bat_sw", "battery.jst_rcy", "switch.in", 22, "power", {}),
    ("w_sw_rx", "switch.out", "rx.bat", 24, "power", {}),
    ("w_sw_wesc", "switch.out", "wesc.bat", 22, "power", {}),
    ("w_sig", "rx.wpn", "wesc.rx", 30, "signal", {}),
    ("w_m_r", "rx.m1", f"drive_{RIGHT}.terminals", 28, "motor", {}),
    ("w_m_l", "rx.m2", f"drive_{LEFT}.terminals", 28, "motor", {}),
    ("w_phase", "wesc.motor", "wmotor_stator.phases", 24, "motor", {"count": 3, "rotor_ok": HOT, "via": [r4((wx, P.RAIL_Y0, wz)), r4((wx + 1, P.TUB_FRONT + 2, wz))]}),
]
wires = [{"id": i, "from": a, "to": b, "awg": g, "kind": k, "slack_mm": SKIP, **kw} for i, a, b, g, k, kw in wires]

spec = {
    "name": "baphomet", "profile": "aws2025", "robot_type": "drum", "locomotion": "roller", "generator": "make_spec.py", "can_run_inverted": False,
    "proven_design": {"robot": "Baphomet (AWS 74, 76, 77)", "source": "AWS wiki photos, reference/"},
    "reference_copy": {"robot": "Baphomet", "source": "AWS wiki photos aws74, aws76 and aws77"},
    "reference": [{"image": f"reference/baphomet.{n}.webp", "mask": f"reference/baphomet.{n}_mask.png", "view": "iso", "approximate": True} for n in ("aws74", "aws76", "aws77")],
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2, "indicator": "status LED of the Malenki Nano receiver, seen through the switch window"},
    "sim": {"forward": [0, 1], "strategy": "spinner", "drive": {"max_rad_s": 105, "torque_Nm": 0.03}, "weapon": {"rpm": 14000, "torque_Nm": 0.03, "spin": 1},
            "danger": [{"deg": 0, "half_deg": 40, "reach_mm": 55}], "battery": {"cells": 2, "mAh": 180, "r_int_ohm": 0.1}},
    "weapon_lock": {"type": "external_pin", "note": "pit lock bar pushed across both arms in front of the rings' teeth; pulled before the fight"},
    "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": conns, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
    f.write("\n")
print(len(parts), "parts", len(fasteners), "screws")
