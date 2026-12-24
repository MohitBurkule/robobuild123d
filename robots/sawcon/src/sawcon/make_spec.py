"""Part registry and spec.json generator."""

from __future__ import annotations

import math
from pathlib import Path

import build123d as bd

from robot.specgen import LABEL_FIRST, buyer, connector, maker, revolute, wirer, write_spec

from . import chassis, drive, fasteners, params as P, weapon

MODEL = "src/build_sawcon.py"
SIDE = {"l": -1, "r": 1}

BUILDERS = {
    "tub": chassis.build_tub, "plough": chassis.build_plough, "link_tab": chassis.build_link, "arm": weapon.build_arm,
    "pinion": weapon.build_pinion, "pivot_stud": weapon.build_stud, "blade": weapon.build_blade, "blade_cap": weapon.build_cap,
    "blade_lock": weapon.build_lock,
}
for _s, _v in SIDE.items():
    BUILDERS[f"lid_{_s}"] = lambda v=_v: chassis.build_lid(v)
    BUILDERS[f"axle_{_s}"] = lambda v=_v: drive.build_axle(v)
    for _e, _f in (("front", True), ("rear", False)):
        BUILDERS[f"hub_{_e}_{_s}"] = lambda v=_v, f=_f: drive.build_hub(f, v)
        BUILDERS[f"tyre_{_e}_{_s}"] = lambda v=_v, f=_f: drive.build_tyre(f, v)


def build(part):
    s = fasteners.cut(part, BUILDERS[part]())
    if part in ("blade", "blade_cap"):    # blade frame: origin on the spin axis
        s = s.moved(bd.Location((-P.BLADE_X0, -P.HUB_Y, -P.HUB_Z)))
    return s


_made = maker(MODEL, "material", "process", "color", "label", order=LABEL_FIRST, at_as=list, rot_as=list)
_bought = buyer("at", "rot", order="id kind role catalog parent rotates_with at rot *", at_as=list, rot_as=list)
PRESS_MM, GRIP_MM = 0.05, 0.1      # interference of a press fit: steel in plastic, printed and rubber hubs
SOFT = ("hub", "tyre")
_join = connector(interference_mm=lambda f: (GRIP_MM if f["a"].startswith(SOFT) else PRESS_MM) if f["method"] == "press_fit" else None)


def _parts():
    head = [P.HUB_Y, P.HUB_Z]
    parts = [_made("tub", "structure", "nylon", "fdm", P.ORANGE, "Tub: two pods, cross box, pivot ears and plough nose in one print", print_orientation="+z")]
    for s in SIDE:
        parts.append(_made(f"lid_{s}", "armor", "nylon", "fdm", P.WHITE, "Clear printed lid with ribs that press the electronics down", print_orientation="-z"))
    parts += [
        _made("plough", "wedge", P.PLOUGH_MATERIAL, "sheet_bent", P.STEEL, "Notched plough, bent back at both ends"),
        _made("arm", "structure", "nylon", "fdm", P.WHITE, "Saw arm with its gear and motor cup", print_orientation="-x",
              joint=revolute([0, P.PIVOT_Y, P.PIVOT_Z], low=-P.SWING, high=0, pivot_as=list)),
        _made("pinion", "other", "nylon", "fdm", P.WHITE, "Servo gear", print_orientation="-x",
              retained="clamp", retained_reason="the servo's output screw clamps it on the spline",
              joint=revolute([0, P.PINION_Y, P.SERVO_Z], high=P.SWING * P.ARM_TEETH / P.PINION_TEETH, pivot_as=list)),
        _made("pivot_stud", "pin", "steel", "cots", P.STEEL, "M3 pivot stud", stock="3 mm steel rod, M3 ends"),
    ]
    for s, v in SIDE.items():
        parts.append(_bought(f"nut_{s}", "nut", "nut_m3_alu", [v * (P.CHANNEL_X + P.EAR_T + P.NUT_T / 2 + P.SEAT_GAP), P.PIVOT_Y, P.PIVOT_Z],
                             [0, 90, 0], retained="clamp", retained_reason="threaded on the stud and tightened against the ear, with thread glue"))
    parts += [
        _bought("wm_stator", "weapon_motor", "brotherhobby_tc1404_3800kv__fixed", [P.WM_X, *head], [0, 0, 180], parent="arm", rotates_with="fixed",
                exposed=True, exposed_reason="saw motor sits in an open cup at the arm tip, as on the real robot"),
        _made("blade", "weapon", "steel", "waterjet", P.DARK, "Loop blade, 3 mm steel", parent="arm",
              rotates_with="blade", drive="motor_is_hub", at=[P.BLADE_X0, *head], secondary_ops=["drilled"], min_web_mm=0.4,
              min_web_reason="the motor bell fixes the pattern: M2 holes on a 5 mm circle round its 1.5 mm shaft",
              weapon={"kind": "disc", "motor": "wm_stator", "cells": 2, "reduction": 1.0, "spin_axis": [1, 0, 0], "teeth": 1, "locking_bar": "blade_lock"},
              joint=revolute([P.BLADE_X0, *head], pivot_as=list)),
        _made("blade_cap", "other", "steel", "turned", P.BLACK, "Washer under the four blade screws", parent="blade", rotates_with="blade",
              at=[0, 0, 0], secondary_ops=["drilled"], role="rotor"),
        _bought("wm_bell", "other", "brotherhobby_tc1404_3800kv__bell", [P.WM_X - P.BLADE_X0, 0, 0], [0, 0, 180], role="rotor", parent="blade",
                rotates_with="blade", exposed=True, color="#2a4f9e", exposed_reason="outrunner bell drives the blade directly"),
        _made("blade_lock", "locking_bar", "petg", "fdm", "#19b34a", "Blade lock, removed before a fight", print_orientation="+x",
              parent="arm", tethered=True),
    ]
    for s, v in SIDE.items():
        parts.append(_bought(f"motor_{s}", "motor", "n10_2200rpm_6v", [v * P.MOTOR_X, P.REAR_Y, P.WHEEL_R], [0, 0, 0] if v > 0 else [0, 0, 180],
                             retained="pocket", exposed=True,
                             exposed_reason="only the bare output shaft leaves the pod, inside its wheel hub; the motor body sits in the pod"))
        for e in ("front", "rear"):
            parts.append(_made(f"hub_{e}_{s}", "pulley" if e == "rear" else "other", "nylon", "fdm", P.ORANGE, "Spoked wheel hub", print_orientation="+x" if v < 0 else "-x"))
            parts.append(_made(f"tyre_{e}_{s}", "wheel", "tpu", "fdm", P.BLACK, "Tooth-tread tyre", tyre_of=f"hub_{e}_{s}", print_orientation="+x",
                               **({"driven": False} if e == "front" else {})))
        parts.append(_made(f"axle_{s}", "shaft", "steel", "turned", P.STEEL, "Headed front wheel axle"))
    parts += [
        _bought("servo", "servo", "servo_cs07", [P.SERVO_X, P.SERVO_Y, P.SERVO_Z], [90, 0, -90], retained="pocket"),
        _bought("battery", "battery", "lipo_2s_180", P.BAT_AT, [0, 0, 90], retained="clamp",
                retained_reason="boxed in by printed walls, a lid rib presses on it"),
        _bought("rx", "esc", "malenki_nano", P.RX_AT, retained="clamp", retained_reason="boxed in by printed walls, a lid rib presses on it"),
        _bought("wesc", "esc", "bbb_ant_esc", P.ESC_AT, [0, 0, 180], retained="clamp",
                retained_reason="boxed in by printed walls, a lid rib presses on it"),
        _bought("switch", "switch", "switch_bbb_ant_rvrn2", P.SWITCH_AT, [0, 0, 90], tool_free=True, marked=True, label="POWER ON/OFF",
                off_dir=[0, -1, 0]),
        _made("link_tab", "other", "nylon", "fdm", "#c8202a", "Red guard fin ahead of the switch lever, where the real robot has its link plug", print_orientation="-z"),
    ]
    return parts


def _connections():
    c = [
        ("arm", "pivot_stud", "shaft", "arm hub turns on the 3 mm steel stud between the two printed ears"),
        ("pivot_stud", "tub", "press_fit", "stud pressed through both ears, which carry the strike load in double shear"),
        ("pinion", "servo", "shaft", "gear pushed on the servo spline and held by the servo's own output screw"),
        ("wm_stator", "arm", "screw", "motor base bolted to the floor of the arm's cup with its four M2 base screws"),
        ("wm_bell", "wm_stator", "shaft", "outrunner bell turns on the stator bearings"),
        ("blade", "wm_bell", "screw", "blade bolted flat to the bell face with M2 screws in the bell holes"),
        ("blade_cap", "blade", "screw", "washer clamped on the blade by the same screws, spreads the heads over the thin web"),
        ("blade_lock", "arm", "pin", "lock post slides through the arm and its finger sits in the blade window so the blade cannot turn"),
        ("servo", "tub", "interlock", "servo ears drop into two slotted posts and the lid closes the slots, so it cannot turn or lift"),
        ("battery", "tub", "interlock", "pack sits in a printed box on the pod floor, clamped down by a lid rib"),
        ("rx", "tub", "interlock", "board sits in a printed box on the pod floor, clamped down by a lid rib"),
        ("wesc", "tub", "interlock", "board sits in a printed box on the pod floor, clamped down by a lid rib"),
        ("switch", "tub", "screw", "both switch ears screwed down on printed posts"),
        ("link_tab", "lid_l", "press_fit", "peg pressed into the lid; the fin keeps the floor and other robots off the switch lever"),
        ("plough", "tub", "screw", "plate lies on the sloping nose and is clamped by two M3 screws, the cross bar stops it turning"),
    ]
    for s in SIDE:
        c += [(f"lid_{s}", "tub", "screw", "four M2 screws clamp the lid on the pod rim; its ribs press the parts below down"),
              (f"nut_{s}", "pivot_stud", "interlock", "nut threaded on the end of the pivot stud and locked with thread glue, clamps against the ear"),
              (f"motor_{s}", "tub", "interlock", "gearmotor drops into a snug cradle and is pressed down by two lid ribs"),
              (f"hub_rear_{s}", f"motor_{s}", "press_fit", "D-bore pressed on the 3 mm D-shaft; the flat carries the drive torque"),
              (f"hub_front_{s}", f"axle_{s}", "shaft", "front hub turns free on its headed axle"),
              (f"axle_{s}", "tub", "press_fit", "3 mm shank pressed 7 mm deep into a printed wall boss")]
        c += [(f"tyre_{e}_{s}", f"hub_{e}_{s}", "press_fit", "TPU tyre stretched over the hub rim, held by the outer lip") for e in ("front", "rear")]
    return [_join(*row) for row in c]


AWG = {"power": 22, "motor": 26, "signal": 28}
SLACK, WEAPON_SLACK = 8, 40        # mm of spare wire; the weapon leads need a loop for the swing


def _wires():
    w = wirer("kind", "slack", order="id from to kind slack_mm awg *", via_as=list, slack=SLACK, awg=lambda f: AWG[f["kind"]])

    def lane(wid, first):
        return {"via": [[s * P.SLOT_X, *P.LANES[wid]] for s in (first, -first)]}
    return [
        w("w_bat_sw", "battery.xt30", "switch.in", "power"),
        w("w_sw_rx", "switch.out", "rx.bat", "power", awg=AWG["motor"], **lane("w_sw_rx", -1)),
        w("w_sw_wesc", "switch.out", "wesc.bat", "power", **lane("w_sw_wesc", -1)),
        w("w_ml", "rx.m2", "motor_l.terminals", "motor", **lane("w_ml", 1)),
        w("w_mr", "rx.m1", "motor_r.terminals", "motor"),
        w("w_servo", "rx.wpn", "servo.signal", "signal"),
        w("w_sig_wesc", "rx.wpn", "wesc.rx", "signal"),
        # out of the pod by the ear, round the arm's spool and up inside the arm, as in the photo
        w("w_weapon", "wesc.motor", "wm_stator.phases", "motor", WEAPON_SLACK, external=True, via=P.LEAD_VIA,
          rotor_ok="phase leads loop round the arm's spool and are taped along the arm, so they swing with it",
          exposed_reason="phase leads run up the outside of the arm to the motor, as on the real robot"),
    ]


def _tooth_roots():
    """Where the arm's gear teeth meet their root circle, for the one sharp-corner opt-out."""
    r, x = P.GEAR_M * (P.ARM_TEETH / 2 - 1), sum(P.ARM_X) / 2
    start = weapon._mesh_deg()
    return [[x, P.PIVOT_Y + r * math.cos(a), P.PIVOT_Z + r * math.sin(a)]
            for a in (math.radians(start + (k + 0.5) * 360 / P.ARM_TEETH) for k in range(P.ARM_TEETH))]


def make_spec():
    return {
        "name": "sawcon", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller", "generator": MODEL,
        "parts": _parts(), "fasteners": fasteners.records(), "wires": _wires(),
        "gears": [{"a": "pinion", "b": "arm", "teeth_a": P.PINION_TEETH, "teeth_b": P.ARM_TEETH, "module": P.GEAR_M}],
        "connections": _connections(),
        "sharp_ok": [{"part": "arm", "near": at, "r_mm": P.GEAR_M * 2.5,
                      "reason": "root of a module 1 gear tooth: the gap is only about 1 mm wide, so its root radius cannot reach 1 mm"} for at in _tooth_roots()]
        + [{"part": "link_tab", "near": [P.SWITCH_AT[0], P.TAB_Y, P.Z_TOP], "r_mm": 2 * P.TAB_PEG[0],
            "reason": "shoulder that sits flat on the lid; a fillet there would hold it off its seat"}],
        "teardown": [{"parts": ["servo", "pinion"], "dir": [0, 0, 1]},
                     {"parts": ["arm"], "dir": [0, P.PIVOT_Y - P.PINION_Y, P.PIVOT_Z - P.SERVO_Z]}],
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "reference": [{"image": "reference/sawcon.aws67.webp", "mask": "reference/sawcon.aws67_mask.png", "view": "iso", "approximate": True}],
        "reference_copy": {"robot": "Sawcon", "source": "AWS wiki photos aws66, aws67, aws70"},
        "proven_design": {"robot": "Sawcon", "source": "https://aws.fandom.com/wiki/Sawcon"},
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": P.LIMIT},
                   {"id": "c_size", "text": "Fits a 150 mm square", "metric": "footprint_mm", "op": "<=", "value": P.LIMIT}],
    }


def main():
    write_spec(Path(__file__).resolve().parents[2], make_spec(), end="\n")
