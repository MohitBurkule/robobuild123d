"""Part registry and spec.json generator."""

from __future__ import annotations

from pathlib import Path

from robot.specgen import LABEL_FIRST, buyer, connector, maker, revolute, rounded, wirer, write_spec

from . import box, drive, fasteners, jaw, params as P, saw

MODEL = "src/build_i_saw_that.py"
SIDE = {"l": -1, "r": 1}

BUILDERS = {"tub": box.build_tub, "lid": box.build_lid, "jaw": jaw.build_jaw, "arm": saw.build_arm, "pivot_pin": saw.build_pin,
            "blade": saw.build_blade, "clamp": saw.build_clamp, "blade_lock": saw.build_lock}
for _s, _v in SIDE.items():
    BUILDERS[f"fork_{_s}"] = lambda v=_v: jaw.build_fork(v)
    BUILDERS[f"hub_{_s}"] = lambda v=_v: drive.build_hub(v)
    BUILDERS[f"tyre_{_s}"] = lambda v=_v: drive.build_tyre(v)


def build(part):
    return fasteners.cut(part, BUILDERS[part]())


_made = maker(MODEL, "material", "process", "color", "label", order=LABEL_FIRST, at_as=list, rot_as=list)
_bought = buyer("at", "rot", order="id kind role catalog parent rotates_with at rot *", at_as=list, rot_as=list)
PRESS_MM, GRIP_MM = 0.05, 0.1      # interference of a press fit: steel in plastic, printed and rubber hubs
SOFT = ("hub", "tyre")
_join = connector(interference_mm=lambda f: (GRIP_MM if f["a"].startswith(SOFT) else PRESS_MM) if f["method"] == "press_fit" else None)


LATTICE = {"exposed": True, "exposed_reason": "the real robot's lid is a lattice of open triangles with a window behind the arm; the parts show through it in the photo"}


def _middle(body):
    return rounded(body.center)


def _parts():
    head = [P.HEAD_Y, P.HEAD_Z]
    disc = [P.DISC_X1, *head]
    bare = "saw motor sits bare on the arm tip, as on the real robot"
    parts = [
        _made("tub", "structure", "nylon", "fdm", P.BLUE, "Blue electronics box", print_orientation="+z"),
        _made("lid", "armor", "nylon", "fdm", P.BLUE, "Blue lid with rows of triangular windows", print_orientation="-z"),
        _made("jaw", "structure", "pc", "fdm", P.BLACK, "Black toothed jaw", print_orientation="+z"),
        _made("arm", "structure", "nylon", "fdm", P.BLACK, "Swinging saw arm", print_orientation="-x",
              weapon={"kind": "axe", "motor": "servo"},
              joint=revolute([0, P.PIVOT_Y, P.PIVOT_Z], low=-P.SWING, high=0, pivot_as=list)),
        _made("pivot_pin", "pin", "steel", "cots", P.STEEL, "3 mm silver steel pivot pin", stock="3 mm silver steel rod"),
        _bought("wm_stator", "weapon_motor", "brotherhobby_tc1404_3800kv__fixed", [P.WM_X, *head], [0, 0, 180], parent="arm", rotates_with="fixed",
                exposed=True, exposed_reason=bare),
        _made("blade", "weapon", "steel", "laser", "#1c211f", "Bosch Carbide Multi Wheel 50 x 10 mm, modelled as a 1 mm steel disc", parent="arm",
              rotates_with="blade", drive="motor_is_hub", at=disc,
              weapon={"kind": "disc", "motor": "wm_stator", "cells": 2, "reduction": 1.0, "spin_axis": [1, 0, 0], "teeth": P.SLOTS, "locking_bar": "blade_lock"},
              joint=revolute([P.DISC_X1 - P.DISC_T / 2, *head], pivot_as=list)),
        _bought("wm_bell", "other", "brotherhobby_tc1404_3800kv__bell", [P.WM_X - P.DISC_X1, 0, 0], [0, 0, 180], role="rotor", parent="blade",
                rotates_with="blade", exposed=True, exposed_reason=bare),
        _made("clamp", "other", "petg", "fdm", P.SAW_BLUE, "Blue blade clamp with centring spigot", parent="blade", rotates_with="blade", print_orientation="+x"),
        _made("blade_lock", "locking_bar", "petg", "fdm", "#d23a2a", "Blade lock pin, removed before a fight", print_orientation="-x", parent="arm", tethered=True),
        _bought("servo", "servo", "servo_cs07", [P.SERVO_X, P.SERVO_Y, P.PIVOT_Z], [90, 0, 90], retained="screws", **LATTICE),
        _bought("battery", "battery", P.BATTERY, _middle(P.BATTERY_BOX), [0, 0, P.BATTERY_YAW], retained="strap",
                retained_reason="cable tie through two floor slots, the front wall and a printed fence stop its ends", **LATTICE),
        _bought("rx", "esc", P.RX, _middle(P.RX_BOX), [0, 0, P.RX_YAW], retained="strap", retained_reason="cable tie through two floor slots", **LATTICE),
        _bought("wesc", "esc", P.WESC, _middle(P.ESC_BOX), [0, 0, P.ESC_YAW], retained="strap", retained_reason="cable tie through two floor slots", **LATTICE),
        _bought("switch", "switch", "switch_bbb_ant_rvrn2", P.SWITCH_AT, [0, 0, 90], tool_free=True, marked=True, label="POWER ON/OFF",
                off_dir=[0, -1, 0], exposed=True, exposed_reason="the real robot's switch stands on top of the lid"),
    ]
    for s, v in SIDE.items():
        parts += [
            _made(f"fork_{s}", "fork", "steel", "laser", "#8d9284", "Barbed steel fork, stands on edge"),
            _bought(f"motor_{s}", "motor", P.MOTOR, [v * P.MOTOR_X, P.AXLE_Y, P.WHEEL_R], list(P.MOT.spec_rot(v)),
                    retained="pocket", exposed=True,
                    exposed_reason="the bare shaft runs out to the wheel and the lid above is an open lattice, as on the real robot"),
            _made(f"hub_{s}", "other", "nylon", "fdm", P.DARK, "Wheel hub with three swept windows", print_orientation="-x" if v > 0 else "+x"),
            _made(f"tyre_{s}", "wheel", "tpu", "fdm", "#26292a", "Ribbed tyre", tyre_of=f"hub_{s}", print_orientation="+x"),
        ]
    return parts


def _connections():
    c = [
        ("lid", "tub", "screw", "four M2 screws clamp the lid on the box rim; its pads hold the gearmotors down"),
        ("jaw", "tub", "screw", "four M2 screws through the jaw's back wall into the box's front bosses carry the ramming load"),
        ("arm", "servo", "shaft", "arm hub sits on the servo spline and is held by the servo's own output screw"),
        ("arm", "pivot_pin", "shaft", "other end of the arm hub turns on a 3 mm steel pin, so the spline sees no bending"),
        ("pivot_pin", "tub", "press_fit", "pin pressed through a printed post beside the arm"),
        ("servo", "tub", "screw", "both servo ears are screwed to printed posts that run into the box walls"),
        ("wm_stator", "arm", "screw", "motor base bolted flat to the arm head with its four M2 base screws"),
        ("wm_bell", "wm_stator", "shaft", "outrunner bell turns on the stator bearings"),
        ("clamp", "wm_bell", "screw", "two M2 screws pull the clamp to the motor bell with the blade squeezed between them"),
        ("blade", "wm_bell", "screw", "both clamp screws run through the blade bore into the bell and squeeze the blade between clamp and bell"),
        ("blade", "clamp", "interlock", "10 mm bore sits on the clamp's spigot and the flange squeezes the blade against the motor bell"),
        ("blade_lock", "arm", "pin", "lock pin slides through the arm and one blade keyhole, so the blade cannot turn"),
        ("battery", "tub", "interlock", "pack lies on the floor between the front wall and a fence under a cable tie"),
        ("rx", "tub", "interlock", "receiver board lies on the floor under a cable tie through two floor slots"),
        ("wesc", "tub", "interlock", "speed controller lies on the floor under a cable tie through two floor slots"),
        ("switch", "lid", "screw", "both switch ears are screwed down on two posts printed on the lid"),
    ]
    for s in SIDE:
        c += [(f"fork_{s}", "jaw", "interlock", "fork tail sits in a slot in the jaw and an M2 screw clamps it there, so it cannot turn or pull out"),
              (f"motor_{s}", "tub", "interlock", "gearmotor drops between the rear wall and a front stop; the lid pads clamp it down"),
              (f"hub_{s}", f"motor_{s}", "press_fit", "D-bore pressed on the 3 mm D-shaft; the flat carries the drive torque"),
              (f"tyre_{s}", f"hub_{s}", "press_fit", "TPU tyre stretched over the hub rim, stopped by the outer lip")]
    return [_join(*row) for row in c]


AWG = {"power": 22, "motor": 26, "signal": 28}
SLACK, WEAPON_SLACK = 8, 40        # mm of spare wire; the saw leads need a loop for the swing


def _wires():
    w = wirer("kind", "awg", "slack", order="id from to kind awg slack_mm *", via_as=list, slack=SLACK)
    return [
        w("w_bat_sw", f"battery.{P.BATTERY_PACK.port}", "switch.in", "power", AWG["power"], **P.SWITCH_WIRE),
        w("w_sw_rx", "switch.out", "rx.bat", "power", AWG["power"], **P.SWITCH_WIRE),
        w("w_sw_wesc", "switch.out", "wesc.bat", "power", AWG["power"], **P.SWITCH_WIRE),
        w("w_ml", "rx.m2", "motor_l.terminals", "motor", AWG["motor"], via=P.MOTOR_L_VIA),
        w("w_mr", "rx.m1", "motor_r.terminals", "motor", AWG["motor"], via=P.MOTOR_R_VIA),
        w("w_servo", "rx.wpn", "servo.signal", "signal", AWG["signal"], via=P.SERVO_WIRE_VIA),
        w("w_sig_wesc", "rx.wpn", "wesc.rx", "signal", AWG["signal"], via=P.ESC_SIGNAL_VIA),
        # up the back edge of the arm, as in the photo, with a free loop at the pivot so the arm can swing
        w("w_weapon", "wesc.motor", "wm_stator.phases", "motor", AWG["motor"], WEAPON_SLACK, external=True, via=P.LEAD_VIA,
          rotor_ok="phase leads are taped along the back edge of the arm and swing with it; the loop at the pivot takes up the swing",
          exposed_reason="phase leads run up the outside of the arm to the bare motor, as on the real robot"),
    ]


PHOTO = "i_saw_that_.aws76"


def make_spec():
    return {
        "name": "i_saw_that", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller", "generator": MODEL,
        "parts": _parts(), "fasteners": fasteners.records(), "wires": _wires(), "connections": _connections(),
        "teardown": [{"parts": [f"motor_{s}", f"hub_{s}", f"tyre_{s}"], "dir": [0, 0, 1]} for s in SIDE],
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "reference": [{"image": f"reference/{PHOTO}.webp", "mask": f"reference/{PHOTO}_mask.png", "view": "iso", "approximate": True}],
        "reference_copy": {"robot": "I SAW that!", "source": "AWS wiki photo, AWS 76", "printed_front": {
            "jaw": {"photo": f"{PHOTO}.webp", "shows": "3D print layer lines along the outside of the near side wall and its teeth, one piece with the jaw floor"}}},
        "proven_design": {"robot": "I SAW that!", "source": "AWS wiki photo, AWS 76"},
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": P.LIMIT},
                   {"id": "c_size", "text": "Fits a 150 mm square", "metric": "footprint_mm", "op": "<=", "value": P.LIMIT}],
    }


def main():
    write_spec(Path(__file__).resolve().parents[2], make_spec(), end="\n")
