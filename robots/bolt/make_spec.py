"""Writes robots/bolt/spec.json from src/bolt/params.py, with the hole records measured on the built parts.
Run from the repo root: python3 robots/bolt/make_spec.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from bolt import params as P  # noqa: E402
from robot.specgen import (  # noqa: E402
    ORIGIN, buyer, connector, maker, overlapper, revolute, rounded, screwer, tidy, wirer, write_spec)

CYAN, BLACK, CLEAR, WHITE, STEEL = "#23a7c0", "#202124", "#d5dde2", "#f2f2f0", "#b9bcc0"
SIDES = (("l", -1), ("r", 1))
PRESS_MM, RUN_MM = 0.05, 0.1          # interference of a press fit, radial clearance of a turning pin
LOOP_MM = 4.0                         # how far a linkage pin leaves its eye when a sweep turns one joint alone


fasteners, connections, wires, allow = [], [], [], []
made = maker("src/build_bolt.py", "material", "process", "color", "label", at_as=tidy, rot_as=tidy, up="+z",
             order="id kind material process color label shape at rot print_orientation *")
bought = buyer("at", "rot", "label", order="id kind catalog at rot label *", rot_as=list)
join = connector(order="a b method * reason", into=connections)
fasten = screwer(order="id designation material at dir through threads_into tool removable head", into=fasteners, tool="hex1.3", removable=True, head="button")
overlap = overlapper(into=allow)
wire = wirer("awg", "kind", "slack", "exposed_reason", into=wires, via_as=list, external=True, strain_relief="hot glue",
             order="id from to awg kind slack_mm external strain_relief exposed_reason via")


def joint(pivot, top):
    return revolute((0, *pivot), low=0.0, high=round(top, 2), default=0.0)


OPEN_CHANNEL = ("the photos show this part in the open centre channel under the push link: the real robot runs it "
                "uncovered, between the two panels and below the lift arms")
LIFT = {"parent": "scoop", "rotates_with": "lifter"}

parts = [
    made("tub", "structure", "petg", "fdm", CYAN, "printed cyan tub with side prongs, rear pods and motor beds", solid_fraction=0.7),
    *[made(f"panel_{s}", "armor", "petg", "fdm", CYAN, "printed cyan top panel", up="-z",
           split_cover_deviation="the real Bolt has two panels: the push link works in the open channel between them")
      for s, _ in SIDES],
    *[made(f"guard_{s}", "armor", "polycarbonate", "laser", CLEAR, "1.5 mm clear polycarbonate wheel guard") for s, _ in SIDES],
    made("scoop", "weapon", "polycarbonate", "laser", CLEAR, "1.5 mm clear polycarbonate lifting scoop", rotates_with="lifter",
         weapon={"kind": "lifter", "motor": "servo"}, actuated_by="servo", joint=joint(P.PIVOT, P.LIFT_DEG)),
    *[made(f"arm_{s}", "other", "nylon", "fdm", BLACK, "printed black lift arm", up="+x", **LIFT) for s, _ in SIDES],
    made("rear_plate", "other", "nylon", "fdm", BLACK, "printed black cross plate with the link knuckles", up="-y",
         sharp_corners_ok="foot of the knuckle against the thick end tab, loaded in compression by the push link", **LIFT),
    made("link_pin", "other", "steel", "cots", STEEL, "M3 bolt shank through the knuckles and the link", stock="3 mm rod", **LIFT),
    made("link", "other", "nylon", "fdm", BLACK, "printed black push link", up="+x", rotates_with="link",
         joint=joint(P.KNUCKLE, P.LINK_MAX_DEG)),
    made("horn", "other", "nylon", "fdm", WHITE, "white servo horn", up="+x", rotates_with="horn", actuated_by="servo",
         joint=joint((P.HORN_Y, P.HORN_Z), P.HORN_MAX_DEG)),
    made("horn_pin", "other", "steel", "cots", STEEL, "M2 pin, horn to link", stock="2 mm rod", parent="horn", rotates_with="horn"),
    *[made(f"pivot_pin_{s}", "pin", "steel", "cots", STEEL, "3 mm dowel the lift arm turns on", stock="3 mm rod") for s, _ in SIDES],
    *[bought(f"motor_{s}", "motor", P.MOTOR_ID, (k * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z), P.MOTOR.spec_rot(k),
             "N20 gearmotor", ports={"terminals": list(P.MOTOR_TAB)}, exposed=True, exposed_reason="as on the real robot: the gearbox end shows in the wheel well, "
             "between the lift arm, the wheel and the clear guard") for s, k in SIDES],
    *[bought(f"wheel_{s}", "wheel", P.WHEEL_ID, (k * P.WHEEL_X, P.AXLE_Y, P.AXLE_Z), [90, 0, 0 if k > 0 else 180],
             "ribbed 25 mm wheel") for s, k in SIDES],
    bought("servo", "servo", P.SERVO_ID, (P.SERVO_X, P.SERVO_Y, P.SERVO_Z), P.SERVO.rot, "lift servo on its side, output inboard",
           exposed=True, exposed_reason=OPEN_CHANNEL),
    bought("battery", "battery", P.BATTERY_ID, (P.BAT_X, P.BAT_Y, P.BAT_Z), P.BATTERY.spec_rot, "2S 180 mAh pack", retained="tape",
           exposed=True, exposed_reason=OPEN_CHANNEL),
    bought("esc", "esc", P.ESC_ID, (P.ESC_X, P.ESC_Y, P.ESC_Z), P.ESC.spec_rot, "Malenki Nano receiver and drive ESC", retained="tape",
           exposed=True, exposed_reason=OPEN_CHANNEL),
    bought("switch", "switch", P.SWITCH_ID, (P.SWITCH_X, P.SWITCH_Y, P.SWITCH_Z), [0, 0, 90], "power switch, marked ON/OFF",
           tool_free=True, marked=True, off_dir=[0, -1, 0]),
]


def screw(sid, size, at, d, through, insert, label, parent=None):
    """Button-head screw into a heat-set; the insert sits right behind the clamped part."""
    grip = P.PANEL_T if through != ["rear_plate"] else P.PLATE_T
    host = label
    at, d = rounded(at), rounded(d)
    mid = [a + (grip + P.INSERT_L / 2) * v for a, v in zip(at, d)]
    rot = ORIGIN if abs(d[2]) == 1 else [0, 90, 0] if abs(d[0]) == 1 else [90, 0, 0]
    if insert.startswith("ins_scoop"):
        rot = [-P.SCOOP_DEG, 0, 0]
    p = bought(insert, "insert", "heatset_m2", mid, rot, f"M2 heat-set in {host}")
    if parent:
        p.update(LIFT)
    parts.append(p)
    fasten(sid, size, at, d, through, insert)
    join(insert, host, "press_fit", "M2 brass heat-set pressed hot into its printed boss, carries the screw's clamp load",
         interference_mm=PRESS_MM)


for s, k in SIDES:
    for i, (x, y) in enumerate(P.PANEL_SCREWS):
        screw(f"s_panel_{s}{i}", "M2x5", (k * x, y, P.DECK_Z), (0, 0, -1), [f"panel_{s}"], f"ins_panel_{s}{i}", "tub")
    for i, (y, z) in enumerate((y, z) for y in P.GUARD_SCREW_Y for z in P.GUARD_SCREW_Z):
        screw(f"s_guard_{s}{i}", "M2x5", (k * (P.HALF_W + P.GUARD_T), y, z), (-k, 0, 0), [f"guard_{s}"], f"ins_guard_{s}{i}", "tub")
    for i, z in enumerate(P.PLATE_SCREW_Z):
        screw(f"s_plate_{s}{i}", "M2x8", (k * P.ARM_X, P.ARM_Y0 - P.PLATE_T, z), (0, 1, 0), ["rear_plate"], f"ins_plate_{s}{i}",
              f"arm_{s}", parent=True)
    for i, d in enumerate(P.SCOOP_SCREW_S):
        y, z = P.scoop_point(d, P.SCOOP_T)
        n0, n1 = P.scoop_point(d, 0), P.scoop_point(d, 1)
        screw(f"s_scoop_{s}{i}", "M2x5", (k * P.ARM_X, y, z), (0, n0[0] - n1[0], n0[1] - n1[1]), ["scoop"], f"ins_scoop_{s}{i}",
              f"arm_{s}", parent=True)
    join(f"pivot_pin_{s}", "tub", "press_fit", "3 mm steel dowel pressed through both pivot ears of the tub, carries the lift reaction in double shear",
         interference_mm=PRESS_MM)
    join(f"arm_{s}", f"pivot_pin_{s}", "shaft", "the arm lug turns on the fixed dowel with 0.1 mm radial running clearance", clearance_mm=RUN_MM)
    join(f"motor_{s}", f"wheel_{s}", "press_fit", "3 mm D-shaft pressed into the D-bore of the wheel hub, the flat carries the drive torque",
         interference_mm=PRESS_MM, mechanical_key=True)
    join(f"motor_{s}", "tub", "interlock", "gearbox sits in a snug printed bed with an outboard lip and can ribs; the screwed panel's rib closes the top",
         mechanical_key=True)
join("servo", "horn", "shaft", "horn boss keyed on the servo output spline with the centre screw, carries the lift torque", mechanical_key=True)
join("horn", "horn_pin", "press_fit", "2 mm pin pressed in the horn tip, carries the push load of the link in shear", interference_mm=PRESS_MM)
join("horn_pin", "link", "shaft", "the link's front eye turns on the horn pin, second joint of the four-bar", clearance_mm=RUN_MM)
join("link_pin", "rear_plate", "press_fit", "M3 bolt clamped across the two knuckles with a lock nut, carries the push load in double shear",
     interference_mm=PRESS_MM)
join("link", "link_pin", "shaft", "the link's rear eye turns on the knuckle bolt between the two knuckles", clearance_mm=RUN_MM)
join("servo", "tub", "interlock", "both servo ears drop into slotted printed posts that take the horn thrust; the left panel's rib holds it down",
     mechanical_key=True)
join("battery", "tub", "tape", "pack taped in its printed fence and pressed down by the right panel's rib")
join("esc", "tub", "tape", "2 g board on foam tape on the flat tub floor, normal antweight practice")
join("switch", "tub", "press_fit", "slide switch glued and pressed in its printed tray, slider up in the open channel", interference_mm=PRESS_MM)
LOOP = ("four-bar loop: frame, link and horn move together; a sweep that turns one joint alone pulls this pin out of its own eye, "
        "which the real linkage cannot do")
for a, b in (("link", "link_pin"), ("link", "rear_plate"), ("link", "horn_pin"), ("link", "horn")):
    overlap(a, b, LOOP_MM, LOOP)

LEAD_Z = P.ESC_Z + 4.0
wire("w_bat_sw", "battery.xt30", "switch.in", 24, "power", 6,
     "pack lead crosses the open channel to the switch beside it, as the red lead does in the AWS 60 photo")
wire("w_sw_esc", "switch.out", "esc.bat", 24, "power", 6,
     "switched lead runs back along the open channel under the push link, seen in the AWS 63 photo")
wire("w_esc_ml", "esc.m1", "motor_l.terminals", 26, "motor", 5,
     "leaves the front of the board in the open channel, then goes under the left panel to the motor")
wire("w_esc_mr", "esc.m2", "motor_r.terminals", 26, "motor", 5,
     "leaves the rear of the board in the open channel, then goes under the right panel to the motor")
wire("w_esc_servo", "esc.wpn", "servo.signal", 26, "signal", 5, "servo lead crosses the channel floor behind the horn, below the push link",
     via=[[2.0, 24.3, LEAD_Z], [-14.0, 24.0, LEAD_Z], [P.SERVO_X, 26.0, P.SERVO_Z]])
spec = {
    "name": "Bolt", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller", "generator": "make_spec.py", "ground_z": 0.0,
    "proven_design": {"robot": "Bolt", "source": "https://aws.fandom.com/wiki/Bolt"},
    "reference_copy": {"robot": "Bolt", "source": "AWS wiki photos aws57, aws60, aws63"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "can_run_inverted": False,
    "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": allow,
    "reference": [{"image": f"reference/bolt.{e}.webp", "mask": f"reference/bolt.{e}_mask.png", "view": "iso", "approximate": True}
                  for e in ("aws57", "aws60", "aws63")],
}
if __name__ == "__main__":
    write_spec(HERE, spec, holes=True)
