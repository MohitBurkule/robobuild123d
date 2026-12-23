"""Write robots/delta_v/spec.json from the masters."""

from __future__ import annotations

import json
from pathlib import Path

from . import params as P
from .front import EYE_T, eye_sketch
from .fasteners import front_part, records

MODEL = "src/build_delta_v.py"
BLACK, WHITE, YELLOW, STEEL, TAN = "#232427", "#f2f2f2", "#d9de55", "#c9ccd1", "#d8b469"
CLEAR = "#cfe6e2"
DEPENDS_ON_FRONT = ("disc", "hub", "fork", "horn_r", "horn_l", "wedge", "blade")
AXLE = [0.0, P.AXLE_Y, P.AXLE_Z]


def _made(pid, kind, material, process, color, label, at=(0, 0, 0), shape=None, **kw):
    params = {"part": shape or pid}
    if P.FRONT != "aws72" and params["part"] in DEPENDS_ON_FRONT:
        params["front_of"] = P.FRONT
    d = {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "label": label,
         "shape": {"type": "model", "file": MODEL, "params": params}, "at": [float(v) for v in at], "rot": [0, 0, 0]}
    d.update(kw)
    return d


def _bought(pid, kind, catalog, at, rot=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "catalog": catalog, "at": [float(v) for v in at], "rot": list(rot), **kw}


def parts():
    fdm = dict(process="fdm", color=BLACK)
    spin = dict(rotates_with="disc")
    out = [
        _made("tub", "structure", "abs", label="Printed body: two bays round the disc slot, eye facets in front", print_orientation="+z", **fdm),
        _made("lid", "plate", "abs", label="Lid: sits on a shelf behind the facet lip, four M2 behind", print_orientation="-z", **fdm),
        _made("tower", "structure", "nylon", label="D-shaped weapon motor tower, bolted to the tub floor", print_orientation="+x", **fdm),
        _made("post", "structure", "nylon", label="Outboard bearing post", print_orientation="+x", **fdm),
    ]
    for s, t in ((1, "r"), (-1, "l")):
        o = "+x" if s > 0 else "-x"
        out += [
            _made(f"side_plate_{t}", "armor", "abs", label="Side plate over the wheel, round rear end", print_orientation=o, **fdm),
            _made(f"eye_{t}", "other", "tape", "laser", WHITE, "Sleepy eye, printed vinyl sticker", volume_mm3=round(eye_sketch().area * EYE_T, 2), retained="adhesive", retained_reason="printed vinyl sticker on the facet"),
        ]
        if P.FRONT != "aws76":
            out.append(_made(front_part(t), {"aws72": "wedge", "aws74": "structure"}[P.FRONT], "nylon", label={"aws72": "Bolt-on wedge pod", "aws74": "Bolt-on fork horn"}[P.FRONT], print_orientation="+y", **fdm))
        out += [_made(f"fork_{t}{i}", "fork", "titanium", "laser", STEEL, "Barbed fork strip, tail trapped between its holder and the tub", shape="fork",
                      at=(s * x, *P.FORK_AT), rot=[-P.FORK_PITCH, 0, 0], parent=front_part(t)) for i, x in enumerate(P.FORK_X)]
        out += [
            _bought(f"motor_{t}", "motor", "n10_2200rpm_6v", (s * P.MOTOR_X, P.WHEEL_Y, P.WHEEL_R), (0, 0, 0 if s > 0 else 180)),
            _bought(f"wheel_{t}", "wheel", "durahubs_25", (s * P.WHEEL_X, P.WHEEL_Y, P.WHEEL_R), (90, 0, 180 if s > 0 else 0), color=TAN),
        ]
    if P.FRONT == "aws76":
        out += [_made("wedge", "wedge", "nylon", label="Bolt-on wedge over the full width, notched for the disc", print_orientation="+y", **fdm),
                _made("blade", "wedge", "polycarbonate", "milled", CLEAR, "Clear blade along the ramp, down to the floor", stock="1.5 mm polycarbonate sheet", parent="wedge")]
    motor = [P.WM_X, P.AXLE_Y, P.AXLE_Z]
    child = [P.WM_X, 0.0, 0.0]
    why = "Delta V carries its outrunner in the open drum of the tower (AWS72, AWS74, AWS76 photos)"
    out += [
        _bought("weapon_motor_stator", "weapon_motor", "bbb_be1806_2300kv__fixed", motor, (P.WM_ROLL, 0, 0), exposed=True, exposed_reason=why),
        _made("disc", "weapon", "steel", "laser", YELLOW, "2.5 mm steel single hooked tooth disc", AXLE, rotates_with="disc", stock="2.5 mm steel sheet", secondary_ops=["drilled", "countersink"],
              joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": AXLE, "min": 0, "max": 360, "default": 0},
              weapon={"kind": "disc", "motor": "weapon_motor_stator", "cells": 2, "reduction": 1.0, "spin_axis": [1, 0, 0], "teeth": 1}),
        _bought("weapon_motor_can", "other", "bbb_be1806_2300kv__bell", child, (P.WM_ROLL, 0, 0), parent="disc", exposed=True, exposed_reason=why, **spin),
        _made("hub", "hub", "nylon", label="Four-lug clamp flange: bell face to disc", print_orientation="-x", parent="disc", **fdm, **spin),
        _made("weapon_shaft", "shaft", "titanium", "turned", STEEL, "5 mm shaft, 4 mm hub seat, 2 mm pilot through the motor bore", parent="disc",
              shaft_of="weapon_motor_can", exposed=True, exposed_reason=why, **spin),
        _made("bearing", "bearing", "steel", "cots", STEEL, "MR105ZZ outboard bearing", AXLE, stock="MR105ZZ 5 x 10 x 4", designation="MR105ZZ"),
        _bought("battery", "battery", "lipo_2s_450", P.BAT_AT, (0, 0, 90), retained="pocket"),
        _bought("rx_esc", "esc", "malenki_nano", P.RX_AT, (90, 0, -90), retained="pocket"),
        _bought("weapon_esc", "esc", "bbb_ant_esc", P.ESC_AT, (90, 0, 90), retained="pocket"),
        _bought("switch", "switch", "switch_bbb_ant_rvrn2", P.SWITCH_AT, (0, 0, 90), tool_free=True, marked=True, retained="screws",
                label="Power switch ON/OFF in the lid", off_dir=[0, -1, 0]),
    ]
    from .weapon import lug_points

    for k, (y, z) in enumerate(lug_points()):
        out.append(_bought(f"nut_{k}", "nut", "nut_m2", (P.DISC_X0 - 0.8, y, z), (0, 90, 0), parent="disc", **spin))
    return out


def connections():
    rows = [("lid", "tub", "screw", "Front edge sits on a shelf behind the facet lip, four M2 behind it take the lifting load"),
            ("tower", "tub", "screw", "Two M2 up through the floor pads; the lid opening braces the tower against side hits"),
            ("post", "tub", "screw", "Two M2 up through the floor pads carry the bearing load into the tub floor"),
            ("weapon_motor_stator", "tower", "screw", "Four M2 on the BE1806 16 and 12 mm pattern through the motor plate"),
            ("weapon_motor_can", "weapon_motor_stator", "shaft", "The bell turns on the motor's own bearings round the fixed stator"),
            ("hub", "weapon_motor_can", "screw", "Four M2 into the 9 mm pattern of the bell face carry the drive torque"),
            ("disc", "hub", "screw", "Four M2 with nuts clamp the disc to the lugs, the sleeve centres it on the bell"),
            ("bearing", "post", "press_fit", "MR105 pressed in the post housing takes the outboard weapon load"),
            ("weapon_shaft", "tower", "shaft", "The 2 mm pilot runs through the motor and in a plain nylon bore in the tower, so both ends are carried"),
            ("weapon_shaft", "bearing", "shaft", "The 5 mm shaft end runs in the bearing's inner race"),
            ("switch", "lid", "screw", "Two M2 through the switch ears into the bosses under the lid")]
    out = [{"a": a, "b": b, "method": m, "reason": r} for a, b, m, r in rows]
    out[7]["interference_mm"] = 0.04
    out.append({"a": "weapon_shaft", "b": "hub", "method": "press_fit", "interference_mm": 0.04, "mechanical_key": True,
                "reason": "4 mm seat of the shaft pressed into the hub bore, a flat keys it so it turns with the disc"})
    for t in "rl":
        out += [{"a": front_part(t), "b": "tub", "method": "screw", "reason": "Three M2 through the pod pockets into bosses behind the front wall"},
                {"a": f"side_plate_{t}", "b": "tub", "method": "screw", "reason": "Two M2 into bosses in the side wall, the plate shields the wheel"},
                {"a": f"motor_{t}", "b": "tub", "method": "snap", "reason": "N10 sits in a cradle on four sides, the lid ribs hold it down"},
                {"a": f"wheel_{t}", "b": f"motor_{t}", "method": "press_fit", "interference_mm": 0.05, "mechanical_key": True,
                 "reason": "D-bore hub pressed on the 3 mm D-shaft of the gearmotor"}]
        out.append({"a": f"eye_{t}", "b": "tub", "method": "tape", "reason": "vinyl sticker on the facet, artwork only, carries no load"})
        out += [{"a": f"fork_{t}{i}", "b": front_part(t), "method": "interlock",
                 "reason": "T tail sits behind the holder's ribs and the tub front wall closes the pocket, so hits bear on both"} for i in range(len(P.FORK_X))]
    if P.FRONT == "aws76":
        out = [c for k, c in enumerate(out) if c not in out[:k]]     # one wedge spans both sides
        out.append({"a": "blade", "b": "wedge", "method": "screw", "reason": "Four countersunk M2 clamp the blade into the step of the ramp"})
    for a, why in (("battery", "Pack slides in through the side hatch between inner stops and the screwed side plate, the lid ribs hold it down"),
                   ("rx_esc", "Board on edge between wall, posts and end stops, lid rib on top"),
                   ("weapon_esc", "Board on edge between wall pads, posts and end stops, lid rib on top")):
        out.append({"a": a, "b": "tub", "method": "snap", "reason": why})
    return out


# Wire lanes. Wires cross behind the slanted slot wall and pass the tower behind its foot.
REAR_LANE_Y, REAR_LANE_X = -49.6, 6.0
CORNER_Y = -47.0                   # left end of the rear lane
BAT_EXIT = [17.0, -44.0, 14.0]     # behind the pack
LANE_Z, LANE_TOP_Z = 14.3, 16.1    # motor leads, and the battery lead over them
UNDER_SWITCH = [[P.SWITCH_AT[0], -33.5, 14.2], [P.SWITCH_AT[0], -36.4, 12.0], [P.SWITCH_AT[0], -36.4, 6.0]]    # round the end of the weapon ESC, hidden by the switch
PHASE_LANE = [[-10.0, -41.0, 8.0], [-24.0, -30.0, 14.0]]     # behind the tower foot and up through its opening
AWG = {"main": 22, "rx": 24, "drive": 26, "signal": 28}
SLACK = 8                          # mm


def wires():
    """One row per wire: ends, gauge, kind."""
    def w(i, a, b, awg, kind, **kw):
        return {"id": i, "from": a, "to": b, "awg": awg, "kind": kind, "slack_mm": SLACK, **kw}

    return [w("w_bat_sw", "battery.xt30", "switch.in", AWG["main"], "power", via=[BAT_EXIT, [REAR_LANE_X, REAR_LANE_Y, LANE_TOP_Z], [-2 * REAR_LANE_X, CORNER_Y, LANE_TOP_Z]]),
            w("w_sw_wesc", "switch.out", "weapon_esc.bat", AWG["main"], "power", via=UNDER_SWITCH),
            w("w_sw_rx", "switch.out", "rx_esc.bat", AWG["rx"], "power"),
            w("w_rx_mr", "rx_esc.m2", "motor_r.terminals", AWG["drive"], "motor", via=[[-REAR_LANE_X - 2, CORNER_Y, LANE_Z], [REAR_LANE_X / 2, REAR_LANE_Y, LANE_Z]]),
            w("w_rx_ml", "rx_esc.m1", "motor_l.terminals", AWG["drive"], "motor"),
            w("w_rx_wesc", "rx_esc.wpn", "weapon_esc.rx", AWG["signal"], "signal"),
            w("w_wesc_wm", "weapon_esc.motor", "weapon_motor_stator.phases", AWG["main"], "motor", via=PHASE_LANE,
              rotor_ok="the motor's own leads: they leave the fixed stator base next to the bell and are tied to the tower plate")]


def reference():
    return [{"image": f"reference/delta_v.aws{n}.webp", "mask": f"reference/delta_v.aws{n}_mask.png", "view": "iso", "approximate": True}
            for n in (72, 74, 76)]


def make_spec():
    return {
        "name": "Delta V", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller",
        "generator": "src/delta_v/make_spec.py",
        "proven_design": {"robot": "Delta V", "source": "https://aws.fandom.com/wiki/Delta_V"},
        "reference_copy": {"robot": "Delta V", "source": "AWS wiki photos aws72, aws74, aws76"},
        "weapon_lock": {"type": "removable_pin", "mode": "tooth_stop", "holes": ["tub"], "at": [0.0, *P.LOCK_PIN],
                        "note": "2.4 mm steel pin pushed in from one side plate through both slot walls, stops the tooth in the slot"},
        "reference": reference(),
        "teardown": [{"parts": ["tower", "weapon_motor_stator", "disc"], "dir": [0, 0, 1],
                      "note": "with the post off, the tower lifts out as one module with motor and disc"}],
        "parts": parts(), "fasteners": records(), "connections": connections(), "wires": wires(),
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "AFHDS 2A (Malenki-Nano built-in)", "cells": 2},
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
                   {"id": "c_footprint", "text": "Fits a 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    }


def main():
    """spec.json is the AWS72 build; the two other fronts are sibling specs."""
    for front, name in (("aws74", "spec_aws74.json"), ("aws76", "spec_aws76.json"), ("aws72", "spec.json")):
        P.use(front)
        out = Path(__file__).resolve().parents[2] / name
        out.write_text(json.dumps(make_spec(), indent=1) + "\n")
        print(f"wrote {out}")
