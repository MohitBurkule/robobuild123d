"""Assemble robots/dragoon/spec.json from the CAD masters; `build(part=...)` serves the spec's `model` shapes."""

import json
from pathlib import Path

from . import body, front, params as P, screws, weapon

MODEL = "src/build_dragoon.py"
WORLD = {
    "tub": body.build_tub,
    "lid": body.build_lid,
    "motor_pod": weapon.build_pod_motor,
    "cheek": weapon.build_cheek,
}
LOCAL = {"ring": weapon.build_disc, "wshaft": weapon.build_shaft, "wbearing": weapon.build_bearing}
for _n, _s in (("l", -1.0), ("r", 1.0)):
    WORLD[f"front_pod_{_n}"] = lambda s=_s: front.build_pod(s)
    WORLD[f"guard_{_n}"] = lambda s=_s: front.build_guard(s)
    for _k, _x in enumerate(P.TINE_X):
        WORLD[f"tip_{_n}{_k}"] = lambda x=_s * _x: front.build_tip(x)


def build(part):
    if part in LOCAL:
        return LOCAL[part]()
    return screws.drill(part, WORLD[part]())


def _made(pid, kind, material, process, color, label, at=(0, 0, 0), **extra):
    if process == "fdm":
        extra.setdefault("print_orientation", "+z")
    return {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "label": label,
            "shape": {"type": "model", "file": MODEL, "params": {"part": pid}}, "at": list(at), "rot": [0, 0, 0], **extra}


def _bought(pid, kind, catalog, at, rot=(0, 0, 0), **extra):
    return {"id": pid, "kind": kind, "catalog": catalog, "at": list(at), "rot": list(rot), **extra}


def _parts():
    axle = (P.WMOTOR_X, P.AXLE_Y, P.AXLE_Z)
    shown = {"exposed": True, "exposed_reason": "the real robot's motor bell face is open toward the ring (AWS76 photo)"}
    ring_at = (P.DISC_X, P.AXLE_Y, P.AXLE_Z)
    parts = [
        _made("tub", "structure", "nylon", "fdm", P.BLUE, "blue twin-block tub with the weapon slot and bevelled nose"),
        _made("lid", "plate", "nylon", "fdm", P.BLUE, "flat blue lid with posts that hold the motors and boards down", print_orientation="-z"),
        _made("motor_pod", "structure", "nylon", "fdm", P.BLACK, "black weapon-motor sleeve, end cap and leg in one print", print_orientation="+x"),
        _made("cheek", "structure", "nylon", "fdm", P.BLACK, "black cheek arm carrying the far end of the weapon shaft", print_orientation="+x"),
        _bought("wmotor", "weapon_motor", "gr1507", axle, (-90, 0, 0), **shown),
        _bought("wbell", "other", "gr1507_can", axle, rotates_with="ring", **shown),
        _made("wshaft", "shaft", "steel", "cots", P.STEEL, "GR1507 5 mm shaft (its mass is in the motor)", (P.WMOTOR_X - P.DISC_X, 0, 0),
              solid_fraction=0.01, shaft_of="wbell", rotates_with="ring", parent="ring", **shown),
        _made("ring", "weapon", "titanium", "waterjet", P.RUST, "one-tooth titanium disc: S web, kidney windows, rim off-centre so it balances",
              ring_at, rotates_with="ring", secondary_ops=["drilled"], min_web_mm=0.75, min_web_reason="GR1507 9 mm bolt circle round its 5 mm shaft",
              joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": list(ring_at), "min": 0, "max": 360, "default": 0},
              weapon={"kind": "disc", "motor": "wmotor", "cells": 2, "reduction": 1.0, "spin_axis": [1, 0, 0],
                      "supported_both_ends": True, "teeth": 1}),
        _made("wbearing", "bearing", "steel", "cots", P.STEEL, "MR85ZZ in the cheek", (P.CHEEK_X0 + P.BEARING_W / 2, P.AXLE_Y, P.AXLE_Z),
              stock="MR85ZZ 5 x 8 x 2.5"),
        _bought("battery", "battery", "lipo_2s_450", (P.BAT_X, P.BAT_Y, P.BAT_Z), (0, 0, 180), retained="pocket"),
        _bought("rx", "esc", "malenki_nano", (P.RX_X, P.BOARD_Y, P.RX_Z), (90, 0, 90), retained="pocket"),
        _bought("wesc", "esc", "bbb_ant_esc", (P.ESC_X, P.BOARD_Y, P.ESC_Z), (90, 0, -90), retained="pocket"),
        _bought("switch", "switch", "switch_bbb_ant_rvrn2", (0, P.REAR_Y + P.SWITCH_SEAT, P.SWITCH_Z), (90, 0, 0),
                tool_free=True, marked=True, label="power slide switch in the rear wall"),
    ]
    for n, s, turn in (("l", -1, 180), ("r", 1, 0)):
        parts += [
            _bought(f"motor_{n}", "motor", "n10_2200rpm_6v", (s * P.MOTOR_X, P.WHEEL_Y, P.WHEEL_R), (0, 0, turn)),
            _bought(f"wheel_{n}", "wheel", "wheel_30x8", (s * P.WHEEL_X, P.WHEEL_Y, P.WHEEL_R), (0, 0, turn)),
            _made(f"front_pod_{n}", "wedge", "nylon", "fdm", P.BLACK, "black front pod with two tines", print_orientation="-y"),
            _made(f"guard_{n}", "armor", "pc", "laser", P.CLEAR, "clear polycarbonate side plate over the bay window and wheel"),
        ]
        for k, x in enumerate(P.TINE_X):
            parts.append(_made(f"tip_{n}{k}", "fork", "steel", "laser", P.STEEL, "steel chisel tip", secondary_ops=["chamfer", "countersink"]))
            at, axis = front.tip_screw(s * x)
            d = P.TIP_T + P.TIP_NUT_GRIP + P.NUT_M2_H / 2
            parts.append(_bought(f"nut_{n}{k}", "nut", "nut_m2", [a + d * b for a, b in zip(at, axis)], (-P.TIP_DEG, 0, 0)))
    return parts


def _connections(parts):
    why = {
        "lid": ("tub", "screw", "three screws close the bays and press the motors and boards into their seats"),
        "motor_pod": ("tub", "screw", "leg keyed in a deep tub socket, held by a front and a floor screw against weapon hits"),
        "cheek": ("tub", "screw", "cheek keyed in a deep tub socket, held by a front and a floor screw against weapon hits"),
        "wmotor": ("motor_pod", "screw", "stator base bolted to the pod end cap on the motor's own 12 mm circle"),
        "wbell": ("wmotor", "shaft", "outrunner bell turns on the stator's own bearings"),
        "wshaft": ("wbell", "press_fit", "the motor's own steel shaft is pressed into its bell"),
        "ring": ("wbell", "screw", "ring bolted straight to the bell face with four M2 screws"),
        "wbearing": ("cheek", "press_fit", "MR85 outer race pressed into the printed cheek seat"),
        "battery": ("tub", "interlock", "pack slides into a close pocket and the side plate closes the open end"),
        "rx": ("tub", "interlock", "board sits between printed fences and a lid post holds it down"),
        "wesc": ("tub", "interlock", "board stands between printed fences and a lid post holds it down"),
        "switch": ("tub", "screw", "both switch ears are screwed to the rear wall"),
    }
    for n in "lr":
        why[f"motor_{n}"] = ("tub", "snap", "gearmotor drops into a close pocket and a lid post holds it down")
        why[f"wheel_{n}"] = (f"motor_{n}", "press_fit", "printed D bore pressed on the 3 mm gearmotor shaft")
        why[f"front_pod_{n}"] = ("tub", "screw", "two screws straight through the nose wall take the ramp loads")
        why[f"guard_{n}"] = ("tub", "screw", "two screws into side bosses keep the plate over bay and wheel")
        for k in range(len(P.TINE_X)):
            why[f"tip_{n}{k}"] = (f"front_pod_{n}", "screw", "countersunk screw clamps the tip on its seat; the printed lip takes the thrust")
    out = []
    for p in parts:
        if p["id"] in why:
            b, method, reason = why[p["id"]]
            c = {"a": p["id"], "b": b, "method": method, "reason": reason}
            if method == "press_fit":
                c["interference_mm"] = 0.05
            out.append(c)
    return out


def _wires():
    z = P.TUB_TOP - P.RUN - P.WALL / 2                 # the lane over the gearmotors, under the lid
    lane = P.SLOT_REAR - P.WALL - P.HOLD_W
    lx, ly = P.LEAD_HOLE
    mx = P.MOTOR_IN_X - P.HOLD_W
    rear = P.BOARD_Y - P.RX[1] / 2 - P.HOLD_W          # behind and in front of the two boards
    front_y = P.BOARD_Y + P.RX[1] / 2 + P.HOLD_W
    side = P.RX_X - P.RX[0] / 2 - 2 * P.HOLD_W
    sw = P.REAR_Y + P.SWITCH_SEAT + 3 * P.HOLD_W
    lead = P.AXLE_Y - P.POD_R - P.HOLD_W
    out = P.POD_X0 - P.HOLD_W

    def w(wid, a, b, via, awg, kind, slack=6, **kw):
        return {"id": wid, "from": a, "to": b, "via": [list(v) for v in via], "awg": awg, "kind": kind, "slack_mm": slack, **kw}

    return [
        w("w_bat", "battery.xt30", "switch.in", [(P.BAT_X, lane, z), (0, lane, z), (-P.HOLD_W, sw, z)], 22, "power"),
        w("w_sw_rx", "switch.out", "rx.bat", [(0, sw, z), (0, lane, z), (P.RX_X, lane, z), (P.RX_X, rear, P.RX_Z)], 24, "power"),
        w("w_sw_wesc", "switch.out", "wesc.bat", [(0, sw, z), (0, lane, z), (side, lane, z), (side, front_y, P.RX_Z), (P.ESC_X, front_y, P.ESC_Z)], 22, "power"),
        w("w_ml", "rx.m2", "motor_l.terminals", [(P.RX_X, rear, P.RX_Z), (P.RX_X, lane, z), (-mx, lane, z), (-mx, P.WHEEL_Y, z)], 26, "motor"),
        w("w_mr", "rx.m1", "motor_r.terminals", [(side, front_y, P.RX_Z), (side, lane, z), (mx, lane, z), (mx, P.WHEEL_Y, z)], 26, "motor"),
        w("w_sig", "rx.wpn", "wesc.rx", [(P.RX_X, front_y, P.RX_Z), (P.ESC_X, front_y, P.ESC_Z)], 28, "signal"),
        w("w_phase", "wesc.motor", "wmotor.phases",
          [(P.ESC_X, rear, z), (lx, ly, z), (lx, ly, P.DECK_Z + P.HOLD_W), (out, lead, P.AXLE_Z), (P.STATOR_X, P.AXLE_Y - P.LEAD_R, P.AXLE_Z)],
          22, "motor", 10, external=True, exposed_reason="phase leads loop from the pod cap into the lid outside, as on the real robot (AWS72)"),
    ]


def make_spec():
    parts = _parts()
    photos = [("aws72", "iso"), ("aws74", "iso"), ("aws76", "iso")]
    return {
        "name": "dragoon",
        "profile": "aws2025",
        "robot_type": "vertical_spinner",
        "locomotion": "roller",
        "generator": MODEL,
        "reference_copy": {"robot": "Dragoon", "source": "AWS wiki photos aws72, aws74, aws76"},
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "AFHDS 2A (Malenki-Nano built-in)", "cells": 2},
        "weapon_lock": {"type": "external_pin", "note": "pit pin pushed through a ring window into the sleeve side; pulled before a fight, not part of the robot"},
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0}],
        "reference": [{"image": f"reference/dragoon.{n}.webp", "mask": f"reference/dragoon.{n}_mask.png", "view": v, "approximate": True}
                      for n, v in photos],
        "parts": parts,
        "fasteners": screws.records(),
        "wires": _wires(),
        "connections": _connections(parts),
    }


def main():
    out = Path(__file__).resolve().parents[2] / "spec.json"
    out.write_text(json.dumps(make_spec(), indent=1) + "\n")
    print(f"wrote {out}")
