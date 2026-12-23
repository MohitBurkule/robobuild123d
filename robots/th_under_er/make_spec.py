"""Writes spec.json from src/th_params.py. Run: python3 robots/th_under_er/make_spec.py"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
import parts as G  # noqa: E402
import th_params as P  # noqa: E402
from robot.cad.holes import hole_plan  # noqa: E402

BLACK, BLUE, WHITE, TYRE, STEEL = "#1d1f22", "#3b28c4", "#eceef0", "#9aa3dc", "#b9bdc2"
holes, fasteners, parts, connections = {}, [], [], []


def screw(fid, at, axis, size, through, into, grip, tool="torx6", cut=None, **kw):
    """One screw: the same catalogue cutter goes through every made part of the joint."""
    extra = {k: kw.pop(k) for k in ("reason", "washer", "label") if k in kw}
    args = dict(head="button", into="tapped", grip=grip, **kw)
    _, rec = hole_plan(at, axis, size, **args)
    fasteners.append(rec.to_spec(fid, through=through, threads_into=into, tool=tool, removable=True, **extra))
    for p in cut or [*through, into]:
        if p == into:                            # the threaded part is cut from the joint face, not from the head
            face = [c + a * grip for c, a in zip(at, axis)]
            holes.setdefault(p, []).append([face, list(axis), size, {**kw, "head": "button", "into": "tapped", "side": "thread",
                                                                     "engage": float(size.split("x")[1]) - grip}])
        else:
            holes.setdefault(p, []).append([list(at), list(axis), size, {**args, "side": "head"}])


def made(pid, kind, part, material, color, orient, side=1, process="fdm", **kw):
    shape = {"type": "model", "file": "src/parts.py", "params": {"part": part, "side": side}}
    p = {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "shape": shape,
         "at": [0, 0, 0], "rot": [0, 0, 0]}
    if orient:
        p["print_orientation"] = orient
    p.update(kw)
    parts.append(p)


def bought(pid, kind, cat, at, rot=(0, 0, 0), **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cat, "at": list(at), "rot": list(rot), **kw})


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


# ---------------------------------------------------------------- made parts
made("tub", "structure", "tub", "petg", BLACK, "+z", label="black printed body tub")
made("deck", "structure", "deck", "petg", BLACK, "-z", label="black deck plate, name painted on it")
made("skid", "structure", "skid", "petg", BLACK, "+z", label="replaceable rear skid foot (hidden in every photo: our design)")
made("motor_cap", "structure", "cap", "petg", WHITE, "-z", label="white three-lug weapon motor cap")
for s, n in ((1, "r"), (-1, "l")):
    made(f"pod_{n}", "armor", "pod", "petg", BLUE, "+z", side=s, label="blue wheel pod")
    made(f"hub_{n}", "wheel_hub", "hub", "petg", BLUE, "+x" if s < 0 else "-x", side=s, rotates_with=f"wheel_{n}", label="printed dished hub, D bore")
    made(f"wheel_{n}", "wheel", "tyre", "tpu", TYRE, "+x", side=s, tyre_of=f"hub_{n}", rotates_with=f"wheel_{n}",
         label="ribbed TPU tyre")
    bought(f"motor_{n}", "motor", "bbb_n10_1000rpm", (s * P.GM_X, 0, 0), (0, 0, 0 if s > 0 else 180), rotates_with="fixed")
    join(f"motor_{n}", f"hub_{n}", "press_fit", "hub D bore pressed on the 3 mm gearmotor D shaft: the flat carries the torque, "
         "the interference holds the hub axially", interference_mm=2 * P.BORE_FIT, mechanical_key=True)
    join(f"motor_{n}", "tub", "interlock", "gearmotor drops into a printed pocket closed on all sides; the deck closes the top")
    join(f"wheel_{n}", f"hub_{n}", "press_fit", "TPU tyre stretched over the rim and trapped between two 0.8 mm lips",
         interference_mm=0.1, mechanical_key=True)

# ---------------------------------------------------------------- weapon
bought("weapon_motor_stator", "weapon_motor", "bbb_be1806_2300kv__fixed", (0, 0, P.MOTOR_Z), (0, 90, 180), rotates_with="fixed",
       ports={"phases": [-P.LEAD_UP, *G.polar(-P.LEAD_R, P.LEAD_EXIT)[::-1]]}, label="BE1806, base up under the cap, bell down")
bought("weapon_motor_can", "other", "bbb_be1806_2300kv__bell", (0, 0, P.MOTOR_Z - P.BLADE_Z), (0, 90, 180), parent="blade", role="rotor",
       label="BE1806 bell, turns with the blade")
made("blade", "weapon", "blade", "steel", STEEL, None, process="waterjet", secondary_ops=["countersink"], at=[0, 0, P.BLADE_Z], rotates_with="blade",
     label="2.5 mm steel hooked undercutter blade", joint={"kind": "revolute", "axis": [0, 0, 1], "pivot": [0, 0, P.BLADE_Z],
     "min": 0, "max": 360, "default": P.BLADE_REST},
     weapon={"kind": "bar", "motor": "weapon_motor_stator", "cells": 2, "reduction": 1.0, "spin_axis": [0, 0, 1],
             "spin_dir": "cw", "supported_both_ends": False, "teeth": 2})

made("weapon_shaft", "shaft", "shaft", "steel", STEEL, None, process="cots", parent="blade", rotates_with="blade", at=[0, 0, 0],
     shaft_of="weapon_motor_stator", stock="2 mm motor shaft", label="the BE1806's own 2 mm shaft; its stub centres the blade")
join("weapon_shaft", "weapon_motor_can", "press_fit", "the motor maker presses the shaft into the bell", interference_mm=0.02)
join("weapon_motor_stator", "weapon_shaft", "shaft", "the motor's own two ball bearings in the stator bore")
join("blade", "weapon_shaft", "shaft", "the shaft stub passes through the blade's centre hole; the four countersunk M2 screws into the bell centre it and carry the torque")

# ---------------------------------------------------------------- electronics
z_floor = P.CAV_BOT
bought("battery", "battery", "c_typical_2s_300mah_lipo_lihv_betafpv_tbs_", (*P.BAT_AT, P.BAT_FLOOR + P.BAT_H / 2 + 0.05), (0, 0, 180), retained="pocket")
bought("rx_esc", "esc", "malenki_nano", (*P.MAL_AT, z_floor + 2.5), retained="adhesive", label="Malenki Nano: receiver + 2 drive ESCs")
bought("weapon_esc", "esc", "bbb_ant_esc", (*P.WESC_AT, z_floor + 2.0), (0, 0, 180), retained="adhesive")
bought("switch", "switch", "switch_slide_12x4", (*P.SWITCH_AT, P.DECK_TOP - 2.0 - P.SWITCH_SINK), (0, 0, 90), tool_free=True, marked=True,
       retained="adhesive", label="ON / OFF painted on the deck", off_dir=[0, -1, 0])
for e, host in (("rx_esc", "tub"), ("weapon_esc", "tub"), ("switch", "deck")):
    join(e, host, "glue", "bonded with a full-face neoprene glue pad ; walls and ribs beside it take the sideways load in a hit")
join("battery", "tub", "interlock", "pack fills the bay height between tub floor and deck, printed ribs hold all four sides")

# ---------------------------------------------------------------- screws
down, top = [0, 0, -1], P.DECK_TOP
for s, n in ((1, "r"), (-1, "l")):
    for i, (x, y) in enumerate(G.screw_points()):
        screw(f"s_deck_{n}{i}", [s * x, y, top], down, "M2x8", ["deck"], "tub", P.DECK_T)
    for i, z in enumerate((P.POD_SCREW_Z, -P.POD_SCREW_Z)):
        screw(f"s_pod_{n}{i}", [s * P.POD_SCREW_X, P.POD_FRONT, z], [0, 1, 0], "M2x12", [f"pod_{n}"], "tub",
              -P.END_Y - P.POD_FRONT, washer=True)
    screw(f"s_arm_{n}", [s * P.POD_SCREW_X, P.POD_REAR, P.ARM_SCREW_Z], [0, -1, 0], "M2x12", [f"pod_{n}"], "tub", P.POD_REAR - P.END_Y)
# rear skid: a printed foot under the tail; the M3 screw goes up through it and the nut the photos show on the deck clamps it
at, up = [0, P.STUD_Y, P.FOOT_Z], [0, 0, 1]
stud_args = dict(head="button", into="through", grip=P.DECK_TOP - P.FOOT_Z, cbore=P.STUD_SINK)
_, stud = hole_plan(at, up, f"M3x{P.STUD_LEN}", **stud_args)
fasteners.append(stud.to_spec("stud", through=["skid", "tub", "deck"], threads_into="stud_nut", tool="hex2", removable=True,
                              reason="clamps skid foot, tub tail and deck; the head sits inside the foot so it never touches the arena"))
for p in ("skid", "tub", "deck"):
    holes.setdefault(p, []).append([at, up, f"M3x{P.STUD_LEN}", stud_args])
join("skid", "tub", "interlock", "a key on the foot's tab sits in a slot in the tub floor, so a side load cannot turn or lever the foot", mechanical_key=True)
bought("stud_nut", "nut", "nut_m3_thin", (0, P.STUD_Y, P.DECK_TOP + P.NUT_T / 2), label="M3 lock nut")

for i, (x, y) in enumerate(G.lug_points()):
    screw(f"s_cap_{i}", [x, y, top + P.CAP_T], down, "M2x10", ["motor_cap", "deck"], "tub", P.CAP_T + P.DECK_T)
for i, (x, y) in enumerate(((P.STATOR_X, 0), (-P.STATOR_X, 0), (0, P.STATOR_Y), (0, -P.STATOR_Y))):
    screw(f"s_stator_{i}", [x, y, top + P.CAP_T], down, "M2x5", ["motor_cap"], "weapon_motor_stator", P.CAP_T, cut=["motor_cap"], tool="hex1.3")
# blade screws: countersunk, cut in the blade's own frame; the spec positions follow the rest angle
csk = dict(head="csk", into="tapped", grip=P.BLADE_T, sink=P.BLADE_BOLT_SINK, fit="loose")
for i in range(4):
    a, z = 45 + 90 * i, -P.BLADE_T / 2
    _, rec = hole_plan([*G.polar(P.BLADE_BOLT_PCR, a + P.BLADE_REST), P.BLADE_Z + z], up, "M2x4", **csk)
    fasteners.append(rec.to_spec(f"s_blade_{i}", through=["blade"], threads_into="weapon_motor_can", tool="hex1.3", removable=True))
    holes.setdefault("blade", []).append([[*G.polar(P.BLADE_BOLT_PCR, a), z], up, "M2x4", {**csk, "side": "head"}])

for p in parts:
    if p["id"] in holes and "shape" in p:
        p["shape"]["params"]["holes"] = holes[p["id"]]

wires = [
    {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 22, "kind": "power", "slack_mm": 8},
    {"id": "w_sw_rx", "from": "switch.out", "to": "rx_esc.bat", "awg": 26, "kind": "power", "slack_mm": 8},
    {"id": "w_sw_wesc", "from": "switch.out", "to": "weapon_esc.bat", "awg": 22, "kind": "power", "slack_mm": 8},
    {"id": "w_m_r", "from": "rx_esc.m1", "to": "motor_r.terminals", "awg": 28, "kind": "motor", "slack_mm": 6},
    {"id": "w_m_l", "from": "rx_esc.m2", "to": "motor_l.terminals", "awg": 28, "kind": "motor", "slack_mm": 6},
    {"id": "w_wpn", "from": "rx_esc.wpn", "to": "weapon_esc.rx", "awg": 30, "kind": "signal", "slack_mm": 6},
    {"id": "w_phase", "from": "weapon_esc.motor", "to": "weapon_motor_stator.phases", "awg": 24, "kind": "motor", "slack_mm": 6},
]
REF = "reference/th_under_er.aws%d.webp"
spec = {
    "name": "Th'UNDER'er", "profile": "aws2025", "robot_type": "hspin_bar", "archetype": "horizontal_spinner",
    "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Th'UNDER'er", "source": "AWS wiki photos aws71, aws72, aws73"},
    "proven_design": {"robot": "Th'UNDER'er", "source": "AWS wiki photos aws71, aws72, aws73"},
    "reference": [{"image": REF % n, "mask": REF % n + "_mask.png", "view": "iso", "approximate": True} for n in (71, 72)],
    "parts": parts, "fasteners": fasteners, "connections": connections, "wires": wires,
    "weapon_lock": {"type": "removable_pin", "holes": ["blade", "tub"]},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "can_run_inverted": False,
    "allow_overlap": [{"a": f"motor_{n}", "b": f"hub_{n}", "max_depth_mm": 0.12,
                       "reason": "deliberate press fit of the hub D bore on the 3 mm D shaft (0.06 mm on diameter)"} for n in "rl"],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
}
(HERE / "spec.json").write_text(json.dumps(spec, indent=1))
print("wrote spec.json:", len(parts), "parts", len(fasteners), "screws")
