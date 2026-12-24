"""Write robots/shoveron/spec.json from src/shoveron/params.py. Run from anywhere: python3 robots/shoveron/make_spec.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from shoveron import params as P  # noqa: E402
from shoveron import parts as G  # noqa: E402

O = [0.0, 0.0, 0.0]
UP, DOWN, LEFT, RIGHT = [0, 0, 1], [0, 0, -1], [-1, 0, 0], [1, 0, 0]
PRINT = {"process": "fdm", "material": "petg", "solid_fraction": 1.0}     # thin walls, printed solid
SIDES = (("r", 1), ("l", -1))
HEAD = {P.HORN_SCREW: (3.0, 1.6, P.HORN_CLEAR, "hex1.3"), 2.0: (P.M2_HEAD_D, P.M2_HEAD_K, P.M2_CLEAR, "hex1.3")}

parts, fasteners, connections, overlaps, wires = [], [], [], [], []


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    parts.append({"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], "rotates_with": "fixed", **kw,
                  "shape": {"type": "model", "file": "src/build_shoveron.py", "params": {"part": model or pid}}})


def cots(pid, kind, cid, at, rot=O, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], "rotates_with": "fixed", **kw})


def connect(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def overlap(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": reason})


def screw(sid, d, length, at, direction, through, into, grip, reason=None, pilot=None, **kw):
    """Button-head screw whose head bears at `at`; `grip` is the clamped thickness."""
    dk, k, clear, tool = HEAD[d]
    hole = {"d": d, "clearance_d": clear, "into": "through", "side": "head", "length": float(length), "head": "button",
            "head_std": "ISO 7380-1", "head_dk": dk, "head_k": k, "grip": round(grip, 3)}
    if pilot:
        hole["pilot_d"] = pilot
    fasteners.append({"id": sid, "designation": f"M{d:g}x{length:g}", "material": "steel", "at": r3(at), "dir": r3(direction),
                      "through": through, "threads_into": into, "tool": tool, "removable": True, "head": "button",
                      **({"reason": reason} if reason else {}), "hole": hole, **kw})


def countersunk(f):
    f["head"] = "countersunk"
    f["hole"].update({"head": "csk", "head_std": "ISO 14581", "head_dk": 3.8, "head_k": 1.2, "csk_angle": 90.0,
                      "csk_d": P.CSK_D, "csk_depth": P.CSK_D / 2 - P.M2_CLEAR / 2})


def insert(iid, host, at, rot=O, **kw):
    cots(iid, "insert", P.INSERT_ID, at, rot, retained="press_fit", **kw)
    connect(iid, host, "press_fit", "M2 brass heat-set insert melted into a 2.9 mm bore; the knurl holds it against pull-out",
            interference_mm=0.15)
    overlap(iid, host, 0.2, "3.2 mm insert melted into its 2.9 mm bore")


FORMING = "thread-forming screw in a printed pilot bore, engagement over 2.5 diameters"
WITH_ARM = {"parent": "shovel", "rotates_with": "shovel"}

# ------------------------------------------------------------------------------------------------- made parts
made("chassis", "structure", **PRINT, print_orientation="+z", color=P.WHITE, label="white one-piece tub with feet for the pods")
made("cover", "structure", **PRINT, print_orientation="+z", color=P.ORANGE, serviceable=True,
     label="orange cover: two cheeks and the channel roof under the shovel, 4 x M2")
made("bracket", "structure", **PRINT, print_orientation="+z", color=P.BLACK, label="servo frame, also holds the drive motors down")
made("shovel", "weapon", material="aluminium", process="sheet_bent", color=P.ALU, rotates_with="shovel",
     joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3([0, P.PIVOT_Y, P.PIVOT_Z]), "min": 0.0, "max": P.LIFT_DEG, "default": 0.0},
     weapon={"kind": "lifter", "motor": "servo"}, actuated_by="servo", label="bent 0.8 mm aluminium shovel, hinged at the rear")
made("arm", "structure", **PRINT, print_orientation="-z", color=P.BLACK, **{**WITH_ARM}, label="black lifter arm under the shovel, two legs on the pivot")
made("clamp", "other", **PRINT, print_orientation="+z", color=P.BLACK, **WITH_ARM, label="black clamp bar on the shovel's rear end")
made("horn", "other", material="aluminium", process="milled", color=P.ALU, **WITH_ARM, label="aluminium servo arm with a tapped M1.6 hole")
made("pivot_pin", "pin", material="steel", process="turned", color=P.ALU, retained="press_fit", label="3 mm pivot pin with head, left leg turns on it")
for i, (x, y) in enumerate(G.clamp_screws()):
    z = G.arm_top(y)
    insert(f"ins_clamp_{i}", "arm", [x, y, z - P.INSERT_L / 2], **WITH_ARM)
    seat = G.clamp_seat()
    screw(f"scr_clamp_{i}", 2.0, 10, [x, y, seat], DOWN, ["clamp", "shovel"], f"ins_clamp_{i}", seat - z, rotates_with="shovel")

for t, s in SIDES:
    rear, front = [s * P.REAR_X, P.REAR_AXLE_Y, P.REAR_AXLE_Z], [s * P.FRONT_X, P.FRONT_AXLE_Y, P.FRONT_AXLE_Z]
    hb, hf, wb, wf, m = f"hub_b_{t}", f"hub_f_{t}", f"wheel_b_{t}", f"wheel_f_{t}", f"motor_{t}"
    pod, fk = f"pod_{t}", f"fork_{t}"
    spin = {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "min": 0, "max": 360, "default": 0}
    made(pod, "armor", **{**PRINT, "solid_fraction": 0.9}, print_orientation="+z", color=P.ORANGE, label="orange pod: fork block, front wheel shell, side guard")
    made(fk, "fork", material="aluminium", process="laser", color=P.ALU, label="2.5 mm aluminium fork on edge")
    made(f"spacer_{t}", "pin", role="standoff", material="aluminium", process="turned", color=P.RED, label="red anodised 5 mm axle spacer")
    made(hb, "pulley", at=rear, **PRINT, print_orientation="+x", color=P.WHITE, rotates_with=hb, joint={**spin, "pivot": r3(rear)},
         label="rear hub with belt groove, D bore")
    made(hf, "pulley", at=front, **PRINT, print_orientation="+x", color=P.WHITE, rotates_with=hf, joint={**spin, "pivot": r3(front)},
         label="front hub with belt groove, turns on the axle spacer")
    made(wb, "wheel", material="rubber", process="molded", color=P.RUBBER, parent=hb, rotates_with=hb, tyre_of=hb, label="28 mm rear tyre")
    made(wf, "wheel", material="rubber", process="molded", color=P.RUBBER, parent=hf, rotates_with=hf, tyre_of=hf, label="16.6 mm front tyre")
    made(f"belt_{t}", "belt", material="rubber", process="cots", color=P.BLACK, label="O-ring drive to the front wheel",
         belt={"pulleys": [hb, hf], "kind": "o_ring", "stock": {"id_mm": P.BELT_ID, "cs_mm": P.BELT_CS},
               "length_mm": round(math.pi * P.BELT_ID, 2), "width_mm": P.BELT_CS})
    cots(m, "motor", P.MOTOR_ID, [s * P.MOTOR_X, P.REAR_AXLE_Y, P.REAR_AXLE_Z], [0, 0, 0 if s > 0 else 180], retained="clamp",
         retained_reason="gearbox drops between two ribs; the screwed bracket holds it down")
    cots(f"ins_axle_{t}", "insert", P.AXLE_INSERT_ID, [s * (P.HALF_W - P.AXLE_INSERT_L / 2), P.FRONT_AXLE_Y, P.FRONT_AXLE_Z], [0, 90, 0], retained="press_fit")
    overlap(f"ins_axle_{t}", "chassis", 0.2, "3.5 mm insert melted into its 3.2 mm bore")
    connect(hb, m, "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.05, mechanical_key=True)
    overlap(hb, m, 1.0, "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep")
    connect(m, "chassis", "interlock", "gearbox between two ribs, side wall and end stop, so the tub takes the drive torque", mechanical_key=True)
    connect(m, "bracket", "interlock", "bracket plate sits 0.15 mm above the gearbox, so the motor cannot lift out", mechanical_key=True)
    connect(wb, hb, "press_fit", "rubber tyre stretched over the hub rim and glued", interference_mm=0.2, mechanical_key=True)
    connect(wf, hf, "press_fit", "rubber tyre stretched between the hub's flanges", interference_mm=0.2, mechanical_key=True)
    connect(hf, f"spacer_{t}", "shaft", "front hub turns greased on the 5 mm aluminium spacer", clearance_mm=P.FIT)
    connect(f"spacer_{t}", "chassis", "screw", "M2 axle screw clamps the spacer between the pod's shell and the side wall")
    connect(f"ins_axle_{t}", "chassis", "press_fit", "M2 brass heat-set insert in the side wall; the axle spacer sits on it, so tightening cannot pull it out",
            interference_mm=0.15)
    for h in (hb, hf):
        connect(f"belt_{t}", h, "interlock", "O-ring stretched into the hub's groove; its tension and the flanks keep it on")
        overlap(f"belt_{t}", h, 0.5, "rubber ring squashed into the groove by its own tension")
    # pod: axle screw from outside, two screws from below through the chassis feet
    screw(f"scr_axle_{t}", P.AXLE_D, P.AXLE_SCREW_L, [s * P.AXLE_HEAD_X, P.FRONT_AXLE_Y, P.FRONT_AXLE_Z], [-s, 0, 0],
          [pod, f"spacer_{t}", "chassis"], f"ins_axle_{t}", P.AXLE_HEAD_X - P.HALF_W,
          access_before=["cover", "bracket", "arm", "shovel"])
    fasteners[-1]["hole"]["cbore_d"] = P.HOLE_D
    for n, (x, y) in (("block", P.BLOCK_SCREW), ("waist", P.WAIST_SCREW)):
        insert(f"ins_{n}_{t}", pod, [s * x, y, P.TONGUE_TOP + P.INSERT_L / 2])
        z = P.BELLY_Z
        screw(f"scr_{n}_{t}", 2.0, P.FOOT_SCREW_L, [s * x, y, z], UP, ["chassis"], f"ins_{n}_{t}", P.TONGUE_TOP - z)
        countersunk(fasteners[-1])
    y, z = P.FORK_SCREW
    screw(f"scr_fork_{t}", 2.0, P.FORK_SCREW_L, [s * P.BLOCK_X[0], y, z], [s, 0, 0], [pod, fk], pod, P.FORK_X + P.FORK_T / 2 - P.BLOCK_X[0],
          FORMING + "; crosses the fork, which sits in its slot", P.M2_TAP, access_before=["cover", "chassis", "shovel", "arm", "bracket"])
    countersunk(fasteners[-1])
    connect(fk, pod, "interlock", "fork stands in a slot of the block that takes the side and lifting loads; the cross screw keeps it in", mechanical_key=True)

# ------------------------------------------------------------------------------------------------- bought parts
cots("servo", "servo", P.SERVO_ID, [P.SERVO_X, P.SERVO_Y, P.PIVOT_Z], [90, 0, 90], retained="screws", label="9 g servo, turns the shovel")
cots("battery", "battery", P.BATTERY_ID, [0, P.BATTERY_Y, P.FLOOR_Z + P.PAD + P.BATTERY_SIZE[2] / 2], retained="tape", label="2S 180 mAh LiPo")
cots("rx_esc", "esc", P.ESC_ID, [0, P.ESC_Y, P.FLOOR_Z + P.PAD + P.ESC_SIZE[2] / 2], retained="tape", label="receiver and drive ESC")
cots("switch", "switch", P.SWITCH_ID, [P.SWITCH_X, *P.SWITCH_YZ], [90, 0, 90], tool_free=True, marked=True,
     label="POWER ON/OFF", off_dir=[0, -1, 0], retained="adhesive")

for i, (x, y) in enumerate((s * a, b) for s in (1, -1) for a, b in P.COVER_SCREWS):
    top = G.post_top(abs(x), y)
    insert(f"ins_cover_{i}", "chassis", [x, y, top - P.INSERT_L / 2])
    screw(f"scr_cover_{i}", 2.0, 6, [x, y, top + P.SEAT_T], DOWN, ["cover"], f"ins_cover_{i}", P.SEAT_T)
for i, (x, y) in enumerate(P.BRACKET_SCREWS):
    insert(f"ins_bracket_{i}", "chassis", [x, y, P.DECK_Z - P.INSERT_L / 2])
    screw(f"scr_bracket_{i}", 2.0, 6, [x, y, P.DECK_Z + P.DECK_T], DOWN, ["bracket"], f"ins_bracket_{i}", P.DECK_T, access_before=["cover", "shovel", "arm"])
for i, s in enumerate((1, -1)):
    screw(f"scr_servo_{i}", 2.0, 8, [P.EAR_X + P.EAR_T, P.SERVO_Y + s * P.EAR_HOLE, P.PIVOT_Z], LEFT, ["servo"], "bracket", P.EAR_T, FORMING, P.M2_TAP,
          access_before=["cover", "arm", "shovel"])
screw("scr_horn", 2.0, 8, [P.LEG_X1, P.PIVOT_Y, P.PIVOT_Z], LEFT, ["arm", "horn"], "servo", P.LEG_X1 - P.SERVO_FACE,
      "the servo's own centre screw holds arm and horn on the spline", 1.6, rotates_with="shovel", lock="threadlock", access_before=["cover"])

screw("scr_horn_tip", P.HORN_SCREW, 4, [P.LEG_X1, *G.horn_tip()], LEFT, ["arm"], "horn", P.LEG_X1 - P.LEG_X0, "tapped M1.6 hole through the 2.4 mm aluminium servo arm", P.HORN_TAP,
      rotates_with="shovel", lock="threadlock", access_before=["cover", "chassis"])

connect("shovel", "arm", "interlock", "sheet lies on the arm from the clamp to the lip bend, so lifting loads press it onto the arm; clamp screws pass through it", mechanical_key=True)
connect("horn", "servo", "shaft", "splined horn carries the lifting torque, the centre screw keeps it on", mechanical_key=True)
connect("horn", "arm", "screw", "servo arm lies flat on the right leg: centre screw and one M1.6 into its tapped hole carry the torque")
connect("arm", "pivot_pin", "shaft", "left leg turns on the 3 mm steel pin in line with the servo spline", clearance_mm=P.FIT)
connect("pivot_pin", "bracket", "press_fit", "pin pressed and glued into the bracket's journal wall; its head keeps the leg on", interference_mm=0.05)
connect("switch", "chassis", "glue", "0.5 g slide switch bonded with epoxy in its printed sleeve in the side wall")
connect("battery", "chassis", "tape", "double-sided foam tape under the pack, printed ribs on four sides take side loads")
connect("rx_esc", "chassis", "tape", "foam tape under the board, printed ribs on four sides take side loads")


def wire(wid, a, b, kind, awg, via=()):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0,
                  "strain_relief": "hot glue over the joints holds the insulation", **({"via": [r3(v) for v in via]} if via else {})})


wire("w_bat_sw", "battery.xt30", "switch.in", "power", 22)
wire("w_sw_esc", "switch.out", "rx_esc.bat", "power", 22)
wire("w_m_r", "rx_esc.m1", "motor_r.terminals", "motor", 26)
wire("w_m_l", "rx_esc.m2", "motor_l.terminals", "motor", 26)
wire("w_servo", "rx_esc.wpn", "servo.signal", "signal", 26)

spec = {
    "name": "Shoveron", "profile": "aws2025", "robot_type": "lifter", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Shoveron", "source": "AWS fan wiki photo Shoveron.aws71"},
    "proven_design": {"robot": "Shoveron", "source": "https://aws.fandom.com/wiki/Shoveron"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "external_pin", "note": "shovel rests on the floor under gravity and stores no energy; the switch isolates the servo"},
    "reference": [{"image": "reference/shoveron.aws71.webp", "mask": "reference/shoveron.aws71_mask.png", "view": "iso", "approximate": True}],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
    "teardown": [{"parts": ["bracket", "servo"], "dir": [0, 0, 1], "reason": "servo is screwed into the bracket on the bench; the pair lifts out as one once the arm is off"}],
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
    f.write("\n")
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
