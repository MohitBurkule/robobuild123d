"""Write robots/ant_ratchet/spec.json from src/ant_ratchet/params.py. Run: python robots/ant_ratchet/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", ".."), os.path.join(HERE, "src")]

from ant_ratchet import params as P  # noqa: E402
from ant_ratchet import parts as G  # noqa: E402
from robot.cad import fastener_catalog as fc  # noqa: E402

RED, PINK, BLACK, CLEAR, STEEL = "#b3261e", "#e6b9b4", "#17181a", "#c9d6d2", "#b9bec4"
SIDES = ((1, "l"), (-1, "r"))
SCREW_D = 2.0


def r3(p):
    return [round(float(v), 4) for v in p]


def made(id, kind, material, process, **kw):
    out = {"id": id, "kind": kind, "material": material, "process": process, "at": [0, 0, 0], "rot": [0, 0, 0],
           "rotates_with": "fixed",
           "shape": {"type": "model", "file": "src/build_ant_ratchet.py", "params": {"part": id}}}
    out.update(kw)
    return out


def cots(id, kind, catalog, at, rot, **kw):
    return {"id": id, "kind": kind, "catalog": catalog, "at": r3(at), "rot": r3(rot), "rotates_with": "fixed", **kw}


parts, fasteners, connections, overlaps, wires = [], [], [], [], []


def connect(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def overlap(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": reason})


def screw(id, length, head, at, d, through, host, grip, insert_rot, tool="hex1.3", parent=None, hole=None):
    """One M2 screw: `at` is the head's bearing point; its heat-set insert sits at the joint face, `grip` further on."""
    dk, k = fc.head(SCREW_D, head)
    ins = f"ins_{id}"
    pos = G.along(at, d, grip + P.INSERT_L / 2)
    part = cots(ins, "insert", P.INSERT_ID, pos, insert_rot, retained="press_fit",
                label=f"M2 heat-set for {id}")
    if parent:
        part.update(rotates_with="lifter")
        part["at"] = r3(pos)
        part["parent"] = parent
    parts.append(part)
    connect(ins, host, "press_fit", "M2 brass heat-set pressed hot into a printed 3.1 mm bore", interference_mm=0.1)
    rec = {"d": SCREW_D, "length": float(length), "head": head, "head_std": fc.head_standard(SCREW_D, head),
           "head_dk": dk, "head_k": k, "clearance_d": P.CLEAR_D, "into": "through", "side": "head", "grip": round(grip, 4)}
    rec.update(hole or {})
    fasteners.append({"id": id, "designation": f"M2x{length}", "material": "steel", "at": r3(at), "dir": r3(d),
                      "through": [through], "threads_into": ins, "tool": tool, "removable": True,
                      "head": fc.SPEC_HEAD[head] or "socket", "hole": rec})


# ------------------------------------------------------------------------------------------------- made parts
pivot = r3([0, 0, P.PIV_Z])
parts += [
    made("chassis", "structure", "petg", "fdm", print_orientation="+z", color=RED,
         label="one-piece red body: ribbed cheeks, side pods, floor, closed drive motor pockets"),
    made("lid", "structure", "petg", "fdm", print_orientation="-z", color=RED,
         label="flush rear lid with switch slot and LED hole, five countersunk M2"),
    made("lifter_plate", "weapon", "pc", "sheet_bent", color="#c8574c", rotates_with="lifter",
         weapon={"kind": "lifter", "motor": "lift_motor"}, actuated_by="lift_motor",
         joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": pivot, "min": 0, "max": P.LIFT_DEG, "default": 0},
         label="1 mm clear polycarbonate lifter face over the art print, lower edge bent flatter as the lip"),
    made("lifter", "other", "petg", "fdm", print_orientation="+x", color=RED, parent="lifter_plate",
         rotates_with="lifter",
         label="printed lifter frame: top bar, plate backing, side rails, motor box on the pivot axis"),
    made("pivot_pin", "pin", "steel", "turned", color=STEEL, retained="press_fit",
         label="turned 4 mm pivot pin with washer and nut face, pressed in the cheek"),
    made("anchor_hub", "shaft", "aluminium", "turned", secondary_ops=["flat", "keyway"], color=STEEL,
         retained="press_fit", label="fixed journal: keyed in the cheek, holds the lifter motor's D-shaft"),
]
for s, t in SIDES:
    hub, ty = f"whub_{t}", f"wheel_{t}"
    axle = r3([s * P.WHEEL_X, P.WHEEL_Y, P.AXLE_Z])
    parts += [
        made(f"guard_{t}", "armor", "pc", "sheet_bent", color=CLEAR, secondary_ops=["chamfer"],
             label="1.5 mm clear polycarbonate wheel guard, one 16 degree bend"),
        made(f"skid_{t}", "armor", "tpu", "fdm", print_orientation="+z", color=BLACK,
             label="black TPU corner skid, two recessed screws"),
        made(hub, "other", "petg", "fdm", print_orientation="+x" if s > 0 else "-x", at=axle, color=RED,
             rotates_with=hub,
             joint={"kind": "revolute", "axis": [float(s), 0, 0], "pivot": axle, "min": 0, "max": 360, "default": 0},
             label="printed wheel with D-bore on the N10 shaft"),
        made(ty, "wheel", "tpu", "fdm", print_orientation="+x", color=PINK, parent=hub, rotates_with=hub, tyre_of=hub,
             label="pale pink TPU gear-tread tyre"),
        cots(f"motor_{t}", "motor", P.DRIVE_ID, [s * (P.DRIVE_FACE_X - P.DRIVE_SHAFT_X), P.WHEEL_Y, P.AXLE_Z],
             [90, 0, 90 * (1 - s)], retained="press_fit", label="N10 drive gearmotor in its closed pocket"),
    ]
    connect(hub, f"motor_{t}", "press_fit", "D-bore on the 3 mm D-shaft; the flat carries the drive torque",
            interference_mm=0.05, mechanical_key=True)
    overlap(hub, f"motor_{t}", 0.6, "the wheel's D flat sits on the shaft flat; the catalogue shaft is drawn round there")
    connect(ty, hub, "press_fit", "TPU ring stretched and bonded over the printed rim", interference_mm=0.1)
    connect(f"motor_{t}", "chassis", "interlock", "gearmotor in a snug printed pocket closed on five sides; it cannot walk "
            "out because the wheel on its shaft meets the bolted wheel guard after 1.4 mm", mechanical_key=True)
    connect(f"motor_{t}", "chassis", "glue", "a dab of E6000 at the pocket mouth stops the 1 mm slide outwards")
    connect(f"skid_{t}", "chassis", "interlock", "besides its two screws the skid hooks round the front of the cheek toe, "
            "so knocks on its nose bear on the cheek", mechanical_key=True)

parts += [
    cots("lift_motor", "motor", P.LIFT_ID, [P.LIFT_AT_X, 0, P.PIV_Z], [90 - P.DIP, 0, 0], parent="lifter_plate",
         retained="press_fit", label="N10 300 rpm gearmotor inside the lifter; its shaft is held by the fixed hub"),
    cots("battery", "battery", P.BATTERY_ID, [0, P.BAT_Y, P.FLOOR_Z1 + P.BAT_SIZE[2] / 2], [0, 0, 180],
         retained="tape", label="2S 180 mAh LiPo between ribs on the floor"),
    cots("esc", "esc", P.ESC_ID, [0, P.ESC_Y, P.ESC_Z], [-90, 0, 0], retained="tape",
         label="Malenki-Nano: receiver and three brushed channels"),
    cots("switch", "switch", P.SWITCH_ID, [*P.SWITCH_XY, P.SWITCH_Z], [0, 0, 0], retained="press_fit", tool_free=True,
         marked=True, actuation=[1, 0, 0], label="slide switch in the lid slot, marked ON / OFF"),
]
parts[-4]["rotates_with"] = "lifter"

# ------------------------------------------------------------------------------------------------- fasteners
for i, (x, y) in enumerate(G.lid_screws()):
    screw(f"lid{i}", 6, "csk", (x, y, P.BODY_H), (0, 0, -1), "lid", "chassis", P.LID_T, [0, 0, 0],
          hole={"csk_angle": 90.0, "csk_d": P.CSK_D, "csk_depth": P.CSK_CONE, "sink": 0.0})
for i, at in enumerate(G.plate_screws()):
    screw(f"plate{i}", 4, "button", G.along(at, G.PLATE_IN, -P.PLATE_T), G.PLATE_IN, "lifter_plate", "lifter",
          P.PLATE_T, [-P.SLOPE, 0, 0], parent="lifter_plate")
for i, at in enumerate(G.face_screws()):
    fasteners.append({"id": f"lift_face{i}", "designation": "M1.6x4", "material": "steel", "at": r3(at), "dir": [-1, 0, 0],
                      "through": ["lifter"], "threads_into": "lift_motor", "tool": "hex1.5", "removable": True,
                      "head": "socket", "lock": "threadlock",
                      "hole": {"d": 1.6, "length": 4.0, "head": "cap", "head_std": "ISO 4762", "head_dk": P.FACE_HEAD_D,
                               "head_k": P.FACE_HEAD_K, "clearance_d": P.FACE_CLEAR_D, "into": "through", "side": "head",
                               "grip": P.MOTOR_FLANGE_T}})
SKID_T = P.SKID_T * P.FL_N[0]
for s, t in SIDES:
    def flip(v):
        return (s * v[0], v[1], v[2])
    for i, (at, d) in enumerate(G.guard_screws()):
        screw(f"guard_{t}{i}", 6, "button", flip(at), flip(d), f"guard_{t}", "chassis", P.GUARD_T + P.SEAT,
              [0, 90, s * P.FLARE_DEG if d[1] else 0])
    for i, (at, d) in enumerate(G.skid_screws()):
        screw(f"skid_{t}{i}", 6, "cap", flip(G.along(at, d, P.SKID_HEAD_DEPTH)), flip(d), f"skid_{t}", "chassis",
              SKID_T - P.SKID_HEAD_DEPTH, [0, 90, s * P.FLARE_DEG], tool="hex1.5",
              hole={"cbore_d": P.CBORE_D, "cbore_depth": P.SKID_HEAD_DEPTH})

# ------------------------------------------------------------------------------------------------- connections
connect("lifter", "pivot_pin", "shaft", "the lifter's side flange turns on the 4 mm steel pin, 0.15 mm radial clearance",
        clearance_mm=0.15)
connect("lifter", "anchor_hub", "shaft", "the lifter's other flange turns on the 8 mm aluminium journal, so hits on "
        "the plate go into the cheek and not the gearbox", clearance_mm=0.15)
connect("lift_motor", "anchor_hub", "shaft", "the D-shaft is held still in the hub's D-bore, so the motor body turns "
        "the lifter", mechanical_key=True, clearance_mm=0.05)
connect("lift_motor", "lifter", "screw", "two M1.6 screws through the frame's end flange into the gearbox face; the snug box "
        "round the motor takes the torque", mechanical_key=True)
overlap("lift_motor", "anchor_hub", 0.6, "the shaft flat sits on the hub's D flat and stays still with the hub; the "
        "catalogue motor is one solid, so its shaft wrongly turns with the body when the lifter is swept")
connect("pivot_pin", "chassis", "press_fit", "4 mm pin pressed through the 5.5 mm cheek against its washer face",
        interference_mm=0.05)
connect("anchor_hub", "chassis", "press_fit", "milled flats key the hub flange in the cheek and take the lift torque; "
        "pressed in from outside", interference_mm=0.05, mechanical_key=True)
connect("battery", "chassis", "tape", "double-sided foam tape under the pack, printed ribs on all four sides take side loads")
connect("esc", "chassis", "tape", "foam tape between the board and the rear wall, its lower edge stands on the floor")
connect("switch", "lid", "press_fit", "switch body pushed into its snug slot and skirt in the lid, epoxy fillet below",
        interference_mm=0.05)

# ------------------------------------------------------------------------------------------------- wires
WIRES = json.load(open(os.path.join(HERE, "src", "wire_paths.json")))
for id, a, b, awg, kind in (("w_bat_sw", "battery.xt30", "switch.in", 22, "power"),
                            ("w_sw_esc", "switch.out", "esc.bat", 22, "power"),
                            ("w_esc_ml", "esc.m1", "motor_l.terminals", 26, "motor"),
                            ("w_esc_mr", "esc.wpn", "motor_r.terminals", 26, "motor"),
                            ("w_esc_lift", "esc.m2", "lift_motor.terminals", 26, "motor")):
    wires.append({"id": id, "from": a, "to": b, "awg": awg, "kind": kind, "slack_mm": 8.0,
                  **({"via": WIRES[id]} if WIRES.get(id) else {}),
                  **({"rotor_ok": "the lead ends on the lifter's own motor, so its last 15 mm moves with the lifter"}
                     if b.startswith("lift_motor") else {})})

spec = {
    "name": "Ant Ratchet",
    "profile": "aws2025",
    "robot_type": "lifter",
    "locomotion": "wheeled",
    "proven_design": {"robot": "Ant Ratchet", "source": "AWS 63, 72 and 76 entrant photos in reference/"},
    "reference": [{"image": f"reference/ant_ratchet.aws{n}.webp", "mask": f"reference/ant_ratchet.aws{n}_mask.png",
                   "view": "iso", "approximate": True} for n in (72, 76)],
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "can_run_inverted": False,
    "claims": [
        {"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
        {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
    "notes": "Generated by make_spec.py from src/ant_ratchet/params.py; do not edit by hand.",
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
    f.write("\n")
print(f"{len(parts)} parts, {len(fasteners)} screws")
