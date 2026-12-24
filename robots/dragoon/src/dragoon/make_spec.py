"""Assemble robots/dragoon/spec.json from the CAD masters; `build(part=...)` serves the spec's `model` shapes."""

import json
from pathlib import Path

from . import body, front, geo, params as P, screws, weapon

MODEL = "src/build_dragoon.py"
MAIN = "aws72"
WORLD = {
    "tub": body.build_tub,
    "lid": body.build_lid,
    "motor_pod": weapon.build_pod_motor,
    "cheek": weapon.build_cheek,
}
PILOT_FLOORS = ("the socket key carries the load; what stays square are the floors of the blind pilot holes and the corners "
                "where the round head meets the straight post")
ROUNDED = ("lid", "front_pod_l", "front_pod_r")
KEYED = ("motor_pod", "cheek")                          # posts deep in close tub sockets
LOCAL = {"ring": weapon.build_disc, "wshaft": weapon.build_shaft, "wbearing": weapon.build_bearing,
         "wheel_l": body.build_wheel, "wheel_r": body.build_wheel}
for _n, _s in (("l", -1.0), ("r", 1.0)):
    WORLD[f"front_pod_{_n}"] = lambda s=_s: front.build_pod(s)
    WORLD[f"fork_{_n}"] = lambda s=_s: front.build_fork(s)
    WORLD[f"guard_{_n}"] = lambda s=_s: front.build_guard(s)
    for _k, _x in enumerate(P.TINE_X):
        WORLD[f"tip_{_n}{_k}"] = lambda x=_s * _x: front.build_tip(x)


FITTED = ("ring", "front_pod_", "fork_")               # what a build swaps; everything else is the same part


def build(part, build="aws72"):
    P.use(build)
    if part in LOCAL:
        return LOCAL[part]()
    solid = WORLD[part]()
    if part in ROUNDED:
        solid = geo.soften(solid, P.ROUND)
    if part.startswith("front_pod_"):
        solid = front.cut_slot(solid, -1.0 if part.endswith("l") else 1.0)
    return screws.drill(part, solid)


HOOK_RING = "titanium ring with one hook tooth on an S web, rim off-centre so it balances"
WEAPON_LABEL = {"aws72": HOOK_RING, "aws74": HOOK_RING, "aws76": "titanium S-web disc with one tall windowed tooth"}
POD_LABEL = {"tines": "black front pod with two tines", "ledge": "black front pod with a flat ledge and a blade slot",
             "wedge": "black hollow wedge pod with a blade slot"}


def _printed_front():
    """The tines of the AWS72 pods yield under the verifier's tip load; the photo shows the real ones printed this slim."""
    if P.FRONT != "tines":
        return {}
    shows = "layer lines run across the black plate and both slim tines of each front pod; only the short tips are metal"
    return {"printed_front": {f"front_pod_{n}": {"photo": "dragoon.aws72.webp", "shows": shows} for n in "lr"}}


def _made(pid, kind, material, process, color, label, at=(0, 0, 0), **extra):
    if process == "fdm":
        extra.setdefault("print_orientation", "+z")
    params = {"part": pid, **({"build": P.BUILD} if P.BUILD != MAIN and pid.startswith(FITTED) else {})}
    return {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "label": label,
            "shape": {"type": "model", "file": MODEL, "params": params}, "at": list(at), **{"rot": [0, 0, 0], **extra}}


def _bought(pid, kind, catalog, at, rot=(0, 0, 0), **extra):
    return {"id": pid, "kind": kind, "catalog": catalog, "at": list(at), "rot": list(rot), **extra}


def _parts():
    axle = (P.WMOTOR_X, P.AXLE_Y, P.AXLE_Z)
    shown = {"exposed": True, "exposed_reason": "the real robot's motor bell face is open toward the ring (AWS76 photo)"}
    ring_at = (P.DISC_X, P.AXLE_Y, P.AXLE_Z)
    parts = [
        _made("tub", "structure", "nylon", "fdm", P.BLUE, "blue twin-block tub with the weapon slot and bevelled nose",
              sharp_corners_ok="shell, slot and post sockets are rounded in the CAD; what stays square are the small fences and saddles "
                               "that locate the square boards, pack and gearmotors, which carry no weapon load"),
        _made("lid", "plate", "nylon", "fdm", P.BLUE, "flat blue lid with posts that hold the motors and boards down", print_orientation="-z"),
        _made("motor_pod", "structure", "pa_cf", "fdm", P.BLACK, "black weapon-motor sleeve, end cap and leg in one print", print_orientation="+x",
              sharp_corners_ok=PILOT_FLOORS),
        _made("cheek", "structure", "pa_cf", "fdm", P.BLACK, "black cheek arm carrying the far end of the weapon shaft", print_orientation="+x",
              sharp_corners_ok=PILOT_FLOORS),
        _bought("weapon_motor_stator", "weapon_motor", "gr1507", axle, (-90, 0, 0), **shown),
        _bought("weapon_motor_can", "other", "gr1507_can", axle, rotates_with="ring", **shown),
        _made("wshaft", "shaft", "steel", "cots", P.STEEL, "GR1507 5 mm shaft (its mass is in the motor)", (P.WMOTOR_X - P.DISC_X, 0, 0),
              solid_fraction=0.01, shaft_of="weapon_motor_can", rotates_with="ring", parent="ring", **shown),
        _made("ring", "weapon", "titanium", "waterjet", P.RUST, WEAPON_LABEL[P.BUILD],
              ring_at, rotates_with="ring", secondary_ops=["drilled"], min_web_mm=0.75, min_web_reason="GR1507 9 mm bolt circle round its 5 mm shaft",
              joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": list(ring_at), "min": 0, "max": 360, "default": 0},
              weapon={"kind": "disc", "motor": "weapon_motor_stator", "cells": 2, "reduction": 1.0, "spin_axis": [1, 0, 0],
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
            _made(f"wheel_{n}", "wheel", "tpu", "fdm", P.BLACK, "ribbed black wheel, D bore on the gearmotor shaft",
                  (s * P.WHEEL_X, P.WHEEL_Y, P.WHEEL_R), rot=[0, 0, turn], print_orientation="+x"),
            _made(f"front_pod_{n}", "wedge", "nylon" if P.FRONT == "ledge" else "pa_cf", "fdm", P.BLACK, POD_LABEL[P.FRONT], print_orientation="-y",
                  sharp_corners_ok="ribs and webs are rounded in the CAD; what stays square are the hex nut pockets, the fork slot and a few short corners where the thin floor wall meets the plate"),
            _made(f"guard_{n}", "armor", "pc", "laser", P.CLEAR, "clear polycarbonate side plate over the bay window and wheel"),
        ]
        if P.FRONT != "tines":
            parts.append(_made(f"fork_{n}", "fork", "titanium", "waterjet", P.STEEL, "titanium fork blade on edge in the pod slot",
                               secondary_ops=["drilled", "ground"]))
            heads, axis = front.fork_screws(s)
            for k, at in enumerate(heads):
                x = at[0] + axis[0] * (front.fork_grip() + P.NUT_M2_H / 2)
                parts.append(_bought(f"nut_{n}{k}", "nut", "nut_m2", (x, *at[1:]), (0, 90, 0)))
            continue
        for k, x in enumerate(P.TINE_X):
            parts.append(_made(f"tip_{n}{k}", "fork", "titanium", "waterjet", P.STEEL, "titanium chisel tip", secondary_ops=["chamfer", "countersink"]))
            at, axis = front.tip_screw(s * x)
            d = P.TIP_T + P.TIP_NUT_GRIP + P.NUT_M2_H / 2
            parts.append(_bought(f"nut_{n}{k}", "nut", "nut_m2", [a + d * b for a, b in zip(at, axis)], (-P.TIP_DEG, 0, 0)))
    return parts


def _connections(parts):
    why = {
        "lid": ("tub", "screw", "three screws close the bays and press the motors and boards into their seats"),
        "motor_pod": ("tub", "screw", "leg keyed in a deep tub socket, held by a front and a floor screw against weapon hits"),
        "cheek": ("tub", "screw", "cheek keyed in a deep tub socket, held by a front and a floor screw against weapon hits"),
        "weapon_motor_stator": ("motor_pod", "screw", "stator base bolted to the pod end cap on the motor's own 12 mm circle"),
        "weapon_motor_can": ("weapon_motor_stator", "shaft", "outrunner bell turns on the stator's own bearings"),
        "wshaft": ("weapon_motor_can", "press_fit", "the motor's own steel shaft is pressed into its bell and held by the motor's circlip at the stator base"),
        "ring": ("weapon_motor_can", "screw", "ring bolted straight to the bell face with four M2 screws"),
        "wbearing": ("cheek", "press_fit", "MR85 outer race pressed into the printed cheek seat"),
        "wshaft ": ("wbearing", "press_fit", "far end of the motor shaft runs in the MR85 inner race"),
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
            why[f"nut_{n}{k}"] = (f"front_pod_{n}", "interlock", "hex pocket keys the nut and the screw pulls it home")
            why[f"tip_{n}{k}"] = (f"front_pod_{n}", "screw", "countersunk screw clamps the tip on its seat; the printed lip takes the thrust")
        if P.FRONT != "tines":
            why[f"fork_{n}"] = (f"front_pod_{n}", "screw", "fork stands in a close slot against the nose wall, two cross screws keep it in")
            for k in range(len(P.FORK_SCREWS)):
                why[f"nut_{n}{k}"] = (f"front_pod_{n}", "screw", "the cross screw pulls the nut against the rib")
    out = []
    ids = {p["id"] for p in parts}
    for a, (b, method, reason) in why.items():
        a = a.strip()                                  # "wshaft " is the shaft's second joint
        if a in ids:
            c = {"a": a, "b": b, "method": method, "reason": reason}
            if a in KEYED or a.startswith(("tip_", "fork_")):
                c["mechanical_key"] = True
            if method == "press_fit":
                c["interference_mm"] = 0.05
            out.append(c)
    return out


def _wires():
    """(id, from, to, gauge, kind); the wiring check finds the paths inside the body."""
    lx, ly = P.LEAD_HOLE
    behind = P.AXLE_Y - P.POD_R - P.HOLD_W
    outside = P.POD_X0 - P.HOLD_W
    loop = [(lx, ly, P.DECK_Z + P.HOLD_W), (outside, behind, P.AXLE_Z), (P.STATOR_X, P.AXLE_Y - P.LEAD_R, P.AXLE_Z)]
    inside = (
        ("w_bat", "battery.xt30", "switch.in", P.AWG_POWER, "power"),
        ("w_sw_rx", "switch.out", "rx.bat", P.AWG_RX, "power"),
        ("w_sw_wesc", "switch.out", "wesc.bat", P.AWG_POWER, "power"),
        ("w_ml", "rx.m2", "motor_l.terminals", P.AWG_DRIVE, "motor"),
        ("w_mr", "rx.m1", "motor_r.terminals", P.AWG_DRIVE, "motor"),
        ("w_sig", "rx.wpn", "wesc.rx", P.AWG_SIGNAL, "signal"),
    )
    out = [{"id": i, "from": a, "to": b, "awg": awg, "kind": kind, "slack_mm": P.WIRE_SLACK} for i, a, b, awg, kind in inside]
    out.append({"id": "w_phase", "from": "wesc.motor", "to": "weapon_motor_stator.phases", "via": [list(v) for v in loop],
                "awg": P.AWG_POWER, "kind": "motor", "slack_mm": P.WIRE_SLACK, "external": True,
                "exposed_reason": "phase leads loop from the pod cap into the lid outside, as on the real robot (AWS72)"})
    return out


def make_spec():
    parts = _parts()
    photos = [(n, "iso") for n in P.BUILDS]
    return {
        "name": "dragoon",
        "profile": "aws2025",
        "robot_type": "vertical_spinner",
        "locomotion": "roller",
        "generator": MODEL,
        "reference_copy": {"robot": "Dragoon", "source": "AWS wiki photos aws72, aws74, aws76", **_printed_front()},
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
    for name in P.BUILDS:
        P.use(name)
        out = Path(__file__).resolve().parents[2] / ("spec.json" if name == MAIN else f"spec_{name}.json")
        out.write_text(json.dumps(make_spec(), indent=1) + "\n")
        print(f"wrote {out}")
    P.use(MAIN)
