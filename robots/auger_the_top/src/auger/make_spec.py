"""Writes ../../spec.json and builds each made part (`build(part)`), all from params.py."""

import json
from pathlib import Path

from . import chassis, fasteners, weapon
from . import params as P

PHOTO = "reference/auger_the_top.aws72.webp"
SIDES = ((1, "r"), (-1, "l"))

BUILDERS = {
    "tub": chassis.tub, "deck": chassis.deck, "horn": weapon.horn, "head": weapon.head, "bit": weapon.bit,
    "arm_l": lambda: weapon.arm_plate(-1), "arm_r": lambda: weapon.arm_plate(1), "idler_pin": weapon.idler_pin,
    "tie_0": lambda: weapon.tie(0), "tie_1": lambda: weapon.tie(1),
    **{f"fork_{s}{n}": (lambda x=sx * fx: weapon.fork(x)) for sx, s in SIDES for n, fx in enumerate(P.FORK_X)},
}


def build(part):
    return fasteners.drill(part, BUILDERS[part]())


def made(pid, kind, material, process, color, **kw):
    d = {"id": pid, "kind": kind, "material": material, "process": process, "color": color,
         "shape": {"type": "model", "file": "src/build_auger.py", "params": {"part": pid}}, "at": [0, 0, 0], "rot": [0, 0, 0]}
    d.update(kw)
    return d


def bought(pid, kind, catalog, at, rot=(0, 0, 0), **kw):
    return {"id": pid, "kind": kind, "catalog": catalog, "at": [round(v, 4) for v in at], "rot": list(rot), **kw}


def parts():
    on_arm = {"parent": "arm_l"}
    motor_at = (0, P.MOTOR_Y, P.MOTOR_Z)
    out = [
        made("tub", "structure", "nylon", "fdm", P.GREEN, print_orientation="+z",
             label="Body, wheel guards and fork bosses in one print"),
        made("deck", "structure", "nylon", "fdm", P.GREEN, print_orientation="+z", label="Deck with the servo box"),
        made("arm_l", "weapon", "pc", "cnc", P.PLATE, label="Left arm plate, on the servo horn",
             weapon={"kind": "axe", "motor": "servo"},
             joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, P.PIVOT_Y, P.PIVOT_Z], "min": P.ARM_MIN,
                    "max": P.ARM_MAX, "default": 0}),
        made("arm_r", "plate", "pc", "cnc", P.PLATE, label="Right arm plate, on the idler pin", **on_arm),
        made("horn", "other", "nylon", "molded", "#e8e8e4", label="Servo horn, supplied with the CS07", **on_arm),
        made("head", "plate", "nylon", "fdm", P.MINT, print_orientation="-z", label="Motor plate", **on_arm),
        bought("motor", "weapon_motor", "brotherhobby_tc1404_3800kv__fixed", motor_at, (0, 90, 0), exposed=True,
               exposed_reason="The real robot carries its 1404 motor bare at the arm tip (AWS 69, 72 and 73 photos)", **on_arm),
        made("bit", "weapon", "steel", "turned", P.BLACK, label="Spinning bit on the motor shaft",
             weapon={"kind": "drill", "motor": "motor", "cells": 2, "reduction": 1.0, "spin_axis": [0, 0, 1]},
             parent="motor", joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [P.BELL_FACE, 0, 0], "min": -180,
                                    "max": 180, "default": 0}),
        bought("bell", "other", "brotherhobby_tc1404_3800kv__bell", (0, 0, P.BELL_FACE), (0, 90, 0), parent="bit",
               rotates_with="bit", exposed=True, color="#1f5fc4", exposed_reason="Outrunner bell, bare on the real robot"),
        made("tie_0", "other", "tpu", "fdm", P.YELLOW, print_orientation="+z", label="Lead tie", **on_arm),
        made("tie_1", "other", "tpu", "fdm", P.YELLOW, print_orientation="+z", label="Lead tie", **on_arm),
        made("idler_pin", "pin", "steel", "cots", "#b9bcc0", stock="3 mm dowel"),
        bought("servo", "servo", "servo_cs07", (P.SERVO_X, P.SERVO_Y, P.PIVOT_Z), (90, 0, -90), exposed=True,
               exposed_reason="Servo face shows in the left side of the servo box on the real robot"),
        bought("battery", "battery", "lipo_2s_350", P.BAT_AT, (0, 0, 180), retained="pocket"),
        bought("rx_esc", "esc", "malenki_nano", P.RX_AT, (0, 0, 0), retained="pocket"),
        bought("weapon_esc", "esc", "bbb_ant_esc", P.ESC_AT, (0, 0, 90), retained="pocket"),
        bought("switch", "switch", "switch_bbb_ant_rvrn2", (P.SWITCH_X, P.Y_REAR + P.SWITCH_FACE, P.SWITCH_Z), (90, 0, 0),
               tool_free=True, marked=True, label="POWER ON/OFF", off_dir=[0, -1, 0]),
    ]
    # the bit hangs from the motor, whose own axis (local x) points down
    next(p for p in out if p["id"] == "bit").update(at=[P.BELL_FACE, 0, 0], rot=[0, -90, 0])
    for sx, s in SIDES:
        rot = (0, 0, 0) if sx > 0 else (0, 0, 180)
        out.append(bought(f"gearmotor_{s}", "motor", "bbb_n10_1000rpm", (sx * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z), rot))
        out.append(bought(f"wheel_{s}", "wheel", "wheel_30x8", (sx * P.X_WHEEL, P.AXLE_Y, P.AXLE_Z), rot))
        for n, fx in enumerate(P.FORK_X):
            out.append(made(f"fork_{s}{n}", "fork", "steel", "laser", P.STEEL, label="Harpoon fork"))
            out.append(bought(f"nut_{s}{n}", "nut", "nut_m2", (sx * (fx + (1 if n else -1) * (P.BOSS_W / 2 + 0.8)), P.BOSS_Y, P.BOSS_Z), (0, 90, 0)))
    return out


def connections():
    c = [("deck", "tub", "screw", "Four M2 screws clamp the deck onto the tub walls and close the electronics bay"),
         ("servo", "deck", "screw", "Two M2 screws through the servo ears take the arm's reaction torque into the box"),
         ("horn", "servo", "shaft", "Horn hub on the servo output spline; the servo's bearings carry the left arm plate"),
         ("horn", "arm_l", "screw", "Two M2 screws carry the swing torque from the horn into the plate"),
         ("arm_r", "idler_pin", "shaft", "Right arm plate turns on the 3 mm idler pin in line with the servo spline"),
         ("bell", "motor", "shaft", "Motor bell turns on the stator's own bearings"),
         ("switch", "tub", "screw", "Two M2 screws hold the power switch ears to posts on the rear wall"),
         ("battery", "tub", "snap", "Pack captured between the front wall, two side ribs and the ribs under the deck"),
         ("rx_esc", "deck", "interlock", "Board lies on the pack between four ribs under the deck, which locate it and hold it down"),
         ("weapon_esc", "tub", "interlock", "Board sits in a ribbed tray on the tub floor and a rib under the deck holds it down")]
    out = [{"a": a, "b": b, "method": m, "reason": r} for a, b, m, r in c]
    out += [{"a": "idler_pin", "b": "deck", "method": "press_fit", "interference_mm": 0.06,
             "reason": "3 mm dowel pressed 6 mm deep into the idler boss of the servo box, carries the right arm plate"},
            {"a": "bit", "b": "bell", "method": "press_fit", "interference_mm": 0.05,
             "reason": "Bit bored 1.45 mm and pressed 4 mm over the motor's 1.5 mm shaft with retaining compound"}]
    for i in range(len(P.TIES)):
        out.append({"a": f"tie_{i}", "b": "arm_l", "method": "snap", "reason": "Stretch tie wrapped round the plate, holds the phase leads"})
    for _, s in SIDES:
        out.append({"a": f"wheel_{s}", "b": f"gearmotor_{s}", "method": "press_fit", "interference_mm": 0.1,
                    "reason": "Wheel hub pressed on the gearmotor's 3 mm D-shaft, drives the robot"})
        out.append({"a": f"gearmotor_{s}", "b": "tub", "method": "snap",
                    "reason": "Gearmotor sits in saddle ribs of the tub and is held down by ribs under the deck"})
    return out


def wires():
    w = [("w_bat_sw", "battery.xt30", "switch.in", 20, "power"), ("w_sw_rx", "switch.out", "rx_esc.bat", 20, "power"),
         ("w_sw_esc", "switch.out", "weapon_esc.bat", 20, "power"), ("w_rx_ml", "rx_esc.m2", "gearmotor_l.terminals", 24, "motor"),
         ("w_rx_mr", "rx_esc.m1", "gearmotor_r.terminals", 24, "motor"), ("w_rx_servo", "rx_esc.wpn", "servo.signal", 26, "signal"),
         ("w_rx_esc", "rx_esc.wpn", "weapon_esc.rx", 26, "signal"), ("w_esc_motor", "weapon_esc.motor", "motor.phases", 22, "motor")]
    out = [{"id": i, "from": a, "to": b, "awg": g, "kind": k, "slack_mm": 10} for i, a, b, g, k in w]
    # out of the servo box under the servo, up the inside of the left plate, into the groove of the motor plate
    x = -P.ARM_IN + 2.0
    along = [[x, P.PIVOT_Y + d * P.HORN_DIR[0], P.PIVOT_Z + d * P.HORN_DIR[1]] for d in (24.0, 34.0, 44.0, 62.0)]
    via = [[-10.5, -9.0, 28.5], [x, -2.0, 34.0], *along, [0, P.PIVOT_Y + 57.0, P.HEAD_BOT_Z + 0.8]]
    out[-1].update(via=[[round(float(v), 2) for v in p] for p in via],
                   rotor_ok="The 1404's leads leave its fixed base 1 mm above the bell; a groove in the motor plate holds them up",
                   external=True, exposed_reason="Phase leads run up the inside of the left arm plate under two ties, as on the real robot")
    return out


def make_spec():
    return {
        "name": "Auger The Top", "profile": "aws2025", "robot_type": "other", "locomotion": "roller",
        "generator": "src/auger/make_spec.py",
        "proven_design": {"robot": "Auger The Top", "source": "https://aws.fandom.com/wiki/Auger_The_Top"},
        "parts": parts(), "fasteners": fasteners.records(), "connections": connections(), "wires": wires(),
        "reference": [{"image": PHOTO, "mask": PHOTO.replace(".webp", "_mask.png"), "view": "iso", "approximate": True}],
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "AFHDS 2A (Malenki-Nano)", "cells": 2},
        "allow_overlap": [{"a": "idler_pin", "b": "deck", "max_depth_mm": 0.15,
                           "reason": "3 mm dowel pressed into a 2.94 mm bore, 0.03 mm of interference per side"}],
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
                   {"id": "c_footprint", "text": "Fits a 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    }


def main():
    path = Path(__file__).resolve().parents[2] / "spec.json"
    path.write_text(json.dumps(make_spec(), indent=1) + "\n")
    print("wrote", path)
