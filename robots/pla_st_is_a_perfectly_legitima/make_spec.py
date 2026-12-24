"""Writes spec.json from src/plast/params.py. Run `sh robots/pla_st_is_a_perfectly_legitima/build.sh` for the whole chain."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from plast import params as P  # noqa: E402
from plast.parts import WHEELS, lid_screws  # noqa: E402

OUT = HERE / "spec.json"
if sys.argv[1:] == ["seats"]:                                     # after the hole records are filled in
    raw = json.loads(OUT.read_text())
    for f in raw["fasteners"]:
        if depth := f.pop("nut_on_face", None):
            f["hole"] |= {"into": "nut", "nut_fit": "surface", "nut_z": depth}
        if f["id"] == "s_pivot":                                  # clear through the right boss and the lug, thread in the left boss
            f["hole"] |= {"grip": P.BOSS_OUT + P.RAIL_IN}
    OUT.write_text(json.dumps(raw, indent=1) + "\n")
    sys.exit()

REV = hashlib.sha256(b"".join(p.read_bytes() for p in sorted((HERE / "src").rglob("*.py")))).hexdigest()[:10]
SLATE, CLEAR, ALU, BLACK, STEEL = "#5d6478", "#a9d8c4", "#c9c5c0", "#26272b", "#b9bec4"
SIDES = (("r", 1), ("l", -1))
parts, screws, links, overlaps, wires = [], [], [], [], []


def r4(v):
    return [round(float(a), 4) for a in v]


def made(pid, kind, material, color, label, process="fdm", orient="+z", **kw):
    p = {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "label": label,
         "shape": {"type": "model", "file": "src/build_plast.py", "params": {"part": pid, "rev": REV}},
         "at": [0, 0, 0], "rot": [0, 0, 0], **kw}
    if process == "fdm":
        p["print_orientation"] = orient
    parts.append(p)


def bought(pid, kind, cat, at, rot=(0, 0, 0), **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cat, "at": r4(at), "rot": r4(rot), **kw})


def screw(sid, size, at, d, through, into, head="button", tool="ph1", **kw):
    screws.append({"id": sid, "designation": size, "at": r4(at), "dir": r4(d), "through": through, "threads_into": into,
                   "head": head, "tool": tool, "removable": True, "material": "steel", **kw})


def on_face(depth):
    """These nuts sit on the outside of the wall, `depth` behind the screw head: no pocket, just a face to bear on."""
    return {"nut_on_face": round(depth, 3)}


def join(a, b, method, reason, **kw):
    links.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def insert(pid, host, at, rot=(0, 0, 0), **kw):
    bought(pid, "insert", "heatset_m2", at, rot, retained="press_fit", **kw)
    join(pid, host, "press_fit", "M2 brass heat-set insert melted into its printed bore; the knurl carries screw pull-out",
         interference_mm=0.15)
    overlaps.append({"a": pid, "b": host, "max_depth_mm": 0.2, "reason": "knurled insert melted into a smaller bore"})


ARM_JOINT = {"kind": "revolute", "axis": [1, 0, 0], "pivot": r4([0, *P.PIVOT]), "min": 0, "max": P.ARM_MAX, "default": 0}
HORN_JOINT = {"kind": "revolute", "axis": [1, 0, 0], "pivot": r4([0, *P.SERVO_OUT]), "min": 0, "max": P.ARM_MAX, "default": 0}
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
overlaps.append({"a": "link_pin", "b": "horn", "max_depth_mm": 0.3, "reason": "thread cut into a smaller bore"})
for a in ("link_pin", "horn"):
    overlaps.append({"a": a, "b": "link", "max_depth_mm": 6, "reason": "horn, link and arm are one parallelogram loop: the link is "
                     "pinned to the horn and follows it. Sweeping the horn alone breaks the loop; tests/test_linkage.py "
                     "moves all of it together and measures the clearances"})

# ---- drive: one gearmotor and one mecanum wheel per corner
for k, (s, ay, hand) in WHEELS.items():
    w, h, m = f"wheel_{k}", f"hub_{k}", f"motor_{k}"
    made(w, "wheel", "tpu", BLACK, f"mecanum roller set, {'right' if hand > 0 else 'left'} hand: 8 rubber-sleeved barrel rollers at 45 degrees, drawn as "
         "one solid with their core", orient="+x" if s < 0 else "-x", rotates_with=w, tyre_of=h,
         joint={"kind": "revolute", "axis": [s, 0, 0], "pivot": r4([s * P.WHEEL_IN, ay, P.AXLE_Z]), "min": 0, "max": 360, "default": 0})
    made(h, "other", "pla_st", SLATE, "mecanum hub: star plate with 8 lobes and D-bore", orient="+x" if s < 0 else "-x", parent=w,
         rotates_with=w)
    bought(m, "motor", P.MOTOR, (s * P.MOTOR_CX, ay, P.AXLE_Z), (0, 0, 0 if s > 0 else 180), retained="interlock", exposed=True,
           exposed_reason="the gearbox stands between the open box corner and its wheel, bare on the real robot (all photos)")
    join(m, h, "press_fit", "D-bore hub pressed on the 3 mm D-shaft: the flat carries the drive torque", interference_mm=0.1,
         mechanical_key=True)
    join(w, h, "press_fit", "roller core ring pressed on the hub drum and keyed by the star lobes", interference_mm=0.05, mechanical_key=True)
    join(m, "body", "interlock", "gearbox sits in a printed cradle with a face plate and a tail stop; the screwed lid clamps it from above",
         mechanical_key=True)
    overlaps.append({"a": m, "b": h, "max_depth_mm": 0.6, "reason": "D-bore pressed on the D-shaft"})

# ---- electronics
bought("servo", "servo", "servo_cs07_no_ears", P.SERVO_AT, (180, -90, 0), retained="interlock", exposed=True,
       exposed_reason="the clear tower lid shows the servo in all photos")
join("servo", "body", "interlock", "servo stands in a box of printed ribs that takes the lifting reaction; the screwed lid clamps it",
     mechanical_key=True)
join("servo", "horn", "shaft", "horn hub on the servo output spline, held by the servo's own centre screw", mechanical_key=True)
bought("battery", "battery", "lipo_2s_180", P.BATTERY_AT, (90, 0, 0), retained="interlock")
join("battery", "body", "interlock", "pack fills the tower between both walls and printed end stops; the saddle under the lid holds it down",
     mechanical_key=True)
bought("esc", "esc", "bbb_malenki_nano", P.ESC_AT, retained="interlock")
join("esc", "body", "interlock", "board drops between printed fences and the front motors above keep it down", mechanical_key=True)
bought("switch", "switch", "switch_bbb_ant_rvrn2", P.SWITCH_AT, (90, 0, 0), tool_free=True, marked=True)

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
X1 = P.RAIL_OUT
bought("nut_link", "nut", "nut_m2", (X1 + .8, *P.ARM_PIN), (0, 90, 0), **ON_ARM)
screw("s_link", "M2x22", (-X1, *P.ARM_PIN), (1, 0, 0), ["arm"], "nut_link", **on_face(2 * X1))

# ---- wires
def lane(x, dz, back=False):
    """Two waypoints that take a wire past the servo horn, in the gap between the link and the battery."""
    pts = [r4([x, y, P.IN_Z + dz]) for y in (P.TOWER_Y[0] - 5, P.TOWER_Y[1] + 3)]
    return pts[::-1] if back else pts


OPEN = {"external": True, "exposed_reason": "crosses the open gap between the lids where link and arm move; leads lie bare there on the real robot too (AWS 67)"}
VIA = {"w_sw": lane(P.WIRE_LANE[1], 2), "w_mrl": lane(P.WIRE_LANE[0], 4, True), "w_mrr": lane(P.WIRE_LANE[1], 4, True)}
for wid, a, b, awg, kind in (("w_bat", "battery.xt30", "switch.in", 24, "power"), ("w_sw", "switch.out", "esc.bat", 24, "power"),
                             ("w_mfr", "esc.m1", "motor_fr.terminals", 28, "motor"), ("w_mrr", "esc.m1", "motor_rr.terminals", 28, "motor"),
                             ("w_mfl", "esc.m2", "motor_fl.terminals", 28, "motor"), ("w_mrl", "esc.m2", "motor_rl.terminals", 28, "motor"),
                             ("w_servo", "esc.wpn", "servo.signal", 28, "signal")):
    wires.append({"id": wid, "from": a, "to": b, "awg": awg, "kind": kind, "slack_mm": 5, **({"via": VIA[wid]} if wid in VIA else {}),
                  **(OPEN if wid in ("w_servo", "w_mrr") else {})})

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
OUT.write_text(json.dumps(spec, indent=1) + "\n")
print(f"{OUT.name}: {len(parts)} parts, {len(screws)} screws, {len(wires)} wires, rev {REV}")
