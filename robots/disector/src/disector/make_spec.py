"""Part registry and spec.json generator."""

from __future__ import annotations

import json
from functools import partial
from pathlib import Path

from . import arm, body, fasteners, front, params as P

MODEL = "src/build_disector.py"
SIDE = {"l": -1, "r": 1}
MIN_LEFT = 0.8          # share of a part that its screw holes leave

BUILDERS = {"tub": body.build_tub, "back": body.build_back, "deck": body.build_deck, "cover": body.build_cover, "strip": body.build_strip,
            "switch_plate": body.build_switch_plate, "sheet": front.build_sheet, "eyes": front.build_eyes,
            "iris_r": partial(front.build_iris, 0), "iris_l": partial(front.build_iris, 1),
            "arm": arm.build_arm, "pivot_pin": arm.build_pin, "saw": arm.build_saw, "clamp": arm.build_clamp, "saw_lock": arm.build_lock}
for _s, _v in SIDE.items():
    BUILDERS |= {f"plate_{_s}": partial(body.build_plate, _v), f"guard_{_s}": partial(body.build_guard, _v), f"mount_{_s}": partial(front.build_mount, _v),
                 f"fork_{_s}": partial(front.build_fork, _v), f"fin_{_s}": partial(front.build_fin, _v)}


def build(part):
    raw = BUILDERS[part]()
    out = fasteners.cut(part, raw)
    if not MIN_LEFT * raw.volume < out.volume <= raw.volume * 1.001:      # a boolean on rounded faces can eat the part
        raise ValueError(f"{part}: screw holes changed the volume from {raw.volume:.0f} to {out.volume:.0f}")
    return out


def _made(pid, kind, material, process, color, label, **kw):
    d = {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "label": label,
         "shape": {"type": "model", "file": MODEL, "params": {"part": pid}}, "at": [0, 0, 0], "rot": [0, 0, 0]}
    d.update(kw)
    return d


def _printed(pid, kind, material, color, label, up, **kw):
    return _made(pid, kind, material, "fdm", color, label, print_orientation=up, **kw)


def _bought(pid, kind, catalog, at, rot, **kw):
    return {"id": pid, "kind": kind, "catalog": catalog, "at": at, "rot": rot, **kw}


BARE = {"exposed": True, "exposed_reason": "saw motor sits bare on the arm tip, as on the real robot"}


def _body_parts():
    return [
        _printed("tub", "structure", "nylon", P.BLUE, "Blue tub: front slope, floor, side walls and inner walls", "+z"),
        _printed("back", "armor", "nylon", P.BLUE, "Curved back, slides off to the rear", "-y"),
        _printed("deck", "armor", "nylon", P.GREEN, "Green deck", "-z"),
        _printed("cover", "armor", "nylon", P.BLUE, "Blue ridged cover over the arm servo", "-z"),
        _printed("strip", "armor", "nylon", P.BLACK, "Black bat-wing clamping strip", "+z"),
        _printed("switch_plate", "plate", "nylon", P.BLUE, "Blue switch plate", "+z"),
        _made("sheet", "armor", "aluminium", "laser", P.SHEET_COLOR, "0.8 mm front sheet with a pearl film"),
        _printed("eyes", "other", "pla", P.WHITE, "Googly eyes", "+z", cosmetic=True),
        _printed("iris_l", "other", "pla", P.BLACK, "Left iris", "+z", fused_with="eyes"),
        _printed("iris_r", "other", "pla", P.BLACK, "Right iris", "+z", fused_with="eyes"),
    ]


def _saw_parts():
    head = [P.HEAD_Y, P.HEAD_Z]
    return [
        _printed("arm", "structure", "nylon", P.BLACK, "Swinging saw arm with tail spikes", "-x", weapon={"kind": "axe", "motor": "servo"},
                 joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, P.PIVOT_Y, P.PIVOT_Z], "min": -P.SWING, "max": 0, "default": 0}),
        _made("pivot_pin", "pin", "steel", "cots", "#8c9096", "3 mm silver steel pivot pin", stock="3 mm silver steel rod", parent="arm"),
        _bought("wm_stator", "weapon_motor", "brotherhobby_tc1404_3800kv__fixed", [P.WM_X, *head], [0, 0, 0], parent="arm", rotates_with="fixed", **BARE),
        _made("saw", "weapon", "steel", "laser", "#1c2a24", "42.6 mm segmented saw, modelled as a 1 mm steel disc", parent="arm", rotates_with="saw",
              drive="motor_is_hub", at=[P.DISC_X0, *head],
              weapon={"kind": "disc", "motor": "wm_stator", "cells": 2, "reduction": 1.0, "spin_axis": [1, 0, 0], "teeth": P.SLOTS, "locking_bar": "saw_lock"},
              joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [P.DISC_X0 + P.DISC_T / 2, *head], "min": 0, "max": 360, "default": 0}),
        _bought("wm_bell", "other", "brotherhobby_tc1404_3800kv__bell", [P.WM_X - P.DISC_X0, 0, 0], [0, 0, 0], role="rotor", parent="saw", rotates_with="saw", **BARE),
        _printed("clamp", "other", "petg", P.BLACK, "Saw clamp with centring spigot", "+x", parent="saw", rotates_with="saw"),
        _printed("saw_lock", "locking_bar", "petg", P.LOCK_BLUE, "Blue saw lock, pulled off before a fight", "+x", parent="arm", tethered=True),
    ]


def _electronics():
    return [
        _bought("servo", "servo", "servo_cs07_no_ears", P.SERVO_AT, [0, -90, 0], retained="pocket"),
        _bought("battery", "battery", "lipo_2s_180", P.BATTERY_AT, [90, 0, 0], retained="pocket"),
        _bought("rx", "esc", "malenki_nano", P.RX_AT, [90, 0, 0], retained="pocket"),
        _bought("wesc", "esc", "bbb_ant_esc", P.ESC_AT, [0, -90, 90], retained="pocket"),
        _bought("switch", "switch", "switch_bbb_ant_rvrn2", P.SWITCH_AT, [0, 0, 0], retained="screws", tool_free=True, marked=True, label="POWER ON/OFF",
                off_dir=[-1, 0, 0], exposed=True, exposed_reason="the lever stands on the deck under the driver's finger, as on the real robot"),
    ]


def _side_parts(s, v):
    return [
        _made(f"plate_{s}", "armor", "polycarbonate", "laser", P.CLEAR, "Clear side plate"),
        _printed(f"guard_{s}", "armor", "nylon", P.ORANGE, "Orange side bumper", "+x" if v > 0 else "-x"),
        _printed(f"mount_{s}", "armor", "nylon", P.ORANGE, "Orange tine mount with clevis", "+z"),
        _made(f"fork_{s}", "fork", "titanium", "laser", "#5f7f70", "Hinged ground fork, stands on edge",
              joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [v * P.MOUNT_X, P.HINGE_Y, P.HINGE_Z], "min": -P.FORK_DROOP, "max": P.FORK_LIFT, "default": 0}),
        _printed(f"fin_{s}", "armor", "nylon", P.ORANGE, "Orange flared outer arm", "+z"),
        _bought(f"motor_{s}", "motor", "n10_2200rpm_6v", [v * P.MOTOR_X, P.AXLE_Y, P.WHEEL_R], [0, 0, 0] if v > 0 else [0, 0, 180], retained="pocket"),
        _bought(f"wheel_{s}", "wheel", "wheel_20x8", [v * P.WHEEL_X, P.AXLE_Y, P.WHEEL_R], [0, 0, 0] if v > 0 else [0, 0, 180]),
    ]


def _connections():
    c = [
        ("back", "tub", "screw", "two top screws go into blocks over the wheels, two low screws pull the back against the pillar between the gearmotors"),
        ("deck", "tub", "screw", "four strip screws and two switch screws clamp the deck on bosses behind the slope"),
        ("strip", "tub", "screw", "four M2 screws clamp the strip and the deck on bosses behind the slope"),
        ("cover", "tub", "screw", "two M2 screws clamp the cover's flange between the deck and a column of the tub"),
        ("switch_plate", "tub", "screw", "two M2 screws clamp the plate over the switch ears"),
        ("switch", "tub", "screw", "both switch ears are clamped between the blue plate and the strip"),
        ("sheet", "tub", "screw", "eight M2 screws hold the sheet flat on the printed slope"),
        ("eyes", "sheet", "press_fit", "a peg behind each eye is pressed in a hole of the front sheet; decoration, carries no load"),
        ("arm", "servo", "shaft", "arm hub sits on the servo spline and is held by the servo's own output screw"),
        ("pivot_pin", "arm", "press_fit", "3 mm steel pin pressed in the outer end of the arm hub"),
        ("pivot_pin", "tub", "shaft", "outer end of the arm turns in a saddle of the tub, closed by the deck, so the spline sees no bending"),
        ("servo", "tub", "interlock", "servo stands in a snug box between the inner walls; the cover's rib holds it down"),
        ("wm_stator", "arm", "screw", "motor base bolted flat to the arm head with its four M2 base screws"),
        ("wm_bell", "wm_stator", "shaft", "outrunner bell turns on the stator bearings"),
        ("clamp", "wm_bell", "screw", "two M2 screws pull the clamp to the motor bell with the saw squeezed between them"),
        ("saw", "wm_bell", "screw", "both clamp screws run through the saw's bore into the bell and squeeze the saw between clamp and bell"),
        ("saw", "clamp", "interlock", "10 mm bore sits on the clamp's spigot and the flange squeezes the saw against the motor bell"),
        ("saw_lock", "arm", "press_fit", "tongue in the arm head and fin in one slot of the saw, so the saw cannot turn"),
        ("battery", "tub", "interlock", "pack stands between the inner walls and a fence; two posts of the deck hold it down"),
        ("rx", "tub", "interlock", "receiver stands on edge between the servo wall and a fence; a post of the deck holds it down"),
        ("wesc", "tub", "interlock", "speed controller lies between the side wall and a fence; a post of the deck holds it down"),
    ]
    for s in SIDE:
        c += [(f"plate_{s}", "tub", "screw", "six M2 screws clamp the side plate on bosses of the side wall"),
              (f"guard_{s}", "tub", "screw", "three M2 screws clamp the bumper and the side plate on bosses of the side wall"),
              (f"mount_{s}", "tub", "screw", "three M2 screws in a triangle carry the fork loads into bosses behind the slope"),
              (f"fork_{s}", f"mount_{s}", "shaft", "fork turns freely on the hinge bolt so its tip follows the floor"),
              (f"fin_{s}", "tub", "screw", "two M2 screws clamp the arm's pad on bosses behind the slope"),
              (f"fin_{s}", "tub", "interlock", "tongue behind the pad sits 3.4 mm deep in a slot of the tub, so bending bears on the slot"),
              (f"motor_{s}", "tub", "interlock", "gearmotor slides in from the rear between the seats; ribs of the back lock it there"),
              (f"wheel_{s}", f"motor_{s}", "press_fit", "D-bore pressed on the 3 mm D-shaft; the flat carries the drive torque")]
    return [{"a": a, "b": b, "method": m, "reason": why, **({"interference_mm": P.PRESS[m, a[:5]]} if m == "press_fit" else {})} for a, b, m, why in c]


AWG = {"power": 22, "motor": 26, "signal": 28}
SLACK, WEAPON_SLACK = 8, 40        # mm of spare wire; the saw leads need a loop for the swing


def _wires():
    def w(wid, a, b, kind, awg, slack=SLACK, **kw):
        return {"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": slack, **kw}
    return [
        w("w_bat_sw", "battery.xt30", "switch.in", "power", AWG["power"]),
        w("w_sw_rx", "switch.out", "rx.bat", "power", AWG["power"]),
        w("w_sw_wesc", "switch.out", "wesc.bat", "power", AWG["power"]),
        w("w_ml", "rx.m2", "motor_l.terminals", "motor", AWG["motor"]),
        w("w_mr", "rx.m1", "motor_r.terminals", "motor", AWG["motor"]),
        w("w_servo", "rx.wpn", "servo.signal", "signal", AWG["signal"]),
        w("w_sig_wesc", "rx.wpn", "wesc.rx", "signal", AWG["signal"]),
        w("w_weapon", "wesc.motor", "wm_stator.phases", "motor", AWG["motor"], WEAPON_SLACK, external=True, via=P.LEAD_VIA,
          rotor_ok="phase leads are clipped along the arm and swing with it; the loop at the pivot takes up the swing",
          exposed_reason="phase leads run along the outside of the arm to the bare motor, as on the real robot"),
    ]


PHOTO = "disector"
SHOWS = {"fin": "orange pad with two screws and an upright strip; layer lines run along the strip, so it is printed",
         "mount": "orange block with three screws and a clevis for the fork; printed in the same orange plastic"}


def make_spec():
    parts = _body_parts() + _saw_parts() + _electronics()
    for s, v in SIDE.items():
        parts += _side_parts(s, v)
    slope = [0, round(P.SL_Z, 4), round(P.SL_Y, 4)]
    source = "photo of the real robot (reference/disector.png)"
    return {
        "name": "Disector", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller", "generator": MODEL,
        "parts": parts, "fasteners": fasteners.records(), "wires": _wires(), "connections": _connections(),
        "allow_overlap": [{"a": f"motor_{s}", "b": f"wheel_{s}", "max_depth_mm": P.PRESS["press_fit", "wheel"],
                           "reason": "catalog wheel hub has a 2.9 mm D-bore pressed on the gearmotor's 3 mm D-shaft"} for s in SIDE],
        "teardown": [{"parts": ["eyes"], "dir": slope}, {"parts": ["sheet"], "dir": slope}]
        + [{"parts": [f"fin_{s}"], "dir": slope} for s in SIDE]
        + [{"parts": ["saw_lock"], "dir": arm.lock_direction()}]
        + [{"parts": [f"motor_{s}", f"wheel_{s}"], "dir": [0, -1, 0]} for s in SIDE]
        + [{"parts": ["servo", "arm", "pivot_pin", "wm_stator", "wm_bell", "saw", "clamp"], "dir": [0, 0, 1]}],
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "reference": [{"image": f"reference/{PHOTO}.png", "mask": f"reference/{PHOTO}_mask.png", "view": "iso", "approximate": True}],
        "reference_copy": {"robot": "Disector", "source": source,
                           "printed_front": {f"{p}_{s}": {"photo": f"{PHOTO}.png", "shows": why} for p, why in SHOWS.items() for s in SIDE}},
        "proven_design": {"robot": "Disector", "source": source},
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": P.LIMIT},
                   {"id": "c_size", "text": "Fits a 150 mm square", "metric": "footprint_mm", "op": "<=", "value": P.LIMIT}],
    }


def main():
    out = Path(__file__).resolve().parents[2] / "spec.json"
    out.write_text(json.dumps(make_spec(), indent=1) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
