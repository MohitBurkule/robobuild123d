"""Regenerates spec.json from src/vanquish/params.py. Run from the repo root: python3 robots/vanquish/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.abspath(os.path.join(HERE, "..", ".."))]
from vanquish import params as P  # noqa: E402
from vanquish import parts as G  # noqa: E402

NYLON = {"material": "nylon", "process": "fdm", "solid_fraction": 1.0}
O, AXIS = [0.0, 0.0, 0.0], [0.0, P.AXIS_Y, P.AXIS_Z]


def r3(v):
    return [round(float(x), 4) for x in v]


def made(pid, kind, model=None, at=O, **kw):
    return {"id": pid, "kind": kind, "at": r3(at), "rot": [0.0, 0.0, 0.0], **kw,
            "shape": {"type": "model", "file": "src/build_vanquish.py", "params": {"part": model or pid}}}


def cots(pid, kind, cid, at, rot, **kw):
    return {"id": pid, "kind": kind, "catalog": cid, "at": r3(at), "rot": [float(a) for a in rot], **kw}


fasteners, connections, wires, overlaps = [], [], [], []


def join(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def overlap(a, b, depth, reason):
    overlaps.append({"a": a, "b": b, "max_depth_mm": depth, "reason": reason})


HEADS = {("M2", "button"): (3.5, 1.3, "ISO 7380-1"), ("M2.5", "button"): (4.7, 1.5, "ISO 7380-1"),
         ("M2", "socket"): (3.8, 2.0, "ISO 4762"), ("M2", "countersunk"): (4.4, 1.2, "ISO 10642")}


def screw(sid, size, length, at, direction, through, into, grip, tool, head="button", pilot=None, reason=None, **kw):
    dk, k, std = HEADS[(size, head)]
    clear = {"M2": P.M2_CLEAR, "M2.5": P.M25_CLEAR}[size]
    hole = {"d": float(size[1:]), "clearance_d": clear, "into": "through", "side": "head", "length": float(length),
            "head": {"socket": "cap"}.get(head, head), "head_std": std, "head_dk": dk, "head_k": k, "grip": round(grip, 3)}
    if pilot:
        hole["pilot_d"] = pilot
    fasteners.append({"id": sid, "designation": f"{size}x{length:g}", "material": "steel", "at": r3(at), "dir": r3(direction),
                      "through": through, "threads_into": into, "tool": tool, "removable": True, "head": head, "hole": hole,
                      **({"reason": reason} if reason else {}), **kw})


def insert(pid, host, at, rot=(0, 0, 0)):
    parts.append(cots(pid, "insert", "heatset_m2", at, rot, retained="press_fit"))
    join(pid, host, "press_fit", "M2 brass heat-set insert melted into a 2.9 mm bore; the knurl holds it against pull-out", interference_mm=0.15)
    overlap(pid, host, 0.2, "3.2 mm insert melted into its 2.9 mm bore")


ROTOR = {"parent": "blade", "rotates_with": "blade"}
parts = [
    made("half_r", "structure", **NYLON, print_orientation="+x", color=P.BLACK, label="right half: weapon ESC, switch, motor mount, upper battery box"),
    made("half_l", "structure", **NYLON, print_orientation="-x", color=P.BLACK, label="left half: receiver, bearing, lower battery box"),
    made("lid_r", "structure", **NYLON, print_orientation="-z", color=P.DARK, serviceable=True, label="right top plate"),
    made("lid_l", "structure", **NYLON, print_orientation="-z", color=P.DARK, serviceable=True, label="left top plate"),
    made("blade", "weapon", at=AXIS, material="steel", process="waterjet", color=P.BRIGHT, rotates_with="blade",
         joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": AXIS, "min": 0.0, "max": 360.0, "default": 0.0},
         weapon={"kind": "bar", "spin_axis": [1, 0, 0], "teeth": 2, "cells": 2, "reduction": 1.0, "motor": "wmotor"},
         label="hardened steel blade, long hooked arm and heavy hooked lobe"),
    made("prop_shaft", "shaft", material="steel", process="turned", secondary_ops=["drilled"], color=P.BRIGHT, shaft_of="wmotor", **ROTOR,
         label="the motor's own shaft with hollow M5 prop thread"),
    made("nut_m5", "other", "nut", material="steel", process="cnc", stock="DIN 985 M5 nyloc nut", retained="press_fit", retained_reason="M5 thread on the hollow shaft with a nylon locking ring", color=P.BRIGHT, **ROTOR, label="M5 nyloc nut"),
    made("bearing", "bearing", material="steel", process="cots", stock="MR105ZZ 5 x 10 x 4", designation="MR105", color=P.STEEL,
         rotates_with="fixed", label="MR105 bearing in the left upright"),
    cots("wmotor", "weapon_motor", P.WMOTOR_ID + "__fixed", AXIS, [90, 0, 180], stator_face="-x", rotates_with="fixed", exposed=True, exposed_reason="open motor between the uprights, as on the real robot in the photo"),
    cots("bell", "other", P.WMOTOR_ID + "__bell", O, [90, 0, 180], role="rotor", **ROTOR),
]
RIGHT, LEFT, UP, DOWN = [1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1]

# weapon
for i, (y, z) in enumerate(G.base_holes()):
    screw(f"scr_base_{i}", "M2", P.BASE_SCREW_L, [P.X0_R + P.HEAD_R_T - P.BASE_SINK, y, z], LEFT, ["half_r"], "wmotor", P.HEAD_R_T - P.BASE_SINK, "hex1.5", "socket")
join("blade", "bell", "press_fit", "blade bore pressed over the full bell and locked with retaining compound, as the glue ring in the photo shows", interference_mm=0.05, mechanical_key=True)
join("prop_shaft", "bearing", "shaft", "M5 prop shaft runs in the MR105 inner ring, clamped between shoulder and nyloc nut")
join("prop_shaft", "bell", "press_fit", "the motor's own shaft, pressed and glued into its bell with the shoulder on the bell face", interference_mm=0.02, mechanical_key=True)
join("nut_m5", "prop_shaft", "press_fit", "M5 nyloc nut on the prop shaft thread, clamps the inner ring against the shoulder; nylon ring stops it backing off", mechanical_key=True)
join("bearing", "half_l", "press_fit", "MR105 outer ring pressed into the upright against a lip", interference_mm=0.05)
join("bell", "wmotor", "shaft", "motor's own 2 mm shaft and bearings carry the bell")

for s, sx in (("r", 1), ("l", -1)):
    h, lid = f"half_{s}", f"lid_{s}"
    for n, (x, y) in (("f", P.LID_FRONT), ("b", P.LID_REAR), ("i", P.LID_IN[s])):
        iid = f"ins_lid_{s}{n}"
        insert(iid, h, [sx * x, y, P.LID_Z0 - P.INSERT_L / 2])
        screw(f"scr_lid_{s}{n}", "M2", P.LID_SCREW_L, [sx * x, y, P.TOP_Z], DOWN, [lid], iid, P.LID_T, "hex1.3")
    parts.append(made(f"fork_{s}", "fork", material="titanium", process="waterjet", secondary_ops=["drilled"], color=P.BRIGHT, label="3 mm fork plate with an upturned horn"))
    join(f"fork_{s}", h, "interlock", "the flat rear edge of the plate seats against the full height of the fin, so tip loads turn into bearing on the fin and the screws only clamp", mechanical_key=True)
    for i, (y, z) in enumerate(P.FORK_SCREWS):
        iid = f"ins_fork_{s}{i}"
        insert(iid, h, [sx * (P.FORK_FACE - P.INSERT_L / 2), y, z], (0, 90, 0))
        screw(f"scr_fork_{s}{i}", "M2", P.FORK_SCREW_L, [sx * (P.FORK_X + P.FORK_T / 2), y, z], [-sx, 0, 0], [f"fork_{s}"], iid, P.FORK_T, "hex1.3")
    w, b, m, at = f"wheel_{s}", f"hub_{s}", f"motor_{s}", [sx * P.WHEEL_X, P.AXLE_Y, P.AXLE_Z]
    parts.append(made(b, "pulley", at=at, material="pla", process="fdm", solid_fraction=1.0, print_orientation="-x" if sx < 0 else "+x", color=P.WHITE, rotates_with=b,
                      joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r3(at), "min": 0, "max": 360, "default": 0},
                      label="white wheel core, D bore"))
    parts.append(made(w, "wheel", "tyre", material="rubber", process="molded", color=P.BLACK, tyre_of=b, parent=b, rotates_with=b, label="black tyre"))
    parts.append(cots(m, "motor", P.MOTOR_ID, [sx * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z], [0, 0, 0] if sx > 0 else [0, 0, 180], retained="clamp", exposed=True, exposed_reason="only the shaft end stands out through the wheel wall",
                      retained_reason="boxed by the outer wall, rear wall, front rib and end stop; the screwed lid closes it from above", rotates_with="fixed"))
    join(m, h, "interlock", "gearbox sits between the rear wall, front rib, outer wall and end stop, so the half takes the drive torque", mechanical_key=True)
    join(m, lid, "interlock", "the screwed lid sits 0.2 mm above the gearbox, so the motor cannot lift out", mechanical_key=True)
    join(b, m, "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the drive torque", interference_mm=0.1, mechanical_key=True)
    join(w, b, "press_fit", "tyre stretched over the wheel core and glued", interference_mm=0.2, mechanical_key=True)
    overlap(b, m, 2.0, "D bore pressed on the D shaft: the turning hub's flat passes the round side of the shaft in the sweep")

for i, (x, y) in enumerate(P.FLAP_SCREWS):
    insert(f"ins_top_{i}", "half_l", [-x, y, P.ROOF_Z0 - P.FIT / 3 - P.INSERT_L / 2])
    screw(f"scr_top_{i}", "M2", P.LID_SCREW_L, [-x, y, P.ROOF_Z1], DOWN, ["half_r"], f"ins_top_{i}", P.WALL, "hex1.3")
    insert(f"ins_low_{i}", "half_r", [x, y, P.BELLY_Z + P.FLAP_T + P.FIT / 3 + P.INSERT_L / 2])
    screw(f"scr_low_{i}", "M2", P.FORK_SCREW_L, [x, y, P.BELLY_Z], UP, ["half_l"], f"ins_low_{i}", P.FLAP_T, "hex1.3", "countersunk")
join("half_r", "half_l", "interlock", "the halves lap over each other round the battery box and four M2 screws clamp the lap from above and below", mechanical_key=True)

parts += [
    cots("battery", "battery", P.BATTERY_ID, [0, P.BAT_Y, P.BAT_Z], [0, 0, 180], retained="pocket", retained_reason="walled box formed by the two lapped halves, end stops in both pods"),
    cots("wesc", "esc", P.ESC_ID, [P.ESC_X, P.ESC_Y, P.ESC_Z], [90, 0, 180], retained="pocket", retained_reason="stands in a ribbed rack under the screwed lid"),
    cots("rx", "esc", P.RX_ID, [-P.RX_X, P.RX_Y, P.RX_Z], [0, 0, 0], retained="pocket", retained_reason="walled bay, ribs under the screwed lid"),
    cots("switch", "switch", P.SWITCH_ID, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 0], tool_free=True, marked=True, label="POWER ON/OFF", off_dir=[1, 0, 0], retained="screws"),
]
for i, s in enumerate((1, -1)):
    screw(f"scr_switch_{i}", "M2", P.SWITCH_SCREW_L, [P.SW_X + s * P.SW_HOLE, P.SW_Y, P.SW_SEAT - P.SW_FLANGE_T], UP, ["switch"], "half_r", P.SW_FLANGE_T, "hex1.3",
          pilot=P.M2_TAP, reason="thread-forming screws pull the switch flange onto its seat; the pocket round the case is clearance only")
join("battery", "half_r", "interlock", "roof, upper walls and end stop of the battery box with 0.15 mm clearance", mechanical_key=True)
join("battery", "half_l", "interlock", "floor, lower walls and end stop of the battery box", mechanical_key=True)
join("wesc", "half_r", "interlock", "board stands between the switch pocket and a rib, low stops at both ends")
join("wesc", "lid_r", "interlock", "two ribs under the screwed lid sit 0.15 mm above the board")
join("rx", "half_l", "interlock", "board lies in a ribbed bay on the floor")
join("rx", "lid_l", "interlock", "ribs under the screwed lid sit 0.15 mm above the board")


def wire(wid, a, b, kind, awg, via=(), **kw):
    wires.append({"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 8.0, **({"via": [r3(v) for v in via]} if via else {}), **kw})


lane_y, over_z, turn_x = P.BOX_Y0 + P.WALL + P.LANE_T / 2, P.WIRE_Z, P.BAT_HX + 1.05


def turn(sx, z=over_z, dx=0.0):
    """Lane end, over the end stop, into the pod."""
    x = sx * (turn_x + dx)
    return [(x, lane_y, z), (x, P.AXLE_Y, z), (x, P.AXLE_Y + P.MOTOR_HW + 1.0, z)]


wire("w_bat_sw", "battery.xt30", "switch.in", "power", 20, [*turn(1), (P.SW_X - 4.0, P.SW_Y - 1.0, P.LID_Z0 - 1.5)])
wire("w_sw_wesc", "switch.out", "wesc.bat", "power", 20, [(P.SW_X + 5.0, P.SW_Y + 1.0, P.LID_Z0 - 1.5)])
wire("w_sw_rx", "switch.out", "rx.bat", "power", 22,
     [(P.SW_X - 3.0, P.SW_Y - 2.0, P.LID_Z0 - 1.5), *turn(1)[::-1], *turn(-1), (-P.RX_X, P.RX_Y - P.RX_W / 2 + 1.0, over_z), (-P.RX_X - P.RX_L / 2 + 1.0, P.RX_Y - 4.0, P.RX_Z + 4.5)])
wire("w_rx_wesc", "rx.wpn", "wesc.rx", "signal", 28,
     [*turn(-1)[::-1], *turn(1), (P.SW_X, P.SW_Y - 1.0, P.LID_Z0 - 1.0), (P.ESC_X + P.ESC_L / 2 + 0.8, P.ESC_Y, P.ESC_Z + 3.0)])
wire("w_m_l", "rx.m1", "motor_l.terminals", "motor", 26, [turn(-1)[2]])
wire("w_m_r", "rx.m2", "motor_r.terminals", "motor", 26,
     [(-P.RX_X - P.RX_L / 2 - 0.8, P.RX_Y + 4.0, P.RX_Z + 3.0), (-P.RX_X, P.RX_Y + 4.0, over_z), *turn(-1)[::-1], *turn(1)[:1], (turn_x + 0.6, P.AXLE_Y + 3.0, P.WIRE_Z)])
hy, hz = P.PHASE_HOLE
wire("w_phase", "wesc.motor", "wmotor.phases", "motor", 20, [(P.POST_X1 + 1.2, hy - 1.6, hz), (P.BAT_HX - 1.0, hy, hz), (P.STRIP_X, hy, hz), (P.X0_R - 1.7, hy, hz), (P.X0_R - 1.7, hy + 3.0, hz + 6.0)],
     external=True, exposed_reason="the motor stands open between the uprights, as on the real robot; the lead runs down the inner face of the right upright, clear of the blade plane")

spec = {
    "name": "Vanquish", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller", "generator": "make_spec.py",
    "reference_copy": {"robot": "Vanquish", "source": "AWS fan wiki photo aws76"},
    "proven_design": {"robot": "Vanquish", "source": "AWS fan wiki photo aws76"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "removable_pin", "mode": "tooth_stop", "holes": ["half_r", "half_l"], "at": r3([0, *P.EAR])},
    "reference": [{"image": "reference/vanquish.aws76.webp", "mask": "reference/vanquish.aws76_mask.png", "view": "iso", "approximate": True}],
    "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps,
}
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections, {len(wires)} wires")
