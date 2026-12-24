"""Writes spec.json from src/doubletap/params.py. Run from the repo root: python3 robots/doubletap/make_spec.py"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from robot.specgen import DOWN, buyer, connector, inserter, maker, overlapper, revolute, wirer, write_spec  # noqa: E402
from doubletap import params as P  # noqa: E402

parts, connections, wires, overlaps, fasteners = [], [], [], [], []
made = maker("src/build_doubletap.py", into=parts)
cots = buyer("at", "rot", into=parts)
join = connector(into=connections)
allow = overlapper(into=overlaps)
insert = inserter(cots, join, allow)
wire = wirer(into=wires)

PRINT = {"material": "nylon", "process": "fdm", "solid_fraction": 1.0}
SIDES = (("r", 1), ("l", -1))
KEYED = {"mechanical_key": True}
DRIVE_RPM, DRIVE_NM = 1000, 0.02            # vendor speed; the stall torque is not published, 0.02 N m is a guess
CELL_V, CELLS = 3.7, 2
RATIO = P.R_BIG / P.R_SMALL
DRUM_RPM = P.WM["kv"] * CELL_V * CELLS / RATIO
DRUM_NM = 60 / (2 * math.pi * P.WM["kv"]) * P.WM["max_current_a"] * RATIO
HEAD = {2: (2 * P.M2_HEAD_R, P.M2_HEAD_H, "hex1.3", P.M2_CLEAR, 2 * P.TAP_R), 3: (2 * P.M3_HEAD_R, P.M3_HEAD_H, "hex2", P.M3_CLEAR, 2 * P.M3_TAP_R)}


def screw(sid, d, length, at, way, through, into, grip, tapped=True, **kw):
    """Button-head screw into plastic or metal thread (`tapped`) or a heat-set insert."""
    dk, k, tool, clear, tap = HEAD[d]
    thread = {"into": "tapped", "side": "both", "tap_d": tap, "thread_depth": length - grip} if tapped else {"into": "through", "side": "head"}
    fasteners.append({"id": sid, "designation": f"M{d}x{length:g}", "material": "steel", "at": [round(v, 4) for v in at], "dir": way, "through": through,
                      "threads_into": into, "tool": tool, "removable": True, "head": "button",
                      "hole": {"d": float(d), "clearance_d": clear, **thread, "length": length, "head": "button", "head_std": "ISO 7380-1",
                               "head_dk": dk, "head_k": k, "grip": round(grip, 3)}, **kw})


# ------------------------------------------------------------------------------------------------ body
made("tub", "structure", **PRINT, print_orientation="+z", color=P.BODY, label="one-piece tub: electronics, wheel guards, front box with the weapon motor inside")
made("lid", "structure", **PRINT, print_orientation="-z", color=P.DARK, serviceable=True, label="lid; its ribs hold the battery down")
SPOTS = [(f"{s}{i}", (sx * x, y)) for s, sx in SIDES for i, (x, y) in enumerate(P.LID_PAIRS)] + [("f", P.LID_FRONT)]
for tag, (x, y) in SPOTS:
    insert(f"ins_lid_{tag}", "tub", [x, y, P.LID_Z0 - P.INSERT_L / 2])
    screw(f"scr_lid_{tag}", 2, P.LID_SCREW_L, [x, y, P.LID_Z1], DOWN, ["lid"], f"ins_lid_{tag}", P.LID_T, tapped=False)

# ------------------------------------------------------------------------------------------------ drum
AXLE = [0, P.AY, P.AZ]
SPIN = {"joint": revolute(AXLE), "rotates_with": "drum"}
HARDOX = {"material": "hardox", "process": "laser", "secondary_ops": ["drilled"], "stock": "3 mm Hardox 500", "color": P.STEEL}
made("disc_r", "weapon", at=AXLE, **SPIN, **HARDOX, label="right disc, two teeth",
     weapon={"kind": "drum", "motor": "weapon_motor_stator", "cells": CELLS, "reduction": round(RATIO, 3), "spin_axis": [1, 0, 0], "spin_dir": "ccw", "supported_both_ends": True, "teeth": 2})
made("disc_l", "other", role="blade", **HARDOX, parent="disc_r", rotates_with="drum", label="left disc, a quarter turn on")
made("core", "pulley", **PRINT, print_orientation="+x", color=P.DARK, parent="disc_r", rotates_with="drum", label="drum core with the belt groove and both bearing seats")
made("axle", "shaft", at=AXLE, material="titanium", process="turned", stock="5 mm grade 5 rod, M3 thread in both ends", secondary_ops=["drilled"], color=P.STEEL, label="fixed axle")
for s, sx in SIDES:
    turn = [0, 0, 0 if sx > 0 else 180]
    made(f"plate_{s}", "structure", material="cf_plate", process="laser", stock="3 mm carbon plate, cut by water jet or router", color=P.TITAN, label="side plate that carries the drum")
    made(f"bearing_{s}", "bearing", part="bearing", at=[sx * P.BEARING_X, P.AY, P.AZ], rot=turn, material="steel", process="cots",
         designation=P.BEARING["code"], stock="MF85ZZ 5 x 8 x 2.5, 9.2 flange", color=P.STEEL)
    made(f"spacer_{s}", "other", part="spacer", at=[sx * P.BEARING_X, P.AY, P.AZ], rot=turn, material="aluminium", process="turned", stock="6 mm rod, 5 mm bore, 1.5 long", color=P.STEEL)
    out = P.BOX_HW + P.PLATE_T
    made(f"washer_{s}", "other", part="washer", at=[sx * out, P.AY, P.AZ], rot=turn, material="steel", process="laser", stock="M3 washer, 1 mm", color=P.STEEL)
    screw(f"scr_axle_{s}", 3, P.AXLE_SCREW_L, [sx * (out + P.WASHER_T), P.AY, P.AZ], [-sx, 0, 0], [f"washer_{s}", f"plate_{s}"], "axle", P.WASHER_T + P.TOUCH)
    for i, (y, z) in enumerate((*P.PLATE_SCREWS, P.PLATE_TOP) if s == "r" else P.PLATE_SCREWS):
        screw(f"scr_plate_{s}{i}", 2, P.PLATE_SCREW_L, [sx * out, y, z], [-sx, 0, 0], [f"plate_{s}"], "tub", P.PLATE_T)
    for i, (y, z) in enumerate(P.ring(P.DISC_SCREWS, P.DISC_PCR, 45)):
        screw(f"scr_disc_{s}{i}", 2, P.DISC_SCREW_L, [sx * (P.DISC_X + P.DISC_T), P.AY + y, P.AZ + z], [-sx, 0, 0], [f"disc_{s}"], "core", P.DISC_T, rotates_with="drum",
              reason="the spigot carries the hit, the screws only hold the disc on it", access_before=[f"plate_{s}"])
    join(f"plate_{s}", "tub", "screw", "M2 screws into bosses inside the front box; on the left the motor's screws run through the plate too")
    join(f"disc_{s}", "core", "screw", "disc on the core's spigot, four M2 screws")
    join(f"bearing_{s}", "core", "press_fit", "MF85ZZ pressed in the end of the core, flange sunk in the end face", interference_mm=0.05, **KEYED)
    allow(f"bearing_{s}", "core", 0.1, "press fit, the outer ring turns with the core")
    join(f"bearing_{s}", "axle", "shaft", "inner race slides on the 5 mm axle", clearance_mm=0.02)
    join(f"spacer_{s}", "axle", "shaft", "spacer between inner race and side plate", clearance_mm=0.03)
    join("axle", f"plate_{s}", "shaft", "axle passes through the plate's eye, screw and washer close it", clearance_mm=0.03)

# ------------------------------------------------------------------------------------------------ weapon motor and belt
WM, BELL = [P.WM_X, P.WM_Y, P.WM_Z], [P.BELL_X, P.WM_Y, P.WM_Z]
cots("weapon_motor_stator", "weapon_motor", P.WEAPON_ID + "__fixed", WM, [0, 0, 0], stator_face="-x")
made("cup", "pulley", at=BELL, **PRINT, print_orientation="+x", color=P.DARK, joint=revolute(BELL), rotates_with="cup", label="motor pulley, screwed on the bell")
cots("weapon_motor_can", "other", P.WEAPON_ID + "__bell", [P.WM_X - P.BELL_X, 0, 0], [0, 0, 0], parent="cup", rotates_with="cup", role="rotor")
made("belt", "belt", material="rubber", process="cots", color=P.TYRE, label=f"stock {P.RING_ID:g} x {P.RING_CS:g} O-ring",
     belt={"pulleys": ["cup", "core"], "kind": "o_ring", "stock": {"id_mm": P.RING_ID, "cs_mm": P.RING_CS}, "length_mm": round(math.pi * P.RING_ID, 1), "width_mm": P.RING_CS})
for i, (y, z) in enumerate(P.ring(4, P.WM_PCD / 2, 45)):
    screw(f"scr_wm_{i}", 2, P.WM_SCREW_L, [-P.BOX_HW - P.PLATE_T, P.WM_Y + y, P.WM_Z + z], [1, 0, 0], ["plate_l", "tub"], "weapon_motor_stator", P.PLATE_T + P.WALL)
for i, (y, z) in enumerate(P.ring(4, P.BELL_PCD / 2, 45)):
    screw(f"scr_cup_{i}", 2, P.CUP_SCREW_L, [P.BELL_X + P.CUP_WEB, P.WM_Y + y, P.WM_Z + z], [-1, 0, 0], ["cup"], "weapon_motor_can", P.CUP_WEB, rotates_with="cup",
          reason="pulley on the bell's own four M2 taps, fitted on the bench", access_before=["tub"])
    allow(f"scr_cup_{i}", f"scr_cup_{(i + 1) % 4}", 0.15, "ISO 7380 M2 heads are 3.5 mm wide and clear each other at 3.54 mm pitch; the checker draws 3.8 mm heads")
join("weapon_motor_stator", "tub", "screw", "four M2 screws through the left side plate and the box wall")
join("weapon_motor_can", "cup", "screw", "four M2 screws into the bell's taps")
join("weapon_motor_can", "weapon_motor_stator", "shaft", "the motor's own shaft and bearings carry the bell")
join("belt", "cup", "interlock", "stretched O-ring sits in the groove")
join("belt", "core", "interlock", "stretched O-ring sits in the groove")

# ------------------------------------------------------------------------------------------------ drive
for s, sx in SIDES:
    m, h, w = f"motor_{s}", f"hub_{s}", f"wheel_{s}"
    at = [sx * P.WHEEL_X, 0, P.AXLE_Z]
    cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, 0, P.AXLE_Z], [0, 0, 0 if sx > 0 else 180], retained="clamp", rotates_with="fixed",
         retained_reason="lies in two notched stands against the wheel wall, the screwed lid closes it from above")
    made(h, "pulley", at=at, **PRINT, print_orientation="-x" if sx < 0 else "+x", color=P.BODY, rotates_with=h, joint=revolute(at), label="wheel hub with a D bore")
    made(w, "wheel", part="tyre", material="rubber", process="molded", color=P.TYRE, tyre_of=h, parent=h, rotates_with=h, label="ribbed soft tyre")
    join(m, "tub", "interlock", "gearbox lies in two notched stands between the wheel wall and a stop", **KEYED)
    join(m, "lid", "interlock", "lid sits 0.15 mm above the gearbox", **KEYED)
    join(h, m, "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the torque", interference_mm=0.1, **KEYED)
    join(w, h, "press_fit", "tyre stretched over the rim and bonded", interference_mm=0.2, **KEYED)
    allow(h, m, 2.0, "D bore on the D shaft: the turning flat passes the round side of the shaft in the sweep")

# ------------------------------------------------------------------------------------------------ electronics
cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], [0, 0, 90], retained="pocket", retained_reason="printed stops on four sides, two ribs of the screwed lid above")
cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [0, 0, 90], retained="adhesive", retained_reason="2.3 g board on a foam pad inside printed stops")
cots("wesc", "esc", P.WESC_ID, [P.WESC_X, P.WESC_Y, P.WESC_Z], [0, 0, 180], retained="adhesive", retained_reason="3 g board on a foam pad inside printed stops")
cots("switch", "switch", P.SWITCH_ID, [P.SWITCH_X, P.SWITCH_Y, P.SWITCH_Z], [0, 0, 0], tool_free=True, marked=True, label="POWER ON/OFF", off_dir=[-1, 0, 0], retained="screws")
for s, sx in SIDES:
    screw(f"scr_switch_{s}", 2, P.SWITCH_SCREW_L, [P.SWITCH_X + sx * P.SW_HOLE, P.SWITCH_Y, P.LID_Z1 + P.SW_FLANGE_T], DOWN, ["switch"], "lid", P.SW_FLANGE_T,
          reason="the screws pull the switch flange flat on the lid; the wheels stand higher than its lever")
join("battery", "tub", "interlock", "pack lies between printed stops on all four sides", **KEYED)
join("battery", "lid", "interlock", "two ribs of the lid stand just above the pack", **KEYED)
for b in ("rx_esc", "wesc"):
    join(b, "tub", "tape", "foam pad on the floor inside printed stops", **KEYED)

wire("w_bat_sw", "battery.xt30", "switch.in", "power", 20)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 24)
wire("w_sw_wesc", "switch.out", "wesc.bat", "power", 20)
wire("w_m_r", "rx_esc.m1", "motor_r.terminals", "motor", 26)
wire("w_m_l", "rx_esc.m2", "motor_l.terminals", "motor", 26)
wire("w_sig", "rx_esc.wpn", "wesc.rx", "signal", 28)
wire("w_wm", "wesc.motor", "weapon_motor_stator.phases", "motor", 22, via=[[4, 31, 13], [2, 25, 13], [-18, 24.5, P.WM_Z], [-25.5, 24.5, P.WM_Z]],
     rotor_ok="the motor's own three leads leave its fixed base 1 mm behind the bell, a gap the motor maker sets; they go straight away from it")

write_spec(HERE, {
    "name": "Doubletap", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller", "generator": "make_spec.py", "can_run_inverted": True,
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": CELLS},
    "teardown": [*[{"parts": [f"motor_{s}", f"hub_{s}", f"wheel_{s}"], "dir": [0, 0, 1], "reason": "gearmotor lifts out with its wheel on"} for s, _ in SIDES]],
    "sim": {"forward": [0, 1], "strategy": "spinner", "drive": {"max_rad_s": round(DRIVE_RPM * math.pi / 30, 1), "torque_Nm": DRIVE_NM},
            "weapon": {"rpm": round(DRUM_RPM), "torque_Nm": round(DRUM_NM, 4), "spin": 1}, "danger": [{"deg": 0, "half_deg": 45, "reach_mm": 95}],
            "battery": {"cells": CELLS, "mAh": 180, "r_int_ohm": 0.1}},
    "weapon_lock": {"type": "removable_pin", "holes": ["plate_r", "disc_r"], "at": [P.BOX_HW, P.AY - P.DISC_PCR, P.AZ], "note": "2 mm steel pin through the right side plate into a hole in the disc"},
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps}, end="\n")
