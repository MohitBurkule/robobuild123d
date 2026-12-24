"""Writes spec.json (AWS 70 build) and spec_tabs.json (AWS 73 / 74 build with the clear side tabs) from src/flik/params.py, with the
hole records measured on the built parts. Run: `python3 robots/flik/make_spec.py`."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from flik import params as P  # noqa: E402
from robot.specgen import (  # noqa: E402
    buyer, connector, inserter, maker, overlapper, revolute, rounded, screwer, surface_nut, tidy, wirer, write_spec)

YELLOW, BLACK, TYRE, STEEL, CLEAR = "#e6d411", "#26282c", "#202226", "#b9bec4", "#cfe3ea"
SIDES = (("r", 1), ("l", -1))
HEX = {"M2": "hex1.3", "M3": "hex2.5"}                            # driver by screw size
ON_ARM = {"parent": "arm", "rotates_with": "arm"}
LOOP = "horn, link and arm are one closed loop: sweeping one of them alone breaks it; tests/test_linkage.py moves all three together " \
       "and measures the clearances"
SOURCE = "AWS wiki photos, AWS 70, 73 and 74"


def hinge(pivot, top):
    return revolute([0, *pivot], high=top)


def build(tabs):
    """(spec, hole fixes) with or without the side tabs."""
    parts, screws, links, overlaps, wires, seats = [], [], [], [], [], {}
    made = maker("src/build_flik.py", "material", "color", "label", "process", "orient", order="id kind material process color label shape at rot * print_orientation",
                 into=parts, at_as=tidy, rot_as=tidy, process="fdm", orient="+z")
    bought = buyer("at", "rot", into=parts, rot_as=list)
    screw = screwer("head", "tool", into=screws, head="button", tool=lambda f: HEX[f["designation"][:2]])
    join = connector(into=links)
    overlap = overlapper(into=overlaps)
    insert = inserter(bought, join, overlap, hold="M2 brass heat-set insert melted into its printed bore; the knurl carries screw pull-out",
                      melt="knurled insert melted into a smaller bore")
    wire = wirer("awg", "kind", order="id from to awg kind slack_mm via *", into=wires, slack=5)

    # ---- printed and cut parts
    made("tub", "structure", "nylon", BLACK, "black tub: narrow between the wheels, sloped nose with a recess for the arm")
    made("deck", "structure", "nylon", BLACK, "black deck with the four hinge lugs, the switch window and the slot for the servo link")
    made("arm", "weapon", "nylon", BLACK, "hollow arm under the yellow lid, hinged at the rear; its sloped front carries the flipper plate",
         orient="-z", weapon={"kind": "flipper", "motor": "servo"}, joint=hinge((0, P.HINGE_Z), P.ARM_MAX), rotates_with="arm")
    made("flipper", "other", "fr4", YELLOW, "yellow sheet flipper plate", process="laser", **ON_ARM)
    made("lid", "other", "fr4", YELLOW, "yellow sheet lid on the arm", process="laser", **ON_ARM)
    for n, s in SIDES:
        made(f"side_{n}", "armor", "fr4", YELLOW, "yellow side panel, also the wheel guard", process="laser")
    made("rear", "armor", "fr4", YELLOW, "yellow rear panel", process="laser")
    made("link", "other", "nylon", BLACK, "link from the servo horn to the pin in the arm", orient="+x")
    made("horn", "other", "nylon", BLACK, "servo horn", orient="+x", joint=hinge(P.SERVO_YZ, 0) | {"min": P.HORN_MIN}, rotates_with="horn")
    made("link_pin", "other", "steel", STEEL, "M2 screw used as crank pin", process="cots", parent="horn", rotates_with="horn")
    made("arm_pin", "other", "steel", STEEL, "M2x25 button screw through the arm's left side, the link turns on it", process="cots", **ON_ARM)
    join("arm_pin", "arm", "press_fit", "M2x25 screw threaded 6 mm deep into the 1.6 mm bore of the arm's right rib", interference_mm=0.2)
    join("link", "arm_pin", "shaft", "the link eye turns on the M2 screw between two ribs of the arm")
    overlap("arm_pin", "arm", 0.3, "thread cut into a smaller bore")
    join("link_pin", "horn", "press_fit", "M2 screw threaded into the 1.6 mm bore of the horn", interference_mm=0.2)
    join("link", "link_pin", "shaft", "the link turns on the plain part of the M2 crank pin, the screw head keeps it on")
    overlap("link_pin", "horn", 0.3, "thread cut into a smaller bore")
    for a, b in (("horn", "link"), ("link_pin", "link"), ("arm", "link"), ("arm_pin", "link"), ("horn", "arm"), ("link_pin", "arm")):
        overlap(a, b, 8, LOOP)

    # ---- drive
    for n, s in SIDES:
        w, m = f"wheel_{n}", f"motor_{n}"
        made(w, "wheel", "tpu", TYRE, "smooth black wheel, tyre and hub in one print", orient="+x" if s < 0 else "-x", rotates_with=w,
             joint=revolute([s * P.WHEEL_IN, P.AXLE_Y, 0], [s, 0, 0]))
        bought(m, "motor", P.MOTOR, (s * P.MOTOR_CX, P.AXLE_Y, 0), P.MOT.spec_rot(s), retained="interlock")
        join(m, w, "press_fit", "D-bore hub pressed on the 3 mm D-shaft: the flat carries the drive torque and the TPU grips the shaft",
             interference_mm=0.1, mechanical_key=True)
        join(m, "tub", "interlock", "gearbox sits in a printed cradle between the side wall, two notched ribs and an end stop; "
             "a rib of the screwed deck closes it from above", mechanical_key=True)
        overlap(m, w, 0.6, "D-bore pressed on the D-shaft")

    # ---- electronics
    bought("servo", "servo", P.SERVO, (P.SERVO_CX, P.SERVO_CY, P.SERVO_YZ[1]), P.LIFT_SERVO.rot, retained="interlock")
    join("servo", "tub", "interlock", "both mounting ears drop into slotted printed posts that take the flip reaction; the screwed deck "
         "holds the servo down", mechanical_key=True)
    join("servo", "horn", "shaft", "horn hub on the servo output spline, held by the servo's own centre screw", mechanical_key=True)
    bought("battery", "battery", P.BATTERY, P.BATTERY_AT, retained="velcro")
    join("battery", "tub", "velcro", "pack sits between four corner rails on a velcro strip on the tub floor, a deck rib holds it down")
    bought("esc", "esc", P.ESC, P.ESC_AT, retained="interlock")
    join("esc", "tub", "interlock", "board drops between printed rails and a rib of the screwed deck keeps it down", mechanical_key=True)
    bought("switch", "switch", "switch_bbb_ant_rvrn2", P.SWITCH_AT, (0, 0, 90), tool_free=True, marked=True)

    # ---- screws
    for i, (x, y) in enumerate(P.DECK_SCREWS):
        insert(f"ins_deck{i}", "tub", (x, y, P.DECK_Z - P.INSERT_L / 2))
        tab = [f"tab_{'r' if x > 0 else 'l'}"] if tabs and x else []
        screw(f"s_deck{i}", "M2x6", (x, y, P.DECK_TOP + (P.TAB_T if tab else 0)), (0, 0, -1), [*tab, "deck"], f"ins_deck{i}")
        if tab:
            made(tab[0], "other", "polycarbonate", CLEAR, "clear tab against landing on the side (AWS 73 and 74)", process="laser")
            parts[-1]["alpha"] = 0.5
    for n, s in SIDES:
        for i, (y, z) in enumerate(P.SIDE_SCREWS):
            insert(f"ins_side_{n}{i}", "tub", (s * (P.FRONT_X - P.INSERT_L / 2), y, z), (0, 90, 0))
            screw(f"s_side_{n}{i}", "M2x6", (s * P.SIDE_X, y, z), (-s, 0, 0), [f"side_{n}"], f"ins_side_{n}{i}")
        x, z = s * P.REAR_SCREW[0], P.REAR_SCREW[1]
        insert(f"ins_rear_{n}", "tub", (x, P.REAR_Y + P.INSERT_L / 2, z), (90, 0, 0))
        screw(f"s_rear_{n}", "M2x6", (x, P.REAR_Y - P.SHEET, z), (0, 1, 0), ["rear"], f"ins_rear_{n}")
        x, y = s * P.LID_SCREW[0], P.LID_SCREW[1]
        insert(f"ins_lid_{n}", "arm", (x, y, P.ARM_TOP - P.INSERT_L / 2), **ON_ARM)
        screw(f"s_lid_{n}", "M2x6", (x, y, P.LID_TOP), (0, 0, -1), ["lid"], f"ins_lid_{n}")
        x, d = s * P.PLATE_SCREW[0], P.PLATE_SCREW[1]
        insert(f"ins_plate_{n}", "arm", P.slope(d, -P.SHEET - P.INSERT_L / 2, x), (P.SLOPE, 0, 0), **ON_ARM)
        down = [a - b for a, b in zip(P.slope(0, 0), P.slope(0, 1))]
        screw(f"s_plate_{n}", "M2x5", P.slope(d, 0, x), down, ["flipper"], f"ins_plate_{n}")
        nut_t = 2.4
        bought(f"nut_hinge_{n}", "nut", "nut_m3_alu", (s * (P.LUG_IN[0] - nut_t / 2), 0, P.HINGE_Z), (0, 90, 0))
        screw(f"s_hinge_{n}", "M3x20", (s * P.LUG_OUT[1], 0, P.HINGE_Z), (-s, 0, 0), ["deck"], f"nut_hinge_{n}", head="socket")
        seats[f"s_hinge_{n}"] = surface_nut(P.LUG_OUT[1] - P.LUG_IN[0])
        nut_z = P.DECK_Z - P.SWITCH_FLANGE
        y = P.SWITCH_AT[1] + s * P.SWITCH_EAR
        bought(f"nut_sw_{n}", "nut", "nut_m2", (P.SWITCH_AT[0], y, nut_z - 0.8))
        screw(f"s_sw_{n}", "M2x6", (P.SWITCH_AT[0], y, P.DECK_TOP), (0, 0, -1), ["deck", "switch"], f"nut_sw_{n}",
              access_before=["tub"])
        seats[f"s_sw_{n}"] = surface_nut(P.DECK_TOP - nut_z)
    join("deck", "arm", "shaft", "the arm turns on two M3 bolts, each through a deck lug, an arm knuckle and a second deck lug")

    # ---- wires
    cross = [[*rounded(p), P.LEAD_Z] for p in P.LEAD_CROSS]
    VIA = {"w_sw": [[*rounded(P.LEAD_LEFT), P.LEAD_Z], *cross[::-1]], "w_ml": cross[:3]}
    for wid, a, b, awg, kind in (("w_bat", f"battery.{P.PACK.port}", "switch.in", 24, "power"), ("w_sw", "switch.out", "esc.bat", 24, "power"),
                                 ("w_mr", "esc.m1", "motor_r.terminals", 28, "motor"), ("w_ml", "esc.m2", "motor_l.terminals", 28, "motor"),
                                 ("w_servo", "esc.wpn", "servo.signal", 28, "signal")):
        wire(wid, a, b, awg, kind, via=VIA.get(wid))

    return {
        "name": "Flik", "profile": "aws2025", "robot_type": "flipper", "locomotion": "wheeled",
        "reference_copy": {"robot": "Flik", "source": SOURCE}, "proven_design": {"robot": "Flik", "source": SOURCE},
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150},
                   {"id": "c_size", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150}],
        "parts": parts, "fasteners": screws, "connections": links, "allow_overlap": overlaps, "wires": wires,
        "reference": [{"image": f"reference/flik.{n}.webp", "mask": f"reference/flik.{n}_mask.png", "view": "iso", "approximate": True}
                      for n in ("aws70", "aws74")],
    }, seats


def spec():
    """(spec, hole fixes) of the AWS 70 build."""
    return build(tabs=False)


if __name__ == "__main__":
    for file, tabs in (("spec.json", False), ("spec_tabs.json", True)):
        whole, seats = build(tabs)
        write_spec(HERE, whole, file, end="\n", holes=True, hole_fixes=seats)
