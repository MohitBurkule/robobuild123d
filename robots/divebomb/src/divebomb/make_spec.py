"""Part registry and spec.json generator."""

from __future__ import annotations

from pathlib import Path

import build123d as bd

import math

from robot.specgen import LABEL_FIRST, buyer, connector, maker, revolute, wirer, write_spec

from . import chassis, drive, fasteners, params as P, weapon

MODEL = "src/build_divebomb.py"
SIDE = {"l": -1, "r": 1}

BUILDERS = {
    "tub": chassis.build_tub,
    "top_plate": chassis.build_top_plate,
    "strip_l": lambda: chassis.build_strip("l"),
    "strip_r": lambda: chassis.build_strip("r"),
    "strip_m": lambda: chassis.build_strip("mid"),
    "arm": weapon.build_arm,
    "pinion": weapon.build_pinion,
    "pivot_pin": weapon.build_pin,
    "blade": weapon.build_blade,
    "blade_lock": weapon.build_lock,
}
for _s, _v in SIDE.items():
    BUILDERS[f"idler_{_s}"] = lambda v=_v: drive.build_idler(v)
    BUILDERS[f"axle_idler_{_s}"] = lambda v=_v: drive.build_axle(False, v)
    for _e, _f in (("front", True), ("rear", False)):
        BUILDERS[f"hub_{_e}_{_s}"] = lambda v=_v, f=_f: drive.build_hub(f, v)
        BUILDERS[f"tyre_{_e}_{_s}"] = lambda v=_v, f=_f: drive.build_tyre(f, v)


BUILDERS["axle_front_r"] = lambda: drive.build_axle(True, 1)
BUILDERS["axle_rear_l"] = lambda: drive.build_live_axle(-1)


def build(part):
    s = fasteners.cut(part, BUILDERS[part]())
    if part == "blade":    # blade frame: origin on the spin axis
        s = s.moved(bd.Location((-P.BLADE_X0, -P.HEAD_Y, -P.HEAD_Z)))
    return s


_made = maker(MODEL, "material", "process", "color", "label", order=LABEL_FIRST, at_as=list, rot_as=list)
_bought = buyer("at", "rot", order="id kind role catalog parent rotates_with at rot *", at_as=list, rot_as=list)
PRESS_MM, GRIP_MM = 0.05, 0.1      # interference of a press fit: steel in plastic, printed and rubber hubs
SOFT = ("hub", "tyre")
_join = connector(interference_mm=lambda f: (GRIP_MM if f["a"].startswith(SOFT) else PRESS_MM) if f["method"] == "press_fit" else None)


def _parts():
    head = [P.HEAD_Y, P.HEAD_Z]
    parts = [
        _made("tub", "structure", "nylon", "fdm", P.BLACK, "Tub, forks, cheeks and pivot blocks in one print", print_orientation="+z"),
        _made("top_plate", "armor", "aluminium", "laser", "#a9a9a4", "0.8 mm aluminium lid"),
    ]
    for t, name in (("l", "Left"), ("m", "Centre"), ("r", "Right")):
        parts.append(_made(f"strip_{t}", "wedge", "pc", "laser", "#8f9a90", f"{name} fork strip, 0.75 mm clear polycarbonate"))
    parts += [
        _made("arm", "structure", "nylon", "fdm", P.BLACK, "Swan-neck arm with its gear sector", print_orientation="+x",
              weapon={"kind": "axe", "motor": "servo"},
              joint=revolute([0, P.PIVOT_Y, P.PIVOT_Z], low=-P.SWING, high=0, pivot_as=list)),
        _made("pinion", "other", "nylon", "fdm", P.BLACK, "Servo gear", print_orientation="-x",
              retained="clamp", retained_reason="the servo's output screw clamps it on the spline",
              joint=revolute([0, P.SERVO_Y_AXIS, P.SERVO_Z_AXIS], high=P.SWING * P.ARM_TEETH / P.SERVO_TEETH, pivot_as=list)),
        _made("pivot_pin", "pin", "steel", "cots", P.STEEL, "3 mm silver steel pivot pin", stock="3 mm silver steel rod"),
        _bought("wm_stator", "weapon_motor", "brotherhobby_tc1404_3800kv__fixed", [P.WM_X, *head], parent="arm", rotates_with="fixed", exposed=True,
                exposed_reason="hammer-saw motor sits bare on the arm tip, as on the real robot"),
        _made("blade", "weapon", "steel", "waterjet", "#55575a", "Hooked single-tooth blade, 3 mm steel", parent="arm",
              rotates_with="blade", drive="motor_is_hub", at=[P.BLADE_X0, *head], secondary_ops=["drilled"], min_web_mm=0.4,
              min_web_reason="the motor bell fixes the pattern: M2 holes on a 5 mm circle round its 1.5 mm shaft",
              weapon={"kind": "disc", "motor": "wm_stator", "cells": 2, "reduction": 1.0, "spin_axis": [1, 0, 0], "teeth": 1,
                      "locking_bar": "blade_lock"},
              joint=revolute([P.BLADE_X0, *head], pivot_as=list)),
        _bought("wm_bell", "other", "brotherhobby_tc1404_3800kv__bell", [P.WM_X - P.BLADE_X0, 0, 0], role="rotor", parent="blade",
                rotates_with="blade", exposed=True, exposed_reason="outrunner bell drives the blade directly"),
        _made("blade_lock", "locking_bar", "petg", "fdm", "#d23a2a", "Blade lock, removed before a fight", print_orientation="-x",
              parent="arm", tethered=True),
    ]
    for s, v in SIDE.items():
        flip = [0, 0, 0] if v > 0 else [0, 0, 180]
        parts.append(_bought(f"motor_{s}", "motor", "n10_2200rpm_6v", [v * P.MOTOR_X, P.MOTOR_Y[v], P.WHEEL_R], flip, retained="pocket",
                             exposed=True, exposed_reason="gearbox end shows through the lid notch beside the wheel, as on the real robot"))
        for e in ("front", "rear"):
            parts.append(_made(f"hub_{e}_{s}", "other", "nylon", "fdm", P.DARK, "Wheel hub with drive gear",
                               print_orientation="+x" if (v > 0) == (e == "front") else "-x"))
            parts.append(_made(f"tyre_{e}_{s}", "wheel", "tpu", "fdm", "#1b1c1f", "Tooth-tread tyre", tyre_of=f"hub_{e}_{s}",
                               print_orientation="+x"))
        parts.append(_made(f"idler_{s}", "other", "nylon", "fdm", P.DARK, "Idler gear, rear wheel to front wheel",
                           print_orientation="+x" if v > 0 else "-x",
                           joint=revolute([0, P.IDLER_Y, P.WHEEL_R], pivot_as=list)))
        parts.append(_made(f"axle_idler_{s}", "shaft", "steel", "turned", P.STEEL, "Headed idler axle"))
    parts += [
        _made("axle_front_r", "shaft", "steel", "turned", P.STEEL, "Headed front wheel axle"),
        _made("axle_rear_l", "shaft", "steel", "turned", P.STEEL, "Rear wheel axle, turns with the wheel, headed inside"),
        _bought("servo", "servo", "servo_cs07", [P.SERVO_X, P.SERVO_Y, P.SERVO_Z_AXIS], [90, 0, -90], retained="pocket"),
        _bought("battery", "battery", "tattu_2s_300_75c_hv", P.BATTERY_AT, retained="pocket"),
        _bought("rx", "esc", "malenki_nano", P.RX_AT, [90, 0, 90], retained="clamp",
                retained_reason="stands in a printed slot, the lid presses on its top edge"),
        _bought("wesc", "esc", "bbb_ant_esc", P.ESC_AT, retained="strap", retained_reason="cable tie through two floor slots"),
        _bought("switch", "switch", "switch_bbb_ant_rvrn2", P.SWITCH_AT, [0, 0, 90], tool_free=True, marked=True, label="POWER ON/OFF",
                off_dir=[0, -1, 0]),
    ]
    return parts


def _connections():
    c = [
        ("top_plate", "tub", "screw", "four M2 screws clamp the lid on the tub rim; it also closes the motor, servo and battery pockets"),
        ("arm", "pivot_pin", "shaft", "arm hub turns on the 3 mm steel pin between the two pivot blocks"),
        ("pivot_pin", "tub", "press_fit", "pin pressed through both printed pivot blocks, which carry the strike load in double shear"),
        ("pinion", "servo", "shaft", "gear pushed on the servo spline and held by the servo's own output screw"),
        ("wm_stator", "arm", "screw", "motor base bolted flat to the arm head with its four M2 base screws"),
        ("wm_bell", "wm_stator", "shaft", "outrunner bell turns on the stator bearings"),
        ("blade", "wm_bell", "screw", "blade bolted flat to the bell face with two M2 screws in the bell holes"),
        ("blade_lock", "arm", "pin", "lock post slides through the arm and its finger sits in a blade window so the blade cannot turn"),
        ("servo", "tub", "interlock", "servo ears drop into two slotted posts and the lid closes the slots, so it cannot turn or lift"),
        ("battery", "tub", "interlock", "pack sits between end stops, rear wall and two front stops on cross rails, clamped down by the lid"),
        ("rx", "tub", "interlock", "board stands in a slot between the servo wall and two posts, held down by the lid"),
        ("wesc", "tub", "interlock", "board strapped to the tub floor with a cable tie through two floor slots"),
        ("switch", "tub", "screw", "both switch ears screwed down on printed posts"),
    ]
    for t in ("l", "m", "r"):
        c.append((f"strip_{t}", "tub", "screw", "strip lies on the printed ramp and is clamped by three M2 screws through it"))
    c += [("hub_front_r", "axle_front_r", "shaft", "front hub turns on its headed axle, driven by the idler gear"),
          ("axle_front_r", "tub", "press_fit", "3 mm shank pressed 6 mm deep into a printed wall boss"),
          ("hub_rear_l", "axle_rear_l", "press_fit", "blind hub bore pressed 7 mm onto the 3 mm axle, driven by the idler gear"),
          ("axle_rear_l", "tub", "shaft", "axle turns in a plain bore in the wall boss; its inside head and the hub stop it sliding")]
    for s in SIDE:
        c += [(f"motor_{s}", "tub", "interlock", "gearmotor drops into a snug cradle and is clamped down by the lid"),
              (f"hub_{'rear' if s == 'r' else 'front'}_{s}", f"motor_{s}", "press_fit", "D-bore pressed on the 3 mm D-shaft; the flat carries the drive torque"),
              (f"idler_{s}", f"axle_idler_{s}", "shaft", "idler gear turns on its headed axle between the two wheel gears"),
              (f"axle_idler_{s}", "tub", "press_fit", "3 mm shank pressed 6 mm deep into a printed wall boss")]
        for e in ("front", "rear"):
            c.append((f"tyre_{e}_{s}", f"hub_{e}_{s}", "press_fit", "TPU tyre stretched over the hub rim between the gear and the outer lip"))
    return [_join(*row) for row in c]


AWG = {"power": 22, "motor": 26, "signal": 28}
SLACK, WEAPON_SLACK = 8, 40        # mm of spare wire; the weapon leads need a loop for the swing


def _gears():
    def pair(a, b, ta, tb):
        return {"a": a, "b": b, "teeth_a": ta, "teeth_b": tb, "module": P.GEAR_M}
    return [pair("pinion", "arm", P.SERVO_TEETH, P.ARM_TEETH)] + [
        pair(f"hub_{e}_{s}", f"idler_{s}", P.DRIVE_Z, P.DRIVE_Z) for s in SIDE for e in ("front", "rear")]


def _wires():
    w = wirer("kind", "awg", "slack", order="id from to kind awg slack_mm *", via_as=list, slack=SLACK)
    return [
        w("w_bat_sw", "battery.jst_ph", "switch.in", "power", AWG["power"], via=P.BATTERY_VIA),
        w("w_sw_rx", "switch.out", "rx.bat", "power", AWG["power"]),
        w("w_sw_wesc", "switch.out", "wesc.bat", "power", AWG["power"]),
        w("w_ml", "rx.m2", "motor_l.terminals", "motor", AWG["motor"]),
        w("w_mr", "rx.m1", "motor_r.terminals", "motor", AWG["motor"]),
        w("w_servo", "rx.wpn", "servo.signal", "signal", AWG["signal"]),
        w("w_sig_wesc", "rx.wpn", "wesc.rx", "signal", AWG["signal"]),
        # up the back edge of the arm, as in the photo, with a free loop at the pivot so the arm can swing
        w("w_weapon", "wesc.motor", "wm_stator.phases", "motor", AWG["motor"], WEAPON_SLACK, external=True,
          via=P.LEAD_VIA,
          rotor_ok="phase leads are taped along the back edge of the arm and swing with it; the loop at the pivot takes up the swing",
          exposed_reason="phase leads run up the outside of the arm to the bare motor, as on the real robot"),
    ]


def make_spec():
    return {
        "name": "divebomb", "profile": "aws2025", "robot_type": "other", "locomotion": "roller", "generator": MODEL,
        "parts": _parts(), "fasteners": fasteners.records(), "wires": _wires(), "gears": _gears(), "connections": _connections(),
        "sharp_ok": [{"part": "arm", "near": [(P.ARM_GEAR_X0 + P.ARM_GEAR_X1) / 2, P.PIVOT_Y + r * math.cos(a), P.PIVOT_Z + r * math.sin(a)], "r_mm": P.TOOTH_REACH,
                      "reason": "root of a module 1 gear tooth: the gap is only about 1 mm wide, so its root radius cannot reach 1 mm"}
                     for r, a in P.TOOTH_ROOTS],
        # with the pivot pin out, the arm lifts off along the line from the servo gear to the pivot, straight out of mesh
        "teardown": [{"parts": ["arm"], "dir": [0, P.PIVOT_Y - P.SERVO_Y_AXIS, P.PIVOT_Z - P.SERVO_Z_AXIS]}],
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "reference": [{"image": "reference/divebomb.aws67.webp", "mask": "reference/divebomb.aws67_mask.png", "view": "iso", "approximate": True}],
        "reference_copy": {"robot": "DiveBomb", "source": "AWS wiki photo aws67"},
        "proven_design": {"robot": "DiveBomb", "source": "https://aws.fandom.com/wiki/DiveBomb"},
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": P.LIMIT},
                   {"id": "c_size", "text": "Fits a 150 mm square", "metric": "footprint_mm", "op": "<=", "value": P.LIMIT}],
    }


def main():
    write_spec(Path(__file__).resolve().parents[2], make_spec(), end="\n")
