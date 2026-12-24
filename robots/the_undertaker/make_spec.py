"""Writes spec.json from src/ut_params.py. Run: python3 robots/the_undertaker/make_spec.py"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
import ut_params as P  # noqa: E402
import ut_parts as G  # noqa: E402
from robot import xform  # noqa: E402
from robot.cad.holes import hole_plan  # noqa: E402

BLACK, TEAL, STEEL, GUARD, WHITE, INK = "#222325", "#2f9c98", "#c9beb2", "#39454a", "#f2f2f4", "#33353a"
holes, fasteners, parts, connections = {}, [], [], []
UP, DOWN = [0, 0, 1], [0, 0, -1]


def cut(part, at, axis, size, **args):
    holes.setdefault(part, []).append([list(at), list(axis), size, args])


def screw(fid, at, axis, size, through, into, grip, tool="hex1.3", made=(), **kw):
    """One screw: the same catalogue cutter goes through every made part of the joint."""
    deep, past = kw.pop("cut_grip", grip), kw.pop("pilot_past", 0.0)
    extra = {k: kw.pop(k) for k in ("reason", "washer", "label", "access_before") if k in kw}
    args = {"head": "button", "into": "tapped", "grip": grip, **kw}
    _, rec = hole_plan(at, axis, size, **args)
    fasteners.append(rec.to_spec(fid, through=through, threads_into=into, tool=tool, removable=True, **extra))
    for p in through:
        cut(p, at, axis, size, **{**args, "grip": deep}, side="head")
    if into in made:                             # the threaded part is cut from the joint face, not from the head
        face = [c + a * grip for c, a in zip(at, axis)]
        cut(into, face, axis, size, **{**kw, "head": "button", "into": "tapped", "side": "thread", "engage": float(size.split("x")[1]) - grip + past})


def made(pid, kind, part, material, color, orient=None, side=1, process="fdm", **kw):
    shape = {"type": "model", "file": "src/ut_parts.py", "params": {"part": part, "side": side}}
    p = {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "shape": shape, "at": [0, 0, 0], "rot": [0, 0, 0]}
    if orient:
        p.update(print_orientation=orient, solid_fraction=1.0)
    p.update(kw)
    parts.append(p)


def bought(pid, kind, cat, at, rot=(0, 0, 0), **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cat, "at": list(at), "rot": list(rot), **kw})


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


PRINTED = ("shell",)
SIDES = ((1, "r"), (-1, "l"))
# ---------------------------------------------------------------- body
made("shell", "structure", "shell", "petg", BLACK, "-z", label="black printed body: deck, walls, motor pad, lid block")
made("base", "structure", "base", "petg", BLACK, "+z", label="bottom plate, screwed from below")
made("lid", "structure", "lid", "petg", BLACK, "-z", label="'Rest in pieces' lid over the electronics", serviceable=True)
made("nose_guard", "armor", "guard", "aluminium", GUARD, process="sheet_bent", label="1 mm bent strip round the nose")
for s, n in SIDES:
    made(f"side_{n}", "armor", "side", "petg", BLACK, "-x" if s > 0 else "+x", side=s, label="side guard with the front skid leg")
    for i, (y, z) in enumerate(P.GUARD_BOLTS):
        screw(f"s_side_{n}{i}", [s * (P.SIDE_IN + P.SIDE_T), y, z], [-s, 0, 0], "M2x8", [f"side_{n}"], "shell", P.SIDE_T, made=PRINTED)
    at, axis = G.guard_screw()
    screw(f"s_nose_{n}", [s * at[0], *at[1:]], [s * axis[0], *axis[1:]], "M2x6", ["nose_guard"], "shell", P.GUARD_T, made=PRINTED, cut_grip=P.GUARD_CUT, pilot_past=P.GUARD_PILOT,
          reason="the strip is rolled round the nose; each screw is square to the strip and the nose where it passes through")
    for i, (x, y) in enumerate(P.BASE_SCREWS):
        screw(f"s_base_{n}{i}", [s * x, y, P.BASE_Z], UP, "M2x8", ["base"], "shell", P.BASE_T, made=PRINTED, access_before=["blade"])
    screw(f"s_lid_{n}", [s * P.EAR_AT[0], P.EAR_AT[1], P.DECK_Z + P.LID_H], DOWN, "M2x8", ["lid"], "shell", P.LID_H, made=PRINTED)
screw("s_base_b", [*P.REAR_BOSS, P.BASE_Z], UP, "M2x8", ["base"], "shell", P.BASE_T, made=PRINTED)
screw("s_lid_f", [*P.TAB_AT, P.DECK_Z + P.LID_H], DOWN, "M2x8", ["lid"], "shell", P.LID_H, made=PRINTED)

# ---------------------------------------------------------------- drive
for s, n in SIDES:
    made(f"hub_{n}", "wheel_hub", "hub", "petg", BLACK, "-x" if s > 0 else "+x", side=s, rotates_with=f"wheel_{n}", label="printed dished hub, D bore")
    made(f"wheel_{n}", "wheel", "tyre", "tpu", TEAL, "+x", side=s, tyre_of=f"hub_{n}", rotates_with=f"wheel_{n}", label="teal ribbed TPU tyre")
    bought(f"motor_{n}", "motor", "bbb_n10_1000rpm", (s * P.GM_X, P.AXLE_Y, P.WHEEL_R), (0, 0, 0 if s > 0 else 180), rotates_with="fixed")
    join(f"motor_{n}", f"hub_{n}", "press_fit", "hub D bore pressed on the 3 mm gearmotor D shaft: the flat carries the torque, "
         "the interference holds the hub axially", interference_mm=2 * P.BORE_FIT, mechanical_key=True)
    join(f"motor_{n}", "shell", "interlock", "gearmotor sits in a printed pocket closed on all sides; the screwed base plate closes the bottom")
    join(f"wheel_{n}", f"hub_{n}", "press_fit", "TPU tyre stretched over the rim and trapped between two lips", interference_mm=0.1, mechanical_key=True)

# ---------------------------------------------------------------- weapon
turn = P.MOTOR_TURN
POSE = xform.pose([0, P.AXIS_Y, P.MOTOR_Z], [0, 90, 180 + turn])
lead = POSE[:3, :3].T @ [*G.polar(P.LEAD_R, P.LEAD_DEG), P.LEAD_UP]      # where the leads leave the stator, in the motor's own frame
bought("weapon_motor_stator", "weapon_motor", "bbb_be1806_2300kv__fixed", (0, P.AXIS_Y, P.MOTOR_Z), (0, 90, 180 + turn), rotates_with="fixed",
       ports={"phases": [round(float(v), 3) for v in lead]}, label="BE1806, base up under the pad, bell down", exposed=True,
       exposed_reason="the real robot's motor hangs in the open-bottomed nose over the blade")
BELL = {"parent": "blade", "rotates_with": "blade"}
bought("weapon_motor_can", "other", "bbb_be1806_2300kv__bell", (0, 0, P.MOTOR_Z - P.BLADE_Z), (0, 90, 180), role="rotor", exposed=True,
       exposed_reason="the bell carries the blade under the open nose, as on the real robot", label="BE1806 bell, turns with the blade", **BELL)
made("blade", "weapon", "blade", "steel", STEEL, process="waterjet", secondary_ops=["countersink"], at=[0, P.AXIS_Y, P.BLADE_Z], rotates_with="blade",
     label="2 mm steel ring blade with one hooked tooth", joint={"kind": "revolute", "axis": [0, 0, 1], "pivot": [0, P.AXIS_Y, P.BLADE_Z], "min": 0, "max": 360, "default": 0},
     weapon={"kind": "ring", "motor": "weapon_motor_stator", "cells": 2, "reduction": 1.0, "spin_axis": [0, 0, 1], "spin_dir": "cw",
             "supported_both_ends": False, "teeth": 1})
made("weapon_shaft", "shaft", "shaft", "steel", STEEL, process="cots", at=[0, 0, 0], shaft_of="weapon_motor_stator", stock="2 mm motor shaft",
     label="the BE1806's own 2 mm shaft; its stub centres the blade", **BELL)
made("shim", "other", "shim", "brass", STEEL, process="laser", at=[0, 0, 0], label="0.3 mm brass shim between bell and blade", **BELL)
join("weapon_shaft", "weapon_motor_can", "press_fit", "the motor maker presses the shaft into the bell", interference_mm=0.02)
join("weapon_motor_stator", "weapon_shaft", "shaft", "the motor's own two ball bearings in the stator bore")
join("blade", "weapon_shaft", "shaft", "the shaft stub passes through the blade's centre hole; the four countersunk M2 screws into the bell carry the torque")
for i, (r, a) in enumerate(((P.STATOR_X, 0), (P.STATOR_X, 180), (P.STATOR_Y, 90), (P.STATOR_Y, 270))):
    x, y = G.polar(r, a + turn)
    screw(f"s_stator_{i}", [x, y + P.AXIS_Y, P.PAD_Z], DOWN, "M2x4", ["shell"], "weapon_motor_stator", P.PAD_T)
for i in range(4):
    x, y = G.polar(P.BLADE_PCR, 45 + 90 * i)
    kw = dict(head="csk", into="tapped", grip=P.BLADE_T + P.SHIM_T, sink=P.BLADE_SINK, fit="loose")
    _, rec = hole_plan([x, y + P.AXIS_Y, P.BLADE_Z - P.BLADE_T / 2], UP, "M2x4", **kw)
    fasteners.append(rec.to_spec(f"s_blade_{i}", through=["blade", "shim"], threads_into="weapon_motor_can", tool="hex1.3", removable=True))
    for p in ("blade", "shim"):
        cut(p, [x, y, -P.BLADE_T / 2], UP, "M2x4", **kw, side="head")

# ---------------------------------------------------------------- electronics
bought("battery", "battery", "lipo_2s_180_turnabot", (*P.BAT_AT, P.FLOOR + P.BAT[2] / 2 + P.BAT_TOP_GAP / 2), retained="pocket")
bought("rx_esc", "esc", "malenki_nano", (*P.RX_AT, P.SHELF_Z + P.RX[2] / 2), retained="adhesive", label="Malenki Nano: receiver + 2 drive ESCs")
bought("weapon_esc", "esc", "bbb_ant_esc", (*P.ESC_AT, P.FLOOR + P.ESC[2] / 2), (0, 0, 180), retained="adhesive")
bought("switch", "switch", "switch_slide_12x4", (*P.SWITCH_AT, P.DECK_Z - P.SWITCH[2] / 2 - P.SWITCH_SINK), tool_free=True, marked=True,
       retained="adhesive", label="POWER, white ON mark on the deck", off_dir=[-1, 0, 0])
join("rx_esc", "shell", "glue", "bonded on the shelf over the drive motors with a full-face neoprene glue pad; block walls take the sideways load")
join("weapon_esc", "base", "glue", "bonded to the base plate with a full-face neoprene glue pad; columns and walls beside it take the sideways load")
join("switch", "shell", "glue", "bonded all round into its deck slot; the slot walls take the sideways load of a push")
join("battery", "shell", "interlock", "pack stands between base plate and deck, printed ribs hold it on all four sides")

# ---------------------------------------------------------------- lettering
for pid, (host, color, lines) in P.LETTERING.items():
    text = " ".join(line[0] for line in lines)
    made(pid, "other", pid, "tape", {"white": WHITE, "black": INK}[color], process="laser", retained="adhesive",
         at=[0, 0, P.DECK_Z + (P.LID_H if host == "lid" else 0)], rot=[0, 0, 180], label=f"'{text}' in cut film",
         volume_mm3=round(G.lettering(pid).volume, 1), solids=len(G.lettering(pid).solids()), solids_reason="separate cut letters of one sticker")
    join(pid, host, "tape", "self-adhesive film letters, where the real robot has paint; decoration, carries no load")

for p in parts:
    if p["id"] in holes and "shape" in p:
        p["shape"]["params"]["holes"] = holes[p["id"]]


def wire(wid, a, b, awg, kind, slack=6, **kw):
    return {"id": wid, "from": a, "to": b, "awg": awg, "kind": kind, "slack_mm": slack, **kw}


wires = [
    wire("w_bat_sw", "battery.jst_rcy", "switch.in", 22, "power", 8),
    wire("w_sw_rx", "switch.out", "rx_esc.bat", 24, "power", 8),
    wire("w_sw_wesc", "switch.out", "weapon_esc.bat", 22, "power", 8),
    wire("w_m_r", "rx_esc.m1", "motor_r.terminals", 28, "motor"),
    wire("w_m_l", "rx_esc.m2", "motor_l.terminals", 28, "motor"),
    wire("w_wpn", "rx_esc.wpn", "weapon_esc.rx", 30, "signal"),
    wire("w_phase", "weapon_esc.motor", "weapon_motor_stator.phases", 24, "motor"),
]
SOURCE = {"robot": "The Undertaker", "source": "AWS wiki photos aws65, aws66, aws67"}
spec = {
    "name": "The Undertaker", "profile": "aws2025", "robot_type": "horizontal_spinner", "archetype": "horizontal_spinner",
    "locomotion": "roller", "generator": "make_spec.py", "reference_copy": SOURCE, "proven_design": SOURCE,
    "reference": [{"image": "reference/the_undertaker.aws67.webp", "mask": "reference/the_undertaker.aws67_mask.png", "view": "front",
                   "approximate": True}],
    "parts": parts, "fasteners": fasteners, "connections": connections, "wires": wires,
    "weapon_lock": {"type": "removable_pin", "holes": ["blade", "base"]},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "can_run_inverted": False,
    "allow_overlap": [{"a": f"motor_{n}", "b": f"hub_{n}", "max_depth_mm": 0.12,
                       "reason": "deliberate press fit of the hub D bore on the 3 mm D shaft (0.06 mm on diameter)"} for _, n in SIDES],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
}
if __name__ == "__main__":
    (HERE / "spec.json").write_text(json.dumps(spec, indent=1))
    print("wrote spec.json:", len(parts), "parts", len(fasteners), "screws")
