"""Part registry and spec.json generator."""

from __future__ import annotations

from pathlib import Path

import build123d as bd

from robot.specgen import LABEL_FIRST, buyer, connector, maker, overlapper, revolute, wirer, write_spec

from . import chassis, drive, fasteners, params as P, weapon

MODEL = "src/build_thwack.py"
SIDE = {"l": -1, "r": 1}
BLADE_FRAME = ("blade", "cap")

BUILDERS = {"tub": chassis.build_tub, "lid_l": chassis.build_lid_l, "lid_r": chassis.build_lid_r, "wedge": chassis.build_wedge, "arm": weapon.build_arm,
            "hammer": weapon.build_hammer, "pinion": weapon.build_pinion, "pivot_pin": weapon.build_pin, "blade": weapon.build_blade, "cap": weapon.build_cap,
            "blade_lock": weapon.build_lock}
for _s, _v in SIDE.items():
    BUILDERS[f"side_{_s}"] = lambda v=_v: chassis.build_side(v)
    BUILDERS[f"fork_{_s}"] = lambda v=_v: chassis.build_fork(v)
    BUILDERS[f"belt_{_s}"] = lambda v=_v: drive.build_belt(v)
    BUILDERS[f"axle_{_s}"] = lambda v=_v: drive.build_axle(v)
    for _e, _f in (("front", True), ("rear", False)):
        BUILDERS[f"pulley_{_e}_{_s}"] = lambda v=_v, f=_f: drive.build_pulley(f, v)
        BUILDERS[f"hub_{_e}_{_s}"] = lambda v=_v, f=_f: drive.build_hub(f, v)
        BUILDERS[f"tyre_{_e}_{_s}"] = lambda v=_v, f=_f: drive.build_tyre(f, v)


def _frame(part):
    x = P.BLADE_X0 - (P.CAP_T if part == "cap" else 0)
    return bd.Location((x, *P.HEAD_S))


def build(part):
    s = BUILDERS[part]()
    if part in BLADE_FRAME:      # built about the spin axis, drilled in the world
        return fasteners.cut(part, s.moved(_frame(part))).moved(_frame(part).inverse())
    return fasteners.cut(part, s)


_made = maker(MODEL, "material", "process", "color", "label", order=LABEL_FIRST, at_as=list, rot_as=list)
_bought = buyer("at", "rot", order="id kind role catalog parent rotates_with at rot *", at_as=list, rot_as=list)
PRESS_MM, GRIP_MM = 0.05, 0.1      # interference of a press fit: steel in plastic, printed and rubber hubs
SOFT = ("hub", "pulley", "tyre", "pinion")
_join = connector(interference_mm=lambda f: (GRIP_MM if f["a"].startswith(SOFT) else PRESS_MM) if f["method"] == "press_fit" else None)


def _weapon_parts():
    hy, hz = P.HEAD_S
    spin = {"parent": "blade", "rotates_with": "blade"}
    parts = [
        _made("arm", "structure", "nylon", "fdm", P.BLACK, "Swinging arm with its gear sector", print_orientation="+x",
              weapon={"kind": "axe", "motor": "arm_motor", "reduction": P.ARM_TEETH / P.PINION_TEETH},
              joint=revolute([0, P.PIVOT_Y, P.PIVOT_Z], low=-P.STRIKE, high=P.STOW, pivot_as=list)),
        _made("hammer", "structure", "titanium", "laser", P.STEEL, "Hammer plate: spike and motor mount", parent="arm"),
        _made("pinion", "other", "nylon", "fdm", P.BLACK, "Arm pinion", print_orientation="-x",
              joint=revolute([0, P.AM_Y, P.AM_Z], low=-P.STOW * P.ARM_TEETH / P.PINION_TEETH, high=P.STRIKE * P.ARM_TEETH / P.PINION_TEETH,
                             pivot_as=list)),
        _made("pivot_pin", "pin", "steel", "cots", P.STEEL, "3 mm silver steel pivot pin", stock="3 mm silver steel rod"),
        _bought("wm_stator", "weapon_motor", "brotherhobby_tc1404_3800kv__fixed", [P.WM_X, hy, hz], [180, 0, 180], parent="hammer",
                rotates_with="fixed", ports={"phases": P.PHASE_PORT}, exposed=True,
                exposed_reason="blade motor sits bare on the arm head, as on the real robot"),
        _made("blade", "weapon", "steel", "waterjet", "#55575a", "Hooked single-tooth blade, 2 mm steel", parent="hammer", rotates_with="blade", drive="motor_is_hub",
              at=[P.BLADE_X0, hy, hz], secondary_ops=["drilled"], min_web_mm=0.4,
              min_web_reason="the motor bell fixes the pattern: M2 holes on a 5 mm circle round its 1.5 mm shaft",
              weapon={"kind": "disc", "motor": "wm_stator", "cells": 2, "reduction": 1.0, "spin_axis": [1, 0, 0], "teeth": 1, "locking_bar": "blade_lock"},
              joint=revolute([P.BLADE_X0, hy, hz], pivot_as=list)),
        _bought("wm_bell", "other", "brotherhobby_tc1404_3800kv__bell", [P.WM_X - P.BLADE_X0, 0, 0], [180, 0, 180], role="rotor", exposed=True,
                exposed_reason="outrunner bell drives the blade directly", **spin),
        _made("cap", "other", "nylon", "fdm", P.BLACK, "Four-eared blade cap", print_orientation="-x", at=[-P.CAP_T, 0, 0], **spin),
        _made("blade_lock", "locking_bar", "petg", "fdm", "#d23a2a", "Blade lock pin, removed before a fight", print_orientation="-x", parent="hammer", tethered=True),
    ]
    return parts


def _parts():
    parts = [
        _made("tub", "structure", "nylon", "fdm", P.BLUE, "Tub, gear tower and wedge mounts in one print", print_orientation="+z"),
        _made("lid_l", "armor", "nylon", "fdm", P.ORANGE, "Left lid, switch side", print_orientation="+z"),
        _made("lid_r", "armor", "nylon", "fdm", P.ORANGE, "Right lid with the lead guard fin", print_orientation="+z"),
        _made("wedge", "wedge", "aluminium", "sheet_bent", P.GREY, "Front plate, 1 mm aluminium, ends folded back"),
    ] + _weapon_parts()
    for s, v in SIDE.items():
        parts += [
            _made(f"side_{s}", "armor", "nylon", "fdm", P.RED, "Wheel guard", print_orientation="-x" if v > 0 else "+x"),
            _made(f"fork_{s}", "fork", "titanium", "laser", P.STEEL, "Barbed fork, 2 mm titanium on edge"),
            _made(f"axle_{s}", "shaft", "steel", "turned", P.STEEL, "Headed front axle"),
            _made(f"belt_{s}", "belt", "rubber", "cots", P.BLACK, "O-ring, rear wheel to front wheel",
                  belt={"pulleys": [f"pulley_rear_{s}", f"pulley_front_{s}"], "kind": "o_ring", "stock": {"id_mm": P.BELT_ID, "cs_mm": P.BELT_CS},
                        "length_mm": round(3.14159 * P.BELT_ID, 1), "width_mm": P.BELT_CS}),
            _bought(f"motor_{s}", "motor", "n10_2200rpm_6v", [v * P.MOTOR_X, P.REAR_Y, P.WHEEL_R], [90, 0, 0] if v > 0 else [-90, 0, 180],
                    retained="pocket"),
        ]
        for e in ("front", "rear"):
            parts.append(_made(f"hub_{e}_{s}", "other", "nylon", "fdm", P.PURPLE, "Wheel hub", print_orientation="-x" if v > 0 else "+x"))
            parts.append(_made(f"pulley_{e}_{s}", "pulley", "nylon", "fdm", P.PURPLE, "Belt pulley with keyed sleeve", print_orientation="+x" if v > 0 else "-x"))
            parts.append(_made(f"tyre_{e}_{s}", "wheel", "tpu", "fdm", P.TYRE, "Ribbed tyre", tyre_of=f"hub_{e}_{s}", print_orientation="+x"))
    parts += [
        _bought("arm_motor", "motor", "n10_300rpm_6v", [P.AM_X, P.AM_Y, P.AM_Z], [0, 0, 180], retained="pocket", drives_weapon="arm", exposed=True,
                exposed_reason="gearbox end shows in the lead well beside the tower, as on the real robot"),
        _bought("battery", "battery", "lipo_2s_180_turnabot", P.BATTERY_AT, [0, 0, 90], retained="pocket"),
        _bought("rx", "esc", "malenki_nano", P.RX_AT, retained="strap", retained_reason="cable tie through two floor slots"),
        _bought("wesc", "esc", "bbb_ant_esc", P.ESC_AT, [0, 0, 180], retained="strap", retained_reason="cable tie through two floor slots"),
        _bought("switch", "switch", "switch_bbb_ant_rvrn2", P.SWITCH_AT, tool_free=True, marked=True, label="POWER ON/OFF", off_dir=[1, 0, 0]),
    ]
    return parts


def _connections():
    c = [
        ("lid_l", "tub", "screw", "four M2 screws clamp the lid on the tub rim; it closes the battery and left motor pockets"),
        ("lid_r", "tub", "screw", "four M2 screws clamp the lid on the tub rim; its ribs hold the arm motor down"),
        ("wedge", "tub", "screw", "four M2 screws clamp the plate flat on the two sloped mount blocks, which take the hit in compression"),
        ("arm", "pivot_pin", "shaft", "arm hub turns on the 3 mm steel pin between the two tower cheeks"),
        ("pivot_pin", "tub", "press_fit", "pin pressed through both printed cheeks, which carry the strike load in double shear"),
        ("hammer", "arm", "screw", "three M2 screws clamp the plate flat on the side of the printed arm"),
        ("pinion", "arm_motor", "shaft", "D-bore pressed on the 3 mm D-shaft; the flat carries the swing torque"),
        ("arm_motor", "tub", "interlock", "gearmotor drops into a snug cradle and two lid ribs clamp it down"),
        ("wm_stator", "hammer", "screw", "motor base bolted flat to the hammer plate with its four M2 base screws"),
        ("wm_bell", "wm_stator", "shaft", "outrunner bell turns on the stator bearings"),
        ("blade", "wm_bell", "screw", "two M2 screws in the bell holes clamp cap and blade to the bell face"),
        ("cap", "wm_bell", "screw", "the two bell screws clamp the cap on the blade; its four pegs sit in blade holes and share the drive torque"),
        ("blade_lock", "hammer", "pin", "pin slides through the hammer plate and sits in the blade window so the blade cannot turn"),
        ("battery", "tub", "interlock", "pack sits between front wall, fence and stops on two rails, clamped down by the lid"),
        ("rx", "tub", "interlock", "board strapped to the tub floor with a cable tie through two floor slots"),
        ("wesc", "tub", "interlock", "board strapped to the tub floor with a cable tie through two floor slots"),
        ("switch", "tub", "screw", "both switch ears screwed down on printed posts"),
    ]
    for s in SIDE:
        c += [(f"side_{s}", "tub", "screw", "two M2 screws pull the plate's pegs onto the tub's posts"),
              (f"fork_{s}", "tub", "screw", "two M2 screws clamp the fork tail flat on the side of its mount block"),
              (f"motor_{s}", "tub", "interlock", "gearmotor drops into a snug cradle and is clamped down by the lid"),
              (f"pulley_rear_{s}", f"motor_{s}", "press_fit", "D-bore pressed on the 3 mm D-shaft; the flat carries the drive torque"),
              (f"pulley_front_{s}", f"axle_{s}", "shaft", "front pulley turns on its headed axle, driven by the belt"),
              (f"axle_{s}", "tub", "press_fit", "3 mm shank pressed 6 mm deep into a printed wall boss"),
              (f"belt_{s}", f"pulley_rear_{s}", "interlock", "stretched O-ring sits in the pulley groove; its tension and the flanks keep it on"),
              (f"belt_{s}", f"pulley_front_{s}", "interlock", "stretched O-ring sits in the pulley groove and drives the front wheel")]
        c += [(f"tyre_{e}_{s}", f"hub_{e}_{s}", "press_fit", "TPU tyre stretched over the hub rim") for e in ("front", "rear")]
        c += [(f"hub_{e}_{s}", f"pulley_{e}_{s}", "press_fit", "hub pressed on the pulley sleeve; its two flats carry the drive torque") for e in ("front", "rear")]
    return [_join(*row) for row in c]


def _wires():
    w = wirer("kind", "awg", "slack", order="id from to kind awg slack_mm *", via_as=list, slack=P.LEAD_SLACK)
    return [
        w("w_bat_sw", "battery.jst_rcy", "switch.in", "power", P.AWG_POWER),
        w("w_sw_rx", "switch.out", "rx.bat", "power", P.AWG_POWER),
        w("w_sw_wesc", "switch.out", "wesc.bat", "power", P.AWG_POWER),
        w("w_ml", "rx.m2", "motor_l.terminals", "motor", P.AWG_MOTOR),
        w("w_mr", "rx.m1", "motor_r.terminals", "motor", P.AWG_MOTOR),
        w("w_arm", "rx.wpn", "arm_motor.terminals", "motor", P.AWG_MOTOR),
        w("w_sig_wesc", "rx.wpn", "wesc.rx", "signal", P.AWG_SIGNAL),
        w("w_weapon", "wesc.motor", "wm_stator.phases", "motor", P.AWG_MOTOR, P.SWING_SLACK, external=True, via=P.arm_lead(),
          rotor_ok="phase leads are taped along the arm and swing with it; the loop at the tower takes up the swing",
          exposed_reason="phase leads run up the outside of the arm to the bare motor, as on the real robot"),
    ]


PHOTOS = {"aws74": "front_right_iso", "aws76": "front_left_iso", "aws77": "front_left_iso"}


def make_spec():
    return {
        "name": "thwack_attack", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller", "generator": MODEL,
        "parts": _parts(), "fasteners": fasteners.records(), "wires": _wires(), "connections": _connections(),
        "gears": [{"a": "pinion", "b": "arm", "teeth_a": P.PINION_TEETH, "teeth_b": P.ARM_TEETH, "module": P.GEAR_M}],
        "teardown": [{"parts": ["arm"], "dir": [0, P.PIVOT_Y - P.AM_Y, P.PIVOT_Z - P.AM_Z]}, {"parts": ["arm_motor", "pinion"], "dir": [0, 0, 1]}],
        "allow_overlap": [overlapper()("pinion", "arm_motor", 0.3,
                                       "the D-shaft turns with the pinion; the catalogue draws shaft and gearbox as one still body")],
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "reference": [{"image": f"reference/thwack_attack.{k}.webp", "mask": f"reference/thwack_attack.{k}_mask.png", "view": v, "approximate": True} for k, v in PHOTOS.items()],
        "reference_copy": {"robot": "Thwack Attack", "source": "AWS wiki photos aws74, aws76, aws77"},
        "proven_design": {"robot": "Thwack Attack", "source": "https://aws.fandom.com/wiki/Thwack_Attack"},
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": P.LIMIT},
                   {"id": "c_size", "text": "Fits a 150 mm square", "metric": "footprint_mm", "op": "<=", "value": P.LIMIT}],
    }


def main():
    write_spec(Path(__file__).resolve().parents[2], make_spec(), end="\n")
