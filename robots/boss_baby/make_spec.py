"""Regenerates spec.json from src/boss_baby/params.py. Run from the repo root: python3 robots/boss_baby/make_spec.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from boss_baby import params as P  # noqa: E402

O = [0.0, 0.0, 0.0]
NYLON = {"material": "nylon", "process": "fdm", "color": P.BLACK}
SOLID = {**NYLON, "solid_fraction": 1.0}
ROTOR = {"parent": "weapon", "rotates_with": "weapon"}
parts, fasteners, connections, overlaps, wires = [], [], [], [], []


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    parts.append({"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], **kw,
                  "shape": {"type": "model", "file": "src/build_boss_baby.py", "params": {"part": model or pid}}})


def cots(pid, kind, cid, at, rot=O, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw})


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def allow(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": reason})


HEADS = {("M2", "socket"): ("cap", "ISO 4762", 3.8, 2.0, "hex1.5"), ("M2", "button"): ("button", "ISO 7380-1", 3.5, 1.3, "hex1.3"),
         ("M3", "socket"): ("cap", "ISO 4762", 5.5, 3.0, "hex2.5"), ("M3", "countersunk"): ("csk", "DIN 7991", 6.0, 1.7, "hex2")}


def screw(sid, size, length, head, at, direction, through, into, kind, grip, reason=None, **hole):
    style, std, dk, k, tool = HEADS[size, head]
    d = float(size[1:])
    f = {"id": sid, "designation": f"{size}x{length:g}", "material": "steel", "at": r3(at), "dir": r3(direction), "through": through,
         "threads_into": into, "tool": tool, "removable": True, "head": head,
         "hole": {"d": d, "length": float(length), "head": style, "head_std": std, "head_dk": dk, "head_k": k, "side": "head",
                  "clearance_d": {"M2": P.M2_CLEAR, "M3": P.M3_CLEAR}[size], "into": kind, "grip": round(grip, 3), **hole}}
    if reason:
        f["reason"] = reason
    fasteners.append(f)


SELF_TAP = "thread-forming M2 straight into the print, as the real robot's lid screws; over 2.5 diameters of thread"


def insert(pid, host, at, rot=O):
    cots(pid, "insert", "heatset_m2", at, rot, retained="press_fit")
    join(pid, host, "press_fit", "M2 heat-set insert melted into its bore; the knurl holds it against pull-out", interference_mm=0.15)


# ------------------------------------------------------------------------------------------------ pods
made("chassis", "structure", **NYLON, print_orientation="+z", label="twin-pod tub: two 55 x 60 mm pods joined by a hollow rear beam, one print")
for s, sx, name in (("r", 1, "right"), ("l", -1, "left")):
    made(f"lid_{s}", "structure", **NYLON, print_orientation="-z", serviceable=True, label=f"{name} pod top plate, 4 screws")
    for i, (x, y) in enumerate(P.LID_SCREWS):
        screw(f"scr_lid_{s}{i}", "M2", 8, "button", [sx * x, y, P.TOP_Z - P.LID_HEAD_D], [0, 0, -1], [f"lid_{s}"], "chassis", "tapped",
              P.LID_T - P.LID_HEAD_D, SELF_TAP, pilot_d=P.M2_TAP, cbore_d=2 * P.LID_HEAD_R, cbore_depth=P.LID_HEAD_D)
    # drive
    cots(f"motor_{s}", "motor", "n10_2200rpm_6v", [sx * P.MOTOR_X, P.WHEEL_Y, 0], [0, 0, 0 if sx > 0 else 180], retained="pocket",
         label=f"{name} drive", retained_reason="cradle on four sides, two lid rails hold it down")
    made(f"wheel_{s}", "wheel", "wheel", [sx * P.WHEEL_X, P.WHEEL_Y, 0], material="pla", process="fdm", print_orientation="+x",
         color=P.TYRE, label="22 x 8 mm wheel inside the pod, printed D-bore hub, ribbed silicone tyre")
    join(f"motor_{s}", f"wheel_{s}", "press_fit", "D bore pressed on the 3 mm D shaft: the flat carries the drive torque, the interference stops "
         "the hub walking off", interference_mm=0.1, mechanical_key=True)
    # fork bracket
    b, t0, t1 = f"bracket_{s}", f"tine_{s}0", f"tine_{s}1"
    made(b, "structure", **SOLID, print_orientation="-y", label=f"{name} fork bracket, replaceable")
    for i, x in enumerate(P.BR_SCREW_X):
        screw(f"scr_{b}{i}", "M2", 8, "button", [sx * x, P.POD_Y + P.BR_T, P.BR_SCREW_Z], [0, -1, 0], [b], "chassis", "tapped", P.BR_T,
              SELF_TAP, pilot_d=P.M2_TAP, cbore_d=0, cbore_depth=0)
    for i, x in enumerate(P.TINE_X):
        made(f"tine_{s}{i}", "fork", material="steel", process="laser", color=P.STEEL, label="1.5 mm steel fork tine")
    head_x = P.TINE_X[1] + P.TINE_T / 2 + P.LUG_T - P.LUG_CBORE
    lug_x = P.TINE_X[0] - P.TINE_T / 2 - P.LUG_T
    insert(f"ins_fork_{s}", b, [sx * (lug_x + P.INSERT_L / 2), P.PIVOT_Y, P.PIVOT_Z], [0, 90, 0])
    screw(f"scr_fork_{s}", "M2", 16, "socket", [sx * head_x, P.PIVOT_Y, P.PIVOT_Z], [-sx, 0, 0], [b, t1, t0], f"ins_fork_{s}", "insert",
          head_x + P.LUG_CBORE - lug_x - P.INSERT_L, "cross bolt through both lugs and both tines, along the hinge line of the real forks",
          cbore_d=2 * P.LUG_CBORE_R, cbore_depth=P.LUG_CBORE, insert_d=2 * P.INSERT_R, insert_len=3.0, insert_depth=P.INSERT_L)
    for t in (t0, t1):
        join(t, b, "interlock", "the tine's tongue sits in a slot of the bracket flange, so a load on the tip bears on the slot and the lugs; "
             "the cross bolt keeps it in", mechanical_key=True)
    join(f"motor_{s}", "chassis", "interlock", "gearmotor boxed in by the printed cradle on four sides and by the lid rails on top", mechanical_key=True)

# ------------------------------------------------------------------------------------------------ electronics
cots("battery", "battery", "lipo_2s_180_turnabot", [P.BAT_X, P.BAT_Y, P.BAT_Z], retained="pocket",
     ports={"jst_rcy": [P.BAT[0] / 2 - 4, -P.BAT[1] / 2 - 2, 2.0]}, label="2S 180 LiPo in the left pod, ribs round it, lid rails on top")
cots("esc", "esc", "c_malenki_nano_antweight_esc_receiver", [P.RX_X, P.RX_Y, P.RX_Z], retained="pocket",
     ports={"bat": [-16.0, -4.0, 0.0], "m1": [16.0, 4.0, 0.0], "m2": [-16.0, 4.0, 0.0], "wpn": [16.0, -4.0, 0.0]}, label="receiver and drive ESC, between floor stops, held down by two lid pegs")
cots("wesc", "esc", "c_bbb_antweight_spinner_brushless_esc", [P.WESC_X, P.WESC_Y, P.WESC_Z], [0, 0, -90], retained="pocket",
     ports={"bat": [-11.5, -3.0, 0.0], "motor": [-11.5, 3.0, 0.0], "rx": [11.5, 0.0, 0.0]}, label="weapon ESC, between floor stops, held down by two lid pegs")
cots("power_switch", "switch", "switch_slide_12x4", [P.SW_X, P.SW_Y, P.SW_Z], label="ON/OFF", marked=True, tool_free=True, retained="adhesive",
     off_dir=[0, -1, 0])

# ------------------------------------------------------------------------------------------------ weapon
# whole motor 15.8 g without wires (palmbeachbots.com, repeat-2004-brushless-150g-fairyweight-motor) + 0.4 g of short leads, half per part
VENDOR = "https://palmbeachbots.com/products/repeat-2004-brushless-150g-fairyweight-motor"
AXIS = [P.AXIS_Y, P.AXIS_Z]
roll, dy, dz = math.radians(P.STATOR_ROLL), P.PHASE_Y - P.AXIS_Y, P.PHASE_Z - P.AXIS_Z
PHASES = r3([-6.9, dy * math.cos(roll) + dz * math.sin(roll), dy * math.sin(roll) - dz * math.cos(roll)])   # lead exit in the motor's own frame
made("upright_r", "structure", **SOLID, print_orientation="+x", label="stator plate on the right pod's inner wall")
made("upright_l", "structure", **NYLON, solid_fraction=0.7, print_orientation="+x", label="bearing upright in the left pod's inner wall")
cots("weapon_motor_stator", "weapon_motor", "repeat_2004_stator", [P.WMOTOR_X, *AXIS], [-P.STATOR_ROLL, 180, 0], scale_mass_g=8.1, mass_source=VENDOR, color=P.RED, rotates_with="fixed", stator_face="-x",
     exposed=True, exposed_reason="open between the pods on the real robot (photos)", ports={"phases": PHASES},
     label="2004 outrunner, stator on the right pod")
made("weapon", "weapon", at=[P.DISC_X, *AXIS], material="titanium", process="laser", secondary_ops=["countersink"], color=P.GREY,
     rotates_with="weapon", joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [P.DISC_X, *AXIS], "min": 0, "max": 360, "default": 0},
     weapon={"kind": "disc", "motor": "weapon_motor_stator", "cells": 2, "reduction": 1.0, "spin_axis": [0, 0, 1], "spin_dir": "ccw",
             "supported_both_ends": True, "teeth": P.TEETH}, label="3 mm Ti disc, 56 mm, 2 teeth, 2 crescent windows")
parts[-1]["rot"] = [0.0, 90.0, 0.0]
cots("weapon_motor_can", "other", "repeat_2004_can", [0, 0, P.WMOTOR_X - P.DISC_X], [0, 90, 0], **ROTOR, role="rotor", drive="motor_is_hub", scale_mass_g=8.1, mass_source=VENDOR, color=P.BLACK,
     exposed=True, exposed_reason="open between the pods on the real robot (photos)", label="black motor bell, carries the disc")
made("whub", "other", **SOLID, **ROTOR, print_orientation="+z", label="black spacer between bell and disc")
made("wbearing", "bearing", material="steel", process="cots", stock="F683ZZ", designation="F683ZZ", color="#555555", rotates_with="fixed",
     label="683ZZ in the left upright")
for i, a in enumerate(P.STATOR_ANG):
    y, z = P.on_axis(P.BOLT_R, a)
    screw(f"scr_stator{i}", "M3", 8, "socket", [P.POD_X0, y, z], [-1, 0, 0], ["upright_r"], "weapon_motor_stator", "tapped", P.PLATE_T,
          "the motor's own three taps on a 15 mm circle", cbore_d=0, cbore_depth=0)
for i, a in enumerate(P.BELL_ANG):
    y, z = P.on_axis(P.BOLT_R, a)
    screw(f"scr_disc{i}", "M3", 10, "countersunk", [P.DISC_X - P.DISC_T / 2, y, z], [1, 0, 0], ["weapon", "whub"], "weapon_motor_can", "tapped",
          P.DISC_T + P.HUB_T, "the bell's own three M3 taps; flat heads because the disc runs 1.6 mm from the pod", csk_d=2 * P.CSK_R)
    fasteners[-1]["access_before"] = ["upright_l"]
for i, y in enumerate(P.PLATE_BOLT_Y):
    insert(f"ins_plate{i}", "upright_r", [P.POD_X0 - 1.55, y, P.PLATE_BOLT_Z], [0, 90, 0])
    screw(f"scr_plate{i}", "M2", 5, "socket", [P.POD_X0 + P.WALL, y, P.PLATE_BOLT_Z], [-1, 0, 0], ["chassis"], f"ins_plate{i}", "insert", P.WALL,
          "driven from inside the pod, along the face the plate sits on", insert_d=3.2, insert_len=3.0, insert_depth=3.1, cbore_d=0, cbore_depth=0)
for i, y in enumerate(P.FOOT_BOLT_Y):
    x = -P.POD_X0 - P.UPRIGHT_T / 2
    screw(f"scr_foot{i}", "M2", 8, "button", [x, y, P.BELLY_Z], [0, 0, 1], ["chassis"], "upright_l", "tapped", P.WALL,
          "the upright stands on the pod floor; the wall gap round it takes the side load; over 3 diameters of thread", pilot_d=P.M2_TAP,
          cbore_d=0, cbore_depth=0)
join("weapon_motor_stator", "upright_r", "screw", "stator base on the plate with the motor's three screws")
join("weapon", "weapon_motor_can", "screw", "disc and spacer clamped on the bell face by three M3 screws")
join("whub", "weapon_motor_can", "screw", "spacer clamped between the bell and the disc by the same three M3 screws")
join("wbearing", "upright_l", "press_fit", "683ZZ pressed into the upright against its shoulder", interference_mm=0.05, mechanical_key=True)
join("wbearing", "weapon_motor_can", "shaft", "inner race on the 3 mm motor shaft's end: the rotor's second support beside the disc")
for s in "rl":
    allow(f"motor_{s}", f"wheel_{s}", 0.6, "round catalog shaft in the hub's D bore")

allow("wbearing", "weapon_motor_can", 0.15, "running fit: the 3 mm shaft in the bearing's 3 mm bore; the catalog draws the shaft 3.2 mm thick")

# ------------------------------------------------------------------------------------------------ battery lead on the lid (photo)
LEAD = {"process": "molded", "retained": "press_fit"}
made("lead_wire", "other", material="silicone", color=P.RED, **LEAD, label="battery lead out of the right lid (photo)")
made("lead_sleeve", "other", material="silicone", solid_fraction=0.5, color="#16201c", **LEAD, label="heat-shrink sleeve")
made("lead_plug", "connector", material="nylon", solid_fraction=0.6, color=P.RED, **LEAD, label="red JST-RCY plug of the lead")
join("lead_wire", "lid_r", "interlock", "cable tie round the lead under the lid: a pull stops on the lid, not on the solder joints", mechanical_key=True)
join("lead_wire", "lead_sleeve", "press_fit", "glue-lined heat-shrink shrunk on the silicone wires carries the plug's weight and any tug on it", interference_mm=0.2)
join("lead_sleeve", "lead_plug", "press_fit", "the same heat-shrink shrunk over the plug's crimp end, so a pull on the plug goes into the wires", interference_mm=0.2)

# ------------------------------------------------------------------------------------------------ wires
BEAM = [0.0, (P.BEAM_Y - P.POD_Y + P.WALL) / 2, -3.0]


def wire(wid, a, b, awg, kind, slack, **kw):
    wires.append({"id": wid, "from": a, "to": b, "awg": awg, "kind": kind, "slack_mm": slack, **kw})


wire("w_bat_sw", "battery.jst_rcy", "power_switch.in", 22, "power", 8.0, via=[[-25.0, -9.0, 4.0], [-24.0, BEAM[1], BEAM[2]], BEAM])
wire("w_sw_esc", "power_switch.out", "esc.bat", 26, "power", 8.0)
wire("w_sw_wesc", "power_switch.out", "wesc.bat", 22, "power", 8.0)
wire("w_esc_ml", "esc.m2", "motor_l.terminals", 26, "motor", 6.0, via=[BEAM])
wire("w_esc_mr", "esc.m1", "motor_r.terminals", 26, "motor", 6.0)
wire("w_wesc_m", "wesc.motor", "weapon_motor_stator.phases", 24, "motor", 6.0, connector="2 mm bullets")
wire("w_rx_wesc", "esc.wpn", "wesc.rx", 30, "signal", 6.0)

WEAPON_MODULE = ["upright_r", "ins_plate0", "ins_plate1", "weapon_motor_stator", "weapon", "wbearing", "upright_l"]
TEARDOWN = [
    {"parts": ["lid_r", "lead_wire"], "dir": [0, 0, 1], "reason": "the battery lead is tied to the lid and lifts off with it"},
    {"parts": ["motor_r", "wheel_r"], "dir": [0, 0, 1], "reason": "wheel is pressed on the shaft; both drop into the open pod together"},
    {"parts": ["motor_l", "wheel_l"], "dir": [0, 0, 1], "reason": "wheel is pressed on the shaft; both drop into the open pod together"},
    {"parts": ["wesc"], "dir": [-1, 0, 1], "reason": "tilted past the lid screw boss once the receiver is out"},
    {"parts": ["upright_l", "wbearing", "weapon"], "dir": [0, 0, 1], "reason": "with the motor plate unbolted and out, the rotor lifts out in its bearing upright"},
    {"parts": WEAPON_MODULE, "dir": [0, 0, 1], "reason": "both uprights with motor, disc and bearing lift out as one unit after 2 plate and 2 foot screws"},
]

spec = {
    "name": "boss baby", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller",
    "archetype": "vertical_spinner_forks", "can_run_inverted": False,
    "proven_design": {"robot": "Boss Baby", "source": "https://aws.fandom.com/wiki/Boss_Baby"},
    "reference_copy": {"robot": "Boss Baby", "source": "https://aws.fandom.com/wiki/Boss_Baby (photos aws72, aws73)"},
    "modules": [{"name": "weapon", "root": "upright_r", "parts": WEAPON_MODULE}],
    "teardown": TEARDOWN,
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "weapon_lock": {"type": "removable_pin", "dia_mm": 2 * P.PIN_R, "axis": [1, 0, 0], "at": [0.0, P.PIN_Y, P.PIN_Z],
                    "holes": ["upright_r", "weapon", "upright_l"], "note": "red 3 mm REMOVE-BEFORE-FIGHT pin through both uprights and the disc"},
    "reference": [{"image": "reference/boss_baby.aws72.webp", "mask": "reference/boss_baby.aws72_mask.png", "view": "iso", "approximate": True}],
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
    f.write("\n")
print("parts", len(parts), "fasteners", len(fasteners))
