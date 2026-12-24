"""Writes ../../spec.json and builds each made part (`build(part)`), all from params.py."""

from functools import partial
from pathlib import Path

from robot.specgen import buyer, connector, maker, overlapper, revolute, rounded, tidy, wirer, write_spec

from . import chassis, fasteners, weapon
from . import params as P
from .geo import box, cyl_x, round_inside, span

PHOTO = "reference/auger_the_top.aws72.webp"
SIDES = ((1, "r"), (-1, "l"))

BUILDERS = {
    "tub": chassis.tub, "deck": chassis.deck, "horn": weapon.horn, "head": weapon.head, "bit": weapon.bit,
    "arm_l": lambda: weapon.arm_plate(-1), "arm_r": lambda: weapon.arm_plate(1), "idler_pin": weapon.idler_pin,
    "tie_0": lambda: weapon.tie(0), "tie_1": lambda: weapon.tie(1),
    **{f"fork_{s}{n}": (lambda x=sx * fx: weapon.fork(x)) for sx, s in SIDES for n, fx in enumerate(P.FORK_X)},
}


ROUNDED = ("tub", "deck", "head", "horn")      # printed and moulded parts


def _bought_shapes():
    """Envelopes of the bought parts: no corner radius may grow into them."""
    out = [box(*[v for c, d in zip(at, size) for v in span(c, d)])
           for at, size in ((P.BAT_AT, P.BAT), (P.RX_AT, P.RX), (P.ESC_AT, P.ESC),
                            ((P.SERVO_X, P.SERVO_Y, P.PIVOT_Z), (P.SERVO_H, P.SERVO_L, P.SERVO_W)),
                            ((P.EAR_X, P.SERVO_Y, P.PIVOT_Z), (P.EAR_T, P.EAR_L, P.SERVO_W)))]
    for sx, _ in SIDES:
        out += [box(*span(sx * x, P.FORK_T), P.FORK_SLOT_Y, P.FAR, 0, P.FORK_SLOT_ROOF - P.TOUCH) for x in P.FORK_X]
        out.append(box(sx * (P.MOTOR_X + P.GM.back), sx * (P.MOTOR_X + P.GM.face), *span(P.AXLE_Y, P.GM.width), *span(P.AXLE_Z, P.GM.height)))
        out.append(cyl_x(P.WHEEL_R, *span(sx * P.X_WHEEL, P.WHEEL_W), P.AXLE_Y, P.AXLE_Z))
    return out


def build(part):
    solid = BUILDERS[part]()
    if part in ROUNDED:
        solid = round_inside(solid, P.ROUND, clear=_bought_shapes())
    return fasteners.drill(part, solid)


SLACK = 10                # mm of spare wire
made = maker("src/build_auger.py", "material", "process", "color", order="id kind material process color shape at rot *", at_as=list, rot_as=list)


bought = buyer("at", "rot", at_as=tidy, rot_as=list)
join = connector(order="a b method * reason")
wire = wirer("awg", "kind", order="id from to awg kind slack_mm via *", via_as=partial(rounded, digits=2), slack=SLACK)


def parts():
    on_arm = {"parent": "arm_l"}
    motor_at = (0, P.MOTOR_Y, P.MOTOR_Z)
    out = [
        made("tub", "structure", "nylon", "fdm", P.GREEN, print_orientation="+z", solid_fraction=P.SOLID_TUB,
             label="Body, wheel guards and fork bosses in one print"),
        made("deck", "structure", "nylon", "fdm", P.GREEN, print_orientation="+z", solid_fraction=P.SOLID_DECK,
             label="Deck with the servo box"),
        made("arm_l", "weapon", "pc", "cnc", P.PLATE, label="Left arm plate, on the servo horn",
             weapon={"kind": "axe", "motor": "servo"},
             joint=revolute([0, P.PIVOT_Y, P.PIVOT_Z], low=P.ARM_MIN, high=P.ARM_MAX, pivot_as=list)),
        made("arm_r", "plate", "pc", "cnc", P.PLATE, label="Right arm plate, on the idler pin", **on_arm),
        made("horn", "other", "nylon", "molded", "#e8e8e4", label="Servo horn, supplied with the CS07", **on_arm),
        made("head", "structure", "nylon", "fdm", P.MINT, print_orientation="-z", solid_fraction=P.SOLID_HEAD, label="Motor plate", **on_arm),
        bought("motor", "weapon_motor", "brotherhobby_tc1404_3800kv__fixed", motor_at, (0, 90, 0), exposed=True,
               exposed_reason="The real robot carries its 1404 motor bare at the arm tip (AWS 69, 72 and 73 photos)", **on_arm),
        made("bit", "weapon", "steel", "turned", P.BLACK, label="Spinning bit on the motor shaft",
             weapon={"kind": "drill", "motor": "motor", "cells": 2, "reduction": 1.0, "spin_axis": [0, 0, 1]},
             parent="motor", joint=revolute([P.BELL_FACE, 0, 0], low=-180, high=180, pivot_as=list)),
        bought("bell", "other", "brotherhobby_tc1404_3800kv__bell", (0, 0, P.BELL_FACE), (0, 90, 0), parent="bit",
               rotates_with="bit", exposed=True, color="#1f5fc4", exposed_reason="Outrunner bell, bare on the real robot"),
        made("tie_0", "other", "tpu", "fdm", P.YELLOW, print_orientation="+z", label="Lead tie", **on_arm),
        made("tie_1", "other", "tpu", "fdm", P.YELLOW, print_orientation="+z", label="Lead tie", **on_arm),
        made("idler_pin", "pin", "steel", "cots", "#b9bcc0", stock="3 mm dowel"),
        bought("servo", "servo", "servo_cs07", (P.SERVO_X, P.SERVO_Y, P.PIVOT_Z), (90, 0, -90), exposed=True,
               exposed_reason="Servo face shows in the left side of the servo box on the real robot"),
        bought("battery", "battery", P.BATTERY, P.BAT_AT, P.BAT_PACK.spec_rot, retained="pocket"),
        bought("rx_esc", "esc", P.RECEIVER, P.RX_AT, P.RX_BOARD.spec_rot, retained="pocket"),
        bought("weapon_esc", "esc", P.WEAPON_ESC, P.ESC_AT, P.ESC_BOARD.spec_rot, retained="pocket"),
        bought("switch", "switch", "switch_bbb_ant_rvrn2", (P.SWITCH_X, P.Y_REAR - P.SWITCH_FLANGE + P.SWITCH_FACE, P.SWITCH_Z), (90, 0, 0),
               tool_free=True, marked=True, label="POWER ON/OFF", off_dir=[0, -1, 0]),
    ]
    # the bit hangs from the motor, whose own axis (local x) points down
    next(p for p in out if p["id"] == "bit").update(at=[P.BELL_FACE, 0, 0], rot=[0, -90, 0])
    for sx, s in SIDES:
        rot = (0, 0, 0) if sx > 0 else (0, 0, 180)
        out.append(bought(f"gearmotor_{s}", "motor", P.MOTOR, (sx * P.MOTOR_X, P.AXLE_Y, P.AXLE_Z), P.GM.spec_rot(sx)))
        out.append(bought(f"wheel_{s}", "wheel", "wheel_30x8", (sx * P.X_WHEEL, P.AXLE_Y, P.AXLE_Z), rot))
        for n, fx in enumerate(P.FORK_X):
            out.append(made(f"fork_{s}{n}", "fork", "steel", "laser", P.STEEL, label="Harpoon fork"))
            out.append(bought(f"nut_{s}{n}", "nut", "nut_m2", (sx * (fx + (1 if n else -1) * (P.BOSS_W + P.NUT_T) / 2), P.BOSS_Y, P.BOSS_Z), (0, 90, 0)))
    return out


def connections():
    c = [("deck", "tub", "screw", "Four M2 screws clamp the deck onto the tub walls and close the electronics bay"),
         ("servo", "deck", "screw", "Servo keyed in a close pocket that carries the arm's torque; two M2 screws through its ears hold it in"),
         ("horn", "servo", "shaft", "Horn hub on the servo output spline; the servo's bearings carry the left arm plate"),
         ("horn", "arm_l", "screw", "Two M2 screws carry the swing torque from the horn into the plate"),
         ("arm_r", "idler_pin", "shaft", "Right arm plate turns on the 3 mm idler pin in line with the servo spline"),
         ("bell", "motor", "shaft", "Motor bell turns on the stator's own bearings"),
         ("switch", "tub", "screw", "Two M2 screws hold the power switch ears to posts on the rear wall"),
         ("battery", "tub", "snap", "Pack captured between the front wall, two side ribs and the ribs under the deck"),
         ("rx_esc", "deck", "interlock", "Board lies on the pack between four ribs under the deck, which locate it and hold it down"),
         ("weapon_esc", "tub", "interlock", "Board sits in a ribbed tray on the tub floor and a rib under the deck holds it down")]
    out = [join(*row) for row in c]
    out += [join("idler_pin", "deck", "press_fit", "3 mm dowel pressed 6 mm deep into the idler boss of the servo box, carries the right arm plate",
                 interference_mm=0.06),
            join("bit", "bell", "press_fit", "Bit bored 1.45 mm and pressed 4 mm over the motor's 1.5 mm shaft with retaining compound",
                 interference_mm=0.05)]
    out += [join("head", f"arm_{s}", "screw", "Flange sits in a shallow seat milled in the plate, two M2 screws clamp it there", mechanical_key=True) for _, s in SIDES]
    for i in range(len(P.TIES)):
        out.append(join(f"tie_{i}", "arm_l", "snap", "Stretch tie wrapped round the plate, holds the phase leads"))
    for _, s in SIDES:
        out += [join(f"fork_{s}{n}", "tub", "screw", "Tab keyed in the boss slot by its roof and rear end, one M2 bolt clamps the slot",
                     mechanical_key=True) for n in range(len(P.FORK_X))]
        out.append(join(f"wheel_{s}", f"gearmotor_{s}", "press_fit", "Wheel hub pressed on the gearmotor's 3 mm D-shaft, drives the robot",
                        interference_mm=0.1))
        out.append(join(f"gearmotor_{s}", "tub", "snap", "Gearmotor sits in saddle ribs of the tub and is held down by ribs under the deck"))
    return out


WIRES = [("w_bat_sw", "battery.xt30", "switch.in", 20, "power"), ("w_sw_rx", "switch.out", "rx_esc.bat", 20, "power"),
         ("w_sw_esc", "switch.out", "weapon_esc.bat", 20, "power"), ("w_rx_ml", "rx_esc.m2", "gearmotor_l.terminals", 24, "motor"),
         ("w_rx_mr", "rx_esc.m1", "gearmotor_r.terminals", 24, "motor"), ("w_rx_servo", "rx_esc.wpn", "servo.signal", 26, "signal"),
         ("w_rx_esc", "rx_esc.wpn", "weapon_esc.rx", 26, "signal"), ("w_esc_motor", "weapon_esc.motor", "motor.phases", 22, "motor")]


def wires():
    leads = {"via": weapon.lead_path(),
             "rotor_ok": "The 1404's leads leave its fixed base 1 mm above the bell; a groove in the motor plate holds them up", "external": True,
             "exposed_reason": "Phase leads run up the inside of the left arm plate under two ties, as on the real robot"}
    return [wire(*row, **(leads if row[0] == "w_esc_motor" else {})) for row in WIRES]


def make_spec():
    return {
        "name": "Auger The Top", "profile": "aws2025", "robot_type": "other", "locomotion": "roller",
        "generator": "src/auger/make_spec.py",
        "proven_design": {"robot": "Auger The Top", "source": "https://aws.fandom.com/wiki/Auger_The_Top"},
        "reference_copy": {"robot": "Auger The Top", "source": "AWS wiki photos aws69 and aws72: four slim steel forks, one bolt each"},
        "parts": parts(), "fasteners": fasteners.records(), "connections": connections(), "wires": wires(),
        "teardown": [{"parts": [f"gearmotor_{s}", f"wheel_{s}"], "dir": [0, 0, 1],
                      "reason": "Wheel pressed on its motor: the pair lifts out through the open-top shaft slot"} for _, s in SIDES],
        "reference": [{"image": PHOTO, "mask": PHOTO.replace(".webp", "_mask.png"), "view": "iso", "approximate": True}],
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "AFHDS 2A (Malenki-Nano)", "cells": 2},
        "allow_overlap": [overlapper()("idler_pin", "deck", 0.15, "3 mm dowel pressed into a 2.94 mm bore, 0.03 mm of interference per side")],
        "claims": [{"id": "c_mass", "text": "150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
                   {"id": "c_footprint", "text": "Fits a 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    }


def main():
    write_spec(Path(__file__).resolve().parents[2], make_spec(), end="\n")
