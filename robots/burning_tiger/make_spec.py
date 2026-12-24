"""Writes spec.json (fork nose, AWS 76) and spec_wedges.json (wedge nose, AWS 74) from src/tiger/params.py, with the hole records
measured on the built parts. Run: `python3 robots/burning_tiger/make_spec.py`."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from robot.specgen import (  # noqa: E402
    buyer, connector, inserter, maker, overlapper, revolute, screwer, surface_nut, tidy, wirer, write_spec)
from tiger import params as P  # noqa: E402

YELLOW, RED, BLACK, STEEL = "#e0a010", "#b5382a", "#1c1d1f", "#b9bec4"
SIDES = (("r", 1), ("l", -1))
SCOOP_COLOR = {"fork": "#c0564a", "wedge": "#a98a6c"}              # the scoop sheet was swapped between the two events
TAPE = "#dcc6b0"
FILES = {"fork": "spec.json", "wedge": "spec_wedges.json"}       # by nose
NOSE_LABEL = {"fork": "yellow front bar with the fork lugs (AWS 76)", "wedge": "yellow front bar with two ramps (AWS 74)"}
ARM_JOINT = revolute([0, *P.PIVOT], high=P.ARM_MAX)
HORN_JOINT = revolute([0, *P.SERVO_YZ_OUT], high=P.ARM_MAX)
ON_ARM = {"parent": "arm", "rotates_with": "arm"}
TEETH_WHY = "tread teeth: the photo shows about 56 square teeth, so each is under 1.2 mm wide; they are solid TPU ribs on a rim"
SOURCE = "AWS wiki photos, AWS 74 and AWS 76"


def build(variant):
    """(spec, hole fixes) with one of the two noses."""
    nose = f"nose_{variant}"
    parts, screws, links, overlaps, wires, seats = [], [], [], [], [], {}
    made = maker("src/build_tiger.py", "material", "color", "label", "process", "orient", order="id kind material process color label shape at rot * print_orientation",
                 into=parts, at_as=tidy, rot_as=tidy, process="fdm", orient="+z")
    bought = buyer("at", "rot", into=parts, rot_as=list)
    screw = screwer("head", "tool", into=screws, head="button", tool="ph1")
    join = connector(into=links)
    overlap = overlapper(into=overlaps)
    insert = inserter(bought, join, overlap, hold="M2 brass heat-set insert melted into its printed bore; the knurl carries screw pull-out",
                      melt="knurled insert melted into a smaller bore")
    wire = wirer("awg", "kind", order="id from to awg kind slack_mm via *", into=wires, slack=5)

    # ---- printed and cut parts
    made("body", "structure", "nylon", YELLOW, "yellow tub with the block between the wheels")
    made("lid", "armor", "nylon", RED, "red lid with the linkage window and the two pivot lugs")
    made(nose, "structure", "nylon", YELLOW, NOSE_LABEL[variant] + "; the noses swap on two M3 screws", orient="-y")
    made("arm", "weapon", "nylon", RED, "lifting arm: two rails, legs and scoop base in one print", orient="+x",
         weapon={"kind": "lifter", "motor": "servo"}, joint=ARM_JOINT, rotates_with="arm")
    made("scoop_plate", "other", "fr4", SCOOP_COLOR[variant], "1 mm sheet scoop, backed by the arm almost to its tip", process="laser", **ON_ARM)
    for t, on in (("scoop", "scoop_plate"), *(((n, nose) for n, _ in SIDES) if variant == "wedge" else ())):
        made(f"tape_{t}", "other", "tape", TAPE, "clear tape, gone pale where it has lifted", process="laser", orient=None, retained="adhesive",
             **(ON_ARM if t == "scoop" else {}))
        join(f"tape_{t}", on, "tape", "self-adhesive film, stuck flat on the slope; it only makes the face slippery, carries no load")
    made("clamp_strip", "other", "nylon", RED, "ribbed strip that clamps the scoop sheet", **ON_ARM)
    for t in ("tube_front", "tube_rear_r", "tube_rear_l"):
        made(t, "other", "nylon", YELLOW, "yellow spacer between the arm rails", orient="+x", **ON_ARM)
    made("link", "other", "nylon", RED, "cranked link from the servo horn to the rear tube bolt", orient="+x", **ON_ARM)
    made("horn", "other", "nylon", RED, "servo horn", orient="+x", joint=HORN_JOINT, rotates_with="horn")
    made("link_pin", "other", "steel", STEEL, "M2 screw used as crank pin", process="cots", parent="horn", rotates_with="horn")
    join("link_pin", "horn", "press_fit", "M2x8 thread cut into the 1.6 mm bore of the horn", interference_mm=0.2)
    join("link", "link_pin", "shaft", "the link turns on the plain part of the M2 crank pin, the screw head keeps it on")
    join("link", "arm", "shaft", "the link eye turns on the sleeve of the right rear spacer, trapped between both spacers")
    overlap("link_pin", "horn", 0.3, "thread cut into a smaller bore")
    for n, s in SIDES if variant == "fork" else ():
        made(f"fork_{n}", "fork", "aluminium", "#8fd8b8", "2 mm barbed fork", process="waterjet")

    # ---- drive: a gearmotor in every wheel
    for a, ay in (("f", P.AXLE_F), ("r", P.AXLE_R)):
        for n, s in SIDES:
            w, m = f"wheel_{a}{n}", f"motor_{a}{n}"
            made(w, "wheel", "tpu", BLACK, "toothed wheel", thin_wall_deviation=TEETH_WHY, orient="+x" if s < 0 else "-x", rotates_with=w,
                 joint=revolute([s * P.WHEEL_IN, ay, 0], [s, 0, 0]))
            bought(m, "motor", P.MOTOR, (s * P.MOTOR_CX, ay, 0), P.MOT.spec_rot(s), retained="interlock")
            join(m, w, "press_fit", "D-bore hub pressed on the 3 mm D-shaft: the flat carries the drive torque and the TPU grips "
                 "the shaft", interference_mm=0.1, mechanical_key=True)
            join(m, "body", "interlock", "gearbox sits in a printed cradle between the side wall, two notched ribs and an end stop; "
                 "the screwed lid closes it from above", mechanical_key=True)
            overlap(m, w, 0.6, "D-bore pressed on the D-shaft")

    # ---- electronics
    bought("servo", "servo", P.SERVO, (P.SERVO_CX, P.SERVO_CY, P.SERVO_YZ_OUT[1]), P.LIFT_SERVO.rot, retained="interlock",
           exposed=True, exposed_reason="the lid window shows the servo in both photos; the arm rails and link sit over it")
    join("servo", "body", "interlock", "both mounting ears drop into slotted printed posts that take the lifting reaction; the "
         "screwed lid holds the servo down", mechanical_key=True)
    join("servo", "horn", "shaft", "horn hub on the servo output spline, held by the servo's own centre screw", mechanical_key=True)
    bought("battery", "battery", P.BATTERY, P.BATTERY_AT, P.PACK.spec_rot, retained="velcro")
    join("battery", "body", "velcro", "pack sits between four corner rails on a velcro strip on the tub floor")
    bought("esc", "esc", P.ESC, P.ESC_AT, P.BOARD.spec_rot, retained="interlock")
    join("esc", "body", "interlock", "board drops between three printed rails and the servo above keeps it down with 0.4 mm of play",
         mechanical_key=True)
    bought("switch", "switch", "switch_bbb_ant_rvrn2", P.SWITCH_AT, (90, 0, 0), tool_free=True, marked=True)

    # ---- screws
    for i, (x, y) in enumerate(P.LID_SCREWS):
        insert(f"ins_lid{i}", "body", (x, y, P.LID_Z - P.INSERT_L / 2))
        screw(f"s_lid{i}", "M2x6", (x, y, P.LID_TOP), (0, 0, -1), ["lid"], f"ins_lid{i}",
              **({} if x > 10 or x < -10 else {"access_before": ["arm", "link", "tube_rear_r", "tube_rear_l", "tube_front"]}))
    for n, s in SIDES:
        screw(f"s_nose_{n}", "M3x20", (s * P.BIG_X, P.NOSE_Y1, P.BIG_Z), (0, -1, 0), [nose], "body", tool="ph2")
        if variant == "fork":
            y, z = P.FORK_BOLT
            bought(f"nut_fork_{n}", "nut", "nut_m2", (s * (P.LUG_IN - .8), y, z), (0, 90, 0))
            screw(f"s_fork_{n}", "M2x14", (s * P.LUG_OUT, y, z), (-s, 0, 0), [nose, f"fork_{n}"], f"nut_fork_{n}")
            seats[f"s_fork_{n}"] = surface_nut(P.LUG_OUT - P.LUG_IN)
            join(f"fork_{n}", nose, "interlock", "the fork tail fills a slot in the nose that stops it turning on its bolt",
                 mechanical_key=True)
        screw(f"s_sw_{n}", "M2x6", (s * P.SWITCH_EAR, P.BODY_Y0 - P.SWITCH_FLANGE, P.SWITCH_AT[2]), (0, 1, 0), ["switch"], "body",
              reason="the screws run square through the switch flange, which is the face that seats on the rear wall")
    for i, (x, d) in enumerate(P.SCOOP_SCREWS):
        down = [a - b for a, b in zip(P.slope(0, 0), P.slope(0, 1))]
        insert(f"ins_sc{i}", "arm", P.slope(d, -P.PLATE_T - P.INSERT_L / 2, x), (P.SCOOP_DEG, 0, 0), **ON_ARM)
        screw(f"s_sc{i}", "M2x6", P.slope(d, P.STRIP_T, x), down, ["clamp_strip", "scoop_plate"], f"ins_sc{i}")
    X0 = P.RAIL_OUT
    bought("nut_pivot", "nut", "nut_m3_alu", (-X0 - 1.2, *P.PIVOT), (0, 90, 0), **ON_ARM)
    screw("s_pivot", "M3x35", (X0, *P.PIVOT), (-1, 0, 0), ["arm"], "nut_pivot", tool="ph2")
    seats["s_pivot"] = surface_nut(2 * X0)
    bought("nut_rear", "nut", "nut_m2", (-X0 - .8, *P.TUBE_R_YZ), (0, 90, 0), **ON_ARM)
    screw("s_rear", "M2x35", (X0, *P.TUBE_R_YZ), (-1, 0, 0), ["arm", "tube_rear_r", "tube_rear_l"], "nut_rear")
    seats["s_rear"] = surface_nut(2 * X0)
    bought("nut_front", "nut", "nut_m2", (-X0 - .8, *P.TUBE_F_YZ), (0, 90, 0), **ON_ARM)
    screw("s_front", "M2x35", (X0, *P.TUBE_F_YZ), (-1, 0, 0), ["arm", "tube_front"], "nut_front")
    seats["s_front"] = surface_nut(2 * X0)
    for a in ("link_pin", "horn"):
        overlap(a, "link", 6, "horn, link and arm are one parallelogram loop: the link is "
                         "pinned to the horn and follows it. Sweeping the horn alone breaks the loop; tests/test_linkage.py "
                         "moves all of it together and measures the clearances")
    join("lid", "arm", "shaft", "the arm turns on the M3 pivot bolt through both lid lugs with 0.15 mm clearance in the rails")

    # ---- wires
    for wid, a, b, awg, kind in (("w_bat", f"battery.{P.PACK.port}", "switch.in", 24, "power"), ("w_sw", "switch.out", "esc.bat", 24, "power"),
                                 ("w_mfr", "esc.m1", "motor_fr.terminals", 28, "motor"),
                                 ("w_mrr", "esc.m1", "motor_rr.terminals", 28, "motor"),
                                 ("w_mfl", "esc.m2", "motor_fl.terminals", 28, "motor"),
                                 ("w_mrl", "esc.m2", "motor_rl.terminals", 28, "motor"),
                                 ("w_servo", "esc.wpn", "servo.signal", 28, "signal")):
        wire(wid, a, b, awg, kind)

    PHOTOS = [{"image": f"reference/burning_tiger.{n}.webp", "mask": f"reference/burning_tiger.{n}_mask.png", "view": "iso",
               "approximate": True} for n in ("aws74", "aws76")]
    return {
        "name": "Burning Tiger", "profile": "aws2025", "robot_type": "lifter", "locomotion": "wheeled",
        "reference_copy": {"robot": "Burning Tiger", "source": SOURCE},
        "proven_design": {"robot": "Burning Tiger", "source": SOURCE},
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150},
                   {"id": "c_size", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150}],
        "parts": parts, "fasteners": screws, "connections": links, "allow_overlap": overlaps, "wires": wires,
        "reference": PHOTOS,
    }, seats


def spec():
    """(spec, hole fixes) of the fork nose build."""
    return build("fork")


if __name__ == "__main__":
    for variant, file in FILES.items():
        whole, seats = build(variant)
        write_spec(HERE, whole, file, end="\n", holes=True, hole_fixes=seats)
