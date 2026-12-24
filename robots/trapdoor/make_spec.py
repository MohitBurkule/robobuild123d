"""Writes spec.json from src/trapdoor/params.py. Run from the repo root: python3 robots/trapdoor/make_spec.py"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from robot.specgen import DOWN, buyer, connector, inserter, maker, overlapper, revolute, rounded, wirer, write_spec  # noqa: E402
from trapdoor import params as P  # noqa: E402

parts, connections, wires, overlaps, fasteners = [], [], [], [], []
made = maker("src/build_trapdoor.py", into=parts)
cots = buyer("at", "rot", into=parts)
join = connector(into=connections)
allow = overlapper(into=overlaps)
insert = inserter(cots, join, allow)
wire = wirer(into=wires)

PRINT = {"material": "nylon", "process": "fdm", "solid_fraction": 1.0}
SIDES = (("r", 1), ("l", -1))
KEYED = {"mechanical_key": True}
DRIVE_RPM, DRIVE_NM = 1000, 0.02           # vendor speed; the stall torque is not published, 0.02 N m is a guess
SERVO_NM = 0.176                           # 1.8 kg cm stall


def screw(sid, length, at, through, into, grip, tapped=False, **kw):
    """M2 button-head screw, straight down into a heat-set insert or, `tapped`, into the plastic."""
    thread = {"into": "tapped", "side": "both", "tap_d": 2 * P.TAP_R, "thread_depth": length - grip} if tapped else {"into": "through", "side": "head"}
    fasteners.append({"id": sid, "designation": f"M2x{length:g}", "material": "steel", "at": [round(v, 4) for v in at], "dir": DOWN, "through": through,
                      "threads_into": into, "tool": "hex1.3", "removable": True, "head": "button",
                      "hole": {"d": 2.0, "clearance_d": P.M2_CLEAR, **thread, "length": length, "head": "button", "head_std": "ISO 7380-1",
                               "head_dk": 2 * P.M2_HEAD_R, "head_k": P.M2_HEAD_H, "grip": round(grip, 3)}, **kw})


# ------------------------------------------------------------------------------------------------ body
made("tub", "structure", **PRINT, orient="+z", color=P.BODY, label="one-piece tub: electronics bay, wheel guards and the ribs that back up the plate")
made("lid", "structure", **PRINT, orient="-z", color=P.DARK, serviceable=True, label="lid; its ribs hold the battery and the servo down")
for s, sx in SIDES:
    for i, (x, y) in enumerate(P.LID_SCREWS):
        insert(f"ins_lid_{s}{i}", "tub", [sx * x, y, P.LID_Z0 - P.INSERT_L / 2])
        screw(f"scr_lid_{s}{i}", P.LID_SCREW_L, [sx * x, y, P.LID_Z1], ["lid"], f"ins_lid_{s}{i}", P.LID_T)

# ------------------------------------------------------------------------------------------------ lifter
HINGE = [0, P.HINGE_Y, P.HINGE_Z]
made("plate", "weapon", material="titanium", process="sheet_bent", color=P.TITAN, rotates_with="plate", joint=revolute(HINGE, high=P.LIFT_DEG),
     weapon={"kind": "lifter", "motor": "servo", "reduction": round(P.RATIO, 2)}, actuated_by="servo", label="1.5 mm grade 5 titanium front, one bent sheet: wedge, armour and lifter")
made("block", "other", **PRINT, orient="+x", color=P.DARK, parent="plate", rotates_with="plate", label="hinge barrel and slotted leg, screwed under the plate")
made("hinge_pin", "pin", material="steel", process="cots", stock="2 mm steel rod", color=P.STEEL, label="hinge pin")
for s, sx in SIDES:
    for i, (x, y) in enumerate(P.ARM_SCREWS):
        insert(f"ins_arm_{s}{i}", "block", [sx * x, y, P.PLATE_Z - P.TOUCH - P.INSERT_L / 2], parent="plate", rotates_with="plate")
        screw(f"scr_arm_{s}{i}", P.ARM_SCREW_L, [sx * x, y, P.PLATE_Z + P.PLATE_T], ["plate", "block"], f"ins_arm_{s}{i}", P.PLATE_T)
OUT = [P.HORN_X0, P.SERVO_OUT_Y, P.SERVO_Z]
made("horn", "other", material="aluminium", process="cnc", color=P.STEEL, rotates_with="horn", joint=revolute(OUT, high=round(P.HORN_TRAVEL, 2)), actuated_by="servo",
     label="aluminium horn with its drive pin, milled in one piece, on the servo's splined hub")
cots("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.SERVO_Z], list(P.SERVO_ROT), retained="clamp",
     retained_reason="front ear in a closed socket, rear end under and in front of the lid's finger")
join("block", "plate", "screw", "four M2 screws through the plate into inserts set from below, so the screws pull them up against the plate")
join("block", "hinge_pin", "shaft", "26 mm long barrel turns on the pin with 0.12 mm clearance", clearance_mm=0.12)
join("hinge_pin", "tub", "press_fit", "2 mm pin pressed through both towers, carried on both sides of the barrel", interference_mm=0.06, **KEYED)
allow("hinge_pin", "tub", 0.1, "pin pressed into the towers")
join("horn", "servo", "shaft", "horn plate riveted to the servo's own splined hub, held by its centre screw", fit="press", **KEYED)
join("servo", "tub", "interlock", "front ear sits in a printed socket that takes the lifting reaction", **KEYED)
join("servo", "lid", "interlock", "the lid's finger blocks the servo's way back and up", **KEYED)
join("block", "horn", "shaft", "the horn's 2 mm pin runs in the leg's slot, 0.2 mm clearance", clearance_mm=0.2)
CAM = "the pin runs in the leg's slot: horn and plate move together, the sweep turns one with the other held still"
allow("horn", "block", 14.0, CAM)

# ------------------------------------------------------------------------------------------------ drive
for s, sx in SIDES:
    m, h, w = f"motor_{s}", f"hub_{s}", f"wheel_{s}"
    at = [sx * P.WHEEL_X, 0, P.AXLE_Z]
    cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, 0, P.AXLE_Z], list(P.MOT.spec_rot(sx)), retained="clamp", rotates_with="fixed",
         retained_reason="lies in two notched stands against the wheel wall, the screwed lid closes it from above")
    made(h, "pulley", at=at, **PRINT, orient="-x" if sx < 0 else "+x", color=P.BODY, rotates_with=h, joint=revolute(at), label="wheel hub with a D bore")
    made(w, "wheel", part="tyre", material="rubber", process="molded", color=P.TYRE, tyre_of=h, parent=h, rotates_with=h, label="ribbed soft tyre")
    join(m, "tub", "interlock", "gearbox lies in two notched stands between the wheel wall and a stop", **KEYED)
    join(m, "lid", "interlock", "lid sits 0.15 mm above the gearbox", **KEYED)
    join(h, m, "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the torque", interference_mm=0.1, **KEYED)
    join(w, h, "press_fit", "tyre stretched over the rim and bonded", interference_mm=0.2, **KEYED)
    allow(h, m, 2.0, "D bore on the D shaft: the turning flat passes the round side of the shaft in the sweep")

# ------------------------------------------------------------------------------------------------ electronics
cots("battery", "battery", P.BATTERY_ID, rounded(P.BAT_BOX.center), retained="pocket", retained_reason="printed stops on four sides, two ribs of the screwed lid above")
cots("rx_esc", "esc", P.ESC_ID, rounded(P.ESC_BOX.center), retained="adhesive", retained_reason="2.3 g board on a foam pad inside printed stops")
cots("switch", "switch", P.SWITCH_ID, [P.SWITCH_X, P.SWITCH_Y, P.SWITCH_Z], tool_free=True, marked=True, label="POWER ON/OFF", off_dir=[-1, 0, 0], retained="screws")
for s, sx in SIDES:
    x = P.SWITCH_X + sx * P.SW_HOLE
    screw(f"scr_switch_{s}", P.SWITCH_SCREW_L, [x, P.SWITCH_Y, P.LID_Z1 + P.SW_FLANGE_T], ["switch"], "lid", P.SW_FLANGE_T, tapped=True,
          reason="the screws pull the switch flange flat on the lid; the wheels stand 8 mm higher than its lever")
join("battery", "tub", "interlock", "pack lies between printed stops on all four sides", **KEYED)
join("battery", "lid", "interlock", "two ribs of the lid stand 0.2 mm above the pack", **KEYED)
join("rx_esc", "tub", "tape", "foam pad on the floor inside printed stops; the board weighs 2.3 g", **KEYED)

wire("w_bat_sw", f"battery.{P.PACK.port}", "switch.in", "power", 22)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22)
wire("w_m_r", "rx_esc.m1", "motor_r.terminals", "motor", 26, via=[rounded(P.LEAD_VIA)])                # behind the servo, out of the lifter's way
wire("w_m_l", "rx_esc.m2", "motor_l.terminals", "motor", 26)
wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 28)

SPEC = {
    "name": "Trapdoor", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller", "generator": "make_spec.py", "can_run_inverted": True,
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "teardown": [
        {"parts": ["hinge_pin"], "dir": [1, 0, 0], "reason": "drifted out sideways over the lid, behind the wheel's top arc"},
        {"parts": ["plate", "block"], "path": [[0, 25, 0], [0, 0, 1]], "reason": "with the pin out the leg's open slot slides forward off the drive pin"},
        *[{"parts": [f"motor_{s}", f"hub_{s}", f"wheel_{s}"], "dir": [0, 0, 1], "reason": "gearmotor lifts out with its wheel on"} for s, _ in SIDES],
        {"parts": ["servo"], "path": [[0, -P.SLIDE, 0], [0, 0, 1]], "reason": "slides back out of the ear socket, then up"}],
    "modules": [{"id": "lift", "root": "plate", "parts": ["block"]}],
    "sim": {"forward": [0, 1], "strategy": "lifter", "drive": {"max_rad_s": round(DRIVE_RPM * math.pi / 30, 1), "torque_Nm": DRIVE_NM},
            "lifter": {"group": "plate", "up_rad": round(math.radians(P.LIFT_DEG), 3), "down_rad": 0, "torque_Nm": round(SERVO_NM * P.RATIO, 3), "lock": ["horn"]},
            "danger": [{"deg": 0, "half_deg": 40, "reach_mm": 65}], "battery": {"cells": 2, "mAh": 180, "r_int_ohm": 0.1}},
    "weapon_lock": {"type": "external_pin", "note": "the plate rests down under its own weight and stores no energy; the switch isolates the servo"},
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps}


def spec():
    return SPEC


if __name__ == "__main__":
    write_spec(HERE, SPEC, end="\n")
