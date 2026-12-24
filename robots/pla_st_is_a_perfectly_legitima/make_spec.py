"""Writes spec.json from src/plast/params.py, with the hole records measured on the built parts.
Run: `python3 robots/pla_st_is_a_perfectly_legitima/make_spec.py`."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from plast import params as P  # noqa: E402
from plast.parts import WHEELS, lid_screws  # noqa: E402
from robot.specgen import (  # noqa: E402
    buyer, connector, inserter, maker, overlapper, revolute, screwer, surface_nut, tidy, wirer, write_spec)

SLATE, CLEAR, ALU, BLACK, STEEL = "#5d6478", "#a9d8c4", "#c9c5c0", "#26272b", "#b9bec4"
SIDES = (("r", 1), ("l", -1))
parts, screws, links, overlaps, wires, seats = [], [], [], [], [], {}
made = maker("src/build_plast.py", "material", "color", "label", "process", "orient", order="id kind material process color label shape at rot * print_orientation",
             into=parts, at_as=tidy, rot_as=tidy, process="fdm", orient="+z")
bought = buyer("at", "rot", into=parts)
screw = screwer("head", "tool", into=screws, head="button", tool="ph1")
join = connector(into=links)
overlap = overlapper(into=overlaps)
insert = inserter(bought, join, overlap, hold="M2 brass heat-set insert melted into its printed bore; the knurl carries screw pull-out",
                  melt="knurled insert melted into a smaller bore")
wire = wirer("awg", "kind", order="id from to awg kind slack_mm via *", into=wires, slack=5)

ARM_JOINT = revolute([0, *P.PIVOT], high=P.ARM_MAX)
HORN_JOINT = revolute([0, *P.SERVO_OUT], high=P.ARM_MAX)
ON_ARM = {"parent": "arm", "rotates_with": "arm"}

# ---- printed, cut and bent parts
made("body", "structure", "pla_st", SLATE, "slate grey PLA chassis: front, cross and rear box with two towers")
for lid, text in (("lid_front", "over the front motors and ESC"), ("lid_rear", "over the rear motors"),
                  ("lid_tower_r", "over the battery"), ("lid_tower_l", "over the servo")):
    made(lid, "plate", "polycarbonate", CLEAR, f"clear lid {text}", process="laser",
         split_cover_deviation="the photos show four separate clear lids, one per bay, so a bay opens alone [expires 2027-12-31]")
for n, s in SIDES:
    made(f"skirt_{n}", "armor", "polycarbonate", CLEAR, "clear side skirt, flared at the bottom", process="sheet_bent")
made("arm", "weapon", "petg", SLATE, "lifting arm: two rails, legs and front cross-piece in one print", orient="+x",
     weapon={"kind": "lifter", "motor": "servo"}, joint=ARM_JOINT, rotates_with="arm")
made("wedge_mount", "other", "pla_st", SLATE, "plate behind the wedge with a tongue under the arm", **ON_ARM)
made("wedge", "wedge", "aluminium", ALU, "1 mm aluminium wedge folded into three facets", process="sheet_bent", **ON_ARM)
made("link", "other", "pla_st", SLATE, "link from the servo horn to the bolt between the arm rails", orient="+x", **ON_ARM)
made("horn", "other", "pla_st", SLATE, "servo horn", orient="+x", joint=HORN_JOINT, rotates_with="horn")
made("link_pin", "other", "steel", STEEL, "M2 screw used as crank pin", process="cots", parent="horn", rotates_with="horn")
made("saddle", "other", "pla_st", SLATE, "open frame that keeps the pack down under the clear lid")
join("link_pin", "horn", "press_fit", "M2x10 thread cut into the 1.6 mm bore of the horn", interference_mm=0.2)
join("link", "link_pin", "shaft", "the link turns on the plain part of the M2 crank pin, the screw head keeps it on")
join("link", "arm", "shaft", "the link eye turns on the M2 bolt between the arm rails, 0.2 mm side play")
join("saddle", "body", "interlock", "frame stands on the battery between both tower walls and the screwed lid closes it from above",
     mechanical_key=True)
join("body", "arm", "shaft", "the arm turns on the M3 pivot bolt through the chassis lug with 0.15 mm clearance")
overlap("link_pin", "horn", 0.3, "thread cut into a smaller bore")
for a in ("link_pin", "horn"):
    overlap(a, "link", 6, "horn, link and arm are one parallelogram loop: the link is "
                     "pinned to the horn and follows it. Sweeping the horn alone breaks the loop; tests/test_linkage.py "
                     "moves all of it together and measures the clearances")

# ---- drive: one gearmotor and one mecanum wheel per corner
for k, (s, ay, hand) in WHEELS.items():
    w, h, m = f"wheel_{k}", f"hub_{k}", f"motor_{k}"
    made(w, "wheel", "tpu", BLACK, f"mecanum roller set, {'right' if hand > 0 else 'left'} hand: 8 rubber-sleeved barrel rollers at 45 degrees, drawn as "
         "one solid with their core", orient="+x" if s < 0 else "-x", rotates_with=w, tyre_of=h,
         joint=revolute([s * P.WHEEL_IN, ay, P.AXLE_Z], [s, 0, 0]))
    made(h, "other", "pla_st", SLATE, "mecanum hub: star plate with 8 lobes and D-bore", orient="+x" if s < 0 else "-x", parent=w,
         rotates_with=w)
    bought(m, "motor", P.MOTOR, (s * P.MOTOR_CX, ay, P.AXLE_Z), (0, 0, 0 if s > 0 else 180), retained="interlock", exposed=True,
           exposed_reason="the gearbox stands between the open box corner and its wheel, bare on the real robot (all photos)")
    join(m, h, "press_fit", "D-bore hub pressed on the 3 mm D-shaft: the flat carries the drive torque", interference_mm=0.1,
         mechanical_key=True)
    join(w, h, "press_fit", "roller core ring pressed on the hub drum and keyed by the star lobes", interference_mm=0.05, mechanical_key=True)
    join(m, "body", "interlock", "gearbox sits in a printed cradle with a face plate and a tail stop; the screwed lid clamps it from above",
         mechanical_key=True)
    overlap(m, h, 0.6, "D-bore pressed on the D-shaft")

# ---- electronics
bought("servo", "servo", P.SERVO, P.SERVO_AT, (180, -90, 0), retained="interlock", exposed=True,
       exposed_reason="the clear tower lid shows the servo in all photos")
join("servo", "body", "interlock", "servo stands in a box of printed ribs that takes the lifting reaction; the screwed lid clamps it",
     mechanical_key=True)
join("servo", "horn", "shaft", "horn hub on the servo output spline, held by the servo's own centre screw", mechanical_key=True)
bought("battery", "battery", P.BATTERY_ID, P.BATTERY_AT, (90, 0, 0), retained="interlock")
join("battery", "body", "interlock", "pack fills the tower between both walls and printed end stops; the saddle under the lid holds it down",
     mechanical_key=True)
bought("esc", "esc", P.RECEIVER, P.ESC_AT, retained="interlock")
join("esc", "body", "interlock", "board drops between printed fences and the front motors above keep it down", mechanical_key=True)
bought("switch", "switch", P.SWITCH, P.SWITCH_AT, (90, 0, 0), tool_free=True, marked=True)

# ---- screws
for i, (lid, x, y, top) in enumerate(lid_screws()):
    insert(f"ins_lid{i}", "body", (x, y, top - P.INSERT_L / 2))
    under_arm = {"access_before": ["arm", "link"]} if abs(x) < P.BOSS_OUT else {}
    screw(f"s_lid{i}", "M2x4", (x, y, top + P.LID_T), (0, 0, -1), [lid], f"ins_lid{i}", **under_arm)
down = [a - b for a, b in zip(P.slope(0, 0), P.slope(0, 1))]
TILT = (-P.WEDGE_DEG, 0, 0)
for i, (x, d) in enumerate(P.WEDGE_SCREWS):
    insert(f"ins_w{i}", "wedge_mount", P.slope(d, -P.WEDGE_T - P.SNUG / 2 - P.INSERT_L / 2, x), TILT, **ON_ARM)
    screw(f"s_w{i}", "M2x4", P.slope(d, 0, x), down, ["wedge"], f"ins_w{i}")
for n, s in SIDES:
    x, d = s * P.ARM_SCREW[0], P.ARM_SCREW[1]
    insert(f"ins_arm_{n}", "wedge_mount", P.slope(d, P.CROSS_N - P.CROSS_T - P.SNUG - P.INSERT_L / 2, x), TILT, **ON_ARM)
    screw(f"s_arm_{n}", "M2x6", P.slope(d, P.CROSS_N, x), down, ["arm"], f"ins_arm_{n}")
    screw(f"s_sw_{n}", "M2x6", (P.SWITCH_X + s * P.SWITCH_EAR, P.REAR_Y - P.SWITCH_FLANGE, P.SWITCH_Z), (0, 1, 0), ["switch"], "body",
          reason="the screws run square through the switch flange, which is the face that seats on the rear wall")
    for i, (y, z) in enumerate(P.SKIRT_SCREWS):
        screw(f"s_sk{i}_{n}", "M2x6", (s * (P.TOWER_X + P.SKIRT_T), y, z), (-s, 0, 0), [f"skirt_{n}"], "body")
X0 = P.BOSS_OUT
screw("s_pivot", "M3x25", (X0, *P.PIVOT), (-1, 0, 0), ["arm"], "arm", tool="ph2",
      reason="bolt through the right boss and the chassis lug, thread cut 7 mm deep into the left boss; the arm turns on its shank")
seats["s_pivot"] = {"grip": P.BOSS_OUT + P.RAIL_IN}            # clear through the right boss and the lug, thread in the left boss
X1 = P.RAIL_OUT
bought("nut_link", "nut", "nut_m2", (X1 + .8, *P.ARM_PIN), (0, 90, 0), **ON_ARM)
screw("s_link", "M2x22", (-X1, *P.ARM_PIN), (1, 0, 0), ["arm"], "nut_link")
seats["s_link"] = surface_nut(2 * X1)


# ---- wires
def lane(x, dz, back=False):
    """Two waypoints that take a wire past the servo horn, in the gap between the link and the battery."""
    pts = [[x, y, P.IN_Z + dz] for y in (P.TOWER_Y[0] - 5, P.TOWER_Y[1] + 3)]
    return pts[::-1] if back else pts


OPEN = {"external": True, "exposed_reason": "crosses the open gap between the lids where link and arm move; leads lie bare there on the real robot too (AWS 67)"}
VIA = {"w_sw": lane(P.WIRE_LANE[1], 2), "w_mrl": lane(P.WIRE_LANE[0], 4, True), "w_mrr": lane(P.WIRE_LANE[1], 4, True)}
for wid, a, b, awg, kind in (("w_bat", "battery.xt30", "switch.in", 24, "power"), ("w_sw", "switch.out", "esc.bat", 24, "power"),
                             ("w_mfr", "esc.m1", "motor_fr.terminals", 28, "motor"), ("w_mrr", "esc.m1", "motor_rr.terminals", 28, "motor"),
                             ("w_mfl", "esc.m2", "motor_fl.terminals", 28, "motor"), ("w_mrl", "esc.m2", "motor_rl.terminals", 28, "motor"),
                             ("w_servo", "esc.wpn", "servo.signal", 28, "signal")):
    wire(wid, a, b, awg, kind, via=VIA.get(wid), **(OPEN if wid in ("w_servo", "w_mrr") else {}))

NAME = "PLA-ST is a Perfectly Legitimate Choice of Material"
SOURCE = "AWS wiki photos, AWS 63, 65 and 67"
photos = json.loads((HERE / "REFERENCE.json").read_text())["photos"]
spec = {
    "name": NAME, "profile": "aws2025", "robot_type": "lifter", "locomotion": "wheeled",
    "reference_copy": {"robot": NAME, "source": SOURCE},
    "proven_design": {"robot": NAME, "source": SOURCE},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150},
               {"id": "c_size", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150}],
    "parts": parts, "fasteners": screws, "connections": links, "allow_overlap": overlaps, "wires": wires,
    "reference": [{"image": f"reference/{p}", "mask": f"reference/{Path(p).stem}_mask.png", "view": "iso", "approximate": True}
                  for p in photos],
}


def make_spec():
    """For robot.cad.chassis.variant."""
    return spec, seats


if __name__ == "__main__":
    write_spec(HERE, spec, end="\n", holes=True, hole_fixes=seats)
