"""Writes spec.json from src/ibj (run from anywhere: python3 robots/ice_breaker_junior/make_spec.py).

Every part is drawn in the body frame; this file pitches the body nose-down about the wheel axle (fork tips on the
floor) and turns the screw table into fasteners, inserts and hole records.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))
import build_ibj  # noqa: E402,F401
from ibj import params as P, screws  # noqa: E402

A = -math.radians(P.pitch_deg())
CA, SA = math.cos(A), math.sin(A)
ROT = [round(math.degrees(A), 5), 0.0, 0.0]


def vec(v):
    x, y, z = v
    return (x, CA * y - SA * z, SA * y + CA * z)


def world(p):
    x, y, z = vec((p[0], p[1] - P.WHEEL_Y, p[2] - P.WHEEL_Z))
    return [round(x, 4), round(y + P.WHEEL_Y, 4), round(z + P.WHEEL_Z, 4)]


PRINT = {"process": "fdm"}
BLACK, BLUE = "#23262a", "#1f4fa8"


def made(pid, kind, material, color, label, up=None, process="fdm", **kw):
    d = {"id": pid, "kind": kind, "material": material, "process": process,
         "shape": {"type": "model", "file": "src/build_ibj.py", "params": {"part": pid}},
         "at": world(P.ORIGIN.get(pid, (0, 0, 0))), "rot": ROT, "color": color, "label": label}
    if up:
        d["print_orientation"] = up
    d.update(kw)
    return d


def bought(pid, kind, cat, at, rot, label, **kw):
    """rot = the part's own turn in the body frame: about z (deg) only, so the world pose is Rx(pitch) Rz(turn)."""
    return {"id": pid, "kind": kind, "catalog": cat, "at": world(at), "rot": compose(rot), "label": label, **kw}


def compose(turn):
    """Euler XYZ (deg) of Rx(pitch) @ Rz(turn) @ Ry(..)=I in the spec's convention (see xform.py)."""
    from robot import xform
    import numpy as np
    t = math.radians(turn)
    rz = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])
    rx = np.array([[1, 0, 0], [0, CA, -SA], [0, SA, CA]])
    m = rx @ rz
    # R = Rz(c) Ry(b) Rx(a)
    b = -math.asin(max(-1, min(1, m[2, 0])))
    a, c = math.atan2(m[2, 1], m[2, 2]), math.atan2(m[1, 0], m[0, 0])
    e = [math.degrees(v) for v in (a, b, c)]
    got = np.asarray(xform.euler(e))[:3, :3]
    assert np.allclose(got, m, atol=1e-6), (got, m)
    return [round(v, 5) for v in e]


PROVEN = "the real robot runs its weapon motor and disc open between two printed pods (AWS 74/76/77 photos)"
parts = [
    made("tub", "structure", "nylon", BLACK, "body tub: battery bay across the middle, ESC bays either side, open weapon well in front", "+z"),
    made("core", "structure", "nylon", BLACK, "spine under the hump: three screws down into the tub, both weapon arms bolt to its flanks", "+z"),
    made("arm_r", "structure", "nylon", BLACK, "right weapon arm: hump side, motor pod and deflector", "-x"),
    made("arm_l", "structure", "nylon", BLACK, "left weapon arm: hump side, bearing pod and deflector", "+x"),
    made("cover", "armor", "nylon", BLACK, "hump cover with the disc window", "-z"),
    made("strap", "structure", "nylon", BLACK, "S-shaped strap that spreads the right arm's screws", "+x"),
]
for n, s in (("r", 1), ("l", -1)):
    side = "right" if s > 0 else "left"
    parts += [
        made(f"lid_{n}", "armor", "nylon", BLACK, f"{side} lid", "+z"),
        made(f"fork_{n}", "fork", "nylon", BLACK, f"{side} corner module: front plate, side wrap and fork in one print", "+z"),
        made(f"guard_{n}", "armor", "nylon", BLUE, f"{side} wheel guard", "+x" if s < 0 else "-x"),
        made(f"horn_{n}", "structure", "nylon", BLACK, f"{side} upright horn: keeps the robot from resting on its back", "+x"),
        bought(f"motor_{n}", "motor", "bbb_n10_1000rpm", (s * P.MOTOR_X, P.WHEEL_Y, P.WHEEL_Z), 0 if s > 0 else 180, f"{side} drive"),
        made(f"whub_{n}", "other", "nylon", "#2b2b2b", f"{side} wheel hub, D-bore on the gearmotor shaft", "+x" if s > 0 else "-x"),
        made(f"wheel_{n}", "wheel", "tpu", "#c9ccc6", f"{side} knurled TPU tyre", "+x", tyre_of=f"whub_{n}"),
    ]
MX = P.MOTOR_BACK - P.MOTOR_L / 2
parts += [
    bought("weapon_motor", "weapon_motor", "bl_1806_2300kv", (MX, P.AXLE_Y, P.AXLE_Z), 180,
           "1806 outrunner, stator on the right pod, bell carries the disc", rotates_with="fixed",
           motor_shaft_extended=True, ports={"phases": [-6.0, 8.6, -4.0]}, exposed=True, exposed_reason=PROVEN),
    made("weapon", "weapon", "steel", "#cfd3d8", "3 mm steel disc, three teeth, laser cut", process="laser", secondary_ops=["drilled"],
         rotates_with="weapon", organic=True,
         joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": world((P.DISC_X, P.AXLE_Y, P.AXLE_Z)), "min": 0,
                "max": 360, "default": 0},
         weapon={"kind": "disc", "motor": "weapon_motor", "cells": 2, "reduction": 1.0, "spin_axis": [1, 0, 0],
                 "spin_dir": "ccw", "supported_both_ends": True, "teeth": P.DISC_TEETH}),
    made("wshaft", "shaft", "titanium", "#777777", "motor shaft lengthened into the left bearing", process="cots",
         stock="3 mm Ti-6Al-4V rod", shaft_of="weapon_motor", rotates_with="weapon", parent="weapon"),
    made("wbearing", "bearing", "steel", "#555555", "MR83ZZ 3x8x3 in the left pod", process="cots", stock="MR83ZZ",
         rotates_with="fixed"),
    bought("battery", "battery", "lipo_2s_450", P.BATTERY, 180, "2S 450 mAh pack boxed in by floor ribs, well wall and core", retained="pocket"),
    bought("rxesc", "esc", "malenki_nano", P.RXESC, 90, "receiver + drive ESC", retained="velcro"),
    bought("wesc", "esc", "bbb_brushless_esc_20a", P.WESC, 90, "weapon ESC", retained="velcro"),
    bought("switch", "switch", "switch_slide_12x4", P.SWITCH, 0, "ON/OFF", marked=True, tool_free=True, retained="adhesive",
           off_dir=[-1, 0, 0], color="#2a63c8"),
]

HEAD = {"button": "button", "cap": "socket", "csk": "countersunk"}
fasteners, connections = [], []
for sc in screws.table():
    _, rec = sc.tool()
    rec = rec.to_spec(f"bolt_{sc.id}")
    into = sc.into
    if sc.thread == "insert":
        c = sc.insert_centre()
        ax = sc.axis
        rot = {2: [0, 0, 0], 1: [90, 0, 0], 0: [0, 90, 0]}[max(range(3), key=lambda i: abs(ax[i]))]
        r = [rot[0] + ROT[0], rot[1], 0.0] if rot[1] == 0 else [0.0, 90.0, 0.0]
        parts.append({"id": f"ins_{sc.id}", "kind": "insert", "catalog": "heatset_m2", "at": world(c), "rot": r,
                      "retained": "press_fit"})
        connections.append({"a": f"ins_{sc.id}", "b": into, "method": "press_fit",
                            "reason": "heat-set insert melted into its printed bore; the knurl carries pull-out and torque"})
        into = f"ins_{sc.id}"
    fasteners.append({"id": f"bolt_{sc.id}", "designation": sc.size, "at": world(rec["at"]),
                      "dir": [round(v, 6) for v in vec(sc.axis)], "through": sc.through, "threads_into": into,
                      **({"access_before": ["cover"]} if sc.id.startswith("core_") else {}), "tool": "hex1.5" if sc.size.startswith("M2.5") else "hex1.3", "removable": True, "head": HEAD[sc.head],
                      "hole": rec["hole"]})

D_BORE = "D-bore on the flat of the 3 mm gearmotor shaft: the flat carries the drive torque, 0.1 mm interference stops the hub walking off"
by_id = {p["id"]: p for p in parts}
# a child is placed in its parent's own frame
by_id["wshaft"].update(at=[round(a - b, 4) for a, b in zip(P.ORIGIN["wshaft"], P.ORIGIN["weapon"])], rot=[0, 0, 0])
for n in "rl":
    connections += [
        {"a": f"motor_{n}", "b": f"whub_{n}", "method": "press_fit", "reason": D_BORE, "interference_mm": 0.1, "mechanical_key": True},
        {"a": f"wheel_{n}", "b": f"whub_{n}", "method": "press_fit", "reason": "TPU tyre stretched over the printed hub and bonded; the stretch carries drive torque", "interference_mm": 0.3},
        {"a": f"motor_{n}", "b": "tub", "method": "interlock", "reason": "gearmotor drops into its printed cradle: cheeks fore and aft, side wall at the gearbox face, lid on top"},
    ]
connections += [
    {"a": "weapon", "b": "weapon_motor", "method": "press_fit", "interference_mm": 0.05, "mechanical_key": True,
     "reason": "disc bore pilots on the bell's 5 mm boss, three M2.5 screws clamp it to the bell face and carry the torque"},
    {"a": "wshaft", "b": "weapon_motor", "method": "press_fit", "interference_mm": 0.05, "mechanical_key": True,
     "reason": "the motor's own rotor shaft, lengthened, pressed in the bell and held by its circlip at the stator"},
    {"a": "wbearing", "b": "arm_l", "method": "press_fit", "interference_mm": 0.05, "mechanical_key": True,
     "reason": "MR83ZZ pressed into the left pod's boss against its shoulder"},
    {"a": "wbearing", "b": "wshaft", "method": "shaft",
     "reason": "MR83ZZ inner race on the shaft end: second support of the rotor, so disc hits do not bend the motor shaft"},
]
allow = [
    {"a": "weapon_motor", "b": "wshaft", "max_depth_mm": 1.6, "reason": "the motor's own shaft inside its bore (catalog motor drawn solid)"},
]
for n in "rl":
    allow.append({"a": f"motor_{n}", "b": f"whub_{n}", "max_depth_mm": 0.6,
                  "reason": "catalog shaft is drawn round; the real shaft has the flat this D-bore keys on"})

W = "power"
wires = [
    {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 22, "kind": W, "slack_mm": 8.0},
    {"id": "w_sw_rx", "from": "switch.out", "to": "rxesc.bat", "awg": 26, "kind": W, "slack_mm": 8.0},
    {"id": "w_sw_wesc", "from": "switch.out", "to": "wesc.bat", "awg": 22, "kind": W, "slack_mm": 8.0},
    {"id": "w_rx_ml", "from": "rxesc.m1", "to": "motor_l.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_rx_mr", "from": "rxesc.m2", "to": "motor_r.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_rx_wesc", "from": "rxesc.wpn", "to": "wesc.rx", "awg": 30, "kind": "signal", "slack_mm": 6.0},
    {"id": "w_wesc_m", "from": "wesc.motor", "to": "weapon_motor.phases", "awg": 24, "kind": "motor", "slack_mm": 6.0},
]
ly, lz = P.polar(P.LOCK_R, P.LOCK_DEG)
spec = {
    "name": "Ice Breaker Junior", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller",
    "generator": "make_spec.py", "can_run_inverted": False,
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "weapon_lock": {"type": "external_pin", "dia_mm": 3.0, "axis": [1, 0, 0], "at": world((0, ly, lz)),
                    "holes": ["arm_r", "weapon", "arm_l"],
                    "note": "3 mm remove-before-fight pin through the lugs on both pods and one of the disc's three holes"},
    "proven_design": {"robot": "Ice Breaker Junior", "source": "AWS 74, 76 and 77 entry photos (reference/)"},
    "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
               {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "reference": [{"image": f"reference/ice_breaker_junior.aws{k}.webp", "view": "iso",
                   "mask": f"reference/ice_breaker_junior.aws{k}_mask.png", "approximate": True} for k in (74, 76, 77)],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": allow,
}
(HERE / "spec.json").write_text(json.dumps(spec, indent=1) + "\n")
print(f"spec.json: {len(parts)} parts, {len(fasteners)} screws, pitch {P.pitch_deg():.2f} deg")
