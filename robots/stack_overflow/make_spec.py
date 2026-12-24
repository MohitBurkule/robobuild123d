"""Regenerates spec.json from src/stackover/params.py. Run from the repo root: python3 robots/stack_overflow/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from stackover import params as P  # noqa: E402
from stackover import parts as G  # noqa: E402

O = [0.0, 0.0, 0.0]
UP, DOWN = [0, 0, 1], [0, 0, -1]
CLEAR, GREEN, ALU, GREY, BLACK, STEEL = "#cfdbe0", "#1f7a4d", "#b9b4b0", "#59627c", "#1d1e20", "#b9bec4"
PC = {"material": "pc", "process": "waterjet", "color": CLEAR}
PETG = {"material": "petg", "process": "fdm", "solid_fraction": 1.0, "color": GREY}
parts, fasteners, connections, wires, overlaps = [], [], [], [], []


def r4(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    parts.append({"id": pid, "kind": kind, "at": r4(at), "rot": [0.0, 0.0, 0.0], **kw,
                  "shape": {"type": "model", "file": "src/build_stack_overflow.py", "params": {"part": model or pid}}})


def cots(pid, kind, cid, at, rot=O, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r4(at), "rot": [float(a) for a in rot], **kw})


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def screw(sid, length, at, d, through, into, grip, **kw):
    """M2 pan-head thread-forming screw into a print."""
    fasteners.append({"id": sid, "designation": f"M2x{length}", "material": "steel", "at": r4(at), "dir": r4(d), "through": through,
                      "threads_into": into, "tool": "ph1", "removable": True, "head": "button",
                      "hole": {"d": 2.0, "clearance_d": P.M2_CLEAR, "into": "through", "side": "head", "length": float(length), "head": "button",
                               "head_std": "ISO 7380-1", "head_dk": 3.5, "head_k": 1.3, "grip": round(grip, 3), "pilot_d": P.M2_TAP},
                      "reason": "thread-forming screw into the print, over two diameters deep, as on the real robot", **kw})


OPEN_BAY = ("aws66 and aws67 show the board under the clear right lid with its leads running back into the open middle; "
            "the real robot has no wall between them, so the board's rear end is seen at a slant from there")
BARE_MOTORS = "aws66 shows the motor ends bare in the open middle of the real robot, between the two lid pieces"
SIDES = (("r", 1), ("l", -1))
# ------------------------------------------------------------------------------------------------ clear box
made("frame", "structure", **PETG, print_orientation="+z", label="grey-blue print: pivot towers, lift motor barrel and the support under the wedge")
made("floor", "structure", **PC, label="clear 1 mm polycarbonate floor")
made("rear", "armor", material="aluminium", process="waterjet", color=ALU, label="1 mm aluminium rear plate")
made("wedge", "wedge", material="aluminium", process="sheet_bent", color=ALU, label="1 mm aluminium folded wedge: centre face, two side facets, two ears")
for s, sx in SIDES:
    def flip(v):
        return [sx * v[0], v[1], v[2]]
    side, green, front, lid, blk = (f"{n}_{s}" for n in ("side", "green", "front", "lid", "block"))
    made(side, "structure", **PC, label="clear 1.5 mm polycarbonate side")
    made(green, "armor", material="fr4", process="waterjet", color=GREEN, label="green FR4 side armour, as at AWS 67")
    made(front, "armor", **PC, label="clear 1.5 mm front piece beside the wedge")
    made(lid, "armor", **PC, serviceable=True, label="clear 1 mm lid piece",
         split_cover_deviation="the real robot has two lid pieces: arm, gears and towers stand up between them, so one sheet cannot cover both")
    for n in ("corner", "mid"):
        made(f"post_{n}_{s}", "structure", **PETG, print_orientation="+z", label="printed post the sheets are screwed to")
    made(blk, "structure", **PETG, print_orientation="+z", label="printed drive motor block, closed behind by the rear plate")
    for i, (post, (y, z)) in enumerate(zip(("mid", "corner"), P.SIDE_SCREWS)):
        screw(f"scr_side_{post}_{s}", P.SIDE_SCREW_L, flip([P.HALF_W + P.GREEN_T, y, z]), [-sx, 0, 0], [green, side], f"post_{post}_{s}", P.GREEN_T + P.SIDE_T)
    for i, (at, d) in enumerate(G.front_screws(sx)):
        screw(f"scr_front_{s}{i}", P.SIDE_SCREW_L, at, d, [front], f"post_corner_{s}", P.FRONT_T)
    for host, (x, y) in zip((f"post_mid_{s}", f"post_corner_{s}", blk), P.LID_SCREWS):
        screw(f"scr_lid_{host}", P.SCREW_L, [sx * x, y, P.SIDE_TOP], DOWN, [lid], host, P.LID_T)
    for host, (x, y) in zip((f"post_mid_{s}", f"post_corner_{s}"), P.POST_FLOOR_SCREWS):
        screw(f"scr_floor_{host}", P.SCREW_L, [sx * x, y, P.SIDE_Z0], UP, ["floor"], host, P.FLOOR_T)
    for i, (x, y) in enumerate(P.BLOCK_FLOOR_SCREWS):
        screw(f"scr_floor_block_{s}{i}", P.SCREW_L, [sx * x, y, P.SIDE_Z0], UP, ["floor"], blk, P.FLOOR_T)
    for i, z in enumerate(P.REAR_SCREW_Z):
        screw(f"scr_rear_{s}{i}", P.SCREW_L, [sx * P.REAR_SCREW_X, P.REAR_Y - P.REAR_T, z], [0, 1, 0], ["rear"], blk, P.REAR_T)
    for i, (x, y) in enumerate(P.FRAME_SCREWS):
        screw(f"scr_floor_frame_{s}{i}", P.SCREW_L, [sx * x, y, P.SIDE_Z0], UP, ["floor"], "frame", P.FLOOR_T)
for i, (at, d) in enumerate(G.wedge_screws()):
    screw(f"scr_wedge_{i}", P.SCREW_L, at, d, ["wedge"], "frame", P.WEDGE_T)

for s in "rl":
    join(f"side_{s}", "floor", "interlock", "tab of the floor sheet in the notch of the side sheet: it takes the side loads, the screws only clamp", mechanical_key=True)

# ------------------------------------------------------------------------------------------------ drive
for s, sx in SIDES:
    m, h, w, b = f"motor_{s}", f"hub_{s}", f"wheel_{s}", f"block_{s}"
    cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z], [0, 0, 0 if sx > 0 else 180], rotates_with="fixed", exposed=True, exposed_reason=BARE_MOTORS)
    join(m, b, "screw", "two M1.6 screws through the block's cheek into the taps of the gearbox face, the usual face mount of a micro metal gearmotor")
    for i, v in enumerate((1, -1)):
        fasteners.append({"id": f"scr_face_{s}{i}", "designation": "M1.6x4", "material": "steel", "at": r4([sx * P.BLOCK_X1, P.AXLE_Y + v * P.FACE_SCREW, P.AXLE_Z]),
                          "dir": [-float(sx), 0.0, 0.0], "through": [b], "threads_into": m, "tool": "hex1.3", "removable": True, "head": "button",
                          "access_before": [h, w, f"side_{s}", f"green_{s}"],
                          "hole": {"d": 1.6, "length": 4.0, "head": "button", "head_std": "ISO 7380-1", "head_dk": 3.2, "head_k": 0.95, "clearance_d": P.M16_CLEAR,
                                   "into": "through", "side": "head", "grip": P.CHEEK_T},
                          "reason": "face mount: the screws clamp the gearbox face to the cheek"})
    at = [sx * P.WHEEL_X, P.AXLE_Y, P.AXLE_Z]
    made(h, "pulley", at=at, **{**PETG, "color": BLACK}, print_orientation="-x" if sx > 0 else "+x", rotates_with=h, label="printed wheel hub, D bore",
         joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4(at), "min": 0, "max": 360, "default": 0})
    made(w, "wheel", "tyre", material="rubber", process="molded", color="#26272a", tyre_of=h, parent=h, rotates_with=h, label="rubber tyre with fine cross ribs")
    join(h, m, "press_fit", "hub's D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
    join(w, h, "press_fit", "tyre stretched over the hub rim and bonded with contact glue", interference_mm=0.2, mechanical_key=True)
    overlaps.append({"a": h, "b": m, "max_depth_mm": 2.0,
                     "reason": "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep"})

# ------------------------------------------------------------------------------------------------ lifter
pivot = r4([0, P.PIVOT_Y, P.PIVOT_Z])
RATIO = P.GEAR_N / P.PINION_N
ON_ARM = {"parent": "arm", "rotates_with": "arm"}
made("arm", "weapon", **PETG, print_orientation="+x", rotates_with="arm", actuated_by="lift_motor",
     weapon={"kind": "lifter", "motor": "lift_motor", "reduction": RATIO},
     joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": pivot, "min": 0.0, "max": P.ARM_UP, "default": 0.0},
     label="printed lifting arm lying over the wedge")
made("arm_gear", "structure", **PETG, print_orientation="+x", **ON_ARM, label="sector gear on the pivot with the tongue the arm is screwed to")
made("sleeve", "other", material="tpu", process="molded", color=BLACK, **ON_ARM, label="black shrink sleeve on the finger")
for i, (at, d) in enumerate(G.arm_screws()):
    screw(f"scr_arm_{i}", P.ARM_SCREW_L, at, d, ["arm"], "arm_gear", P.ARM_T, parent="arm")
join("sleeve", "arm", "press_fit", "elastic sleeve stretched over the finger like heat-shrink, with contact glue underneath", interference_mm=0.1, mechanical_key=True)
made("pinion", "pulley", **PETG, print_orientation="+x", rotates_with="pinion", label="nine-tooth pinion on the lift motor",
     joint={"kind": "revolute", "axis": [-1.0, 0.0, 0.0], "pivot": r4([0, P.BARREL_Y, P.LIFT_Z]), "min": 0.0, "max": round(P.ARM_UP * RATIO, 3), "default": 0.0})
for pid, label in (("pivot_pin", "3 mm aluminium pivot of the arm"), ("bearing_pin", "3 mm aluminium pin, outer bearing of the pinion")):
    made(pid, "pin", material="aluminium", process="cots", stock="3 mm 7075 aluminium rod", color=STEEL, retained="press_fit", rotates_with="fixed", label=label)
    join(pid, "frame", "press_fit", "3 mm rod pressed into the printed tower, carries the arm's load in shear", interference_mm=0.05, mechanical_key=True)
join("arm_gear", "pivot_pin", "shaft", "the gear hub turns on the fixed pivot between the two towers", clearance_mm=P.PIN_RUN)
join("pinion", "bearing_pin", "shaft", "the free end of the pinion turns on this pin, so the tooth load does not bend the motor shaft", clearance_mm=P.PIN_RUN)
cots("lift_motor", "motor", P.LIFT_ID, [P.LIFT_FACE_X - P.LIFT_FACE, P.BARREL_Y, P.LIFT_Z], [90, 0, 0], rotates_with="fixed", exposed=True, exposed_reason=BARE_MOTORS, retained="glue",
     label="N10 300 rpm gearmotor in the left barrel")
join("lift_motor", "frame", "interlock", "gearmotor slid into its snug square bore up to the tower's cheek; the bore walls take the torque", mechanical_key=True)
join("lift_motor", "frame", "glue", "a dab of E6000 round the can at the open end of the barrel stops it sliding back out")
join("pinion", "lift_motor", "press_fit", "D bore on the 3 mm D shaft; the flat carries the lift torque", interference_mm=0.1, mechanical_key=True)
overlaps.append({"a": "pinion", "b": "lift_motor", "max_depth_mm": 2.0, "reason": "D bore on the D shaft: the shaft turns with the pinion, but the sweep holds the motor still"})

# ------------------------------------------------------------------------------------------------ electronics
cots("battery", "battery", P.BATTERY_ID, [P.BAT_X, P.BAT_Y, P.BAT_Z], [0, 0, 180], retained="pocket",
     retained_reason="boxed in by the right tower, both posts with their ledges above it, the side sheet and the floor")
for a, why in (("post_corner_r", "post face in front and its ledge above stop the pack moving forward or up"),
               ("post_mid_r", "post face behind and its ledge above stop the pack moving back or up"),
               ("floor", "the pack lies flat on the floor sheet, which carries its weight and every landing"),
               ("frame", "the right tower's flat wall stops the pack moving inwards"),
               ("side_r", "the screwed side sheet closes the bay and stops the pack moving outwards")):
    join("battery", a, "interlock", why, mechanical_key=True)
cots("rx_esc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [0, 0, 90], exposed=True, exposed_reason=OPEN_BAY, retained="tape", retained_reason="VHB foam tape over its whole underside")
join("rx_esc", "frame", "tape", "2.3 g board on foam tape on the ledge of the right tower, above the pack and under the lid, where aws66 and aws67 show it")
cots("switch", "switch", P.SWITCH_ID, [-P.SW_X, P.SW_Y, P.SW_Z], [0, 0, 90], tool_free=True, marked=True, label="POWER ON/OFF", off_dir=[0, -1, 0], retained="screws")
for host, y in zip(("post_mid_l", "post_corner_l"), G.SWITCH_YS):
    screw(f"scr_switch_{host}", P.SIDE_SCREW_L, [-P.SW_X, y, P.SIDE_TOP], DOWN, ["lid_l", "switch"], host, P.LID_T + P.SW_FLANGE)


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, "external": True, "exposed_reason": OPEN_MIDDLE, **({"via": [r4(v) for v in via]} if via else {})})


OPEN_MIDDLE = ("the real robot has no lid between the two lid pieces: aws66 looks straight down on the floor behind the gears, with the motor ends and "
               "their yellow leads in view; the lead crosses that open middle low over the floor and the rest of it runs under the lids")
# everything that crosses the robot goes behind the towers, low over the floor, away from the gears
OUT, BACK, EDGE = P.BARREL_X1 + 2.5, P.TOWER_REAR - 4.0, P.ESC_X
LOW, MID, HIGH, TOP = (P.FLOOR_Z + h for h in (3.0, 6.0, 9.0, 17.0))
wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22, [[P.LUG_X1, BACK, LOW], [-OUT, BACK, LOW]])
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22, [[-OUT, BACK, MID], [P.LUG_X1, BACK, MID]])
wire("w_m_r", "rx_esc.m2", "motor_r.terminals", "motor", 26, [[P.BLOCK_X0, BACK, HIGH + 3.0]])
wire("w_m_l", "rx_esc.m1", "motor_l.terminals", "motor", 26, [[EDGE, BACK, TOP], [0.0, BACK, HIGH + 3.0]])
wire("w_lift", "rx_esc.wpn", "lift_motor.terminals", "motor", 26, [[EDGE + 1.5, BACK, TOP], [0.0, BACK, HIGH], [-OUT, BACK, HIGH]])

spec = {
    "name": "Stack Overflow", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Stack Overflow", "source": "AWS fan wiki photos aws65, aws66 and aws67"},
    "proven_design": {"robot": "Stack Overflow", "source": "https://aws.fandom.com/wiki/Stack_Overflow"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "external_pin", "note": "the arm stores no energy at rest; the switch isolates its motor"},
    "gears": [{"a": "arm_gear", "b": "pinion", "teeth_a": P.GEAR_N, "teeth_b": P.PINION_N, "module": P.MODULE}],
    "reference": [{"image": f"reference/stack_overflow.aws{n}.webp", "mask": f"reference/stack_overflow.aws{n}_mask.png", "view": "iso", "approximate": True} for n in (67,)],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
