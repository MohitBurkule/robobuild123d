"""Write robots/shark_attack/spec.json from src/shark_attack/params.py. Run: python robots/shark_attack/make_spec.py [barb]

Two builds share everything but the front and the fin: four clear forks and a clear fin blade (photos AWS72 / AWS74,
spec.json) and two grey barbed forks with a blue printed blade (photo AWS76, `barb`, writes spec_barb.json).

Made parts are built in world coordinates at rest, so they sit at the origin; moving ones carry a joint.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..")), os.path.join(HERE, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from shark_attack import params as P  # noqa: E402
from shark_attack import parts as G  # noqa: E402

BARB = "barb" in sys.argv[1:]
OUT = os.path.join(HERE, "spec_barb.json" if BARB else "spec.json")
BLUE, CLEAR, SILVER, GREY, BLACK = "#1668c7", "#bfe3dc", "#c9cdd3", "#7f868b", "#202226"
PLASTIC = "abs"
EXPIRES = "[expires 2028-12-31]"
parts, fasteners, connections, overlaps = [], [], [], []


def r4(p):
    return [round(float(v), 4) for v in p]


def made(pid, kind, label, orient, color, material=PLASTIC, process="fdm", part=None, **kw):
    p = {"id": pid, "kind": kind, "material": material, "process": process,
         "shape": {"type": "model", "file": "src/build_shark_attack.py", "params": {"part": part or pid}},
         "at": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0], "color": color, "label": label, **kw}
    if process == "fdm":
        p["print_orientation"] = orient
    parts.append(p)


def bought(pid, kind, cid, at, rot, label, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r4(at), "rot": r4(rot), "label": label, **kw})


def connect(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def overlap(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": f"{reason} {EXPIRES}"})


def screw(fid, at, direction, through, into, length, grip, **kw):
    hole = {"d": P.M2, "clearance_d": P.CLEAR_D, "into": "through", "side": "head", "length": length, "head": "button",
            "head_std": "ISO 7380-1", "head_dk": P.BTN_D, "head_k": P.BTN_H, "grip": round(grip, 3)}
    fasteners.append({"id": fid, "designation": f"M2x{length}", "material": "steel", "at": r4(at), "dir": r4(direction),
                      "through": through, "threads_into": into, "tool": "hex1.3", "removable": True, "head": "button",
                      "hole": hole, **kw})


def insert(pid, top, direction, host, rot, **kw):
    """Heat-set insert whose open end is flush at `top`, bore running along `direction`."""
    bought(pid, "insert", "heatset_m2", [top[i] + direction[i] * P.INSERT_L / 2 for i in range(3)], rot,
           f"M2 heat-set insert in {host}", retained="press_fit", **kw)
    connect(pid, host, "press_fit", "M2 brass heat-set insert melted into its printed boss; the knurl keys it against pull-out",
            interference_mm=0.1)
    overlap(pid, host, 0.15, "heat-set OD 3.2 melted into the 3.0 mm printed bore")


DOWN, X_AXIS = (0.0, 0.0, -1.0), [0, 90, 0]
SLOPE_DEG = P.math.degrees(P.SLOPE)

# ------------------------------------------------------------------------------------------------ made parts
made("tub", "structure", "blue printed tub: floor, walls, arm post, servo posts, motor cradles", "+z", BLUE)
made("deck", "structure", "black printed inner deck, clamps motors and battery, carries and hides the ESC", "+z", BLACK)
made("lid", "structure", "blue printed lid with the two humps", "+z", BLUE)
made("panel_r", "armor", "right side panel, clear polycarbonate with folded rear corner", None, CLEAR, "pc", "sheet_bent")
made("panel_l", "armor", "left side panel, clear polycarbonate with folded rear corner", None, CLEAR, "pc", "sheet_bent")
if BARB:
    made("plate", "armor", "blue printed front plate with two fork slots", "+y", BLUE, part="plate_barb")
    for tag, side in (("r", "right"), ("l", "left")):
        made(f"barb_{tag}", "fork", f"{side} barbed fork, aluminium plate", None, GREY, "aluminium", "waterjet")
        connect(f"barb_{tag}", "tub", "press_fit", "the fork's tang is pressed into a slot of the tub nose, 0.05 mm tight per side; it is taller than "
                "the slot in the front plate, so the screwed plate locks it in as well", interference_mm=0.1, mechanical_key=True)
        overlap(f"barb_{tag}", "tub", 0.1, "2.5 mm tang pressed into its 2.4 mm printed slot")
else:
    made("plate", "armor", "blue printed front plate, notched for the arm", "+y", BLUE)
    made("comb", "fork", "four clear polycarbonate forks folded out of one sheet, clamped behind the plate", None, CLEAR, "pc", "sheet_bent")
turn = {"kind": "revolute", "axis": [-1.0, 0.0, 0.0], "pivot": r4([0.0, *P.HINGE]), "min": 0.0, "max": P.STRIKE_DEG, "default": 0.0}
made("arm", "weapon", "blue axe arm: two knuckles astride the post, the left one is the 11 tooth gear", "+x", BLUE,
     weapon={"kind": "axe", "motor": "servo", "reduction": round(P.RATIO, 3)}, actuated_by="servo", joint=turn)
if BARB:
    made("blade", "other", "blue printed shark fin, the axe head", "+x", BLUE, parent="arm")
else:
    made("blade", "other", "clear polycarbonate shark fin, the axe head", None, CLEAR, "pc", "laser", parent="arm")
made("pin", "pin", "3 mm steel dowel, arm pivot", None, SILVER, "steel", "cots", stock="3 mm dowel pin", retained="press_fit")
made("servo_gear", "other", "20 tooth sector on the servo spline", "+x", BLACK, "nylon", rotates_with="servo_gear", actuated_by="servo",
     joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4([0.0, P.AXIS_Y, P.AXIS_Z]), "min": 0.0,
            "max": round(P.STRIKE_DEG * P.RATIO, 1), "default": 0.0})

# ---------------------------------------------------------------------------------------------- bought parts
for side, tag in ((1, "r"), (-1, "l")):
    bought(f"motor_{tag}", "motor", P.MOTOR_ID, [side * P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z], [0, 0, 90 * (1 - side)],
           "N10 1000 rpm gearmotor, clamped between cradle and inner deck")
    made(f"wheel_{tag}", "wheel", "printed TPU wheel, hidden behind the side panel", "+x", BLACK, "tpu",
         joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4([side * P.WHEEL_X, P.WHEEL_Y, P.AXLE_Z]),
                "min": 0.0, "max": 360.0, "default": 0.0})
    connect(f"motor_{tag}", f"wheel_{tag}", "press_fit", "D-bore in the TPU hub grips the flat of the 3 mm motor shaft and "
            "carries the drive torque; the side wall outboard stops it walking off", interference_mm=0.1, mechanical_key=True)
    overlap(f"motor_{tag}", f"wheel_{tag}", 1.5, "D-shaft pressed into the TPU D-bore: the shaft turns with the wheel, the model's shaft stands still")
    connect(f"motor_{tag}", "tub", "interlock", "gearmotor drops into a cradle that boxes it in on five sides; the screwed "
            "inner deck closes the top", mechanical_key=True)
bought("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.AXIS_Z], [90, 0, 90], "9 g servo, drives the arm through the gear pair")
bought("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.FLOOR_Z + P.BAT_H / 2], [0, 0, 90], "2S 180 mAh LiPo", retained="pocket")
bought("esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [0, 0, 90], "Malenki Nano receiver + ESC", retained="adhesive")
bought("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.FLOOR_Z + P.SW_LIFT + P.SW_H / 2], [180, 0, 0], "slide switch, worked through the belly",
       tool_free=True, marked=True, off_dir=[-1, 0, 0], actuation=[1, 0, 0], retained="adhesive")

# ------------------------------------------------------------------------------------------ screws and inserts
front = ["plate"] if BARB else ["plate", "comb"]
for i, (x, yz) in enumerate(G.plate_screws()):
    screw(f"bolt_plate{i}", (x, *yz), P.PLATE_IN, front, f"insert_plate{i}", 8, P.STACK)
    insert(f"insert_plate{i}", (x, *P.plate(yz[1], P.STACK)), P.PLATE_IN, "tub", [SLOPE_DEG - 90, 0, 0])
for i, (x, y, z) in enumerate(G.lid_screws()):
    grip = z - P.TUB_TOP
    screw(f"bolt_lid{i}", (x, y, z), DOWN, ["lid"], f"insert_lid{i}", 8 if z == P.PAD_TOP else 5, grip)
    insert(f"insert_lid{i}", (x, y, P.TUB_TOP), DOWN, "tub", [0, 0, 0])
for i, (x, y) in enumerate(P.DECK_SCREWS):
    screw(f"bolt_deck{i}", (x, y, P.DECK_Z + P.DECK_T), DOWN, ["deck"], f"insert_deck{i}", 5, P.DECK_T, access_before=["lid"])
    insert(f"insert_deck{i}", (x, y, P.DECK_Z), DOWN, "tub", [0, 0, 0])
for side, tag in ((1, "r"), (-1, "l")):
    into = (-float(side), 0.0, 0.0)
    for i, at in enumerate(G.panel_screws(side)):
        screw(f"bolt_panel_{tag}{i}", at, into, [f"panel_{tag}"], f"insert_panel_{tag}{i}", 5, P.PANEL_T)
        insert(f"insert_panel_{tag}{i}", (side * P.TUB_X, *at[1:]), into, "tub", X_AXIS)
for i, yz in enumerate((P.MID, P.REAR)):
    screw(f"bolt_blade{i}", (P.ARM_MID_X + P.ARM_X, *yz), (-1.0, 0.0, 0.0), ["arm", "blade"], f"insert_blade{i}", 16, 2 * P.ARM_X - P.INSERT_L, parent="arm", lock="threadlock")
    insert(f"insert_blade{i}", (P.ARM_MID_X - P.ARM_X + P.INSERT_L, *yz), (-1.0, 0.0, 0.0), "arm", X_AXIS, parent="arm")
for i, yz in enumerate(G.servo_screws()):
    screw(f"bolt_servo{i}", (P.SERVO_X + P.EAR_X0, *yz), (1.0, 0.0, 0.0), ["servo"], "tub", 8, P.EAR_X1 - P.EAR_X0, access_before=["wheel_l", "motor_l"],
          reason="servo ear screw: self-tapped along the layers into a post as deep as the screw is long, only undone to change the servo")
screw("bolt_gear", (P.SECTOR_X[1] - P.HEAD_SINK, P.AXIS_Y, P.AXIS_Z), (-1.0, 0.0, 0.0), ["servo_gear"], "servo", 10, P.SECTOR_X[1] - P.HEAD_SINK - P.SERVO_TOP_X,
      rotates_with="servo_gear", access_before=["battery"], reason="driven through the hole in the arm post; the servo's own centre screw holds the sector on the spline")

# ----------------------------------------------------------------------------------------------- connections
connect("servo_gear", "servo", "shaft", "sector hub moulded over the servo spline and held by the servo's centre screw; carries the arm torque",
        clearance_mm=0.05, mechanical_key=True)
connect("pin", "tub", "press_fit", "3 mm steel dowel pressed through the arm post; it stands out on both sides and carries both knuckles",
        interference_mm=0.1, mechanical_key=True)
overlap("pin", "tub", 0.15, "dowel pressed into its 2.9 mm bore")
connect("arm", "pin", "shaft", "the arm's two knuckles turn on the dowel and straddle the post, which takes side loads", clearance_mm=0.12)
connect("battery", "tub", "interlock", "fence walls on the floor locate the pack and two pads of the screwed inner deck hold it down", mechanical_key=True)
connect("esc", "deck", "glue", "receiver / ESC board bonded to the inner deck with silicone, so shocks go into the soft bond")
connect("switch", "tub", "glue", "switch body bonded with epoxy inside its printed fence, slider through the belly slot")

wires = [
    {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 22, "kind": "power", "slack_mm": 8.0},
    {"id": "w_sw_esc", "from": "switch.out", "to": "esc.bat", "awg": 22, "kind": "power", "slack_mm": 8.0},
    {"id": "w_esc_mr", "from": "esc.m1", "to": "motor_r.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_esc_ml", "from": "esc.m2", "to": "motor_l.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_esc_servo", "from": "esc.wpn", "to": "servo.signal", "awg": 26, "kind": "signal", "slack_mm": 6.0},
]
for w in wires:
    if w["id"] in P.LEADS:
        w["via"] = [r4(p) for p in P.LEADS[w["id"]]]
photos = ["shark_attack.aws72", "shark_attack.aws74", "shark_attack.aws76"]
spec = {
    "name": "shark_attack_barb" if BARB else "shark_attack", "profile": "aws2025", "robot_type": "other", "locomotion": "roller",
    "reference_copy": {"robot": "Shark Attack", "source": "AWS wiki photos aws72, aws74, aws76"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "claims": [
        {"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
        {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "reference": [{"image": f"reference/{p}.webp", "mask": f"reference/{p}_mask.png", "view": "iso", "approximate": True} for p in photos],
    "gears": [{"a": "servo_gear", "b": "arm", "teeth_a": P.Z_SERVO, "teeth_b": P.Z_ARM, "module": P.MODULE}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
    "teardown": [{"parts": [f"motor_{t}", f"wheel_{t}"], "dir": [0, 0, 1],
                  "reason": "wheel is pressed on the shaft on the bench, then the pair drops into the open cradle"} for t in "rl"]
                + [{"parts": ["servo", "servo_gear", "bolt_gear"], "dir": [0, 0, 1],
                    "reason": "the sector is screwed to the servo on the bench; the pair drops in beside the arm post"},
                   {"parts": ["pin"], "path": [[P.PIN_OUT, 0, 0], [0, 0, 1]],
                    "reason": "dowel driven out to the right above the inner deck, then lifted out"},
                   {"parts": ["switch"], "path": [[0, -P.SW_BACK, 0], [0, 0, 1]],
                    "reason": "with the battery out the switch slides back out of its open pocket and up"}],
    "service_pose": [
        {"parts": ["arm", "blade", "bolt_blade0", "bolt_blade1", "insert_blade0", "insert_blade1"], "axis_at": [0, *P.HINGE],
         "axis_dir": [-1, 0, 0], "deg": P.STRIKE_DEG, "reason": "axe swung forward by hand so that the lid lifts off"},
        {"parts": ["servo_gear", "bolt_gear"], "axis_at": r4([0, P.AXIS_Y, P.AXIS_Z]), "axis_dir": [1, 0, 0],
         "deg": P.STRIKE_DEG * P.RATIO, "reason": "turns with the arm through the gear pair"}],
    "notes": "Generated by robots/shark_attack/make_spec.py from src/shark_attack/params.py. "
             + ("Barbed forks and printed fin of AWS76." if BARB else "Clear forks and clear fin of AWS72 / AWS74."),
}
with open(OUT, "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections")
