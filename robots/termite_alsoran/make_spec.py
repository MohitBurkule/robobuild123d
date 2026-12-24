"""Regenerates spec.json from src/alsoran/params.py. Run from the repo root: python3 robots/termite_alsoran/make_spec.py"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from alsoran import params as P  # noqa: E402
from alsoran.parts import label_mid, plate_screws  # noqa: E402
from robot.specgen import buyer, connector, maker, overlapper, revolute, rounded, screwer, wirer, write_spec  # noqa: E402

ABS = {"material": "abs", "process": "fdm"}
FILM = {"material": "tape", "process": "laser", "retained": "adhesive"}
BLACK, PLATE, WHITE, BLUE, LIPGREEN, GREY, INK, STEEL = "#26272a", "#37373b", "#ececea", "#4f8fae", "#c3e3cd", "#8f8a90", "#16171a", "#5a5b5f"
SIDES = (("r", 1), ("l", -1))

parts, fasteners, connections, wires, overlaps = [], [], [], [], []
made = maker("src/build_alsoran.py", "model", "at", into=parts)
cots = buyer("at", "rot", into=parts)
join = connector(into=connections)
allow = overlapper(into=overlaps)
screw = screwer(into=fasteners)
wire = wirer(into=wires, slack_mm=5.0)

# ------------------------------------------------------------------------------------------------ body
made("tub", "structure", **ABS, print_orientation="+z", color=BLACK, label="tub with splayed side walls, plate beams, yoke and upright tab, one print")
made("plate", "structure", **ABS, print_orientation="-z", color=PLATE, serviceable=True, label="sloped top plate, 6 x M2; feet below hold battery, board and switch")
made("label", "other", at=label_mid(), rot=[-P.PLATE_A, 0, 0], **FILM, color=WHITE, label="white name strip", solids=7, solids_reason="the strip and the white inside the letters e, e, A, o, a, ...")
made("name", "other", at=label_mid(), rot=[-P.PLATE_A, 0, 0], **FILM, color=INK, label="Termite Cluster / Alsoran in black print", solids=22, solids_reason="separate printed letters in the strip")
made("tape", "other", **FILM, color=GREY, label="grey tape over the joint of plate and nose")
made("rod", "pin", at=[0, P.ROD_Y, P.ROD_Z], material="steel", process="cots", stock="2 mm steel rod", retained="press_fit", color=STEEL,
     label="2 mm steel tie rod through beams and yoke")
made("lip", "wedge", material="pc", process="laser", color=LIPGREEN, label="0.5 mm clear polycarbonate lip, rests on the floor")

join("plate", "tub", "screw", "six M2 screws clamp the plate on the two side beams and the centre beam; its front edge lies in the nose's rebate", mechanical_key=True)
join("label", "plate", "tape", "self-adhesive name strip on the flat upper face of the plate; it carries no load")
join("name", "plate", "tape", "black print of the same strip, drawn as its own film on the plate; it carries no load")
join("tape", "tub", "tape", "grey adhesive tape on the flat upper face of the nose, as in the photos; it carries no load")
join("rod", "tub", "press_fit", "2 mm steel rod pressed through both side beams; it ties them together above the motors", interference_mm=2 * P.ROD_PRESS, mechanical_key=True)
allow("rod", "tub", 0.15, "2 mm rod pressed into 1.9 mm bores in the beams")
join("lip", "tub", "interlock", "sheet tongue sits deep in the nose's slot, which takes the lifting load; two steel pins through it stop it pulling out", mechanical_key=True)

NORMAL = [0.0, math.sin(math.radians(P.PLATE_A)), math.cos(math.radians(P.PLATE_A))]
for i, (x, y) in enumerate(plate_screws()):
    screw(f"scr_plate_{i}", f"M2x{P.SCREW_L:g}", [x, y, P.plate_z(y)], [-v for v in NORMAL], ["plate"], "tub", head="pan", tool="ph1",
          reason="thread-forming screw into the print, as on the real robot",
          hole={"d": 2.0, "clearance_d": P.M2_CLEAR, "into": "through", "side": "head", "length": P.SCREW_L, "head": "pan", "head_std": "ISO 7045",
                "head_dk": 4.0, "head_k": 1.6, "grip": P.PLATE_T, "pilot_d": P.M2_PILOT})

a = math.radians(P.LIP_A)
for s, sx in SIDES:
    along, up = -P.PIN_IN, P.PIN_L / 2 - P.PIN_LOW
    at = [sx * P.PIN_X, P.NOSE_Y + along * math.cos(a) + up * math.sin(a), P.SLOT_Z - along * math.sin(a) + up * math.cos(a)]
    made(f"pin_{s}", "pin", "pin", at, rot=[-P.LIP_A, 0, 0], material="steel", process="cots", stock="2 mm steel rod", color="#b9bcc0",
         label="2 mm steel pin through the lip")
    join(f"pin_{s}", "tub", "press_fit", "steel pin pressed from below into the nose, above and below the slot, so it is loaded in double shear", interference_mm=0.1)
    join("lip", f"pin_{s}", "pin", "the pin passes through the sheet's tongue inside the slot and stops the lip pulling out", mechanical_key=True)
    allow(f"pin_{s}", "tub", 0.15, "2 mm pin pressed into its 1.9 mm bore")

# ------------------------------------------------------------------------------------------------ drive
for s, sx in SIDES:
    m, h, w = f"motor_{s}", f"hub_{s}", f"wheel_{s}"
    cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, 0, P.AXLE_Z], [0, 0, 0 if sx > 0 else 180], rotates_with="fixed", exposed=True,
         exposed_reason="the real robot's rear bay is open: cans and gearboxes are in plain view in AWS 65, 68 and 69")
    join(m, "tub", "screw", "two M1.6 screws through the side wall into the taps of the gearbox face, the usual face mount of a micro metal gearmotor")
    for i, side in enumerate((1, -1)):
        screw(f"scr_motor_{s}{i}", f"M1.6x{P.FACE_L:g}", [sx * P.BACK_X, side * P.FACE_SCREW, P.AXLE_Z], [-sx, 0, 0], ["tub"], m, tool="hex0.9",
              head="countersunk", access_before=[h, w], reason="face mount: the screws clamp the gearbox face to the side wall",
              hole={"d": 1.6, "length": P.FACE_L, "head": "csk", "head_std": "ISO 14581", "head_dk": 3.0, "head_k": 0.96, "clearance_d": P.FACE_CLEAR,
                    "into": "tapped", "side": "both", "csk_angle": 90.0, "csk_d": P.FACE_CSK_D, "csk_depth": (P.FACE_CSK_D - P.FACE_CLEAR) / 2, "sink": 0.0,
                    "grip": P.BACK_WALL, "tap_d": 1.25, "thread_depth": 2.9})
    at = [sx * P.WHEEL_X, 0, P.AXLE_Z]
    made(h, "pulley", f"hub_{s}", at, **ABS, print_orientation="-x" if sx > 0 else "+x", color=WHITE, rotates_with=h, joint=revolute(at),
         label="white printed hub, D bore")
    made(w, "wheel", "tyre", material="tpu", process="fdm", print_orientation="+x", color=BLUE, tyre_of=h, parent=h, rotates_with=h, label="blue ten-block tyre")
    join(h, m, "press_fit", "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
    join(w, h, "press_fit", "TPU tyre stretched over the drum between the hub's two rim rings, which stop it walking off", interference_mm=0.2, mechanical_key=True)
    allow(h, m, 2.0, "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep")

# ------------------------------------------------------------------------------------------------ electronics
OPEN_BAY = "stands in the open rear bay, in view from above, as in AWS 65 and AWS 68"
cots("battery", "battery", P.BATTERY_ID, color="#a83232", at=[P.BAT_X, P.BAT_Y0 + P.BAT_L / 2, P.BAT_Z], rot=[0, 0, 90], retained="pocket", exposed=True, exposed_reason=OPEN_BAY,
     retained_reason="hook over its rear end, beam and fence at its sides, two feet of the screwed plate over and before its front end")
cots("rx_esc", "esc", P.ESC_ID, color="#2f6b45", at=[P.ESC_X, P.ESC_Y0 + P.ESC_L / 2, P.ESC_Z], rot=[0, 0, -90], retained="pocket", exposed=True, exposed_reason=OPEN_BAY,
     retained_reason="hook over its rear end, beam and fence at its sides, two feet of the screwed plate over and before its front end")
cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 90], tool_free=True, marked=True, label="POWER ON/OFF", off_dir=[0, -1, 0],
     retained="pocket", retained_reason="boxed on the floor under the plate, a foot of the plate holds it down")
for pid, why in (("battery", "pack stands between beam and fence with 0.15 mm clearance, a hook laps its rear end"),
                 ("rx_esc", "board lies between beam and fence with 0.15 mm clearance, a hook laps its rear end"),
                 ("switch", "slide switch boxed on four sides on the floor, its slider reached through the belly slot")):
    join(pid, "tub", "interlock", why, mechanical_key=True)
    join(pid, "plate", "interlock", "printed foot under the screwed plate sits 0.12 mm above it and keeps it seated", mechanical_key=True)

IN_VIEW = {"external": True, "external_reason": "the rear bay has no lid on the real robot: its red, orange, green, yellow, blue and purple leads lie open to view in AWS 65, 68 and 69"}
wire("w_bat_sw", "battery.xt30", "switch.in", "power", 24, **IN_VIEW)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 24, **IN_VIEW)
wire("w_m_r", "rx_esc.m1", "motor_r.terminals", "motor", 28, **IN_VIEW)
wire("w_m_l", "rx_esc.m2", "motor_l.terminals", "motor", 28, **IN_VIEW)

# ------------------------------------------------------------------------------------------------ taking it apart
UP = [0, 0, 1]
teardown = [{"parts": ["plate", "label", "name"], "dir": rounded(NORMAL)},
            {"parts": ["lip"], "dir": rounded([0, math.cos(a), -math.sin(a)])},
            {"parts": ["rod"], "dir": [1, 0, 0]},
            {"parts": ["battery"], "path": [[0, P.HOOK + P.FIT, 0], UP]},
            {"parts": ["rx_esc"], "path": [[0, P.HOOK + P.FIT, 0], UP]}]
teardown += [{"parts": [f"motor_{s}"], "path": [[-sx * (P.MOTOR_SHAFT + 1), 0, 0], UP]} for s, sx in SIDES]      # inwards until the shaft is out of the wall

spec = {
    "teardown": teardown,
    "name": "Termite Cluster (Alsoran)", "profile": "aws2025", "robot_type": "wedge", "locomotion": "roller", "cluster": 2,
    "generator": "make_spec.py",
    "reference_copy": {"robot": "Termite Cluster, bot Alsoran", "source": "AWS fan wiki photos aws65, aws68, aws69"},
    "electronics": {"failsafe": True, "weapon_remote_disable": False, "radio": "2.4 GHz", "cells": 2},
    "reference": [{"image": f"reference/termite_cluster.{n}", "mask": f"reference/termite_cluster.{n.split('.')[0]}_mask.png", "view": v, "approximate": True}
                  for n, v in (("aws69.webp", "front"), ("aws68_alsoran.png", "front"), ("aws65_alsoran.png", "front"))],
    "claims": [{"id": "c_mass", "text": "half of the 150 g cluster limit", "metric": "mass_total_g", "op": "<=", "value": 75.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
if __name__ == "__main__":
    write_spec(HERE, spec)
